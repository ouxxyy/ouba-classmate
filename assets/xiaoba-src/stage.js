/**
 * 小八 Three.js 三维舞台渲染模块
 * 保持原始 Meshopt 几何体、PBR 材质着色器与 6 条骨骼动画轨迹（Idle/Walk/TurnL/TurnR/Look/Wave）完整一致，
 * 移除低优先级限制以显著加快公网模型首帧就绪速度。
 */
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import manifest from './export/manifest.json';
import bounds from './export/motion-bounds.json';
import { seams } from './export/integration.json';
import { Court } from './export/reference-lighting.json';

export const H = manifest.bounds[1][1] - manifest.ground;
export const STEP = seams.Walk.wrapperDelta[2][3];
export const reach = Math.max(
  ...Object.values(bounds.clips).map(({ min, max }) =>
    Math.hypot(Math.max(-min[0], max[0]), Math.max(-min[2], max[2]))
  )
);
const net = Object.fromEntries(
  Object.entries(seams).map(([key, v]) => [key, new T.Matrix4().set(...v.wrapperDelta.flat())])
);
const duration = Object.fromEntries(manifest.animations.map((c) => [c.name, c.duration]));
export const rad = Math.PI / 180;

// 仅在完整动作周期结束时交接父级位移与旋转，周期内躯干运动忠实于原始 GLB 轨迹
export class Motion {
  constructor({ scene, animations }) {
    this.pivot = new T.Group();
    this.pivot.name = 'Path';
    this.pivot.add(scene);
    this.model = scene;
    this.joints = {};
    scene.traverse((o) => {
      if (o.userData.sourceName) this.joints[o.userData.sourceName] = o;
    });
    this.body = this.joints[manifest.travel];
    this.mixer = new T.AnimationMixer(scene);
    this.actions = Object.fromEntries(
      animations.map((clip) => {
        const action = this.mixer.clipAction(clip).setLoop(T.LoopOnce, 1);
        action.clampWhenFinished = true;
        return [clip.name, action];
      })
    );
    if (
      !this.body ||
      manifest.animations.some((c) => this.actions[c.name]?.getClip().tracks.length !== c.tracks)
    ) {
      throw Error('动作与交接清单不一致');
    }
    this.reset();
  }
  reset() {
    this.pivot.position.set(0, 0, 0);
    this.pivot.quaternion.identity();
    this.turn = 0;
    this.travel = 0;
    this.play('Idle');
  }
  play(name) {
    this.active?.stop();
    this.name = name;
    this.t = 0;
    this.active = this.actions[name].reset().play();
    this.mixer.update(0);
  }
  sample(t) {
    this.t = Math.max(0, Math.min(duration[this.name], t));
    this.active.time = this.t;
    this.mixer.update(0);
  }
  advance(dt, onEnd = () => this.name) {
    while (dt > 0) {
      const name = this.name;
      const left = duration[name] - this.t;
      if (dt + 1e-9 < left) {
        this.sample(this.t + dt);
        return;
      }
      dt -= left;
      this.sample(duration[name]);
      this.pivot.updateMatrix();
      this.pivot.matrix
        .multiply(net[name])
        .decompose(this.pivot.position, this.pivot.quaternion, this.pivot.scale);
      if (name === 'Walk') this.travel += STEP;
      if (name === 'TurnL') this.turn++;
      if (name === 'TurnR') this.turn--;
      this.play(onEnd(name) || 'Idle');
    }
  }
}

function lights(scene, renderer) {
  const room = new RoomEnvironment();
  const pm = new T.PMREMGenerator(renderer);
  const env = pm.fromScene(room, 0.04, 0.1, 100, { size: 128 });
  room.dispose();
  pm.dispose();
  scene.environment = env.texture;
  scene.environmentIntensity = 0.155;
  scene.add(new T.HemisphereLight(0xfff5e8, 0x866848, 0.21));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  Court.lights.forEach(({ matrix, color, name }, i) => {
    const light = new T.DirectionalLight(new T.Color(...color), [2.68, 3.05, 0.29][i]);
    light.name = name;
    if (i <= 1) {
      light.castShadow = true;
      light.shadow.mapSize.set(1024, 1024);
      light.shadow.radius = 1.5;
      light.shadow.bias = -0.000018;
      light.shadow.normalBias = 0.00035;
      light.shadow.intensity = 1;
      Object.assign(light.shadow.camera, {
        left: -0.54,
        right: 0.54,
        top: 0.54,
        bottom: -0.54,
        near: 0.2,
        far: 4,
      });
      light.shadow.camera.updateProjectionMatrix();
    }
    light.position.set(...matrix.slice(0, 3).map((row) => row[3]));
    light.target.position.y = 0.32;
    scene.add(light, light.target);
  });
  return env;
}

function contact(scene, rig) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  for (const [stop, a] of [
    [0, 1],
    [0.42, 0.83],
    [0.7, 0.28],
    [1, 0],
  ]) {
    gradient.addColorStop(stop, `rgba(0,0,0,${a})`);
  }
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 128, 128);
  const texture = new T.CanvasTexture(c);
  const geo = new T.PlaneGeometry(1, 1);
  geo.rotateX(-Math.PI / 2);
  const shoes = manifest.sections_in_order
    .filter((s) => s.includes('_shoe_'))
    .map((k) => {
      const section = manifest.sections[k];
      const foot = rig.joints[section.parents[0]];
      const m = new T.Mesh(
        geo,
        new T.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false })
      );
      m.name = k + ' • contact';
      scene.add(m);
      m.renderOrder = -1;
      const mid = new T.Vector3(...section.center);
      mid.y = manifest.ground;
      foot.worldToLocal(mid);
      const width = section.max[0] - section.min[0];
      const depth = section.max[2] - section.min[2];
      return () => {
        m.position.copy(mid).applyMatrix4(foot.matrixWorld);
        const h = Math.max(0, m.position.y);
        m.position.y = -0.0004;
        m.scale.set(width * 1.76 + h * 4, 1, depth * 1.67 + h * 4);
        m.material.opacity = 0.84 / (1 + h * 120);
        m.rotation.y = Math.atan2(foot.matrixWorld.elements[8], foot.matrixWorld.elements[10]);
      };
    });
  return () => shoes.forEach((fn) => fn());
}

function capVisibility(material) {
  material.onBeforeCompile = (shader) => {
    const vary = 'varying vec3 xbLocal; varying vec3 xbOrientation; varying float rimClearance;\n';
    shader.vertexShader =
      vary +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nxbLocal = position; xbOrientation = normal; rimClearance = .130 + (mat3(modelMatrix) * position).y;'
      );
    shader.fragmentShader =
      vary +
      shader.fragmentShader.replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
      float inset = .170 - length(xbLocal);
      float lip = smoothstep(.1,.62,xbOrientation.y)*smoothstep(.012,.043,-xbLocal.y);
      float throat = lip*smoothstep(.00024,.00082,inset)*(1.-smoothstep(.003,.005,inset));
      float openSky = mix(1.,clamp(.00012/max(inset,.0001),.045,.85),throat);
      float collar = smoothstep(-.0025,.016,rimClearance);
      openSky *= mix(.19,1.,collar);
      reflectedLight.indirectDiffuse *= openSky;
      reflectedLight.indirectSpecular *= openSky;
    `
      );
  };
  material.customProgramCacheKey = () => 'head-channel-collar';
}

function enamelFilter(material) {
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <map_fragment>',
      `#include <map_fragment>
      vec2 texels = vec2(textureSize(map,0));
      float rho = max(length(dFdx(vMapUv)*texels),length(dFdy(vMapUv)*texels));
      float amount = .64 * (1. - smoothstep(.36,1.0,rho));
      if (amount > .001 && texels.x >= 2500.) {
        vec2 dx=vec2(1./texels.x,0.), dy=vec2(0.,1./texels.y);
        vec3 a=textureLod(map,vMapUv-dx,0.).rgb, b=textureLod(map,vMapUv+dx,0.).rgb;
        vec3 c=textureLod(map,vMapUv-dy,0.).rgb, d=textureLod(map,vMapUv+dy,0.).rgb;
        vec3 base=sampledDiffuseColor.rgb;
        vec3 delta=base-.25*(a+b+c+d);
        vec3 limit=min(.2*base,vec3(.05));
        diffuseColor.rgb += diffuse * clamp(amount*delta,-limit,limit);
      }
    `
    );
  };
  material.customProgramCacheKey = () => 'enamel-filter';
}

/**
 * 双源并行竞速拉取：在 *.redboook.cn 站点同时并发请求同源（已启用宝塔 gzip_static 预压缩直出）
 * 与 Fastly CDN（oubacareer.com，开启 CORS *），谁先完整返回有效 ArrayBuffer 就立即采用并中止较慢一方，
 * 彻底消除原先串行 8 秒超时腰斩后再从头下载的性能灾难。
 */
export async function fetchAssetBuffer(sameOriginUrl, signal) {
  const host = (location.hostname || '').toLowerCase();
  const useDualRace = host.endsWith('.redboook.cn');
  const pull = async (targetUrl, opts, ctrl) => {
    const res = await fetch(targetUrl, { ...opts, signal: ctrl.signal });
    if (!res.ok) throw Error(`Asset ${res.status}`);
    const buf = await res.arrayBuffer();
    if (!buf.byteLength) throw Error('Empty buffer');
    return buf;
  };

  if (useDualRace) {
    const file = sameOriginUrl.split('?')[0].split('/').pop();
    const cdnUrl = `https://oubacareer.com/assets/xiaoba-v2/${file}`;
    const cSame = new AbortController();
    const cCdn = new AbortController();
    const onOuterAbort = () => {
      cSame.abort();
      cCdn.abort();
    };
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    signal?.addEventListener('abort', onOuterAbort, { once: true });
    try {
      const winner = await Promise.any([
        pull(sameOriginUrl, { credentials: 'omit' }, cSame).then((buf) => {
          cCdn.abort();
          return buf;
        }),
        pull(cdnUrl, { mode: 'cors', credentials: 'omit' }, cCdn).then((buf) => {
          cSame.abort();
          return buf;
        }),
      ]);
      return winner;
    } catch (err) {
      if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      throw err instanceof AggregateError ? err.errors[0] || Error('Dual fetch failed') : err;
    } finally {
      signal?.removeEventListener('abort', onOuterAbort);
    }
  }

  const response = await fetch(sameOriginUrl, { signal, credentials: 'omit' });
  if (!response.ok) throw Error(`GLB ${response.status}`);
  return response.arrayBuffer();
}

export async function createStage(canvas, urlOrBuffers, signal, upgrade = []) {
  const start = performance.now();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  // 支持直接消费 companion.js 顶层提前并行预取好的 ArrayBuffer / Promise，彻底打破串行加载瀑布
  const resolveItem = (item) => {
    if (item instanceof ArrayBuffer) return Promise.resolve(item);
    if (item && typeof item.then === 'function') return item;
    return fetchAssetBuffer(item, signal);
  };
  const chunks = await Promise.all([urlOrBuffers].flat().map(resolveItem));
  const data = chunks.length === 1 ? chunks[0] : await new Blob(chunks).arrayBuffer();
  const download = performance.now();
  const gltf = await loader.parseAsync(data, '');
  const decode = performance.now();
  const rig = new Motion(gltf);
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.01, 12);
  const renderer = new T.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    powerPreference: 'high-performance',
  });
  renderer.toneMapping = T.AgXToneMapping;
  renderer.toneMappingExposure = 1.06;
  scene.add(rig.pivot);
  scene.updateMatrixWorld(true);
  const env = lights(scene, renderer);
  const feet = contact(scene, rig);
  const mats = new Map();
  let count = 0;
  let triangles = 0;
  gltf.scene.traverse((obj) => {
    if (!obj.isMesh) return;
    const m = obj.material;
    mats.set(m.name, m);
    count++;
    triangles += obj.geometry.index.count / 3;
    if (m.name === 'MAT_Head') capVisibility(m);
    if (m.name === 'MAT_Shell') enamelFilter(m);
    if (m.transparent) {
      m.depthWrite = false;
      obj.renderOrder = 3;
    } else {
      obj.castShadow = true;
      obj.receiveShadow = true;
      m.shadowSide = m.name === 'MAT_Head' || m.name === 'MAT_Shell' ? T.BackSide : T.DoubleSide;
    }
    if (
      !obj.geometry.attributes.color ||
      !obj.geometry.attributes._partcolor ||
      !m.vertexColors ||
      m.aoMap
    ) {
      throw Error('材质或顶点色与工作件不同');
    }
  });
  if (
    mats.size !== manifest.materials ||
    count !== manifest.primitives ||
    triangles < 10000 ||
    gltf.parser.json.images.length !== manifest.textures ||
    [...mats.values()].some((m) => m.name !== 'MAT_Core' && !m.map)
  ) {
    throw Error('资源不完整');
  }
  const target = new T.Vector3();
  const eye = new T.Vector3();
  let lastPose;
  function draw({
    w,
    h,
    size,
    x = w / 2,
    y = h / 2,
    yaw = 0,
    pitch = 6,
    focus = H / 2,
    follow = false,
    custom,
  } = {}) {
    if (canvas.width !== w || canvas.height !== h) renderer.setSize(w, h, false);
    rig.pivot.updateMatrixWorld(true);
    feet();
    const k = H / size;
    camera.left = -x * k;
    camera.right = (w - x) * k;
    camera.top = y * k;
    camera.bottom = (y - h) * k;
    if (follow) rig.body.getWorldPosition(target);
    else target.set(0, 0, 0);
    target.y = focus;
    eye.setFromSphericalCoords(3, (90 - pitch) * rad, yaw * rad).add(target);
    camera.position.copy(eye);
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    const pose = rig.name + '-' + rig.t + '-' + rig.travel + '-' + rig.turn;
    renderer.shadowMap.needsUpdate = !!custom || pose !== lastPose;
    lastPose = pose;
    renderer.render(scene, custom || camera);
  }
  await renderer.compileAsync(scene, camera);
  const stats = {
    download: download - start,
    decode: decode - download,
    setup: performance.now() - decode,
    bytes: data.byteLength,
    triangles,
    count,
    materials: [...mats.values()].map((m) => [
      m.name,
      m.type,
      m.transparent,
      m.depthWrite,
      m.vertexColors,
      m.emissiveIntensity,
      m.map?.colorSpace,
      m.normalMap?.colorSpace,
    ]),
    textures: gltf.parser.json.images.length,
    actions: gltf.animations.map((c) => [
      c.name,
      c.duration,
      c.tracks.length,
      c.tracks[0].times.length,
    ]),
  };
  function dispose() {
    rig.mixer.stopAllAction();
    rig.mixer.uncacheRoot(rig.model);
    const all = new Set();
    scene.traverse((o) => {
      o.shadow?.dispose();
      if (o.isMesh) {
        all.add(o.geometry);
        all.add(o.material);
        for (const v of Object.values(o.material)) if (v?.isTexture) all.add(v);
      }
    });
    for (const res of all) {
      res.image?.close?.();
      res.dispose();
    }
    env.dispose();
    renderer.dispose();
  }
  const pending = new Map();
  async function upgradeMaps() {
    const p = gltf.parser;
    const swaps = new Map();
    for (const m of mats.values()) {
      for (const v of Object.values(m)) {
        if (v?.isTexture) {
          const index = p.associations.get(v)?.textures;
          const ref = p.json.textures[index]?.extensions?.EXT_texture_webp?.source;
          const name = p.json.images[ref]?.name;
          if (upgrade.includes(name)) {
            if (!swaps.has(name)) swaps.set(name, new Set());
            swaps.get(name).add(v);
          }
        }
      }
    }
    if (swaps.size !== upgrade.length) throw Error('原图索引不完整');
    for (const [name, versions] of swaps) {
      if (!pending.has(name)) {
        pending.set(
          name,
          (async () => {
            const buf = await fetchAssetBuffer(new URL(name + '.webp', import.meta.url).href, signal);
            const image = await createImageBitmap(new Blob([buf], { type: 'image/webp' }), {
              colorSpaceConversion: 'none',
            });
            if (signal?.aborted) {
              image.close();
              return;
            }
            const old = new Set();
            for (const texture of versions) {
              old.add(texture.image);
              texture.dispose();
            }
            for (const texture of versions) {
              texture.image = image;
              texture.needsUpdate = true;
              renderer.initTexture(texture);
            }
            for (const bitmap of old) if (bitmap !== image) bitmap?.close?.();
          })().catch((e) => {
            pending.delete(name);
            throw e;
          })
        );
      }
      await pending.get(name);
    }
  }
  return { scene, renderer, camera, rig, stats, draw, dispose, upgradeMaps };
}
