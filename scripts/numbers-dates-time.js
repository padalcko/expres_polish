import { quizData } from './numbers-dates-time-data.js';
import { mountQuiz } from './quiz-engine.js';

document.querySelectorAll('[data-quiz="numbers-dates-time"]').forEach(root => mountQuiz(root, quizData, document.documentElement.lang));
