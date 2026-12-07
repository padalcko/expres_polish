import { quizData } from './job-interview-data.js';
import { mountQuiz } from './quiz-engine.js';

const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
document.querySelectorAll('[data-quiz="job-interview"]').forEach(root => mountQuiz(root, quizData, lang));
