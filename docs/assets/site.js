/* ==========================================================================
   oubacareer.com 渐进增强交互引擎（零依赖 · 全站无障碍 · 100+ 体验打磨）
   功能：
   1. 移动端磨砂抽屉菜单与键盘焦点管理
   2. 桌面端双层卡片 & 动态卡片 Spotlight 追光
   3. 顶部极细阅读进度条 + 返回顶部悬浮胶囊
   4. 代码块 & 任意 [data-copy-cmd] 一键复制（含 aria-live 反馈）
   5. 首页安装终端宿主快捷切换（含键盘左右切换）
   6. GitHub 动态项目卡片：分类筛选、影院/双列视图切换、高清灯箱预览、全局暂停/恢复动效
   7. Hub 专题页 & 招聘板明细页即时搜索与视频模型胶囊筛选（支持 `/` 快捷键）
   8. 12 仓横评总表交互排序（aria-sort）与一键选型过滤
   9. 宽表格横向滚动渐隐提示
   ========================================================================== */
(function () {
  "use strict";

  const isEn = (document.documentElement.lang || "").toLowerCase().startsWith("en");
  function record(name, data) {
    try {
      const pending = data === undefined ? window.umami?.track(name) : window.umami?.track(name, data);
      pending?.catch?.(() => {});
    } catch (_) {}
  }
  // 透传粗粒度来源分类至自有工具（不含用户 ID 或搜索词）
  try {
    const key = "ouba-route-start-v1";
    const ref = document.referrer ? new URL(document.referrer).hostname : "";
    const previous = JSON.parse(sessionStorage.getItem(key) || "null");
    let origin = /(^|\.)(google\.(com|com.hk|co.jp|cn)|bing\.com|baidu\.com|sogou\.com|so\.com)$/.test(ref)
      ? "search_ref" : (ref === "github.com" ? "github" : null);
    if (ref === location.hostname && previous && Date.now()-previous.at < 1800000 &&
        ["github","search_ref"].includes(previous.origin)) origin=previous.origin;
    sessionStorage.setItem(key,JSON.stringify({origin,at:Date.now()}));
    if (origin) for (const a of document.querySelectorAll('a[href^="https://interview.redboook.cn/"],a[href^="https://albertou.redboook.cn/"]')) {
      const u=new URL(a.href);
      u.searchParams.set("via",origin);
      a.href=u.href;
    }
  } catch (_) { /* Navigation still works when storage is disabled. */ }
  // 可见态真实互动停留心跳（排除无头爬虫与自动化特征；不采集文本、坐标或标识）
  const isBot = Boolean(navigator.webdriver) || /HeadlessChrome|PhantomJS|Playwright|Puppeteer/i.test(navigator.userAgent || "");
  if (!isBot) {
    let visibleSince = document.hidden ? null : performance.now();
    let engaged = false;
    let hasInteracted = false;
    let lastActivityAt = 0;
    let lastClockAt = document.hidden ? null : performance.now();
    let engagedMs = 0;
    let lastPingAt = 0;
    let lastScrollCheckAt = 0;
    let scrollDepth = 0;
    const sentMilestones = new Set();
    const updateScrollDepth = () => {
      try {
        const doc = document.documentElement;
        const scrollHeight = Math.max(doc ? doc.scrollHeight : 0, document.body ? document.body.scrollHeight : 0);
        const vh = window.innerHeight || (doc ? doc.clientHeight : 0) || 0;
        if (scrollHeight <= vh + 2) {
          scrollDepth = 100;
          return scrollDepth;
        }
        const top = window.scrollY || (doc ? doc.scrollTop : 0) || 0;
        const pct = (top + vh) >= scrollHeight - 2 ? 100 : Math.min(100, Math.max(0, Math.round((top + vh) / scrollHeight * 100)));
        const bucket = pct >= 100 ? 100 : pct >= 75 ? 75 : pct >= 50 ? 50 : pct >= 25 ? 25 : 0;
        if (bucket > scrollDepth) scrollDepth = bucket;
      } catch (_) {}
      return scrollDepth;
    };
    const syncEngagedClock = (forceHide) => {
      const now = performance.now();
      if (lastClockAt !== null && hasInteracted && (now - lastActivityAt) <= 60000) {
        engagedMs += Math.max(0, Math.min(now - lastClockAt, 5000));
      }
      lastClockAt = (forceHide || document.hidden) ? null : now;
    };
    const sendEngaged = (name) => {
      lastPingAt = Date.now();
      record(name, { engaged_sec: Math.max(1, Math.round(engagedMs / 1000)), scroll_depth: updateScrollDepth() });
    };
    const checkMilestones = () => {
      for (const sec of [5, 15, 45, 120]) {
        if (engagedMs >= sec * 1000 && !sentMilestones.has(sec)) {
          sentMilestones.add(sec);
          sendEngaged("engaged_" + sec + "s");
        }
      }
    };
    const flushEngagedPing = () => {
      syncEngagedClock(true);
      if (hasInteracted && engagedMs >= 3000 && (Date.now() - lastPingAt) >= 2000) {
        sendEngaged("engaged_ping");
      }
    };
    updateScrollDepth();
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        visibleSince = null;
        flushEngagedPing();
      } else {
        const now = performance.now();
        visibleSince = now;
        lastClockAt = now;
      }
    });
    window.addEventListener("pagehide", flushEngagedPing);
    const mark = (e) => {
      if (!e || !e.isTrusted) return;
      const now = performance.now();
      if (!hasInteracted) {
        hasInteracted = true;
        lastActivityAt = now;
        if (!document.hidden && lastClockAt === null) lastClockAt = now;
      } else {
        syncEngagedClock(false);
        lastActivityAt = now;
      }
      if (e.type === "scroll" && (now - lastScrollCheckAt) >= 250) {
        lastScrollCheckAt = now;
        updateScrollDepth();
      }
      if (!engaged && e.type !== "scroll" && e.type !== "pointermove" && e.type !== "touchmove" && visibleSince !== null && now - visibleSince >= 10000) {
        engaged = true;
        record("active-10s");
      }
    };
    for (const type of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart", "touchmove", "scroll"]) {
      document.addEventListener(type, mark, { passive: true, capture: true });
    }
    window.addEventListener("scroll", mark, { passive: true });
    window.setInterval(() => {
      if (document.hidden) return;
      syncEngagedClock(false);
      if (!hasInteracted) return;
      updateScrollDepth();
      checkMilestones();
    }, 1000);
  }
  const exampleCheck = document.getElementById('one-project');
  if (exampleCheck) exampleCheck.addEventListener('change', () => {
    document.getElementById('switch-count').textContent = exampleCheck.checked
      ? '按窗口切换 3 次，按项目切换 2 次。' : '按窗口切换 3 次，按项目切换 3 次。';
    record('example-recalculated');
  });
  document.addEventListener('click', (e) => {
    const a=e.target.closest?.('a[href]');
    if (!a || a.hasAttribute('data-umami-event') || !e.isTrusted) return;
    const to=new URL(a.href,location.href);
    if (to.hostname==='interview.redboook.cn' && to.searchParams.has('practice')) record('practice-open');
    if (to.hostname==='albertou.redboook.cn' && to.pathname.startsWith('/tools/')) record('selfcheck-open');
    if (to.hostname==='github.com' && to.pathname.startsWith('/ouxxyy/')) record('repository-open');
  });
  const supportsHover =
    window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const reducedMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* 通用剪贴板封装（HTTPS 与本地降级全兼容） */
  const copyText = (text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
    }
    return fallbackCopy(text);
  };
  const fallbackCopy = (text) =>
    new Promise((resolve, reject) => {
      try {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        const copied = document.execCommand("copy");
        document.body.removeChild(ta);
        if (copied) resolve(); else reject(new Error("Clipboard unavailable"));
      } catch (err) {
        reject(err);
      }
    });

  /* 全局无障碍 live region 播报器 */
  let liveRegion = null;
  const announce = (msg) => {
    if (!liveRegion) {
      liveRegion = document.createElement("div");
      liveRegion.setAttribute("aria-live", "polite");
      liveRegion.setAttribute("aria-atomic", "true");
      liveRegion.style.cssText =
        "position:fixed;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;";
      document.body.appendChild(liveRegion);
    }
    liveRegion.textContent = "";
    setTimeout(() => {
      liveRegion.textContent = msg;
    }, 30);
  };

  /* ------------------------------------------------------------------------
     1. 移动端汉堡菜单与全屏磨砂抽屉
     ------------------------------------------------------------------------ */
  const burger = document.getElementById("nav-burger");
  const drawer = document.getElementById("mobile-drawer");
  if (burger && drawer) {
    const setDrawer = (open) => {
      burger.setAttribute("aria-expanded", String(open));
      drawer.classList.toggle("is-open", open);
      drawer.setAttribute("aria-hidden", String(!open));
      document.body.style.overflow = open ? "hidden" : "";
    };
    burger.addEventListener("click", () => {
      const next = burger.getAttribute("aria-expanded") !== "true";
      setDrawer(next);
      if (next) {
        const firstLink = drawer.querySelector("a");
        if (firstLink) firstLink.focus();
      }
    });
    drawer.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setDrawer(false));
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) {
        setDrawer(false);
        burger.focus();
      }
    });
  }

  /* ------------------------------------------------------------------------
     2. 桌面端 Spotlight 鼠标追光
     ------------------------------------------------------------------------ */
  if (supportsHover && !reducedMotion) {
    document
      .querySelectorAll(".bezel-shell, .grid > .card, .project-showcase")
      .forEach((el) => {
        el.addEventListener("pointermove", (e) => {
          const rect = el.getBoundingClientRect();
          el.style.setProperty("--mx", e.clientX - rect.left + "px");
          el.style.setProperty("--my", e.clientY - rect.top + "px");
        });
      });
  }

  /* ------------------------------------------------------------------------
     3. 顶部阅读进度条 + 返回顶部悬浮按钮
     ------------------------------------------------------------------------ */
  const progressBar = document.createElement("div");
  progressBar.className = "reading-progress";
  progressBar.setAttribute("aria-hidden", "true");
  document.body.appendChild(progressBar);

  const backBtn = document.createElement("button");
  backBtn.type = "button";
  backBtn.className = "back-to-top";
  backBtn.setAttribute("aria-label", isEn ? "Back to top" : "返回顶部");
  backBtn.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg>';
  backBtn.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
  });
  document.body.appendChild(backBtn);

  let scrollTicking = false;
  const updateScrollUI = () => {
    scrollTicking = false;
    const scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
    const maxScroll = Math.max(
      1,
      document.documentElement.scrollHeight - window.innerHeight
    );
    const ratio = Math.min(1, Math.max(0, scrollTop / maxScroll));
    progressBar.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
    backBtn.classList.toggle("is-visible", scrollTop > 460);
  };
  window.addEventListener(
    "scroll",
    () => {
      if (!scrollTicking) {
        scrollTicking = true;
        window.requestAnimationFrame(updateScrollUI);
      }
    },
    { passive: true }
  );
  updateScrollUI();

  /* ------------------------------------------------------------------------
     4. 代码块一键复制 & 任意 [data-copy-cmd] 快捷复制按钮
     ------------------------------------------------------------------------ */
  document.querySelectorAll("main pre").forEach((pre) => {
    if (pre.parentElement && pre.parentElement.classList.contains("pre-wrap")) return;
    const wrap = document.createElement("div");
    wrap.className = "pre-wrap";

    const bar = document.createElement("div");
    bar.className = "code-bar";
    const dots = document.createElement("span");
    dots.className = "code-bar-dots";
    dots.setAttribute("aria-hidden", "true");
    dots.innerHTML = "<i></i><i></i><i></i><span>TERMINAL</span>";

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-code-btn";
    btn.textContent = isEn ? "Copy" : "复制";
    btn.addEventListener("click", () => {
      const text = (pre.innerText || pre.textContent || "").trim();
      copyText(text).then(() => {
        record(location.pathname.startsWith("/storyboard-prompts/") && !text.startsWith("npx ") ? "storyboard-copied" : "example-copied");
        btn.textContent = isEn ? "Copied ✓" : "已复制 ✓";
        btn.classList.add("is-copied");
        announce(isEn ? "Command copied to clipboard" : "命令已复制到剪贴板");
        setTimeout(() => {
          btn.textContent = isEn ? "Copy" : "复制";
          btn.classList.remove("is-copied");
        }, 1800);
      });
    });

    bar.appendChild(dots);
    bar.appendChild(btn);
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(bar);
    wrap.appendChild(pre);
  });

  document.querySelectorAll("[data-copy-cmd]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cmd = btn.getAttribute("data-copy-cmd") || "";
      if (!cmd) return;
      const orig = btn.getAttribute("data-orig-label") || btn.textContent;
      btn.setAttribute("data-orig-label", orig);
      copyText(cmd).then(() => {
        record("install-copied");
        btn.textContent = isEn ? "Copied ✓" : "已复制命令 ✓";
        btn.classList.add("is-copied");
        announce(isEn ? "Install command copied" : "安装命令已复制");
        setTimeout(() => {
          btn.textContent = orig;
          btn.classList.remove("is-copied");
        }, 1800);
      });
    });
  });

  /* ------------------------------------------------------------------------
     5. 首页精雕安装终端宿主快捷切换（支持键盘左右方向键）
     ------------------------------------------------------------------------ */
  const installTabs = Array.from(document.querySelectorAll("[data-install-cmd]"));
  const quickCmdCode = document.getElementById("quick-install-cmd");
  const quickCopyBtn = document.getElementById("quick-install-copy");
  if (installTabs.length && quickCmdCode) {
    const activateTab = (tab) => {
      installTabs.forEach((t) => {
        t.classList.remove("is-active");
        t.setAttribute("aria-selected", "false");
        t.setAttribute("tabindex", "-1");
      });
      tab.classList.add("is-active");
      tab.setAttribute("aria-selected", "true");
      tab.setAttribute("tabindex", "0");
      quickCmdCode.textContent = tab.getAttribute("data-install-cmd") || "";
    };
    installTabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activateTab(tab));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
          e.preventDefault();
          const dir = e.key === "ArrowRight" ? 1 : -1;
          const next = installTabs[(idx + dir + installTabs.length) % installTabs.length];
          activateTab(next);
          next.focus();
        }
      });
    });
  }
  if (quickCopyBtn && quickCmdCode) {
    quickCopyBtn.addEventListener("click", () => {
      copyText((quickCmdCode.textContent || "").trim()).then(() => {
        record("install-copied");
        const orig = quickCopyBtn.textContent;
        quickCopyBtn.textContent = isEn ? "Copied ✓" : "已复制 ✓";
        announce(isEn ? "Quick install command copied" : "快捷安装命令已复制");
        setTimeout(() => {
          quickCopyBtn.textContent = orig;
        }, 1800);
      });
    });
  }

  /* ------------------------------------------------------------------------
     6. 动态项目卡片互动系统（动效暂停定格 / 灯箱预览 / 分类筛选 / 视图切换）
     ------------------------------------------------------------------------ */
  const freezeImageToCanvas = (img) => {
    const stage = img.closest(".showcase-stage");
    if (!stage) return;
    let canvas = stage.querySelector(".showcase-freeze-canvas");
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.className = "showcase-freeze-canvas";
      canvas.setAttribute("aria-hidden", "true");
      stage.appendChild(canvas);
    }
    const draw = () => {
      try {
        canvas.width = img.naturalWidth || 1300;
        canvas.height = img.naturalHeight || 360;
        const ctx = canvas.getContext("2d");
        if (ctx) {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          canvas.classList.add("is-ready");
        }
      } catch {
        /* 跨域或未就绪时静默忽略 */
      }
    };
    if (img.complete && img.naturalWidth > 0) draw();
    else img.addEventListener("load", draw, { once: true });
  };

  let motionPaused = false;
  const syncMotionButtons = () => {
    document.querySelectorAll("[data-toggle-motion]").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(motionPaused));
      btn.textContent = motionPaused
        ? isEn
          ? "▶ Play Motion"
          : "▶ 恢复动效"
        : isEn
          ? "⏸ Pause Motion"
          : "⏸ 暂停动效";
    });
  };
  document.querySelectorAll("[data-toggle-motion]").forEach((btn) => {
    btn.addEventListener("click", () => {
      motionPaused = !motionPaused;
      if (motionPaused) {
        document.querySelectorAll("img.showcase-svg").forEach(freezeImageToCanvas);
      }
      document.body.classList.toggle("motion-paused", motionPaused);
      syncMotionButtons();
      announce(
        motionPaused
          ? isEn
            ? "Card animations paused"
            : "已暂停动态卡片动画"
          : isEn
            ? "Card animations playing"
            : "已恢复动态卡片动画"
      );
    });
  });

  /* 卡片高清灯箱预览 */
  let lightbox = null;
  let lastTrigger = null;
  const ensureLightbox = () => {
    if (lightbox) return lightbox;
    lightbox = document.createElement("div");
    lightbox.className = "card-lightbox";
    lightbox.setAttribute("role", "dialog");
    lightbox.setAttribute("aria-modal", "true");
    lightbox.setAttribute("aria-hidden", "true");
    lightbox.setAttribute("aria-labelledby", "card-lightbox-title");
    lightbox.innerHTML =
      '<div class="card-lightbox-dialog">' +
      '  <div class="card-lightbox-head">' +
      '    <h3 class="card-lightbox-title" id="card-lightbox-title"></h3>' +
      '    <button type="button" class="ctrl-btn" data-lb-close>' +
      (isEn ? "✕ Close (ESC)" : "✕ 关闭 (ESC)") +
      "</button>" +
      "  </div>" +
      '  <div class="card-lightbox-img-wrap"><img id="card-lightbox-img" width="1300" height="360" alt=""></div>' +
      '  <div class="card-lightbox-foot">' +
      '    <span id="card-lightbox-desc"></span>' +
      '    <a id="card-lightbox-link" class="btn btn-primary btn-sm" href="#">' +
      (isEn ? "Open Project →" : "前往对应项目 →") +
      "</a>" +
      "  </div>" +
      "</div>";
    document.body.appendChild(lightbox);

    const closeLb = () => {
      lightbox.classList.remove("is-open");
      lightbox.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      if (lastTrigger) lastTrigger.focus();
    };
    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox || e.target.closest("[data-lb-close]")) closeLb();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && lightbox.classList.contains("is-open")) closeLb();
    });
    return lightbox;
  };

  document.querySelectorAll("[data-preview-card]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      lastTrigger = btn;
      const lb = ensureLightbox();
      const src = btn.getAttribute("data-preview-src") || "";
      const title = btn.getAttribute("data-preview-title") || "";
      const desc = btn.getAttribute("data-preview-desc") || "";
      const href = btn.getAttribute("data-preview-href") || "#";
      lb.querySelector("#card-lightbox-title").textContent = title;
      const imgEl = lb.querySelector("#card-lightbox-img");
      imgEl.src = src;
      imgEl.alt = title;
      lb.querySelector("#card-lightbox-desc").textContent = desc;
      const linkEl = lb.querySelector("#card-lightbox-link");
      linkEl.href = href;
      lb.classList.add("is-open");
      lb.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      const closeBtn = lb.querySelector("[data-lb-close]");
      if (closeBtn) closeBtn.focus();
    });
  });

  /* 分类筛选胶囊（独立支持 #core-tools 与 #all-projects） */
  document.querySelectorAll("[data-filter-scope]").forEach((bar) => {
    const scopeId = bar.getAttribute("data-filter-scope");
    const scopeEl = document.getElementById(scopeId);
    if (!scopeEl) return;
    const cards = Array.from(scopeEl.querySelectorAll("[data-category]"));
    const pills = Array.from(bar.querySelectorAll("[data-filter-val]"));
    pills.forEach((pill) => {
      pill.addEventListener("click", () => {
        const val = pill.getAttribute("data-filter-val");
        pills.forEach((p) => {
          const active = p === pill;
          p.classList.toggle("is-active", active);
          p.setAttribute("aria-pressed", String(active));
        });
        let shown = 0;
        cards.forEach((card) => {
          const cats = (card.getAttribute("data-category") || "").split(/\s+/);
          const hit = val === "all" || cats.includes(val);
          card.classList.toggle("is-hidden", !hit);
          if (hit) shown++;
        });
        announce(
          isEn
            ? `Showing ${shown} projects`
            : `已筛选显示 ${shown} 个项目`
        );
      });
    });
  });

  /* #all-projects 影院单列 / 双列画廊视图切换 */
  document.querySelectorAll("[data-view-toggle]").forEach((btn) => {
    const targetId = btn.getAttribute("data-view-toggle");
    const grid = document.getElementById(targetId);
    if (!grid) return;
    btn.addEventListener("click", () => {
      const isGrid = grid.classList.toggle("is-grid-view");
      btn.setAttribute("aria-pressed", String(isGrid));
      btn.textContent = isGrid
        ? isEn
          ? "▬ Cinema View"
          : "▬ 宽幅影院"
        : isEn
          ? "⊞ 2-Col Gallery"
          : "⊞ 双列画廊";
    });
  });

  /* ------------------------------------------------------------------------
     7. Hub 专题页 & 雇主岗位表即时搜索与模型筛选（渐进挂载）
     ------------------------------------------------------------------------ */
  const path = window.location.pathname || "/";
  const isHubCardsPage =
    /^\/(interview-prep|company-check|resume-check|storyboard-prompts)\/?$/.test(path);
  if (isHubCardsPage) {
    const grid = document.querySelector("main > .grid");
    const cards = grid ? Array.from(grid.children).filter((el) => el.classList.contains("card")) : [];
    if (grid && cards.length >= 6) {
      const bar = document.createElement("div");
      bar.className = "hub-filter-bar";

      const searchWrap = document.createElement("div");
      searchWrap.className = "hub-search-wrap";
      const input = document.createElement("input");
      input.type = "search";
      input.className = "hub-search-input";
      input.setAttribute("autocomplete", "off");
      input.setAttribute("aria-label", isEn ? "Filter items" : "关键词实时筛选");
      input.placeholder =
        path.includes("interview-prep")
          ? "搜索岗位、技术栈或级别（如 AI / Java / Go / P7）…"
          : path.includes("company-check")
            ? "搜索公司名或赛道（如 字节 / 腾讯 / Kimi / AI）…"
            : path.includes("storyboard-prompts")
              ? "搜索视频场景、模型或运镜（如 可灵 / 即梦 / 短剧 / 航拍）…"
              : "搜索岗位或简历关键词（如 AI PM / 后端 / 应届生）…";
      const kbd = document.createElement("span");
      kbd.className = "hub-search-kbd";
      kbd.textContent = "/";
      kbd.setAttribute("aria-hidden", "true");
      searchWrap.appendChild(input);
      searchWrap.appendChild(kbd);
      bar.appendChild(searchWrap);

      let activeTag = "all";
      const tagButtons = [];
      if (path.includes("storyboard-prompts")) {
        const models = ["全部", "可灵", "即梦", "Veo", "Sora"];
        const pillWrap = document.createElement("div");
        pillWrap.className = "filter-pills";
        models.forEach((m, i) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "filter-pill" + (i === 0 ? " is-active" : "");
          b.setAttribute("aria-pressed", String(i === 0));
          b.textContent = m;
          b.addEventListener("click", () => {
            activeTag = i === 0 ? "all" : m.toLowerCase();
            tagButtons.forEach((tb) => {
              tb.classList.toggle("is-active", tb === b);
              tb.setAttribute("aria-pressed", String(tb === b));
            });
            applyHubFilter();
          });
          tagButtons.push(b);
          pillWrap.appendChild(b);
        });
        bar.appendChild(pillWrap);
      }

      const meta = document.createElement("span");
      meta.className = "hub-filter-meta";
      meta.setAttribute("aria-live", "polite");
      bar.appendChild(meta);

      const emptyBox = document.createElement("div");
      emptyBox.className = "hub-empty-state";
      emptyBox.style.display = "none";
      emptyBox.innerHTML =
        '<p>未找到匹配条目，试试换个关键词或清空筛选条件。</p>' +
        '<button type="button" class="btn-pill is-gold">清空筛选条件</button>';

      const applyHubFilter = () => {
        const q = (input.value || "").trim().toLowerCase();
        let count = 0;
        cards.forEach((c) => {
          const txt = (c.textContent || "").toLowerCase();
          const okTag = activeTag === "all" || txt.includes(activeTag);
          const okQ = !q || txt.includes(q);
          const visible = okTag && okQ;
          c.style.display = visible ? "" : "none";
          if (visible) count++;
        });
        meta.textContent = `显示 ${count} / ${cards.length} 项`;
        emptyBox.style.display = count === 0 ? "block" : "none";
      };

      emptyBox.querySelector("button").addEventListener("click", () => {
        input.value = "";
        activeTag = "all";
        tagButtons.forEach((tb, idx) => {
          tb.classList.toggle("is-active", idx === 0);
          tb.setAttribute("aria-pressed", String(idx === 0));
        });
        applyHubFilter();
        input.focus();
      });

      input.addEventListener("input", applyHubFilter);
      input.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          input.value = "";
          applyHubFilter();
          input.blur();
        }
      });
      document.addEventListener("keydown", (e) => {
        if (
          e.key === "/" &&
          !/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || "")
        ) {
          e.preventDefault();
          input.focus();
        }
      });

      grid.parentNode.insertBefore(bar, grid);
      grid.parentNode.insertBefore(emptyBox, grid.nextSibling);
      applyHubFilter();
    }
  }

  /* 雇主招聘板岗位明细页（/radar/boards/<id>/）表格即时过滤 */
  if (/^\/radar\/boards\/[^/]+\/?$/.test(path)) {
    const tbody = document.querySelector("main table tbody");
    const rows = tbody ? Array.from(tbody.querySelectorAll("tr")) : [];
    if (tbody && (rows.length >= 6 || document.getElementById("arrival-filter"))) {
      const tableWrap = tbody.closest(".table-wrap");
      const bar = document.createElement("div");
      bar.className = "hub-filter-bar";
      bar.innerHTML =
        '<div class="hub-search-wrap">' +
        '  <input type="search" class="hub-search-input" autocomplete="off" aria-label="按岗位名、城市或关键词筛选" placeholder="筛选岗位名、城市、薪资或职责关键词（按 / 聚焦）…">' +
        '  <span class="hub-search-kbd" aria-hidden="true">/</span>' +
        "</div>" +
        '<span class="hub-filter-meta" aria-live="polite"></span>';
      const input = bar.querySelector("input");
      const meta = bar.querySelector(".hub-filter-meta");
      const arrival = document.getElementById("arrival-filter");
      const filterRows = () => {
        const q = (input.value || "").trim().toLowerCase();
        let shown = 0;
        rows.forEach((tr) => {
          const hit = (!arrival?.value || tr.dataset.arrival === arrival.value) && (!q || (tr.textContent || "").toLowerCase().includes(q));
          tr.style.display = hit ? "" : "none";
          if (hit) shown++;
        });
        meta.textContent = `命中 ${shown} / ${rows.length} 岗`;
      };
      arrival?.addEventListener("change", filterRows);
      input.addEventListener("input", filterRows);
      document.addEventListener("keydown", (e) => {
        if (
          e.key === "/" &&
          !/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || "")
        ) {
          e.preventDefault();
          input.focus();
        }
      });
      tableWrap.parentNode.insertBefore(bar, tableWrap);
      filterRows();
    }
  }

  /* ------------------------------------------------------------------------
     8. 12 仓横评表格交互排序（aria-sort）与快捷选型筛选
     ------------------------------------------------------------------------ */
  document.querySelectorAll("main table").forEach((table) => {
    const ths = Array.from(table.querySelectorAll("thead th"));
    const d1Idx = ths.findIndex((th) => /D1/.test(th.textContent || ""));
    const d2Idx = ths.findIndex((th) => /D2/.test(th.textContent || ""));
    const d3Idx = ths.findIndex((th) => /D3/.test(th.textContent || ""));
    const totalIdx = ths.findIndex((th) => /(总分|Total)/.test(th.textContent || ""));
    if (d1Idx === -1 || totalIdx === -1) return;

    const tbody = table.querySelector("tbody");
    const origRows = tbody ? Array.from(tbody.querySelectorAll("tr")) : [];
    if (origRows.length < 4) return;

    const parseNum = (cell) => {
      const m = (cell ? cell.textContent : "").match(/(\d+(?:\.\d+)?)/);
      return m ? parseFloat(m[1]) : -1;
    };

    /* 快捷选型过滤条 */
    const tableEn = isEn || Boolean(table.closest('[lang^="en"]'));
    const wrap = table.closest(".table-wrap");
    if (wrap) {
      const toolbar = document.createElement("div");
      toolbar.className = "bench-toolbar";
      const pills = document.createElement("div");
      pills.className = "filter-pills";
      const presets = tableEn
        ? [
            { id: "all", label: "All 12 Repos" },
            { id: "top", label: "Top Tier (≥9/12)" },
            { id: "evidence", label: "D1+D2 Full (4/4)" },
            { id: "pdf", label: "D3 PDF Leader (2/2)" },
          ]
        : [
            { id: "all", label: "全部 12 仓" },
            { id: "top", label: "第一梯队 (≥9 分)" },
            { id: "evidence", label: "D1+D2 证据算分满分" },
            { id: "pdf", label: "D3 PDF 排版满分" },
          ];
      const countSpan = document.createElement("span");
      countSpan.className = "hub-filter-meta";
      countSpan.setAttribute("aria-live", "polite");

      const applyPreset = (id) => {
        let shown = 0;
        Array.from(tbody.querySelectorAll("tr")).forEach((tr) => {
          const tds = tr.children;
          const total = parseNum(tds[totalIdx]);
          const d1 = parseNum(tds[d1Idx]);
          const d2 = d2Idx >= 0 ? parseNum(tds[d2Idx]) : 0;
          const d3 = d3Idx >= 0 ? parseNum(tds[d3Idx]) : 0;
          let ok = true;
          if (id === "top") ok = total >= 9;
          else if (id === "evidence") ok = d1 === 2 && d2 === 2;
          else if (id === "pdf") ok = d3 === 2;
          tr.style.display = ok ? "" : "none";
          if (ok) shown++;
        });
        countSpan.textContent = tableEn
          ? `Showing ${shown} / ${origRows.length} · Click headers to sort`
          : `显示 ${shown} / ${origRows.length} 仓 · 点击数值表头可排序`;
      };

      presets.forEach((p, idx) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "filter-pill" + (idx === 0 ? " is-active" : "");
        b.setAttribute("aria-pressed", String(idx === 0));
        b.textContent = p.label;
        b.addEventListener("click", () => {
          pills.querySelectorAll("button").forEach((x) => {
            x.classList.toggle("is-active", x === b);
            x.setAttribute("aria-pressed", String(x === b));
          });
          applyPreset(p.id);
        });
        pills.appendChild(b);
      });
      toolbar.appendChild(pills);
      toolbar.appendChild(countSpan);
      wrap.parentNode.insertBefore(toolbar, wrap);
      applyPreset("all");
    }

    /* 数值列点击排序 */
    ths.forEach((th, colIdx) => {
      const text = (th.textContent || "").trim();
      const sortable = /^(Star|D[1-6]|总分|Total)/.test(text);
      if (!sortable) return;
      th.setAttribute("aria-sort", colIdx === totalIdx ? "descending" : "none");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sort-th-btn";
      btn.innerHTML =
        "<span>" +
        text +
        '</span><span class="sort-indicator" aria-hidden="true">' +
        (colIdx === totalIdx ? "↓" : "↕") +
        "</span>";
      th.textContent = "";
      th.appendChild(btn);

      btn.addEventListener("click", () => {
        const prev = th.getAttribute("aria-sort");
        const next = prev === "descending" ? "ascending" : "descending";
        ths.forEach((other) => {
          if (other !== th && other.hasAttribute("aria-sort")) {
            other.setAttribute("aria-sort", "none");
            const ind = other.querySelector(".sort-indicator");
            if (ind) ind.textContent = "↕";
          }
        });
        th.setAttribute("aria-sort", next);
        btn.querySelector(".sort-indicator").textContent = next === "descending" ? "↓" : "↑";
        const rows = Array.from(tbody.querySelectorAll("tr"));
        rows.sort((a, b) => {
          const va = parseNum(a.children[colIdx]);
          const vb = parseNum(b.children[colIdx]);
          return next === "descending" ? vb - va : va - vb;
        });
        rows.forEach((r) => tbody.appendChild(r));
        announce(
          isEn
            ? `Sorted by ${text} ${next}`
            : `已按「${text}」${next === "descending" ? "降序" : "升序"}排列`
        );
      });
    });
  });

  /* ------------------------------------------------------------------------
     9. 宽表格横向滚动渐隐提示
     ------------------------------------------------------------------------ */
  const updateTableScrollShells = () => {
    document.querySelectorAll(".table-wrap").forEach((wrap) => {
      let shell = wrap.parentElement;
      if (!shell || !shell.classList.contains("table-scroll-shell")) {
        shell = document.createElement("div");
        shell.className = "table-scroll-shell";
        const hint = document.createElement("div");
        hint.className = "table-scroll-hint";
        hint.setAttribute("aria-hidden", "true");
        hint.textContent = isEn ? "← Swipe horizontally to view all columns →" : "← 左右滑动查看完整表格列 →";
        wrap.parentNode.insertBefore(shell, wrap);
        shell.appendChild(hint);
        shell.appendChild(wrap);
        wrap.addEventListener(
          "scroll",
          () => {
            const atEnd = wrap.scrollLeft + wrap.clientWidth >= wrap.scrollWidth - 8;
            shell.classList.toggle("is-scrolled-end", atEnd);
          },
          { passive: true }
        );
      }
      const scrollable = wrap.scrollWidth > wrap.clientWidth + 6;
      shell.classList.toggle("is-scrollable", scrollable);
      const atEnd = wrap.scrollLeft + wrap.clientWidth >= wrap.scrollWidth - 8;
      shell.classList.toggle("is-scrolled-end", atEnd);
    });
  };
  updateTableScrollShells();
  window.addEventListener("resize", updateTableScrollShells, { passive: true });
})();
