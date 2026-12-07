import { mountQuiz } from './quiz-engine.js';

const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
for (const disclosure of document.querySelectorAll('[data-topic-module]')) {
  let loading = false;
  const target = disclosure.querySelector('[data-topic-quiz]');
  disclosure.addEventListener('toggle', async () => {
    if (!disclosure.open || loading) return;
    loading = true;
    target.setAttribute('aria-busy', 'true');
    try {
      const { quizData } = await import(disclosure.dataset.topicModule);
      mountQuiz(target, quizData, lang);
    } catch {
      target.textContent = disclosure.dataset.error;
      loading = false;
    } finally {
      target.removeAttribute('aria-busy');
    }
  });
}
