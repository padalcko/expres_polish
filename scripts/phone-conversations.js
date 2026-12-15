import { quizData } from './phone-conversations-data.js';
import { mountQuiz } from './quiz-engine.js';
const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="polish-phone-conversations"]').forEach(root => mountQuiz(root, quizData, lang));
