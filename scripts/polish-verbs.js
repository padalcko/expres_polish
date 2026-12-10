import { quizData } from './polish-verbs-data.js';
import { mountQuiz } from './quiz-engine.js';

const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="polish-verbs"]').forEach(root => mountQuiz(root, quizData, lang));
