import { quizData } from './banking-polish-data.js';
import { mountQuiz } from './quiz-engine.js';
const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="banking-polish"]').forEach(root => mountQuiz(root, quizData, lang));
