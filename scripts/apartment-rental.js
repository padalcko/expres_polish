import { quizData } from './apartment-rental-data.js';
import { mountQuiz } from './quiz-engine.js';

const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="apartment-rental"]').forEach(root => mountQuiz(root, quizData, lang));
