import { quizData } from './car-service-polish-data.js';
import { mountQuiz } from './quiz-engine.js';
const lang=document.documentElement.lang==='ru'?'ru':'uk';
document.querySelectorAll('[data-quiz=\"car-service-polish\"]').forEach(root=>mountQuiz(root,quizData,lang));
