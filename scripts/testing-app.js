import { calculateResult, canResume, createSession, selectQuestions, trainingStats } from './testing-model.js';

const root = document.querySelector('[data-testing-app]');
const config = JSON.parse(document.querySelector('#testing-config').textContent);
const lang = document.documentElement.lang === 'ru' ? 'ru' : 'uk';
const labels = {
  uk: {
    learn: 'Режим навчання', exam: 'Режим іспиту', placement: 'Визначення рівня',
    chooseMode: 'Оберіть режим тестування',
    learnDescription: 'Без обмеження часу. Пояснення після кожної відповіді.',
    examDescription: 'Обмежений час. Результати та пояснення після завершення тесту.',
    free: 'Безкоштовно та без реєстрації.',
    minutes: 'хвилин',
    resume: 'Продовжити тест', reset: 'Почати спочатку', level: 'Рівень', mixed: 'Змішаний рівень',
    back: 'Назад', next: 'Далі', check: 'Перевірити', finish: 'Завершити тест', cancel: 'Вийти з тесту',
    confirmNext: 'Підтвердити й далі', confirmLast: 'Підтвердити й завершити',
    confirmCancel: 'Вийти з тесту й видалити поточний прогрес?', confirmFinish: 'Завершити тест із пропущеними завданнями?',
    skipped: 'Пропущено', answered: 'Дано відповідей', choose: 'Оберіть відповідь.', correct: 'Правильно',
    wrong: 'Неправильно', errors: 'Помилки', solution: 'Правильна відповідь', yourAnswer: 'Ваша відповідь',
    timer: 'Залишилось', timerNote: minutes => `Таймер — ${minutes} хвилин. Повний державний іспит має іншу тривалість.`,
    question: 'Завдання', navigation: 'Навігація за завданнями', result: 'Результат', time: 'Час',
    review: 'Переглянути помилки', retry: 'Пройти тест ще раз', share: 'Поділитися результатом', other: 'Обрати інший тест',
    copied: 'Результат скопійовано.', copy: 'Скопіюйте текст і посилання', estimated: 'Орієнтовний рівень',
    beginner: 'Почніть навчання з базового рівня.', unavailable: 'Тест не завантажився. Спробуйте ще раз.',
    stats: 'Ваші тренування', completed: 'Завершено', best: 'Рекорд', average: 'Середній результат',
    streak: 'Днів поспіль', history: 'Останні проходження',
    categories: {reading: 'Читання', grammar: 'Граматика', vocabulary: 'Лексика', communication: 'Комунікація'},
    guidance: ['Рекомендовано повторити матеріал.', 'Необхідне додаткове тренування.',
      'Хороший результат.', 'Високий результат.'],
  },
  ru: {
    learn: 'Режим обучения', exam: 'Режим экзамена', placement: 'Определение уровня',
    chooseMode: 'Выберите режим тестирования',
    learnDescription: 'Без ограничения времени. Объяснения после каждого ответа.',
    examDescription: 'Ограниченное время. Результаты и объяснения после завершения теста.',
    free: 'Бесплатно и без регистрации.',
    minutes: 'минут',
    resume: 'Продолжить тест', reset: 'Начать заново', level: 'Уровень', mixed: 'Смешанный уровень',
    back: 'Назад', next: 'Далее', check: 'Проверить', finish: 'Завершить тест', cancel: 'Выйти из теста',
    confirmNext: 'Подтвердить и продолжить', confirmLast: 'Подтвердить и завершить',
    confirmCancel: 'Выйти из теста и удалить текущий прогресс?', confirmFinish: 'Завершить тест с пропущенными заданиями?',
    skipped: 'Пропущено', answered: 'Дано ответов', choose: 'Выберите ответ.', correct: 'Правильно',
    wrong: 'Неправильно', errors: 'Ошибки', solution: 'Правильный ответ', yourAnswer: 'Ваш ответ',
    timer: 'Осталось', timerNote: minutes => `Таймер — ${minutes} минут. Полный государственный экзамен имеет другую продолжительность.`,
    question: 'Задание', navigation: 'Навигация по заданиям', result: 'Результат', time: 'Время',
    review: 'Посмотреть ошибки', retry: 'Пройти тест ещё раз', share: 'Поделиться результатом', other: 'Выбрать другой тест',
    copied: 'Результат скопирован.', copy: 'Скопируйте текст и ссылку', estimated: 'Примерный уровень',
    beginner: 'Начните обучение с базового уровня.', unavailable: 'Тест не загрузился. Попробуйте ещё раз.',
    stats: 'Ваши тренировки', completed: 'Завершено', best: 'Рекорд', average: 'Средний результат',
    streak: 'Дней подряд', history: 'Последние прохождения',
    categories: {reading: 'Чтение', grammar: 'Грамматика', vocabulary: 'Лексика', communication: 'Коммуникация'},
    guidance: ['Рекомендуется повторить материал.', 'Необходима дополнительная тренировка.',
      'Хороший результат.', 'Высокий результат.'],
  },
}[lang];

const prefix = 'expres-testing:' + config.id;
const historyKey = prefix + ':history';
const quick = config.type === 'quick';
const practice = config.type === 'practice';
const timedMode = 'exam';
const loaded = new Map();
let bank = new Map();
let session = null;
let timer = null;
let running = false;
let finishing = false;
let loading = false;
root.classList.add('testing-app', 'learning-widget');

function read(key) {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}

function write(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* Storage is optional. */ }
}

function history() {
  const saved = read(historyKey);
  return Array.isArray(saved) ? saved.filter(entry =>
    Number.isFinite(entry?.ended) && Number.isFinite(entry.percent) && typeof entry.attempt === 'string') : [];
}

function analytics(event, attempt, fields = {}) {
  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push({
    event,
    test_id: config.id,
    test_type: config.type,
    test_level: attempt?.level || config.level,
    ...(attempt ? { test_mode: attempt.mode } : {}),
    interface_language: lang,
    question_count: config.count,
    ...fields,
  });
}

function el(tag, text = '', className = '') {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function polish(tag, text) {
  const element = el(tag, text);
  element.lang = 'pl';
  return element;
}

function button(label, run, primary = false) {
  const element = el('button', label, 'btn ' + (primary ? 'btn--primary' : 'btn--ghost'));
  element.type = 'button';
  element.addEventListener('click', run);
  return element;
}

function actions(...items) {
  const element = el('div', '', 'testing-actions');
  element.append(...items);
  return element;
}

function draw(heading, ...children) {
  const focused = root.contains(document.activeElement);
  const title = el('h2', heading);
  title.tabIndex = -1;
  root.replaceChildren(title, ...children);
  if (focused) title.focus();
}

function clock(seconds) {
  const mins = Math.floor(seconds / 60);
  return `${mins}:${String(seconds % 60).padStart(2, '0')}`;
}

function progress(value, max, label) {
  const bar = el('progress');
  bar.value = value;
  bar.max = max;
  bar.setAttribute('aria-label', label);
  return bar;
}

async function loadBank(level) {
  const levels = quick && level !== 'mixed' ? [level] : practice
    ? [config.level] : Object.keys(config.banks);
  const groups = await Promise.all(levels.map(async band => {
    if (!loaded.has(band)) {
      const response = await fetch(config.banks[band]);
      if (!response.ok) throw new Error('Testing bank unavailable');
      loaded.set(band, await response.json());
    }
    return loaded.get(band);
  }));
  return new Map(groups.flat().map(question => [question.id, question]));
}

function setRunning(value) {
  running = value;
  document.body.classList.toggle('is-testing', value);
  clearInterval(timer);
  timer = null;
}

function showStats() {
  const stats = trainingStats(history());
  const box = el('section');
  box.append(el('h3',labels.stats), el('p',
    `${labels.completed}: ${stats.count} · ${labels.best}: ${stats.best}% · ${labels.average}: ${stats.average}% · ${labels.streak}: ${stats.streak}`));
  if (stats.latest.length) {
    const list = el('ol');
    const dates = new Intl.DateTimeFormat(lang === 'uk' ? 'uk-UA' : 'ru-RU');
    for (const attempt of stats.latest) list.append(el('li', `${dates.format(attempt.ended)} · ${attempt.percent}%`));
    const details = el('details');
    details.append(el('summary', labels.history), list);
    box.append(details);
  }
  return box;
}

function launchChoices(name, heading, options, selected, disabled) {
  const choices = el('fieldset', '', 'testing-launch-options');
  choices.disabled = disabled;
  const list = el('div', '', `testing-launch-choices testing-launch-${name}s`);
  for (const [value, title, description] of options) {
    const choice = el('label', '', 'testing-launch-choice');
    const input = el('input');
    input.type = 'radio';
    input.name = name;
    input.value = value;
    input.checked = value === selected;
    const text = el('strong', title);
    text.id = `testing-launch-${value}-title`;
    input.setAttribute('aria-labelledby', text.id);
    choice.append(input, text);
    if (description) {
      const details = el('span', description, 'testing-launch-description');
      details.id = `testing-launch-${value}-description`;
      input.setAttribute('aria-describedby', details.id);
      const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      icon.setAttribute('viewBox', '0 0 24 24');
      icon.setAttribute('aria-hidden', 'true');
      icon.innerHTML = '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>';
      choice.append(icon, details);
    }
    list.append(choice);
  }
  choices.append(el('legend', heading), list);
  return choices;
}

function showSetup(error = '') {
  setRunning(false);
  const saved = read(prefix);
  const resumable = Boolean(saved && !saved.ended && saved.version === config.version);
  const panel = el('div', '', 'testing-launch');
  const metadata = el('ul', '', 'testing-launch-meta');
  const [count, duration] = config.duration.split(' · ');
  const fullDuration = duration.replace(/\s(?:хв|мин)$/, ` ${labels.minutes}`);
  for (const value of [config.level, count, fullDuration]) {
    metadata.append(el('li', value));
  }
  panel.append(metadata);
  const levels = quick ? launchChoices('level', labels.level,
    [['mixed', labels.mixed], ...config.levels.map(level => [level, level])],
    resumable ? saved.level : 'mixed', resumable) : null;
  if (levels) panel.append(levels);
  const modes = practice ? launchChoices('mode', labels.chooseMode, [
    ['learn', labels.learn, labels.learnDescription],
    ['exam', labels.exam, labels.examDescription],
  ], resumable ? saved.mode : 'learn', resumable) : null;
  if (modes) {
    const note = el('p', labels.timerNote(config.timer), 'testing-launch-note');
    const exam = modes.querySelector('input[value="exam"]');
    const updateNote = () => { note.hidden = !exam.checked; };
    modes.addEventListener('change', updateNote);
    updateNote();
    panel.append(modes, note);
  }
  const controls = el('div', '', 'testing-launch-controls');
  if (resumable) {
    controls.append(button(labels.resume, () => launch(saved.level, saved.mode, saved), true),
      button(labels.reset, () => {
        if (!window.confirm(labels.confirmCancel)) return;
        analytics('test_abandon', saved, {answered_count: Object.keys(saved.answers || {}).length});
        write(prefix, null);
        showSetup();
      }));
  } else {
    controls.append(button(config.startLabel, () => launch(
      levels ? levels.querySelector('input:checked').value : config.level,
      modes ? modes.querySelector('input:checked').value : quick ? 'learn' : 'placement'), true));
  }
  controls.append(el('p', labels.free, 'testing-launch-free'));
  panel.append(controls);
  if (error) {
    const status = el('p', error, 'testing-launch-note');
    status.setAttribute('role', 'status');
    panel.append(status);
  }
  if (quick) panel.append(showStats());
  draw(config.title, panel);
}

async function launch(level, mode, saved, retry = false) {
  if (loading) return;
  loading = true;
  root.setAttribute('aria-busy','true');
  try {
    bank = await loadBank(level);
    if (saved && !canResume(config, saved, bank)) {
      write(prefix, null);
      showSetup(labels.unavailable);
      return;
    }
    if (saved) {
      session = saved;
    } else {
      const previous = quick ? session || read(prefix) : null;
      const previousOrder = previous?.version === config.version ? previous.order : [];
      const questions = selectQuestions(config, [...bank.values()], level, Math.random, previousOrder);
      session = createSession(config, questions, mode, level);
    }
    write(prefix, session);
    if (!saved) {
      if (retry) analytics('test_retry', session);
      analytics('test_start', session);
    }
    setRunning(true);
    showQuestion();
    if (session.deadline && running) timer = setInterval(updateTimer, 1000);
  } catch {
    showSetup(labels.unavailable);
  } finally {
    loading = false;
    root.removeAttribute('aria-busy');
  }
}

function updateTimer() {
  if (!running || !session.deadline) return;
  const seconds = Math.max(0, Math.ceil((session.deadline - Date.now()) / 1000));
  const display = root.querySelector('[data-test-timer]');
  if (display) display.textContent = `${labels.timer}: ${clock(seconds)}`;
  if (!seconds) finish(true);
}

function optionText(question, id) {
  return question.options.find(option => option.id === id)?.text || '';
}

function move(index) {
  if (session.deadline && Date.now() >= session.deadline) {
    finish(true);
    return;
  }
  session.index = index;
  write(prefix, session);
  showQuestion();
}

function showQuestion() {
  const entry = session.order[session.index];
  const q = bank.get(entry.id);
  const learn = session.mode === 'learn';
  const checked = learn && session.checked.includes(q.id);
  const answeredCount = Object.keys(session.answers).length;
  const title = `${config.title} · ${labels.question} ${session.index + 1}/${config.count}`;
  const header = el('p', `${labels.level}: ${q.level} · ${labels[session.mode]}`);
  const clockNode = el('p');
  if (session.deadline) {
    clockNode.dataset.testTimer = '';
    clockNode.setAttribute('role','timer');
  }
  const fieldset = el('fieldset');
  fieldset.append(polish('legend', q.question));
  for (const id of entry.options) {
    const choice = el('label', '', 'learning-option');
    const input = el('input');
    input.type = 'radio';
    input.name = q.id;
    input.value = id;
    input.checked = session.answers[q.id] === id;
    input.disabled = checked;
    choice.append(input, polish('span',optionText(q,id)));
    if (checked && (input.checked || id === q.correctAnswerId)) {
      const correct = id === q.correctAnswerId;
      choice.dataset.outcome = correct ? 'correct' : 'wrong';
      choice.append(el('strong', correct ? `✓ ${labels.correct}` : `✕ ${labels.wrong}`));
    }
    input.addEventListener('change', () => {
      if (session.deadline && Date.now() >= session.deadline) {
        finish(true);
        return;
      }
      session.answers[q.id] = id;
      write(prefix, session);
      bar.value = Object.keys(session.answers).length;
      const numberButton = nav?.children[session.index];
      if (numberButton) labelNumber(numberButton, entry, session.index);
      if (session.mode === timedMode) primary.textContent = last ? labels.confirmLast : labels.confirmNext;
      feedback.textContent = '';
    });
    fieldset.append(choice);
  }
  const feedback = el('p', checked ? q.explanation[lang] : '');
  feedback.setAttribute('role','status');
  const previous = button(labels.back, () => move(session.index-1));
  previous.disabled = !session.index;
  const last = session.index === config.count - 1;
  const actionLabel = session.mode === 'placement' || (session.mode === timedMode && session.answers[q.id])
    ? last ? labels.confirmLast : labels.confirmNext
    : last ? labels.finish : labels.next;
  const primary = learn && !checked ? button(labels.check, () => {
    if (!session.answers[q.id]) { feedback.textContent = labels.choose; return; }
    session.checked.push(q.id);
    write(prefix, session);
    showQuestion();
    const message = root.querySelector('[role="status"]');
    message.tabIndex = -1;
    message.focus();
  }, true) : button(actionLabel, () => {
    if (session.mode === 'placement' && !session.answers[q.id]) { feedback.textContent = labels.choose; return; }
    if (last) finish();
    else move(session.index+1);
  }, true);
  const controls = actions(previous, primary);
  if (!last || (learn && !checked)) controls.append(button(labels.finish, () => finish()));
  controls.append(button(labels.cancel, () => {
    if (!window.confirm(labels.confirmCancel)) return;
    if (session.deadline && Date.now() >= session.deadline) { finish(true); return; }
    analytics('test_abandon', session, {answered_count: Object.keys(session.answers).length});
    write(prefix, null);
    session = null;
    showSetup();
  }));
  const bar = progress(answeredCount, config.count, labels.answered);
  function labelNumber(item, question, index) {
    const state = session.answers[question.id] ? labels.answered : labels.skipped;
    item.setAttribute('aria-label', `${labels.question} ${index+1}: ${state}`);
    item.textContent = `${index+1}${session.answers[question.id] ? ' ✓' : ''}`;
  }
  const nav = session.mode === timedMode ? el('nav', '', 'testing-numbers') : null;
  if (nav) {
    nav.setAttribute('aria-label',labels.navigation);
    session.order.forEach((question, index) => {
      const item = button('', () => move(index));
      labelNumber(item, question, index);
      if (index === session.index) item.setAttribute('aria-current','step');
      nav.append(item);
    });
  }
  draw(title, header, ...(session.deadline ? [clockNode] : []), bar, fieldset, feedback, controls, ...(nav ? [nav] : []));
  updateTimer();
}

async function finish(automatic = false) {
  if (!running || finishing) return;
  const deadlineReached = session.deadline && Date.now() >= session.deadline;
  const answeredCount = Object.keys(session.answers).length;
  const skipped = config.count - answeredCount;
  if (!automatic && !deadlineReached && skipped && !window.confirm(`${labels.skipped}: ${skipped}. ${labels.confirmFinish}`)) return;
  finishing = true;
  setRunning(false);
  const ended = Math.min(Date.now(), session.deadline ?? Infinity);
  session.ended = ended;
  session.result = calculateResult(session, bank, config.levels, ended);
  const record = () => {
    const attempts = history();
    if (attempts.some(entry => entry.attempt === session.attempt)) return;
    const {correct, percent, seconds} = session.result;
    write(historyKey, [...attempts, {attempt: session.attempt, ended, percent}]);
    const current = read(prefix);
    if (!current || current.attempt === session.attempt) write(prefix, session);
    analytics('test_complete', session, {answered_count: answeredCount, correct_count: correct,
      score_percent: percent, duration_seconds: seconds});
  };
  try {
    if (navigator.locks?.request) await navigator.locks.request(prefix, record);
    else record();
  } catch {
    record();
  } finally {
    finishing = false;
  }
  showResult();
}

function review() {
  const list = el('ol');
  for (const [index, entry] of session.order.entries()) {
    const question = bank.get(entry.id);
    const answer = session.answers[entry.id];
    if (answer === question.correctAnswerId) continue;
    const item = el('li');
    item.value = index+1;
    const chosen = el('p', `${labels.yourAnswer}: `);
    chosen.append(answer ? polish('span',optionText(question,answer)) : labels.skipped);
    const solution = el('p', `${labels.solution}: `);
    solution.append(polish('span', optionText(question,question.correctAnswerId)));
    item.append(polish('h4',question.question), chosen, solution, el('p',question.explanation[lang]));
    list.append(item);
  }
  const details = el('details');
  details.append(el('summary', labels.review), list);
  return details;
}

async function shareResult(target) {
  const url = document.querySelector('link[rel="canonical"]').href;
  const text = `${config.title}: ${session.result.percent}% (${session.result.correct}/${config.count})`;
  try {
    if (navigator.share) {
      await navigator.share({text,url});
      analytics('test_result_share',session,{score_percent:session.result.percent});
      return;
    }
  } catch (error) {
    if (error.name === 'AbortError') return;
  }
  const content = text + '\n' + url;
  try {
    await navigator.clipboard.writeText(content);
    target.textContent = labels.copied;
    analytics('test_result_share',session,{score_percent:session.result.percent});
  } catch {
    const input = el('textarea');
    input.readOnly = true;
    input.value = content;
    input.setAttribute('aria-label',labels.copy);
    target.replaceChildren(el('p',labels.copy),input);
    input.select();
  }
}

function showResult() {
  const result = session.result;
  const score = el('div', '', 'testing-ring');
  score.style.setProperty('--score', `${result.percent}%`);
  score.append(el('strong', `${result.percent}%`));
  const totals = el('p', `${labels.correct}: ${result.correct}/${config.count} · ${labels.errors}: ${result.wrong} · ${labels.skipped}: ${result.skipped} · ${labels.time}: ${clock(result.seconds)}`);
  const categories = el('ul');
  for (const [category, entry] of Object.entries(result.categories)) {
    const name = labels.categories[category];
    const row = el('li');
    row.append(el('p', `${name}: ${entry.correct}/${entry.count}`),progress(entry.correct,entry.count,name));
    categories.append(row);
  }
  const placement = [];
  if (session.mode === 'placement') {
    const blocks = el('ul');
    for (const level of config.levels) {
      const entry = result.levels[level];
      blocks.append(el('li', `${level}: ${entry.correct}/${entry.count} · ${entry.correct * 100 / entry.count}%`));
    }
    placement.push(el('p', result.placement ? `${labels.estimated}: ${result.placement}` : labels.beginner), blocks);
  }
  const other = el('a',labels.other,'btn btn--ghost');
  other.href = config.home;
  const shareStatus = el('div');
  shareStatus.setAttribute('role','status');
  const band = [50, 70, 85].filter(threshold => result.percent >= threshold).length;
  const retry = button(labels.retry, () => launch(session.level,session.mode,null,true), true);
  const share = button(labels.share, () => shareResult(shareStatus));
  draw(`${labels.result} · ${config.title}`,score,totals,...placement,categories,
    ...(result.wrong || result.skipped ? [review()] : []),el('p',labels.guidance[band]),el('p',config.disclaimer),
    actions(retry,share,other),shareStatus,...(quick ? [showStats()] : []));
}

document.querySelector('[data-testing-cta] a')?.addEventListener('click', () =>
  analytics('test_consultation_click',session));

showSetup();
