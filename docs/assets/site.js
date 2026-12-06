/* ==========================================================================
   oubacareer.com 渐进增强交互脚本（零侵入静态 HTML 与正文哈希）
   功能：移动端磨砂抽屉菜单、双层卡片 Spotlight 追光、代码块一键复制、首页安装终端切换
   ========================================================================== */
(function () {
  "use strict";

  /* 1. 移动端汉堡菜单与全屏磨砂抽屉 */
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

  /* 2. 桌面端 Spotlight 鼠标追光（.bezel-shell 与 .grid > .card） */
  const supportsHover =
    window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const reducedMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (supportsHover && !reducedMotion) {
    document.querySelectorAll(".bezel-shell, .grid > .card").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const rect = el.getBoundingClientRect();
        el.style.setProperty("--mx", e.clientX - rect.left + "px");
        el.style.setProperty("--my", e.clientY - rect.top + "px");
      });
    });
  }

  /* 3. 为所有 <pre> 代码块自动挂载右上角一键复制按钮 */
  const copyText = (text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise((resolve, reject) => {
      try {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        resolve();
      } catch (err) {
        reject(err);
      }
    });
  };

  const isEn = (document.documentElement.lang || "").toLowerCase().startsWith("en");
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
        btn.textContent = isEn ? "Copied ✓" : "已复制 ✓";
        btn.classList.add("is-copied");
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

  /* 4. 首页右侧精雕安装终端宿主快捷切换 */
  const installTabs = document.querySelectorAll("[data-install-cmd]");
  const quickCmdCode = document.getElementById("quick-install-cmd");
  const quickCopyBtn = document.getElementById("quick-install-copy");
  if (installTabs.length && quickCmdCode) {
    installTabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        installTabs.forEach((t) => {
          t.classList.remove("is-active");
          t.setAttribute("aria-selected", "false");
        });
        tab.classList.add("is-active");
        tab.setAttribute("aria-selected", "true");
        quickCmdCode.textContent = tab.getAttribute("data-install-cmd") || "";
      });
    });
  }
  if (quickCopyBtn && quickCmdCode) {
    quickCopyBtn.addEventListener("click", () => {
      copyText((quickCmdCode.textContent || "").trim()).then(() => {
        const orig = quickCopyBtn.textContent;
        quickCopyBtn.textContent = isEn ? "Copied ✓" : "已复制 ✓";
        setTimeout(() => {
          quickCopyBtn.textContent = orig;
        }, 1800);
      });
    });
  }
})();
