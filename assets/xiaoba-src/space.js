/**
 * 小八视口空间规划与自然巡游路线模块（适配 position: fixed 纯视口浮层）
 * 核心原则：
 * 1. 绝不占据画面正中央（强烈偏好左右侧翼安全边栏与页边留白）；
 * 2. 保护交互按钮、导航、表单、筛选栏与返回顶部按钮，移除 a:hover 防止鼠标划过链接误打断；
 * 3. 强化正文文字避让与连续平滑转向，让行进路线自然灵动。
 */
import { bounds } from './export/manifest.json';
import { seams } from './export/integration.json';
import { clips } from './export/motion-bounds.json';

export const height = bounds[1][1];
export const stride = seams.Walk.wrapperDelta[2][3] / height;
export const pitch = 26;
export const slope = Math.sin((pitch * Math.PI) / 180);
export const headings = [0, 1, -1, 2, -2, 3, -3, 4];

export const wrap = (n) => (((n + 12) % 8) + 8) % 8 - 4;

export const vector = (angle, h) => [
  Math.sin((angle * Math.PI) / 4) * h * stride,
  Math.cos((angle * Math.PI) / 4) * h * stride * slope,
];

/** 按完整转身与挥手包络计算 CSS 像素占空盒 [left, top, right, bottom] */
export function envelope(h) {
  const k = h / height;
  const side = Math.max(
    ...['TurnL', 'TurnR', 'Look'].map((key) => {
      const { min: a, max: b } = clips[key];
      return Math.hypot(Math.max(-a[0], b[0]), Math.max(-a[2], b[2]));
    })
  );
  const radius = Math.max(20, side * k);
  const left = Math.max(radius, -clips.Wave.min[0] * k);
  const top = Math.max(
    20,
    ((clips.Wave.max[1] - height / 2) * Math.cos((pitch * Math.PI) / 180) + side * slope) * k
  );
  const bottom = Math.max(
    20,
    (height * 0.5 * Math.cos((pitch * Math.PI) / 180) + side * slope) * k
  );
  return [Math.ceil(left) + 1, Math.ceil(top) + 1, Math.ceil(radius) + 1, Math.ceil(bottom) + 1];
}

/** 测量当前视口内需避让的交互控件边界与正文文字行边界 */
export function measureSpace(root) {
  const width = document.documentElement.clientWidth;
  const win = window.visualViewport;
  const rects = [];
  const left = win?.offsetLeft || 0;
  const top = win?.offsetTop || 0;
  const right = Math.min(width, (win?.width || width) + left);
  const bottom = Math.min(innerHeight, (win?.height || innerHeight) + top);
  const styles = getComputedStyle(root);
  const edge = (p) => parseFloat(styles.getPropertyValue('padding-' + p)) || 0;
  const screen = [left + edge('left') + 4, top + edge('top') + 4, right - edge('right') - 4, bottom - edge('bottom') - 4];

  // 移除 a:hover，避免鼠标随便掠过文字链接就污染障碍矩阵并打断动画
  const controls =
    'header,nav,form,input,textarea,select,button,a.btn,a:focus,summary,[role=button],[role=tab],[contenteditable=true],[data-xb-avoid],[data-modal],video,iframe,.nav-dock-wrap,.back-to-top.is-visible,.hub-filter-bar,.bench-toolbar,.install-tabs,.preset-row,.receipt-actions,.showcase-stage-tools,.mobile-dock';

  const avoid = (r, tag, pad) => {
    if (r.width > 0 && r.height > 0 && r.right >= left && r.left <= right && r.bottom >= top && r.top <= bottom) {
      rects.push([r.left - pad, r.top - pad, r.right + pad, r.bottom + pad, tag]);
    }
  };

  const hidden = (e) => {
    if (e.closest('[hidden],[aria-hidden=true].mobile-drawer,.skip-link:not(:focus),script,style,template,noscript')) {
      return true;
    }
    const cs = getComputedStyle(e);
    return cs.visibility === 'hidden' || cs.display === 'none' || cs.opacity === '0';
  };

  for (const e of document.querySelectorAll(controls)) {
    if (root.contains(e) || hidden(e)) continue;
    const tag = e.id || e.tagName;
    const pad = e.matches('a.btn,button,input,select,textarea,header,nav,form,.nav-dock-wrap,.back-to-top') ? 6 : 3;
    for (const r of e.getClientRects()) avoid(r, tag, pad);
  }

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const range = new Range();
  const text = [];
  let node;
  while ((node = walker.nextNode())) {
    const parent = node.parentElement;
    if (!node.textContent.trim() || !parent || root.contains(parent) || parent.closest(controls) || hidden(parent)) {
      continue;
    }
    range.selectNodeContents(node);
    for (const r of range.getClientRects()) {
      if (r.width && r.height && r.bottom > top && r.top < bottom) {
        text.push([r.left, r.top, r.right, r.bottom]);
      }
    }
  }

  return { rects, text, screen, width, height: bottom - top };
}

export function inside(space, box) {
  const [l, t, r, b] = box;
  const [x, y, X, Y] = space.screen;
  return l >= x && r <= X && t >= y && b <= Y && !space.rects.some((a) => a[0] < r && a[2] > l && a[1] < b && a[3] > t);
}

export function footprint({ x, y, h }) {
  const [l, t, r, b] = envelope(h);
  return [x - l, y - t, x + r, y + b];
}

export function safeCells(space, h) {
  const [l, t, r, b] = envelope(h);
  const [x, y, X, Y] = space.screen;
  const walls = space.rects.map((a) => [a[0] - r, a[1] - b, a[2] + l, a[3] + t]);
  const fits = (ax, ay, bx = ax, by = ay) => {
    const x0 = Math.min(ax, bx);
    const y0 = Math.min(ay, by);
    const x1 = Math.max(ax, bx);
    const y1 = Math.max(ay, by);
    return x0 >= x + l && x1 <= X - r && y0 >= y + t && y1 <= Y - b && !walls.some((a) => a[0] < x1 && a[2] > x0 && a[1] < y1 && a[3] > y0);
  };
  return { fits, walls, limits: [x + l, y + t, X - r, Y - b] };
}

export function legs(cell, p) {
  const options = [];
  for (const a of headings) {
    const [dx, dy] = vector(a, p.h);
    let x = p.x;
    let y = p.y;
    for (let n = 1; n <= 9; n++) {
      if (!cell.fits(x, y, x + dx, y + dy)) break;
      x += dx;
      y += dy;
      options.push({ x, y, n, a, length: Math.hypot(x - p.x, y - p.y) });
    }
  }
  return options;
}

/** 拖拽放置时寻找最近的安全立足点 */
export function nearest(space, h, x, y) {
  const { walls, limits: [l, t, r, b], fits } = safeCells(space, h);
  const cx = Math.min(r, Math.max(l, x));
  const cy = Math.min(b, Math.max(t, y));
  if (fits(cx, cy)) return { x: cx, y: cy };
  let best = null;
  let d = Infinity;
  const ys = [cy, t, b, ...walls.flatMap((a) => [a[1] - 0.25, a[3] + 0.25])];
  const xs = [cx, l, r, ...walls.flatMap((a) => [a[0] - 0.25, a[2] + 0.25])];
  for (const v of ys) {
    for (const u of xs) {
      const dd = (u - x) ** 2 + (v - y) ** 2;
      if (dd < d && fits(u, v)) {
        d = dd;
        best = { x: u, y: v };
      }
    }
  }
  return best;
}

/** 统计指定坐标周围与正文文字行重叠的个数 */
function countTextHits(space, cx, cy, h) {
  let hits = 0;
  const rx = 0.42 * h;
  const ry = 0.52 * h;
  for (const a of space.text) {
    if (a[0] < cx + rx && a[2] > cx - rx && a[1] < cy + ry && a[3] > cy - ry) {
      hits++;
      if (hits >= 5) break;
    }
  }
  return hits;
}

/**
 * 选点评分：严禁初始占据画面正中央，强烈偏好左右侧翼安全边栏与无文字留白区
 * @param {object} space
 * @param {object|null} previous
 * @param {'left'|'right'|null} preferredSide
 */
export function choose(space, previous, preferredSide = null) {
  const { width, height: vh } = space;
  // 宽屏优先 92/80px 刚好舒展嵌入 1180px 主容器左右暗金留白边栏；移动端优先 64~72px 贴边不挡字
  const sizes =
    width >= 1580
      ? [104, 92, 80, 72, 60, 50]
      : width >= 1100
        ? [92, 80, 72, 64, 56, 48]
        : [72, 64, 56, 48, 42, 36, 30];

  const isSideSafe = (cx) => {
    const nx = cx / width;
    return nx <= 0.24 || nx >= 0.76;
  };

  let best = null;
  for (const h of sizes) {
    const cell = safeCells(space, h);
    const [l, t, r, b] = cell.limits;
    if (previous && previous.h === h && cell.fits(previous.x, previous.y)) {
      return previous;
    }

    const rows = new Set([t, b]);
    for (const a of cell.walls) {
      for (const y of [a[1] - 0.25, a[3] + 0.25]) {
        if (y > t && y < b) rows.add(y);
      }
    }
    for (let y = t; y <= b; y += Math.max(10, h * 0.42)) rows.add(y);

    let levelBest = null;
    for (const y of rows) {
      const blocked = cell.walls
        .filter((a) => a[1] < y && a[3] > y && a[0] < r && a[2] > l)
        .sort((a, b) => a[0] - b[0]);
      let x = l;
      for (const wall of [...blocked, [r + 1, 0, r + 1]]) {
        const end = Math.min(wall[0] - 0.1, r);
        if (end >= x) {
          const candidates = [
            x + 2,
            x + (end - x) * 0.12,
            x + (end - x) * 0.28,
            x + (end - x) * 0.5,
            x + (end - x) * 0.72,
            x + (end - x) * 0.88,
            end - 2,
          ];
          for (const rawCx of candidates) {
            const cx = Math.min(end, Math.max(x, rawCx));
            if (!cell.fits(cx, y)) continue;
            const nx = cx / width;
            const ny = y / vh;
            const edgeDist = Math.abs(nx - 0.5);

            // 1. 强力惩罚画面正中央（0.24 ~ 0.76 区间），绝不让小八一出来就挡在画面中央
            let sideScore = 0;
            if (nx <= 0.22 || nx >= 0.78) {
              sideScore = 2.6;
            } else if (nx <= 0.25 || nx >= 0.75) {
              sideScore = 1.1;
            } else {
              sideScore = -4.2 * (1 - edgeDist / 0.26);
            }

            // 2. 跨页同侧陪伴习惯微加分；无记忆时略偏好左侧边栏（避开右下角返回顶部按钮）
            if (preferredSide === 'left' && nx < 0.32) sideScore += 0.55;
            else if (preferredSide === 'right' && nx > 0.68) sideScore += 0.55;
            else if (!preferredSide && nx < 0.25) sideScore += 0.2;

            // 3. 垂直位置偏好中下侧翼（0.58 ~ 0.85），避开最顶部导航下方与右下极端底角返回顶部区
            let vertScore = -Math.abs(ny - 0.73) * 2.1;
            if (ny < 0.22) vertScore -= 1.6;
            if (nx > 0.88 && ny > 0.82) vertScore -= 0.9;

            // 4. 强化正文文字行避让
            const textHits = countTextHits(space, cx, y, h);
            const textPenalty = textHits * 0.95;

            // 5. 宽阔活动余量与尺寸平衡
            const roomScore = 1.1 * Math.min(2.2, (end - x) / h) + h / 46;
            const driftPenalty = previous ? 0.0022 * Math.hypot(previous.x - cx, previous.y - y) : 0;

            const score = sideScore + vertScore + roomScore - textPenalty - driftPenalty;
            if (!levelBest || score > levelBest.score) {
              levelBest = { x: cx, y, h, score };
            }
          }
        }
        x = Math.max(x, wall[2] + 0.1);
        if (x > r) break;
      }
    }

    if (levelBest && (!best || levelBest.score > best.score)) {
      best = levelBest;
    }
    // 只有当当前尺寸已经成功落位在侧翼安全区且具备活动余地时才提前返回，防止大尺寸妥协占中央
    if (
      levelBest &&
      isSideSafe(levelBest.x) &&
      countTextHits(space, levelBest.x, levelBest.y, levelBest.h) <= 1 &&
      (!previous || h <= previous.h) &&
      legs(safeCells(space, levelBest.h), levelBest).some((o) => o.n >= 2)
    ) {
      return levelBest;
    }
  }
  return best;
}

/**
 * 自然灵动的巡游路线规划：
 * 偏好延续当前朝向（微弧转向）、沿侧翼走廊或章节留白漫步，软避让正文高密核心区。
 */
export function plan(space, p, turn, history) {
  const cell = safeCells(space, p.h);
  const opts = legs(cell, p);
  if (!opts.length) return null;

  let best = null;
  let score = -Infinity;
  const old = history.at(-1);
  const ago = history.slice(-5);
  const targetSteps = old ? 2 + Math.floor(Math.random() * 5) : 3 + Math.floor(Math.random() * 3);
  const preferDiag = Math.random() < 0.56;

  for (const leg of opts) {
    const dist = Math.min(p.h * 2.2, ...ago.map((a) => Math.hypot(a.x - leg.x, a.y - leg.y)));
    const turnDiff = Math.abs(wrap(leg.a - turn));
    const diagonal = Math.abs(leg.a) % 2 === 1;
    const novelty =
      old?.a === leg.a ? -0.45 : old && Math.abs(wrap(old.a - leg.a)) === 4 ? -1.35 : 0;

    // 软避让视口水平正中央与正文文字，鼓励沿着侧翼空白区自然来回踱步、微探张望
    const endNx = leg.x / space.width;
    const centerPenalty = endNx > 0.26 && endNx < 0.74 ? -1.35 : 0.45;
    const textPenalty = countTextHits(space, leg.x, leg.y, p.h) * 0.65;
    const strideBias = diagonal ? (preferDiag ? 0.55 : 0.15) : 0.3;

    const s =
      (leg.length / p.h) * 0.85 +
      (dist / p.h) * 0.58 -
      0.24 * Math.abs(leg.n - targetSteps) -
      0.42 * turnDiff +
      strideBias +
      centerPenalty -
      textPenalty +
      novelty +
      Math.random() * 0.24;

    if (s > score) {
      best = leg;
      score = s;
    }
  }
  return best;
}
