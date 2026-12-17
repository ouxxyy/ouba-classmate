#!/usr/bin/env node
/**
 * 小八机器人桌宠生产打包脚本
 * 功能：
 * 1. 基于只读归档 roam.glb 生成极速首屏漫游包 roam-boot.bin（保留全部 46 节点、38 primitives、
 *    7 材质、17 贴图、6 段动画轨道与原生米制 POSITION，移除冗余 TANGENT 并做安全简化与 Normal/UV 量化）
 * 2. 使用隔离环境中的 three@0.180.0 + esbuild 打包 stage.js 与 companion.js 输出至 docs/assets/xiaoba-v2/
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../..');
const OUT_DIR = path.join(REPO_ROOT, 'docs/assets/xiaoba-v2');
const SOURCE_ROAM_GLB = '/Users/apple/Desktop/小八/02-ThreeJS网页桌宠版/export/roam.glb';
const GAME_ANYTHING_PKG = '/Users/apple/.local/share/game-anything/workspace/package.json';
const BUILD_ENV = process.env.XIAOBA_BUILD_ENV || '/tmp/xiaoba-build-env';

const skipGlb = process.argv.includes('--skip-glb');

async function buildBootGlb() {
  const manifest = JSON.parse(fs.readFileSync(path.join(__dirname, 'export/manifest.json'), 'utf8'));
  const req = createRequire(GAME_ANYTHING_PKG);
  const { NodeIO } = req('@gltf-transform/core');
  const { ALL_EXTENSIONS, EXTMeshoptCompression } = req('@gltf-transform/extensions');
  const { dedup, weld, simplify, quantize, prune } = req('@gltf-transform/functions');
  const { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = req('meshoptimizer');
  const sharp = req('sharp');

  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({
      'meshopt.encoder': MeshoptEncoder,
      'meshopt.decoder': MeshoptDecoder,
    });

  const doc = await io.read(SOURCE_ROAM_GLB);

  // 移除页边小尺寸漫游态下冗余的 TANGENT（Three.js MeshStandardMaterial 自动按片元偏导计算切线空间）
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      if (prim.getAttribute('TANGENT')) {
        prim.setAttribute('TANGENT', null);
      }
    }
  }

  // 严禁量化 POSITION：stage.js 的 MAT_Head capVisibility 着色器直接依赖米制局部坐标常量（.170 / .130）
  await doc.transform(
    dedup(),
    weld({ overwrite: true }),
    simplify({ simplifier: MeshoptSimplifier, ratio: 0.07, error: 0.025, lockBorder: false }),
    quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 8, quantizeTexcoord: 12 }),
    prune({ keepNodes: true, keepLeaves: true, keepAttributes: false })
  );

  // 漫游首屏内置贴图缩至 256px WebP，全屏近看时由 upgradeMaps() 无缝替换 4K 原图
  for (const tex of doc.getRoot().listTextures()) {
    const img = tex.getImage();
    if (img && img.byteLength > 6000) {
      const resized = await sharp(Buffer.from(img))
        .resize(256, 256, { fit: 'inside' })
        .webp({ quality: 70 })
        .toBuffer();
      tex.setImage(new Uint8Array(resized));
    }
  }

  doc
    .createExtension(EXTMeshoptCompression)
    .setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });

  const bytes = await io.writeBinary(doc);

  // 解码回检：严格验证节点、材质、贴图、顶点色、动画轨道数及 MAT_Head 米制坐标完整性
  const decoded = await io.readBinary(bytes);
  const root = decoded.getRoot();
  const primitives = root.listMeshes().flatMap((m) => m.listPrimitives());
  const materials = root.listMaterials();
  const textures = root.listTextures();
  const animations = root.listAnimations();

  assert.equal(root.listNodes().length, manifest.nodes, '节点数量与 manifest 不一致');
  assert.equal(primitives.length, manifest.primitives, 'primitive 数量与 manifest 不一致');
  assert.equal(materials.length, manifest.materials, '材质数量与 manifest 不一致');
  assert.equal(textures.length, manifest.textures, '贴图数量与 manifest 不一致');
  assert.equal(animations.length, manifest.animations.length, '动画段数与 manifest 不一致');

  for (const animSpec of manifest.animations) {
    const anim = animations.find((a) => a.getName() === animSpec.name);
    assert.ok(anim, `缺少动画 ${animSpec.name}`);
    assert.equal(anim.listChannels().length, animSpec.tracks, `动画 ${animSpec.name} 轨道数不一致`);
  }

  let triangles = 0;
  for (const prim of primitives) {
    assert.ok(prim.getAttribute('POSITION'), '缺少 POSITION');
    assert.ok(prim.getAttribute('COLOR_0'), '缺少 COLOR_0');
    assert.ok(prim.getAttribute('_PARTCOLOR'), '缺少 _PARTCOLOR');
    assert.equal(prim.getAttribute('POSITION').getComponentType(), 5126, 'POSITION 必须维持 FLOAT32 米制精度');
    triangles += prim.getIndices().getCount() / 3;
  }

  const headPrim = primitives.find((p) => p.getMaterial()?.getName() === 'MAT_Head');
  assert.ok(headPrim, '缺少 MAT_Head primitive');
  const posArr = headPrim.getAttribute('POSITION').getArray();
  let minY = Infinity;
  let maxY = -Infinity;
  for (let i = 1; i < posArr.length; i += 3) {
    if (posArr[i] < minY) minY = posArr[i];
    if (posArr[i] > maxY) maxY = posArr[i];
  }
  assert.ok(minY > -0.25 && maxY < 0.25, `MAT_Head POSITION Y 超出米制预期范围: [${minY}, ${maxY}]`);

  fs.mkdirSync(OUT_DIR, { recursive: true });
  const bootPath = path.join(OUT_DIR, 'roam-boot.bin');
  fs.writeFileSync(bootPath, bytes);

  // 同步更新 transport.json，保留原始 pieces 与 upgrade 供近看按需升级
  const transportPath = path.join(__dirname, 'transport.json');
  const transport = JSON.parse(fs.readFileSync(transportPath, 'utf8'));
  transport.boot = ['roam-boot.bin'];
  transport.bootBytes = bytes.byteLength;
  fs.writeFileSync(transportPath, JSON.stringify(transport) + '\n');

  const gzBytes = zlib.gzipSync(bytes, { level: 9 }).byteLength;
  console.log(
    JSON.stringify({
      ok: true,
      step: 'roam-boot.bin',
      triangles,
      nodes: root.listNodes().length,
      primitives: primitives.length,
      materials: materials.length,
      textures: textures.length,
      rawBytes: bytes.byteLength,
      gzip9Bytes: gzBytes,
      headPosY: [Number(minY.toFixed(5)), Number(maxY.toFixed(5))],
    })
  );
}

function buildBundles() {
  const esbuildBin = path.join(BUILD_ENV, 'node_modules/.bin/esbuild');
  const threeLicense = path.join(BUILD_ENV, 'node_modules/three/LICENSE');
  assert.ok(fs.existsSync(esbuildBin), `找不到 esbuild: ${esbuildBin}`);
  assert.ok(fs.existsSync(threeLicense), `找不到 three LICENSE: ${threeLicense}`);

  const env = { ...process.env, NODE_PATH: path.join(BUILD_ENV, 'node_modules') };
  const bundle = (from, to) => {
    execFileSync(
      esbuildBin,
      [
        path.join(__dirname, from),
        '--bundle',
        '--minify',
        '--loader:.css=text',
        '--format=esm',
        '--target=es2022',
        `--outfile=${path.join(OUT_DIR, to)}`,
      ],
      { env, stdio: 'inherit' }
    );
  };

  bundle('stage.js', 'stage.js');
  bundle('companion.js', 'companion.js');

  const licenseNote =
    '\n/*!\n' +
    fs
      .readFileSync(threeLicense, 'utf8')
      .replace(
        'three.js authors',
        'three.js authors\nmeshoptimizer Copyright (C) 2016-2024, by Arseny Kapoulkine (arseny.kapoulkine@gmail.com)'
      ) +
    '\n*/\n';
  fs.appendFileSync(path.join(OUT_DIR, 'stage.js'), licenseNote);

  const stageSize = fs.statSync(path.join(OUT_DIR, 'stage.js')).size;
  const companionSize = fs.statSync(path.join(OUT_DIR, 'companion.js')).size;
  console.log(JSON.stringify({ ok: true, step: 'bundles', stageBytes: stageSize, companionBytes: companionSize }));
}

async function main() {
  if (!skipGlb) {
    await buildBootGlb();
  }
  buildBundles();
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
