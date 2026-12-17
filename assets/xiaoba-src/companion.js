/**
 * 小八机器人桌宠 · 灵魂增强主控模块（适配 oubacareer.com 全站多 Tab）
 * 核心升级：
 * 1. position: fixed 视口纯浮层，100% 脱离文档流、零排版空白；
 * 2. 0.3s 侧边丝滑探入与静帧呼吸律动，后台高速流式加载 3D 模型并无缝交接，消灭生产久不行动；
 * 3. 初始位置严格避开画面正中央，路线自然流畅且取消每段僵硬回正；
 * 4. 集成《尼尔：机械纪元》机械生命体风格哲思气泡与全站跨 Tab / 页内 Tab 感知；
 * 5. 屏蔽卡片 Spotlight (--mx/--my) 与阅读进度条引发的 MutationObserver 风暴。
 */
import { template, pauseIcon } from './ui.js';
import { supportBlend } from './support.js';
import { boot, pieces, upgrade } from './transport.json';
import {
  measureSpace,
  choose,
  nearest,
  inside,
  footprint,
  safeCells,
  plan,
  wrap,
  vector,
  pitch as elevation,
  slope,
  height as H,
} from './space.js';
import {
  detectChannel,
  loadSoulMemory,
  saveSoulMemory,
  pickLine,
  isEnglishPage,
} from './dialogue.js';

const asset = (name) => new URL(name, import.meta.url).href;
const clamp = (n, l, h) => Math.min(h, Math.max(l, n));
const STAGE_VERSION = '20261218s1';

/** 顶层极速双源竞速预取：不等 DOM 扫描与 stage.js 下载完毕即并行拉取首屏 3D 模型 */
async function prefetchAssetBuffer(sameOriginUrl, signal) {
  const host = (location.hostname || '').toLowerCase();
  const pull = async (targetUrl, opts, ctrl) => {
    const res = await fetch(targetUrl, { ...opts, signal: ctrl.signal });
    if (!res.ok) throw Error(`Asset ${res.status}`);
    const buf = await res.arrayBuffer();
    if (!buf.byteLength) throw Error('Empty buffer');
    return buf;
  };
  if (host.endsWith('.redboook.cn')) {
    const file = sameOriginUrl.split('?')[0].split('/').pop();
    const cdnUrl = `https://oubacareer.com/assets/xiaoba-v2/${file}`;
    const cSame = new AbortController();
    const cCdn = new AbortController();
    const onAbort = () => {
      cSame.abort();
      cCdn.abort();
    };
    if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    signal?.addEventListener('abort', onAbort, { once: true });
    try {
      return await Promise.any([
        pull(sameOriginUrl, { credentials: 'omit' }, cSame).then((buf) => {
          cCdn.abort();
          return buf;
        }),
        pull(cdnUrl, { mode: 'cors', credentials: 'omit' }, cCdn).then((buf) => {
          cSame.abort();
          return buf;
        }),
      ]);
    } catch (err) {
      if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      throw err instanceof AggregateError ? err.errors[0] || Error('Prefetch failed') : err;
    } finally {
      signal?.removeEventListener('abort', onAbort);
    }
  }
  const response = await fetch(sameOriginUrl, { signal, credentials: 'omit' });
  if (!response.ok) throw Error(`GLB ${response.status}`);
  return response.arrayBuffer();
}

export function mount() {
  const previous = document.getElementById('xiaoba');
  if (previous) return previous.xiaoba;

  // 严格使用 position: fixed 视口纯浮层，绝不修改文档高度或产生底部大片空白
  const root = document.createElement('div');
  root.id = 'xiaoba';
  root.style.cssText =
    'position:fixed;inset:0;width:100%;height:100%;overflow:clip;pointer-events:none;z-index:42;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)';

  const sh = root.attachShadow({ mode: 'open' });
  sh.innerHTML = template;
  const $ = (s) => sh.querySelector(s);
  const pet = $('.pet');
  const hit = $('.hit');
  const viewer = $('dialog');
  const quick = $('.quick');
  const poster = $('.poster');
  const canvas = $('canvas');
  const still = $('dialog img');
  const message = $('.message');
  const speech = $('.speech');
  const speechText = $('.speech-text');
  const viewerQuote = $('.viewer-quote');

  if (isEnglishPage()) {
    const headSpan = $('.speech-head span:last-child');
    if (headSpan) headSpan.textContent = 'UNIT 08 · XIAOBA';
  }

  const life = new AbortController();
  const on = (o, k, f, opts) => o.addEventListener(k, f, { ...opts, signal: life.signal });
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const quiet = () =>
    reduced.matches ||
    navigator.connection?.saveData ||
    /^(slow-)?2g$/.test(navigator.connection?.effectiveType);
  const probe = ['127.0.0.1', 'localhost'].includes(location.hostname) ? window.__xbProbe : null;

  // 读取跨 Tab 会话记忆
  const channel = detectChannel();
  const memory = loadSoulMemory();
  const hopped = Boolean(
    memory && memory.lastPath && memory.lastPath !== location.pathname && Date.now() - (memory.at || 0) < 600000
  );
  let preferredSide = memory?.side || null;

  let space;
  let p;
  let screenPos;
  let stage;
  let loader;
  let loading;
  let quality = 'poster';
  let failure = '';
  let lost = false;
  let paused = false;
  let suspended = true;
  let visible = false;
  let scrolling = false;
  let blocked = false;
  let blurred = false;
  let disposed = false;
  let expanded = false;
  let manual = false;
  let keyboard = false;
  let stillWave = false;
  let posterGreeting = false;
  let hasAutoGreeted = false;
  let hasSpokenEnter = false;
  const mountedAt = performance.now();

  let preloadController = null;
  let stageModulePromise = null;
  let bootChunksPromise = null;
  const usingBoot = Array.isArray(boot) && boot.length > 0;
  const initialPieces = usingBoot ? boot : pieces;

  // 模块挂载即立刻并行预热 stage.js、roam-boot.bin 与 wave.webp，彻底消灭首屏串行加载瀑布
  if (!quiet()) {
    const wavePreload = new Image();
    wavePreload.src = asset('wave.webp');
    if (window.WebGL2RenderingContext) {
      preloadController = new AbortController();
      stageModulePromise = import(asset(`stage.js?v=${STAGE_VERSION}`));
      stageModulePromise.catch(() => {});
      bootChunksPromise = initialPieces.map((file) => {
        const prom = prefetchAssetBuffer(asset(file), preloadController.signal);
        prom.catch(() => {});
        return prom;
      });
    }
  }

  let clock = 0;
  let prev = 0;
  let raf = 0;
  let dirty = true;
  let resume = 0;
  let cycle = 0;
  let waves = 0;
  let greeting = false;
  let settle = null;
  let cool = 0;
  let hold = false;
  let drag = false;
  let two = false;
  let cancelled = false;
  let origin;
  let distance;
  let fromY;
  let scrollAnchorY = window.scrollY || 0;

  let scrollTimer;
  let scrollCheckTimer;
  let checkTimer;
  let toolsTimer;
  let hideRafTimer;
  let speechTimer;
  let enterSpeechTimer;
  let idleSpeechTimer;
  const posterGreetTimers = [];
  let lastSpokeAt = 0;
  let lastTabReactAt = 0;
  let currentSpeech = '';

  let yaw = -11;
  let pitch = 6;
  let zoom = 1;
  let pan = 0;
  let sy = yaw;
  let sp = pitch;
  let sz = zoom;
  let sc = pan;

  const queue = [];
  const history = [];
  const pointers = new Map();
  let blend = null;
  let afterBlend = null;
  let parkUntil = 0;
  let glanceAfter = 0;

  function clearBlend() {
    blend?.restore();
    blend = null;
    afterBlend = null;
  }

  function connect(entering, t, after) {
    const rig = stage.rig;
    blend = supportBlend(rig, entering, t);
    afterBlend = after;
    rig.name = entering ? 'joining' : 'gathering';
    event(rig.name);
  }

  const getSide = () => (screenPos && space ? (screenPos.x < space.width * 0.5 ? 'left' : 'right') : preferredSide);

  const stats = () => ({
    quality,
    failure,
    paused,
    suspended,
    visible,
    scrolling,
    lost,
    expanded,
    manual,
    clock,
    cycle,
    waves,
    greeting,
    drag,
    two,
    points: pointers.size,
    zoom,
    pitch,
    yaw,
    pan,
    size: p?.h,
    x: screenPos?.x,
    y: screenPos?.y,
    base: p && [p.x, p.y],
    bounds: screenPos && footprint(screenPos),
    hidden: !visible,
    action: stage?.rig.name || (stillWave ? 'PosterWave' : 'PosterBreathe'),
    time: stage?.rig.t || 0,
    turn: stage?.rig.turn || 0,
    travel: stage?.rig.travel || 0,
    draws: stage?.renderer.info.render.frame || 0,
    channel,
    side: getSide(),
    speech: currentSpeech,
    speechVisible: speech.classList.contains('is-shown'),
  });

  const event = (label) => probe?.event?.(label, stats());

  /** 更新进出场侧边偏移变量，让小八始终贴近最近一侧边缘探出与退回 */
  function syncEnterAxis() {
    if (!screenPos || !space) return;
    const isLeft = screenPos.x < space.width * 0.5;
    pet.style.setProperty('--enter-x', isLeft ? '-18px' : '18px');
  }

  /** 精准定位哲学气泡：在上方/下方候选位中自动挑选遮挡正文文字最少的一侧，且永不超出视口边界 */
  function positionSpeech() {
    if (!speech.classList.contains('is-shown') || !screenPos || !space || expanded || !visible) return;
    const bw = speech.offsetWidth || 200;
    const bh = speech.offsetHeight || 60;
    const margin = 10;
    const vw = space.width;
    const vh = space.height;
    const [, t, , b] = footprint(screenPos);
    const onLeft = screenPos.x < vw * 0.5;

    // 紧贴所在侧边缘，最大程度留在侧翼边栏空白带内
    const baseLeft = onLeft ? margin : vw - bw - margin;
    const left = clamp(baseLeft, margin, Math.max(margin, vw - bw - margin));

    const candidates = [];
    if (t - bh - 12 >= 68) candidates.push({ top: t - bh - 12, below: false });
    if (b + 10 + bh <= vh - margin) candidates.push({ top: b + 10, below: true });
    if (!candidates.length) {
      candidates.push({ top: clamp(t - bh - 12, 68, Math.max(68, vh - bh - margin)), below: false });
    }

    const overlapArea = (l1, t1, r1, b1) => {
      let area = 0;
      for (const a of space.text) {
        const ox = Math.max(0, Math.min(r1, a[2]) - Math.max(l1, a[0]));
        if (!ox) continue;
        const oy = Math.max(0, Math.min(b1, a[3]) - Math.max(t1, a[1]));
        area += ox * oy;
      }
      return area;
    };

    let chosen = candidates[0];
    let minArea = Infinity;
    for (const c of candidates) {
      const area = overlapArea(left, c.top, left + bw, c.top + bh) + (c.below ? 80 : 0);
      if (area < minArea) {
        minArea = area;
        chosen = c;
      }
    }

    const tailX = clamp(screenPos.x - left - 4, 14, Math.max(14, bw - 22));
    speech.style.left = `${Math.round(left)}px`;
    speech.style.top = `${Math.round(chosen.top)}px`;
    speech.style.setProperty('--tail-x', `${Math.round(tailX)}px`);
    speech.classList.toggle('is-below', chosen.below);
  }

  function hideSpeech() {
    clearTimeout(speechTimer);
    speech.classList.remove('is-shown');
  }

  /** 让小八开口说一句带尼尔灵魂气质的话 */
  function say(kindOrText, opts = {}) {
    if (disposed) return '';
    const isDirect = opts.direct === true;
    const text = isDirect ? String(kindOrText || '') : pickLine(kindOrText, { hopped, channel });
    if (!text) return '';
    currentSpeech = text;
    lastSpokeAt = performance.now();

    if (expanded) {
      viewerQuote.textContent = text;
      viewerQuote.classList.add('is-shown');
      clearTimeout(speechTimer);
      speechTimer = setTimeout(() => viewerQuote.classList.remove('is-shown'), opts.duration || 6500);
      return text;
    }

    if (!visible || !screenPos || drag) return text;
    speechText.textContent = text;
    speech.classList.add('is-shown');
    positionSpeech();
    requestAnimationFrame(positionSpeech);
    clearTimeout(speechTimer);
    const stay = opts.duration || clamp(3600 + text.length * 95, 5200, 7600);
    speechTimer = setTimeout(hideSpeech, stay);
    event('say');
    return text;
  }

  /** 规划日常自主哲学低语循环（克制自然，约 18~28 秒一次） */
  function armIdleSpeech(delayMs) {
    clearTimeout(idleSpeechTimer);
    if (disposed) return;
    const wait = delayMs ?? 18000 + Math.random() * 10000;
    idleSpeechTimer = setTimeout(() => {
      if (disposed) return;
      if (
        visible &&
        !suspended &&
        !scrolling &&
        !expanded &&
        !drag &&
        !paused &&
        !speech.classList.contains('is-shown') &&
        performance.now() - lastSpokeAt > 15000
      ) {
        if (stage && stage.rig.name === 'Idle') {
          stage.rig.play('Look');
          wake();
        }
        say('idle');
      }
      armIdleSpeech();
    }, wait);
  }

  // 实体剪影精确命中路径（透明处完全穿透）
  const mask = document.createElement('canvas');
  const ink = mask.getContext('2d', { willReadFrequently: true });
  let previousPath = '';
  let posterStamp = '';

  function contour() {
    if (expanded || !p || disposed) return;
    const isStill = canvas.hidden;
    const source = isStill ? poster : canvas;
    const w = Math.max(44, Math.round(p.h * 0.72));
    const h = Math.max(44, p.h);
    const stamp = isStill ? poster.src + '@' + p.h : '';
    if (isStill && (!poster.complete || !poster.naturalWidth)) {
      hit.style.clipPath = 'inset(50%)';
      previousPath = posterStamp = '';
      return;
    }
    if (isStill && stamp === posterStamp) return;
    posterStamp = stamp;
    if (mask.width !== w || mask.height !== h) {
      mask.width = w;
      mask.height = h;
    }
    const span = p.h * 1.66 * (isStill ? 0.73 : 1);
    const ratio = isStill ? poster.naturalWidth / poster.naturalHeight : 1;
    const sw = span * Math.min(1, ratio);
    const sh = span / Math.max(1, ratio);
    ink.clearRect(0, 0, w, h);
    ink.drawImage(source, (w - sw) / 2, (h - sh) / 2, sw, sh);
    const data = ink.getImageData(0, 0, w, h).data;
    let path = '';
    for (let y = 0, i = 3; y < h; y++) {
      let from = -1;
      for (let x = 0; x < w; x++, i += 4) {
        if (data[i] > 148) {
          if (from < 0) from = x;
        } else if (from >= 0) {
          path += `M${from} ${y}H${x}v1H${from}Z`;
          from = -1;
        }
      }
      if (from >= 0) path += `M${from} ${y}H${w}v1H${from}Z`;
    }
    if (path !== previousPath) {
      hit.style.clipPath = path ? `path("${path}")` : 'inset(50%)';
      previousPath = path;
    }
  }

  on(poster, 'load', () => {
    if (canvas.hidden) contour();
  });

  function stopPosterGreeting(resetWave = false) {
    while (posterGreetTimers.length) clearTimeout(posterGreetTimers.pop());
    if (posterGreeting || (resetWave && stillWave)) {
      posterGreeting = false;
      if (resetWave) stillWave = false;
      drawPoster();
    }
  }

  /** 首屏 0.15s 静帧自动招手序列：3D 加载完成前即刻挥手两次，消灭进站静止发呆感 */
  function startPosterGreeting() {
    if (disposed || stage || quiet() || paused || expanded) return;
    stopPosterGreeting(false);
    const scheduleWave = (ms, fn) => {
      posterGreetTimers.push(
        setTimeout(() => {
          if (disposed || stage || expanded || paused || !visible) {
            stopPosterGreeting(true);
            return;
          }
          fn();
        }, ms)
      );
    };
    scheduleWave(40, () => {
      posterGreeting = true;
      stillWave = true;
      drawPoster();
    });
    scheduleWave(460, () => {
      stillWave = false;
      drawPoster();
    });
    scheduleWave(760, () => {
      stillWave = true;
      drawPoster();
    });
    scheduleWave(1240, () => {
      posterGreeting = false;
      stillWave = false;
      drawPoster();
    });
  }

  function drawPoster() {
    const fallback = !stage || lost || !!failure;
    canvas.hidden = fallback;
    poster.hidden = !fallback;
    pet.classList.toggle('is-poster-alive', fallback && !quiet());
    pet.classList.toggle('is-poster-greeting', fallback && posterGreeting && !quiet());
    still.hidden = !expanded || !fallback;
    const img = asset(stillWave ? 'wave.webp' : 'rest.webp');
    if (poster.src !== img) poster.src = img;
    if (expanded && fallback) still.src = img;
    $('.levels').hidden = fallback;
    for (const b of sh.querySelectorAll('.pause,.reset')) b.hidden = fallback;
    for (const b of sh.querySelectorAll('.pause')) {
      const txt = paused ? '继续' : '暂停';
      b.title = txt;
      b.setAttribute('aria-label', txt);
      b.innerHTML = pauseIcon(paused) + (quick.contains(b) ? '' : txt);
    }
  }

  function position() {
    if (!p) return;
    const h = p.h;
    const s = h * 1.66;
    let x = p.x;
    let y = p.y;
    if (stage) {
      const rig = stage.rig;
      rig.pivot.updateMatrixWorld(true);
      const m = rig.body.matrixWorld.elements;
      x += (m[12] * h) / H;
      y += (m[14] * slope * h) / H;
    }
    screenPos = { x, y, h };
    pet.style.width = pet.style.height = s + 'px';
    pet.style.transform = `translate3d(${x - s / 2}px,${y - s / 2}px,0)`;
    hit.style.width = Math.max(44, Math.round(h * 0.72)) + 'px';
    hit.style.height = Math.max(44, h) + 'px';
    syncEnterAxis();
    if (canvas.hidden) contour();
    if (speech.classList.contains('is-shown')) positionSpeech();
  }

  function resetView() {
    yaw = sy = -11;
    pitch = sp = 6;
    zoom = sz = 1;
    pan = sc = 0;
    $('.ratio').textContent = '100%';
  }

  function reset() {
    clearBlend();
    resetView();
    greeting = stillWave = false;
    settle = null;
    cool = 0;
    queue.length = 0;
    history.length = 0;
    stage?.rig.reset();
    cycle = 0;
    clock = 0;
    drawPoster();
    input();
    position();
    event('reset');
  }

  function input() {
    dirty = true;
    resume = performance.now() + 4500;
    wake();
  }

  function pause() {
    paused = !paused;
    prev = 0;
    dirty = true;
    drawPoster();
    if (!paused) resume = performance.now() + 300;
    event(paused ? 'pause' : 'resume');
    wake();
  }

  function turnTo(to) {
    let n = wrap(to - stage.rig.turn);
    while (n !== 0) {
      queue.push(n < 0 ? 'TurnR' : 'TurnL');
      n -= Math.sign(n);
    }
  }

  /** 自然灵动的下一段行程编排：不再每走完一段就原地转圈回正 */
  function route() {
    const rig = stage.rig;
    const leg = plan(space, p, rig.turn, history);
    if (!leg) {
      queue.push('Look', 'Idle');
      return;
    }
    turnTo(leg.a);
    queue.push(...Array(leg.n).fill('Walk'));

    // 停步时保留自然斜侧朝向，仅当完全背对页面内容中心时才温柔地转 1 格（45°）侧头回望
    const endTurn = wrap(leg.a);
    if (Math.abs(endTurn) >= 3) {
      queue.push(endTurn > 0 ? 'TurnR' : 'TurnL');
    } else if (space) {
      const onLeft = leg.x < space.width * 0.4;
      const onRight = leg.x > space.width * 0.6;
      if (onLeft && endTurn === -2) queue.push('TurnL');
      if (onRight && endTurn === 2) queue.push('TurnR');
    }

    if (cycle % 2 === 0 || Math.random() < 0.65) {
      queue.push('Look');
    }
    // 简短呼吸停顿（1~2 拍 Idle），保持鲜活不呆板
    queue.push(...Array(1 + (Math.random() < 0.45 ? 1 : 0)).fill('Idle'));
    history.push(leg);
    if (history.length > 6) history.shift();
    cycle++;
    event('leg');
  }

  function commit() {
    const rig = stage.rig;
    const v = rig.pivot.position;
    p.x += (v.x * p.h) / H;
    p.y += (v.z * slope * p.h) / H;
    v.set(0, 0, 0);
  }

  function next(name) {
    const rig = stage.rig;
    if (name === 'Walk') commit();
    event('end:' + name);
    if (name === 'Wave') {
      greeting = false;
      cool = clock + 0.6;
      waves++;
      event('greeted');
    }
    if (greeting) return wrap(rig.turn) ? (wrap(rig.turn) > 0 ? 'TurnR' : 'TurnL') : 'Wave';
    if (expanded || hold || performance.now() < Math.max(parkUntil, resume)) return 'Idle';
    if (!queue.length) route();
    return queue.shift() || 'Idle';
  }

  function greet() {
    // 无论处于静帧预热期还是 3D 就绪期，点击必立即回应一句尼尔灵魂台词
    say('greet');
    if (!stage || failure || lost) {
      if (posterGreeting) {
        stopPosterGreeting(false);
        stillWave = true;
      } else {
        stillWave = !stillWave;
      }
      drawPoster();
      if (!quiet() && !failure && !lost) void load();
      return;
    }
    if (greeting || clock < cool) return;
    greeting = true;
    queue.length = 0;
    resume = performance.now() + 2600;
    dirty = true;
    resetView();
    yaw = sy = 0;
    const rig = stage.rig;
    if (blend) {
      blend.reverse();
      afterBlend = null;
      rig.name = 'gathering';
    } else if (rig.name === 'Walk') {
      const phase = rig.t % 0.45;
      settle = rig.t + (phase > 0.11666 && phase < 0.33334 ? 0.33334 - phase : 0);
    } else if (!rig.name.startsWith('Turn')) {
      rig.play(next('interrupted'));
    }
    event('greet');
    wake();
  }

  function advance(dt) {
    const rig = stage.rig;
    clock += dt;
    if (blend) {
      if (!greeting && (expanded || hold)) return;
      if (blend.advance(dt)) {
        const after = afterBlend;
        clearBlend();
        rig.play(greeting ? next('joined') : after);
        event('blend-done');
      } else {
        rig.t = blend.phase;
      }
      return;
    }
    if (settle !== null) {
      const left = settle - rig.t;
      if (dt < left) {
        rig.advance(dt);
        return;
      }
      rig.sample(settle);
      const dz = rig.body.position.z;
      rig.pivot.translateZ(dz);
      rig.travel += dz;
      commit();
      const at = settle;
      settle = null;
      event('end:support');
      connect(false, at, null);
      return;
    }
    if (!greeting && (expanded || hold || performance.now() < resume) && !['Idle', 'Look'].includes(rig.name)) {
      return;
    }
    const before = rig.name;
    rig.advance(dt, next);
    if (before !== 'Walk' && rig.name === 'Walk') connect(true, 0, 'Walk');
    else if (before === 'Walk' && rig.name !== 'Walk') connect(false, 0, rig.name);
  }

  function render() {
    const r = stage.rig;
    if (expanded) {
      const w = viewer.clientWidth;
      const h = viewer.clientHeight;
      const d = Math.min(devicePixelRatio, 2, Math.max(1, Math.sqrt(2073600 / (w * h))));
      const size = Math.max(96, Math.min((h - (h < 520 ? 104 : 174)) * 0.9, w * 0.78)) * (greeting ? 1 : sz);
      stage.draw({
        w: Math.round(w * d),
        h: Math.round(h * d),
        size: size * d,
        x: d * (w * 0.5 + (r.name === 'Wave' ? Math.min(w * 0.08, size * 0.16) * Math.min(1, r.t * 4, (2 - r.t) * 4) : 0)),
        y: h * 0.48 * d,
        yaw: sy,
        pitch: sp,
        focus: H / 2 + sc,
        follow: true,
      });
    } else {
      position();
      const px = Math.round(p.h * 1.66 * Math.max(1.8, Math.min(devicePixelRatio, 2.25)));
      stage.draw({ w: px, h: px, size: px / 1.66, pitch: elevation, follow: true });
      contour();
    }
    probe?.draw?.(stage, stats(), space);
    dirty = false;
  }

  function frame(t) {
    raf = 0;
    if (disposed || !stage || suspended || lost || !p) return;
    const dt = prev ? Math.min(0.125, (t - prev) / 1000) : 0;
    prev = t;
    if (expanded && !manual && !paused && !greeting && !pointers.size && performance.now() > resume && !keyboard) {
      close();
      return;
    }
    const moving = (!paused || greeting) && !pointers.size;
    const smooth =
      expanded && Math.abs(yaw - sy) + Math.abs(pitch - sp) + 100 * (Math.abs(zoom - sz) + Math.abs(pan - sc)) > 0.001;
    if (smooth) {
      const f = 1 - Math.exp(-48 * (dt || 1 / 60));
      sy += (yaw - sy) * f;
      sp += (pitch - sp) * f;
      sz += (zoom - sz) * f;
      sc += (pan - sc) * f;
    }
    if (moving) advance(dt);
    if (moving || smooth || dirty) render();
    if (moving || smooth || pointers.size) wake();
    else prev = 0;
  }

  function wake() {
    if (!raf && !suspended && stage && !disposed && !lost) {
      raf = requestAnimationFrame(frame);
    }
  }

  function interrupt() {
    for (const [id, v] of pointers) {
      if (v.target.hasPointerCapture(id)) v.target.releasePointerCapture(id);
    }
    pointers.clear();
    drag = two = hold = false;
    prev = 0;
    quick.hidden = true;
  }

  /** 丝滑潜隐退避（替代硬切 hidden=true） */
  function glideOut(isScrollGlide = false) {
    clearTimeout(hideRafTimer);
    hideSpeech();
    interrupt();
    if (!visible && suspended) return;
    visible = false;
    pet.classList.remove('is-visible');
    pet.classList.toggle('is-gliding-out', isScrollGlide);
    pet.classList.toggle('is-hidden', !isScrollGlide);
    if (!suspended) event('suspend');
    // 留出 240ms 让 CSS 渐隐退场平滑播完后再暂停 WebGL 循环
    hideRafTimer = setTimeout(() => {
      if (!visible) {
        suspended = true;
        cancelAnimationFrame(raf);
        raf = 0;
      }
    }, isScrollGlide ? 245 : 220);
  }

  /** 丝滑侧边探入重现 */
  function glideIn(reason = 'place') {
    clearTimeout(hideRafTimer);
    if (expanded) return;
    syncEnterAxis();
    visible = true;
    pet.classList.remove('is-hidden', 'is-gliding-out');
    // 强制下一帧加上 is-visible 以确保初次挂载也能触发 CSS 入场缓动
    requestAnimationFrame(() => {
      if (visible && !expanded && !disposed) {
        pet.classList.add('is-visible');
      }
    });
    if (!hasAutoGreeted && !stage && !quiet()) {
      hasAutoGreeted = true;
      startPosterGreeting();
    }
    if (!hasSpokenEnter) {
      clearTimeout(enterSpeechTimer);
      const enterDelay = hopped ? 110 : 150;
      enterSpeechTimer = setTimeout(() => {
        enterSpeechTimer = 0;
        if (!disposed && visible && !expanded && !scrolling && !hasSpokenEnter) {
          const spoke = say('enter');
          if (spoke && speech.classList.contains('is-shown')) {
            hasSpokenEnter = true;
            armIdleSpeech(16000 + Math.random() * 8000);
          }
        }
      }, enterDelay);
    } else if (reason === 'scroll' && performance.now() - lastSpokeAt > 12000 && Math.random() < 0.36) {
      setTimeout(() => {
        if (!disposed && visible && !expanded && !scrolling) {
          say('scroll');
        }
      }, 520);
    }
  }

  function measure(reason = 'layout') {
    if (disposed || !root.isConnected) return;
    const active = document.activeElement;
    // 仅在真正打开模态框/移动端抽屉/高清灯箱时退避
    const modal = Array.from(
      document.querySelectorAll(
        'dialog[open],.modal-overlay:not([hidden]),.mobile-drawer.is-open,.card-lightbox.is-open,[aria-modal=true].is-open'
      )
    ).some((o) => !root.contains(o) && o.getClientRects().length);
    // 仅当用户在输入框/文本域打字或拖选了正文文字时礼貌退避；点击页内 Tab 绝不误隐藏！
    const typing =
      active && active !== root && active.matches('input,textarea,select,[contenteditable="true"]');
    const reading =
      typing ||
      !document.getSelection()?.isCollapsed ||
      document.body.matches('.reading-mode,.reduce-motion,[data-reading=true]');

    if (modal && expanded) close(false);
    if (blurred || document.hidden || scrolling || modal || reading) {
      glideOut(scrolling);
      return;
    }

    if (!expanded) {
      const updated = measureSpace(root);
      const same = space && JSON.stringify(updated) === JSON.stringify(space);
      space = updated;

      if (!same || !p || blocked) {
        const keepOld = p && !blocked && inside(space, footprint(p));
        const found = keepOld ? p : choose(space, blocked ? null : p, preferredSide);
        if (!found) {
          blocked = true;
          glideOut(false);
          return;
        }
        if (found !== p) {
          const sameSide = p && (found.x < space.width * 0.5) === (p.x < space.width * 0.5);
          const nearShift = p && Math.hypot(found.x - p.x, found.y - p.y) < 220;
          const inBootWindow = performance.now() - mountedAt < 3200;
          const softReason =
            reason === 'init' ||
            reason === 'fonts' ||
            reason === 'fonts-ready' ||
            reason === 'mutation' ||
            reason === 'resize';
          if (p && visible && !((sameSide && nearShift) || (inBootWindow && softReason))) {
            glideOut(true);
            blocked = true;
            clearTimeout(checkTimer);
            checkTimer = setTimeout(() => measure(reason), 260);
            return;
          }
          const wasVisible = Boolean(p && visible);
          p = found;
          preferredSide = p.x < space.width * 0.5 ? 'left' : 'right';
          saveSoulMemory({ lastPath: location.pathname, side: preferredSide });
          if (!wasVisible) {
            queue.length = 0;
            history.length = 0;
            clearBlend();
            stage?.rig.reset();
            settle = null;
            greeting = false;
            cycle = 0;
            prev = 0;
            resume = performance.now();
            if (stage) queue.push('Look');
          }
          position();
          event('place');
        } else if (stage && !greeting && !same) {
          const r = stage.rig;
          let a = r.turn;
          let x = p.x;
          let y = p.y;
          const safe = safeCells(space, p.h);
          for (const name of [r.name, ...queue]) {
            if (name === 'TurnR') a--;
            if (name === 'TurnL') a++;
            if (name === 'Walk') {
              const [dx, dy] = vector(a, p.h);
              if (!safe.fits(x, y, x + dx, y + dy)) {
                // 仅清空后续冲突路径并重新规划，若当前立足点仍安全则不必闪烁隐藏
                queue.length = 0;
                break;
              }
              x += dx;
              y += dy;
            }
          }
        }
        blocked = false;
        quick.hidden = true;
        if (hold || (keyboard && sh.activeElement === hit)) showQuick();
      }
    }

    if (suspended) {
      prev = 0;
      resume = Math.max(resume, performance.now() + 260);
      suspended = false;
    }
    scrollAnchorY = window.scrollY || 0;
    dirty = true;
    position();
    if (!expanded) glideIn(reason);
    if (!stage && !lost && !failure && !loading && !quiet()) void load();
    wake();
  }

  function schedule(delay = 160, reason = 'layout') {
    clearTimeout(checkTimer);
    checkTimer = setTimeout(() => measure(reason), delay);
  }

  async function sharpen() {
    if (quality !== 'boot' && quality !== 'roam') return;
    const prevQuality = quality;
    quality = 'upgrading';
    message.textContent = '正在载入近景细节…';
    try {
      await stage.upgradeMaps();
      if (!stage || lost) return;
      quality = 'full';
      message.textContent = '';
      dirty = true;
      wake();
      event('full');
    } catch {
      if (stage) {
        quality = prevQuality;
        message.textContent = '原图暂不可用，保留漫游画质';
      }
    }
  }

  async function load() {
    if (stage || loading || quiet() || disposed || lost || failure) return;
    loading = true;
    loader = new AbortController();
    const signal = loader.signal;
    const onLoadAbort = () => preloadController?.abort();
    signal.addEventListener('abort', onLoadAbort, { once: true });
    try {
      if (
        !window.WebGL2RenderingContext ||
        !canvas.getContext('webgl2', {
          alpha: true,
          antialias: true,
          powerPreference: 'high-performance',
          failIfMajorPerformanceCaveat: true,
        })
      ) {
        throw Error('当前设备使用静帧');
      }
      const engine = await (stageModulePromise || import(asset(`stage.js?v=${STAGE_VERSION}`)));
      stageModulePromise = null;
      if (signal.aborted) return;
      const source = bootChunksPromise || initialPieces.map(asset);
      bootChunksPromise = null;
      const model = await engine.createStage(canvas, source, signal, upgrade);
      if (signal.aborted) {
        model.dispose();
        return;
      }
      const userClickedWave = stillWave && !posterGreeting;
      stopPosterGreeting(true);
      stage = model;
      quality = usingBoot ? 'boot' : 'roam';
      message.textContent = '';
      // 3D 真身就绪第 1 帧零等待立即行动：首进直接挥手打招呼并衔接歪头巡游，消灭 1s 原地 Idle 发呆
      resume = 0;
      queue.length = 0;
      if (!paused && !expanded) {
        if (!hopped || userClickedWave) {
          greeting = true;
          yaw = sy = 0;
          stage.rig.play('Wave');
          queue.push('Look');
        } else {
          stage.rig.play('Look');
        }
      }
      drawPoster();
      if (!suspended && p) render();
      probe?.loaded?.(stage);
      event('ready');
      if (expanded) void sharpen();
      wake();
    } catch (e) {
      if (signal.aborted) return;
      failure = e.message;
      quality = 'poster';
      stopPosterGreeting(false);
      drawPoster();
      message.textContent = '静帧模式 · 可点打招呼';
      event('fallback');
    } finally {
      signal.removeEventListener('abort', onLoadAbort);
      loading = false;
    }
  }

  function showQuick() {
    if (!p || suspended || !visible || expanded || !screenPos || greeting) return;
    clearTimeout(toolsTimer);
    const [l, t, r, b] = footprint(screenPos);
    const w = stage ? 92 : 44;
    const { x, y } = screenPos;
    for (const [left, top] of [
      [x - w / 2, b + 4],
      [x - w / 2, t - 48],
      [r + 4, y - 22],
      [l - w - 4, y - 22],
      [r + 4, t],
      [l - w - 4, t],
      [r + 4, b - 44],
      [l - w - 4, b - 44],
    ]) {
      if (!inside(space, [left, top, left + w, top + 44])) continue;
      quick.style.left = left + 'px';
      quick.style.top = top + 'px';
      quick.hidden = false;
      $('.inspect').title = '查看小八';
      return;
    }
  }

  function leave() {
    hold = false;
    clearTimeout(toolsTimer);
    toolsTimer = setTimeout(() => {
      if (!quick.matches(':hover') && !quick.contains(sh.activeElement)) quick.hidden = true;
    }, 550);
  }

  function open(explicit = true) {
    if (expanded || disposed || !p) return;
    expanded = true;
    manual = explicit;
    fromY = scrollY;
    hideSpeech();
    input();
    quick.hidden = true;
    visible = false;
    pet.classList.remove('is-visible');
    pet.classList.add('is-hidden');
    $('.stage').append(canvas);
    canvas.tabIndex = 0;
    canvas.setAttribute('aria-label', '拖动旋转，方向键转动，正负号缩放，空格打招呼');
    viewer.showModal();
    drawPoster();
    say(currentSpeech ? currentSpeech : 'idle', { direct: !!currentSpeech, duration: 7000 });
    if (stage) void sharpen();
    else {
      message.textContent = quiet() || failure ? '静帧模式 · 可点打招呼' : '正在准备 3D 细节…';
      void load();
    }
    if (explicit && !canvas.hidden) canvas.focus({ preventScroll: true });
    prev = 0;
    event('open');
    measure('open');
  }

  function close(focus = true) {
    if (!expanded) return;
    interrupt();
    expanded = manual = false;
    viewerQuote.classList.remove('is-shown');
    viewer.close();
    canvas.removeAttribute('tabindex');
    $('.pet-body').append(canvas);
    resetView();
    drawPoster();
    if (scrollY !== fromY) window.scrollTo({ top: fromY, behavior: 'instant' });
    resume = performance.now() + 900;
    prev = 0;
    event('close');
    measure('close');
    if (focus && keyboard) hit.focus({ preventScroll: true });
  }

  function magnify(r, center = 0.5) {
    const v = clamp(zoom * r, 0.72, 3.25);
    pan = clamp(pan + (0.5 - center) * 0.76 * (1 / zoom - 1 / v), -0.27, 0.27);
    zoom = v;
    if (v <= 1) pan = 0;
    $('.ratio').textContent = Math.round(100 * zoom) + '%';
    input();
  }

  function span() {
    const [a, b] = pointers.values();
    return Math.max(1, Math.hypot(a.x - b.x, a.y - b.y));
  }

  function down(e) {
    if (e.button !== 0 || suspended) return;
    keyboard = false;
    if (!pointers.size) {
      two = drag = cancelled = false;
      origin = { x: e.clientX, y: e.clientY, anchor: screenPos, yaw, pitch, t: performance.now() };
    }
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, target: e.currentTarget });
    e.currentTarget.setPointerCapture(e.pointerId);
    if (pointers.size >= 2) {
      two = true;
      distance = span();
    }
    prev = 0;
    dirty = true;
    wake();
  }

  function move(e) {
    const o = pointers.get(e.pointerId);
    if (!o) return;
    o.x = e.clientX;
    o.y = e.clientY;
    if (pointers.size >= 2) {
      if (!expanded) return;
      const n = span();
      magnify(n / distance);
      distance = n;
      return;
    }
    if (two || cancelled) return;
    const dx = o.x - origin.x;
    const dy = o.y - origin.y;
    if (!drag && Math.hypot(dx, dy) < (e.pointerType === 'touch' ? 10 : 6)) return;
    if (!expanded) {
      if (!drag) {
        clearBlend();
        hideSpeech();
        queue.length = 0;
        history.length = 0;
        settle = null;
        greeting = stillWave = hold = false;
        cycle = 0;
        cool = 0;
        stage?.rig.reset();
        quick.hidden = true;
        drag = true;
        drawPoster();
        event('pickup');
      }
      const target = nearest(space, p.h, origin.anchor.x + dx, origin.anchor.y + dy);
      if (target) {
        p.x = target.x;
        p.y = target.y;
        position();
        dirty = true;
        wake();
      }
      return;
    }
    drag = true;
    yaw = origin.yaw - dx * 0.43;
    pitch = clamp(origin.pitch + dy * 0.31, -30, 70);
    input();
  }

  function up(e) {
    if (!pointers.has(e.pointerId)) return;
    if (e.type !== 'pointerup') {
      interrupt();
      input();
      event('cancel');
      return;
    }
    if (!two) move(e);
    pointers.delete(e.pointerId);
    if (!pointers.size) {
      if (!expanded && drag) {
        hold = false;
        quick.hidden = true;
        preferredSide = p.x < space.width * 0.5 ? 'left' : 'right';
        saveSoulMemory({ lastPath: location.pathname, side: preferredSide });
        parkUntil = resume = performance.now() + 4200;
        glanceAfter = parkUntil;
        dirty = true;
        if (stage && !paused) stage.rig.play('Look');
        say('drop');
        event('drop');
      } else if (!drag && !two && !cancelled) {
        if (!expanded && performance.now() - origin.t >= 480) open();
        else greet();
      } else {
        input();
      }
      drag = two = false;
      prev = 0;
      wake();
    }
  }

  for (const e of [canvas, hit]) {
    on(e, 'pointerdown', down);
    on(e, 'pointermove', move);
    for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) on(e, k, up);
  }
  on(hit, 'pointerenter', (e) => {
    if (e.pointerType === 'mouse' && !drag) {
      hold = true;
      showQuick();
    }
  });
  on(hit, 'pointerleave', leave);
  on(hit, 'focus', () => {
    if (keyboard) showQuick();
  });
  on(hit, 'click', (e) => {
    if (!e.detail) greet();
  });
  on(speech, 'click', () => {
    say('greet');
    if (stage && !paused && !greeting) {
      stage.rig.play('Look');
      wake();
    }
  });

  // 鼠标靠近感应：更敏捷（冷却 7.5s），歪头张望并偶发低语
  on(
    document,
    'pointermove',
    (e) => {
      if (
        e.pointerType !== 'mouse' ||
        !screenPos ||
        drag ||
        hold ||
        paused ||
        suspended ||
        !visible ||
        expanded ||
        greeting ||
        pointers.size ||
        performance.now() < glanceAfter
      ) {
        return;
      }
      const d = Math.hypot(e.clientX - screenPos.x, e.clientY - screenPos.y);
      if (d > p.h * 0.65 && d < p.h * 2.1) {
        glanceAfter = performance.now() + 7500;
        if (stage && stage.rig.name === 'Idle') {
          stage.rig.play('Look');
          wake();
        }
        if (performance.now() - lastSpokeAt > 11000 && Math.random() < 0.45) {
          say('notice');
        }
        event('notice');
      }
    },
    { passive: true }
  );

  // 感知页面内 Tab / 筛选胶囊 / 个人站诊断卡片与四步流节点切换：保持小八在线并歪头互动
  on(document, 'click', (e) => {
    const tabEl = e.target?.closest?.(
      '[role="tab"],.install-tab,.diag-tab,[data-diag-tab],.pipe-node,[data-pipe-node],.filter-pill,[data-view-toggle],[data-filter-val]'
    );
    if (!tabEl || root.contains(tabEl) || expanded || disposed) return;
    setTimeout(() => {
      if (disposed || expanded) return;
      measure('tab');
      if (visible && stage && !paused && !greeting && stage.rig.name === 'Idle') {
        stage.rig.play('Look');
        wake();
      }
      if (visible && performance.now() - lastTabReactAt > 9000) {
        lastTabReactAt = performance.now();
        say('tab');
      }
    }, 90);
  });

  on(quick, 'pointerenter', () => {
    clearTimeout(toolsTimer);
    hold = true;
  });
  on(quick, 'pointerleave', leave);
  on(
    viewer,
    'wheel',
    (e) => {
      e.preventDefault();
      if (stage) magnify(Math.exp(-clamp(e.deltaY * (e.deltaMode ? 16 : 1), -160, 160) * 0.002), e.clientY / innerHeight);
    },
    { passive: false }
  );
  on(viewer, 'cancel', (e) => {
    e.preventDefault();
    close();
  });
  on($('.close'), 'click', () => close());
  on($('.inspect'), 'click', () => open());
  on($('.hi'), 'click', greet);
  for (const b of sh.querySelectorAll('.pause')) on(b, 'click', pause);
  on($('.reset'), 'click', reset);
  on($('.plus'), 'click', () => magnify(1.22));
  on($('.minus'), 'click', () => magnify(1 / 1.22));
  on(sh, 'keydown', (e) => {
    if (e.altKey || e.metaKey || e.ctrlKey) return;
    const k = e.key;
    if (k.toLowerCase() === 'p' && stage) {
      e.preventDefault();
      if (!e.repeat) pause();
      return;
    }
    if (k === 'Escape' && expanded) {
      e.preventDefault();
      close();
      return;
    }
    if (k === ' ' || k === 'Enter') {
      if (e.target === canvas || e.target === hit) {
        e.preventDefault();
        if (!e.repeat) greet();
      }
      return;
    }
    if (!['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', '+', '=', '-', '0', 'Home'].includes(k)) return;
    e.preventDefault();
    if (!expanded) open();
    if (k === '0' || k === 'Home') reset();
    if (k === '+' || k === '=') magnify(1.2);
    if (k === '-') magnify(1 / 1.2);
    if (k === 'ArrowRight') yaw -= 15;
    if (k === 'ArrowLeft') yaw += 15;
    if (k === 'ArrowUp') pitch = Math.min(70, pitch + 8);
    if (k === 'ArrowDown') pitch = Math.max(-30, pitch - 8);
    input();
  });

  function release() {
    clearBlend();
    preloadController?.abort();
    preloadController = null;
    stageModulePromise = null;
    bootChunksPromise = null;
    loader?.abort();
    stopPosterGreeting(false);
    const old = stage;
    stage = null;
    quality = 'poster';
    drawPoster();
    queueMicrotask(() => old?.dispose());
  }

  on(canvas, 'webglcontextlost', (e) => {
    e.preventDefault();
    lost = true;
    glideOut(false);
    release();
    message.textContent = '图形恢复中 · 静帧模式';
    event('lost');
    measure('lost');
  });
  on(canvas, 'webglcontextrestored', () => {
    lost = false;
    reset();
    message.textContent = '';
    measure('restored');
    event('restored');
  });

  on(document, 'keydown', () => { keyboard = true; }, true);
  on(document, 'pointerdown', () => { keyboard = false; }, true);
  on(document, 'focusin', () => schedule(120, 'focus'));
  on(document, 'focusout', () => schedule(120, 'focus'));
  on(document, 'visibilitychange', () => measure('visibility'));
  on(document, 'selectionchange', () => schedule(160, 'selection'));

  /** 智能平滑滚动处理：微滚稳驻不闪退，大滚侧边柔和淡出，停滚 340ms 柔和重现 */
  function onScrollEvent(forceGlide = false) {
    if (expanded) return;
    const dy = Math.abs((window.scrollY || 0) - scrollAnchorY);
    if (!scrolling && !forceGlide && dy < 56) {
      clearTimeout(scrollCheckTimer);
      scrollCheckTimer = setTimeout(() => {
        if (disposed || expanded || scrolling || !p) return;
        const fresh = measureSpace(root);
        space = fresh;
        if (!inside(space, footprint(p))) {
          onScrollEvent(true);
        }
      }, 110);
      return;
    }
    scrolling = true;
    blocked = true;
    glideOut(true);
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => {
      scrolling = false;
      measure('scroll');
    }, 340);
  }

  on(window, 'scroll', () => onScrollEvent(false), { passive: true });
  on(window, 'resize', () => onScrollEvent(true));
  on(window, 'hashchange', () => onScrollEvent(true));
  if (visualViewport) {
    on(visualViewport, 'resize', () => onScrollEvent(true));
  }
  on(window, 'blur', () => {
    blurred = true;
    glideOut(false);
  });
  on(window, 'focus', () => {
    blurred = false;
    measure('focus');
  });

  function mode() {
    if (quiet()) {
      glideOut(false);
      release();
      stillWave = false;
      drawPoster();
    }
    measure('mode');
  }
  on(reduced, 'change', mode);
  if (navigator.connection) on(navigator.connection, 'change', mode);

  function dispose() {
    disposed = true;
    close(false);
    glideOut(false);
    clearTimeout(checkTimer);
    clearTimeout(toolsTimer);
    clearTimeout(scrollTimer);
    clearTimeout(scrollCheckTimer);
    clearTimeout(hideRafTimer);
    clearTimeout(speechTimer);
    clearTimeout(enterSpeechTimer);
    clearTimeout(idleSpeechTimer);
    stopPosterGreeting(false);
    mo.disconnect();
    ro.disconnect();
    life.abort();
    release();
    root.remove();
  }

  root.xiaoba = { open, close, reset, greet, pause, say, dispose, stats };
  document.body.append(root);

  // 过滤掉高频噪音变更（阅读进度条、Spotlight 卡片 --mx/--my 追光、自身容器），彻底避免 Mutation 风暴
  const mo = new MutationObserver((entries) => {
    let relevant = false;
    for (const entry of entries) {
      const t = entry.target;
      if (t === root || root.contains(t)) continue;
      if (t instanceof Element) {
        if (t.classList.contains('reading-progress')) continue;
        if (
          entry.type === 'attributes' &&
          entry.attributeName === 'style' &&
          t.matches('.bezel-shell,.card,.project-showcase')
        ) {
          continue;
        }
      }
      relevant = true;
      break;
    }
    if (!relevant) return;
    if (!expanded || document.querySelector('.modal-overlay:not([hidden]),.mobile-drawer.is-open,.card-lightbox.is-open')) {
      schedule(180, 'mutation');
    }
  });
  mo.observe(document.body, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ['class', 'style', 'hidden', 'aria-hidden', 'open', 'aria-expanded', 'data-reading'],
  });

  const ro = new ResizeObserver(() => schedule(180, 'resize'));
  for (const el of document.querySelectorAll('body,header,main,footer')) ro.observe(el);

  on(window, 'pagehide', (e) => {
    saveSoulMemory({ lastPath: location.pathname, side: getSide() });
    if (e.persisted) glideOut(false);
    else dispose();
  });
  on(window, 'pageshow', () => schedule(60, 'pageshow'));
  on(document.fonts, 'loadingdone', () => schedule(120, 'fonts'));

  drawPoster();
  // 首帧即可落位展示带呼吸律动的静帧小八，绝不苦等所有外部字体或大模型下载完才出现
  requestAnimationFrame(() => {
    if (!disposed) measure('init');
  });
  document.fonts.ready.then(() => {
    if (!disposed) schedule(80, 'fonts-ready');
  });

  return root.xiaoba;
}

mount();
