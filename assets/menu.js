// The board's menu for the static pages (landing pages, About, all roles, role pages): the same violet button,
// sliding panel with its curved edge, focus kept inside while open, Escape or the shade to close.
(() => {
  const $ = id => document.getElementById(id);
  const menu = $('menu'), shut = $('burger');
  if (!menu || !shut) return;
  const panel = menu.querySelector('.mpanel'), still = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
  const EASE = 'cubic-bezier(.76,0,.24,1)';
  let navOpen = false, navTimer = 0, curveAnim = 0, touchedAt = 0;
  const anim = (el, frames, ms, delay = 0) => el.animate(frames, {duration: still() ? Math.min(ms, 200) : ms, delay: still() ? 0 : delay, easing: EASE, fill: 'both'});
  const slide = () => still() ? 'translateX(0px)' : `translateX(${panel.offsetWidth + 100}px)`;
  const curve = (from, to, ms) => {
    cancelAnimationFrame(curveAnim);
    const H = innerHeight, path = $('mcurve'), t0 = performance.now();
    path.parentNode.setAttribute('viewBox', `0 0 100 ${H}`);
    const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    const step = now => {
      const k = still() ? 1 : Math.min(1, (now - t0) / ms), c = from + (to - from) * ease(k);
      path.setAttribute('d', `M100 0 L100 ${H} Q${c} ${H / 2} 100 0`);
      if (k < 1) curveAnim = requestAnimationFrame(step);
    };
    curveAnim = requestAnimationFrame(step);
  };
  const noScroll = e => { if (navOpen && !(e.target.closest('.mbody') && $('mbody').scrollHeight > $('mbody').clientHeight)) e.preventDefault(); };
  menu.addEventListener('touchmove', noScroll, {passive: false});
  menu.addEventListener('wheel', noScroll, {passive: false});
  addEventListener('keydown', e => {
    if (!navOpen || e.key !== 'Tab') return;
    const items = [shut, ...menu.querySelectorAll('a')], i = items.indexOf(document.activeElement);
    if (i === -1 || (e.shiftKey ? i === 0 : i === items.length - 1)) { e.preventDefault(); items[e.shiftKey ? items.length - 1 : 0].focus(); }
  });
  const openNav = () => {
    if (navOpen) return; navOpen = true; clearTimeout(navTimer);
    shut.classList.add('pinned', 'is-x'); menu.hidden = false;
    anim($('mshade'), [{opacity: 0}, {opacity: 1}], 600);
    anim(panel, [{transform: slide(), opacity: still() ? 0 : 1}, {transform: 'translateX(0px)', opacity: 1}], 800);
    if (!still()) curve(-100, 100, 1000);
    menu.querySelectorAll('.mlist a').forEach((a, i) => anim(a, [{transform: 'translateX(80px)', opacity: 0}, {transform: 'translateX(0px)', opacity: 1}], 800, 100 + i * 50));
    anim($('mfoot'), [{opacity: 0}, {opacity: 1}], 600, 350);
    shut.setAttribute('aria-expanded', 'true'); shut.setAttribute('aria-label', 'Close menu');
    panel.focus({preventScroll: true});
  };
  const closeNav = () => {
    if (!navOpen) return; navOpen = false;
    shut.classList.remove('is-x');
    anim($('mshade'), [{opacity: 1}, {opacity: 0}], 700);
    anim(panel, [{transform: 'translateX(0px)', opacity: 1}, {transform: slide(), opacity: still() ? 0 : 1}], 800);
    if (!still()) curve(100, -100, 800);
    [...menu.querySelectorAll('.mlist a')].forEach((a, i) => anim(a, [{transform: 'translateX(0px)', opacity: 1}, {transform: 'translateX(80px)', opacity: 0}], 600, i * 40));
    anim($('mfoot'), [{opacity: 1}, {opacity: 0}], 300);
    navTimer = setTimeout(() => {
      menu.hidden = true; shut.classList.remove('pinned');
      shut.setAttribute('aria-expanded', 'false'); shut.setAttribute('aria-label', 'Open menu'); shut.focus({preventScroll: true});
    }, still() ? 200 : 800);
  };
  const toggleNav = () => navOpen ? closeNav() : openNav();
  shut.addEventListener('pointerup', e => { if (e.pointerType === 'touch' || e.pointerType === 'pen') { touchedAt = Date.now(); toggleNav(); } });
  shut.addEventListener('click', () => { if (Date.now() - touchedAt > 700) toggleNav(); });
  $('mshade').addEventListener('click', closeNav);
  addEventListener('keydown', e => { if (e.key === 'Escape' && navOpen) closeNav(); });
})();
