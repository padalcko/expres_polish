(() => {
  const carousel = document.getElementById('home-teacher-list');
  const controls = carousel.closest('section').querySelector('.home-nav-controls');
  const previous = controls.querySelector('[data-home-scroll="previous"]');
  const next = controls.querySelector('[data-home-scroll="next"]');

  function updateControls() {
    const limit = carousel.scrollWidth - carousel.clientWidth;
    controls.hidden = limit <= 1;
    previous.disabled = carousel.scrollLeft <= 1;
    next.disabled = carousel.scrollLeft >= limit - 1;
  }

  function scrollCard(direction) {
    const [first, second] = carousel.children;
    const step = second.offsetLeft - first.offsetLeft;
    carousel.scrollBy({ left: direction * step });
  }

  previous.addEventListener('click', () => scrollCard(-1));
  next.addEventListener('click', () => scrollCard(1));
  carousel.addEventListener('scroll', updateControls, { passive: true });
  new ResizeObserver(updateControls).observe(carousel);
  updateControls();

  for (const section of document.querySelectorAll('[data-home-navigation]')) {
    section.addEventListener('click', event => {
      const link = event.target.closest('a[data-home-item], a[data-home-hub]');
      if (!link || typeof pushAnalyticsEvent !== 'function') return;
      pushAnalyticsEvent('homepage_navigation_click', {
        source: 'homepage',
        section: section.dataset.homeNavigation,
        content_id: link.dataset.homeItem ?? 'all',
        link_url: link.href,
      });
    });
  }
})();
