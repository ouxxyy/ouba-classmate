/**
 * 小八 Shadow DOM 控件模板（含丝滑内层容器、哲学气泡与全屏近看独白栏）
 */
import css from './skin.css';

const asset = (name) => new URL(name, import.meta.url).href;

const paths = {
  view: 'M3 10V4h6m6 0h6v6m0 4v6h-6m-6 0H3v-6 M8 12h8m-4-4v8',
  pause: 'M8 5v14M16 5v14',
  play: 'M6 4l13 8-13 8Z',
  reset: 'M4 10a8 8 0 1 1 1 7M4 4v6h6',
  close: 'M5 5l14 14M19 5 5 19',
  plus: 'M4 12h16M12 4v16',
  minus: 'M4 12h16',
};
const icon = (key) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[key]}"/></svg>`;
const button = (name, label, key, hide = false) =>
  `<button type="button" class="${name}" aria-label="${label}">${key ? icon(key) : ''}${hide ? '' : label}</button>`;

export const template = `<style>${css}</style>
<div class="pet is-hidden is-poster-alive" aria-live="off">
  <div class="pet-body">
    <img alt="小八机器人桌宠" class="poster" src="${asset('rest.webp')}" draggable="false">
    <canvas hidden></canvas>
  </div>
  <button class="hit" type="button" aria-label="点小八打招呼和听它说话，拖动移位，长按或按方向键近看，按 P 暂停" aria-keyshortcuts="Enter Space ArrowLeft ArrowRight P"></button>
</div>
<div class="speech" role="status" aria-live="polite" title="点击换一句小八的话">
  <div class="speech-head"><span class="speech-dot" aria-hidden="true"></span><span>UNIT 08 · 小八</span></div>
  <p class="speech-text"></p>
</div>
<div class="quick" hidden>${button('inspect', '查看小八', 'view', true)}${button('pause', '暂停', 'pause', true)}</div>
<dialog aria-label="近看小八" class="viewer">
  <div class="floor"></div><div class="stage"></div><img hidden alt="小八静帧"/>
  <div class="bar"><div><strong>小八</strong><small>OU BA &nbsp; / &nbsp; 08</small></div>${button('close', '收起', 'close')}</div>
  <div class="viewer-quote" role="status" aria-live="polite"></div>
  <div class="hint">拖动旋转 · 滚轮缩放 · 空格打招呼 · Esc 收起</div>
  <div class="levels">${button('plus', '放大', 'plus', true)}<span class="ratio">100%</span>${button('minus', '缩小', 'minus', true)}</div>
  <div class="tools"><span role="status" class="message"></span>${button('hi', '打招呼')}${button('pause', '暂停', 'pause')}${button('reset', '复位', 'reset')}</div>
</dialog>`;

export function pauseIcon(paused) {
  return icon(paused ? 'play' : 'pause');
}
