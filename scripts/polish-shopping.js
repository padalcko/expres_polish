import { quizData } from './polish-shopping-data.js';
import { mountQuiz } from './quiz-engine.js';

const root = document.querySelector('[data-quiz="polish-shopping"]');
if (root) mountQuiz(root, quizData);
