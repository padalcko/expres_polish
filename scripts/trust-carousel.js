(() => {
  'use strict';
  const root = document.querySelector('[data-trust-carousel]');
  if (!root) return;
  const viewport = root.querySelector('.trust-carousel__viewport');
  const list = root.querySelector('.trust-carousel__list');
  const items = Array.from(list.children);
  const controls = root.querySelector('.trust-carousel__controls');
  const dots = root.querySelector('.trust-carousel__dots');
  const prev = root.querySelector('.trust-carousel__arrow--prev');
  const next = root.querySelector('.trust-carousel__arrow--next');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let page = 0, count = 0, columns = 0, scrollTimer;
  // Use only prepared local assets. A missing file leaves a readable brand name.
  for (const item of items) {
    const name = item.querySelector('.trust-brand__name');
    const img = new Image();
    img.className = 'trust-brand__logo';
    img.alt = name.textContent;
    img.decoding = 'async';
    img.addEventListener('load', () => { (item.querySelector('.trust-brand__link') || item).append(img); name.hidden = true; }, {once: true});
    img.src = item.dataset.logo;
  }
  function update() {
    Array.from(dots.children).forEach((dot, i) => dot.setAttribute('aria-current', String(i === page)));
  }
  function go(i, instant = false) {
    page = (i + count) % count;
    viewport.scrollTo({left: page * viewport.clientWidth, behavior: instant || motion.matches ? 'instant' : 'smooth'});
    update();
  }
  function rebuild() {
    const nextColumns = Number(getComputedStyle(root).getPropertyValue('--trust-columns')) || 2;
    if (nextColumns === columns) { go(page, true); return; }
    const first = page * (columns || nextColumns);
    columns = nextColumns;
    count = Math.ceil(items.length / columns);
    page = Math.min(count - 1, Math.floor(first / columns));
    list.replaceChildren(); dots.replaceChildren();
    for (let i = 0; i < count; i++) {
      const group = document.createElement('li');
      group.className = 'trust-carousel__page';
      group.setAttribute('role', 'presentation');
      const inner = document.createElement('ul');
      inner.className = 'trust-carousel__page-items';
      inner.append(...items.slice(i * columns, (i + 1) * columns));
      group.append(inner); list.append(group);
      const dot = document.createElement('button');
      dot.type = 'button'; dot.className = 'trust-carousel__dot';
      dot.setAttribute('aria-label', `${root.dataset.pageLabel} ${i + 1}`);
      dot.addEventListener('click', () => go(i));
      dots.append(dot);
    }
    const hideNavigation = count < 2;
    controls.hidden = hideNavigation;
    prev.hidden = hideNavigation;
    next.hidden = hideNavigation;
    root.dataset.enhanced = '';
    go(page, true);
  }
  prev.addEventListener('click', () => go(page - 1));
  next.addEventListener('click', () => go(page + 1));
  viewport.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault(); go(page + (event.key === 'ArrowRight' ? 1 : -1));
  });
  viewport.addEventListener('scroll', () => {
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => {
      const next = Math.max(0, Math.min(count - 1, Math.round(viewport.scrollLeft / (viewport.clientWidth || 1))));
      if (next !== page) { page = next; update(); }
    }, 130);
  }, {passive: true});
  rebuild();
  if ('ResizeObserver' in window) new ResizeObserver(rebuild).observe(viewport);
  else window.addEventListener('resize', rebuild);
})();
