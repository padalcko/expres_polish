import { quizData } from './pharmacy-polish-data.js';
import { mountQuiz } from './quiz-engine.js';
const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="pharmacy-polish"]').forEach(root => mountQuiz(root, quizData, lang));
