/* Both sites share these action definitions. Never pass link text, form values, IDs or URLs. */
(() => {
  'use strict';
  const consult = !!document.querySelector('script[data-domain="albertou.redboook.cn"]');
  const qa = new URLSearchParams(location.search).get('analytics_test') === '1';
  const surfaces = new Set(['home', 'radar', 'daily', 'weekly', 'daily_issue', 'weekly_issue', 'board',
    'job_tools', 'interview', 'offer', 'hero', 'social', 'services', 'guide', 'guide_example', 'directory',
    'jd_result', 'jd_example', 'offer_result', 'task_result', 'nav', 'drawer', 'dock', 'footer', 'body',
    'advice', 'receipt', 'welfare', 'banner', 'pipeline', 'other']);
  function surface(el) {
    const key = el?.closest('[data-surface]')?.dataset.surface;
    if (surfaces.has(key)) return key;
    for (const [selector, value] of [['#mobile-drawer','drawer'],['.nav-island','nav'],['.mobile-dock','dock'],
      ['footer','footer'],['.receipt-card','receipt'],['.social-matrix','social'],['#welfare','welfare'],
      ['#services','services'],['.hero','hero'],['.cta-banner','banner'],['#pipe-detail-link','pipeline']]) {
      if (el?.closest(selector)) return value;
    }
    return 'body';
  }
  const repos = new Set(['ouba-classmate','jd-resume-match','job-search','sherlock-company','ai-interviewer',
    'mbai','mystery-skill','travel-art-album-skill','postapp','Attention','codex-gif-video','storyboard-scavenger']);
  function describe(el) {
    if (!el) return;
    const place = surface(el);
    const info = (target,action) => ({surface:place,target,action});
    if (el.matches('[data-action="official"],[data-modal="gzh"]')) return info('official','open');
    if (el.matches('[data-modal="contact"]')) return info('wechat','open');
    if (el.matches('[data-copy-wechat],[data-copy="AI_Albertou"],[data-advice-copy]')) return info('wechat','copy');
    if (!el.matches('a[href]')) return;
    let dest;
    try { dest = new URL(el.href); } catch (_) { return; }
    if (dest.origin === 'https://albertou.redboook.cn' && !consult && dest.pathname === '/' && dest.hash === '#wechat-advice') return info('wechat','handoff');
    if (dest.origin !== 'https://github.com') return;
    const slug = /^\/ouxxyy\/([\w-]+)\/?$/.exec(dest.pathname)?.[1];
    if (repos.has(slug)) return info(slug, el.dataset.action === 'star' ? 'star' : 'repo');
  }
  const pending = [];
  const send = (name, data) => {
    try {
      if (navigator.doNotTrack === '1') return;
      const sdk = consult ? window.oubaAnalytics : window.umami;
      if (!sdk && document.readyState !== 'complete' && pending.length < 30) {
        pending.push([name, data]); return;
      }
      sdk?.track(name, {schema_version:1, ...data})?.catch?.(() => {});
    } catch (_) { /* Never lose the navigation or the clipboard operation. */ }
  };
  document.addEventListener('DOMContentLoaded', () => {
    for (const [name, data] of pending.splice(0)) if (consult ? window.oubaAnalytics : window.umami) send(name, data);
  }, {once:true});
  // Preserve legacy placement values. The opening control also identifies later modal actions.
  window.oubaPathFields = (el, target) => ({surface:surface(el), target});
  if (qa && !consult) {
    for (const a of document.querySelectorAll('a[href]')) {
      if (a.getAttribute('href').startsWith('#')) continue;
      try {
        const u = new URL(a.href);
        if (u.origin === location.origin || ['https://oubacareer.com','https://albertou.redboook.cn'].includes(u.origin)) {
          u.searchParams.set('analytics_test', '1'); a.href = u.href;
        }
      } catch (_) {}
    }
  }
  const actionSelector = 'a[href],[data-action="official"],[data-modal="gzh"],[data-modal="contact"],[data-copy-wechat],[data-copy="AI_Albertou"],[data-advice-copy]';
  const buttons = document.querySelectorAll(actionSelector);
  document.addEventListener('click', e => {
    const el = e.target.closest?.(actionSelector);
    const info = describe(el);
    if (!info) return;
    if (el.dataset.modal === 'contact' || el.dataset.modal === 'gzh') {
      const modal = document.getElementById('modal-' + el.dataset.modal);
      if (modal) modal.dataset.surface = info.surface;
    }
    if (info.action === 'repo') send('repo_visit', info);
    if (info.action === 'star') send('star_intent', info);
    if (info.action === 'handoff') send('consult_handoff', info);
  }, true);
  // Native details also work with keyboard and with no analytics script.
  for (const box of document.querySelectorAll('.cp-account')) {
    box.addEventListener('toggle', () => {
      if (box.open) send('official_account_opened', {surface:surface(box), target:'official', placement:'inline'});
    });
  }
  for (const btn of document.querySelectorAll('[data-account-copy],[data-advice-copy]')) {
    btn.addEventListener('click', async () => {
      const official = btn.hasAttribute('data-account-copy');
      const text = official ? '欧八同学' : 'AI_Albertou';
      const label = btn.closest('[lang]')?.lang === 'en';
      const fields = {surface:surface(btn), target:official ? 'official' : 'wechat', placement:'inline'};
      const status = btn.nextElementSibling;
      let ok = false;
      try { await navigator.clipboard.writeText(text); ok = true; } catch (_) {
        const area = document.createElement('textarea');
        try {
          area.style.cssText = 'position:fixed;top:0;opacity:0'; area.value = text;
          area.readOnly = true; document.body.append(area); area.select(); ok = document.execCommand('copy') === true;
        } catch (_) {} finally { area.remove(); btn.focus({preventScroll:true}); }
      }
      status.textContent = ok ? (label ? 'Copied. Search in WeChat.' : official ? '已复制，在微信里搜公众号。' : '已复制，在微信「添加朋友」里粘贴。')
        : (label ? 'Select and copy manually: ' : '复制受限，请长按复制 ') + text;
      send(official ? (ok ? 'official_account_copied' : 'official_copy_failed') : (ok ? 'wechat_copied' : 'wechat_copy_failed'), fields);
    });
  }
  // One exposure per page, location and intent. Never infer visibility from a click alone.
  if (!window.IntersectionObserver) return;
  const seen = new Set(), inView = new Set(), timers = new Map();
  function measure(el) {
    clearTimeout(timers.get(el)); timers.delete(el);
    if (!inView.has(el) || document.hidden) return;
    const qr = el.matches('[data-official-qr]');
    const landed = el.id === 'wechat-advice';
    if (qr && (!el.complete || !el.naturalWidth)) return;
    const info = qr ? {surface:surface(el),target:'official',action:'qr'} : landed ? {surface:'advice',target:'wechat',action:'land'} : describe(el);
    if (!info || (landed && location.hash !== '#wechat-advice')) return;
    const key = JSON.stringify(info);
    if (seen.has(key)) return;
    timers.set(el, setTimeout(() => {
      timers.delete(el);
      if (!inView.has(el) || document.hidden || seen.has(key) || !el.isConnected || el.closest('[hidden],[aria-hidden="true"]')) return;
      if (!landed && !qr && JSON.stringify(describe(el)) !== key) return;
      if (qr && (!el.complete || !el.naturalWidth || el.closest('details:not([open])') || surface(el) !== info.surface)) return;
      if (landed && location.hash !== '#wechat-advice') return;
      const rect = el.getBoundingClientRect(), style = getComputedStyle(el);
      const width = Math.min(innerWidth,rect.right) - Math.max(0,rect.left);
      const height = Math.min(innerHeight,rect.bottom) - Math.max(0,rect.top);
      if (width <= 0 || height <= 0 || width * height < rect.width * rect.height * .5 || style.visibility !== 'visible' || Number(style.opacity || '1') === 0) return;
      if (document.elementFromPoint) {
        const atCenter = document.elementFromPoint(rect.left + rect.width/2, rect.top + rect.height/2);
        if (!atCenter || !el.contains(atCenter)) return;
      }
      seen.add(key);
      send(qr ? 'official_qr_viewed' : landed ? 'contact_landed' : 'action_viewed', info);
    }, 750));
  }
  const view = new IntersectionObserver(entries => {
    for (const entry of entries) {
      const el = entry.target;
      if (entry.isIntersecting && entry.intersectionRatio >= .5) inView.add(el); else inView.delete(el);
      measure(el);
    }
  }, {threshold:[0,.5]});
  for (const el of buttons) if (describe(el)) view.observe(el);
  const updated = new MutationObserver(records => {
    for (const {target} of records) {
      for (const el of target.querySelectorAll(actionSelector)) if (describe(el)) {
        view.observe(el); measure(el);
      }
      if (target.matches(actionSelector)) measure(target);
    }
  });
  for (const el of document.querySelectorAll('.career-paths,#pipe-detail-link,#re-output')) {
    updated.observe(el, {attributes:true, attributeFilter:['data-surface','href','hidden'], childList:el.id === 're-output'});
  }
  for (const el of document.querySelectorAll('[data-official-qr],#wechat-advice')) {
    view.observe(el); el.addEventListener('load', () => measure(el));
  }
  document.addEventListener('visibilitychange', () => inView.forEach(measure));
  window.addEventListener('hashchange', () => inView.forEach(measure));
})();
