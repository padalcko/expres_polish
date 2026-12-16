const controls = document.querySelector('[data-blog-filter-ui]');

if (controls) {
  const cards = Array.from(document.querySelectorAll('[data-blog-card]'));
  const filters = Array.from(controls.querySelectorAll('[data-blog-filter]'));
  const results = controls.querySelector('[data-blog-results]');
  const reset = controls.querySelector('[data-blog-reset]');
  const empty = controls.querySelector('[data-blog-empty]');
  const resetAll = controls.querySelector('[data-blog-reset-all]');
  const language = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
  const total = cards.length;
  const totalWithQuiz = cards.filter(card => card.dataset.hasQuiz === 'true').length;
  const counts = new Map();
  const quizCounts = new Map();

  for (const card of cards) {
    const category = card.dataset.category;
    counts.set(category, (counts.get(category) || 0) + 1);
    if (card.dataset.hasQuiz === 'true') {
      quizCounts.set(category, (quizCounts.get(category) || 0) + 1);
    }
  }

  let category = 'all';
  let withQuiz = false;

  function updateCounts() {
    for (const button of filters) {
      const filter = button.dataset.blogFilter;
      const count = button.querySelector('[data-filter-count]');
      if (!count) continue;

      if (filter === 'all') {
        count.textContent = withQuiz ? totalWithQuiz : total;
      } else if (filter === 'with-quiz') {
        count.textContent = category === 'all' ? totalWithQuiz : (quizCounts.get(category) || 0);
      } else {
        count.textContent = withQuiz ? (quizCounts.get(filter) || 0) : (counts.get(filter) || 0);
      }
    }
  }

  function applyFilters() {
    let visible = 0;
    for (const card of cards) {
      const matchesCategory = category === 'all' || card.dataset.category === category;
      const matchesQuiz = !withQuiz || card.dataset.hasQuiz === 'true';
      card.hidden = !(matchesCategory && matchesQuiz);
      if (!card.hidden) visible += 1;
    }

    for (const button of filters) {
      const filter = button.dataset.blogFilter;
      const active = filter === 'with-quiz' ? withQuiz : filter === category;
      button.setAttribute('aria-pressed', String(active));
      button.classList.toggle('is-active', active);
    }

    results.textContent = language === 'ru'
      ? `Показано ${visible} из ${total} статей`
      : `Показано ${visible} із ${total} статей`;
    reset.hidden = category === 'all' && !withQuiz;
    empty.hidden = visible !== 0;
    updateCounts();
  }

  for (const button of filters) {
    button.addEventListener('click', () => {
      const filter = button.dataset.blogFilter;
      if (filter === 'all') category = 'all';
      else if (filter === 'with-quiz') withQuiz = !withQuiz;
      else category = filter;
      applyFilters();
    });
  }

  reset.addEventListener('click', () => {
    category = 'all';
    withQuiz = false;
    applyFilters();
  });
  resetAll.addEventListener('click', () => {
    category = 'all';
    withQuiz = false;
    applyFilters();
  });

  applyFilters();
  controls.hidden = false;
}
