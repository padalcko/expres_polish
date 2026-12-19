import { quizData } from './postal-services-polish-data.js';
import { mountQuiz } from './quiz-engine.js';
const lang=document.documentElement.lang==='ru'?'ru':'uk';
document.querySelectorAll('[data-quiz=\"postal-services-polish\"]').forEach(root=>mountQuiz(root,quizData,lang));
