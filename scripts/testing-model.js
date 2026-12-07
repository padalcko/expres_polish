export function shuffled(items, random = Math.random) {
  const result = [...items];
  for (let index = result.length - 1; index > 0; index--) {
    const other = Math.floor(random() * (index + 1));
    [result[index], result[other]] = [result[other], result[index]];
  }
  return result;
}

export function selectQuestions(config, bank, level, random = Math.random, previous = []) {
  const take = (group, count) => {
    if (group.length < count) throw new Error('Insufficient reviewed questions');
    return shuffled(group, random).slice(0, count);
  };
  if (config.allocation) {
    const sampleLevel = band => shuffled(Object.entries(config.allocation).flatMap(([category, count]) =>
      take(bank.filter(question => question.level === band && question.category === category), count)), random);
    return config.type === 'placement' ? config.levels.flatMap(sampleLevel) : sampleLevel(config.level);
  }
  const pool = shuffled(bank.filter(question => level === 'mixed' || question.level === level), random);
  if (pool.length < config.count) throw new Error('Insufficient reviewed questions');
  const selection = pool.slice(0, config.count);
  // An immediate repeat should differ even if the random sample contains the same IDs.
  const previousIds = new Set(previous.map(question => question.id));
  if (pool.length > config.count && selection.every(question => previousIds.has(question.id))) {
    selection[selection.length - 1] = pool[config.count];
  }
  return selection;
}

export function createSession(config, questions, mode, level, now = Date.now()) {
  const timer = mode === 'exam' ? config.timer : null;
  return {
    id: config.id,
    attempt: globalThis.crypto?.randomUUID?.() || `${now}-${Math.random()}`,
    version: config.version,
    mode,
    level,
    order: questions.map(question => ({
      id: question.id, options: shuffled(question.options.map(option => option.id)),
    })),
    index: 0,
    answers: {},
    checked: [],
    started: now,
    deadline: timer ? now + timer * 60_000 : null,
    ended: null,
    result: null,
  };
}

export function canResume(config, session, questions) {
  const modes = {practice: ['learn', 'exam'], placement: ['placement'], quick: ['learn']};
  const validLevels = config.type === 'quick' ? [...config.levels, 'mixed'] : [config.level];
  if (!session || session.ended !== null || session.id !== config.id ||
      session.version !== config.version || typeof session.attempt !== 'string' ||
      !modes[config.type].includes(session.mode) || !validLevels.includes(session.level) ||
      !Number.isInteger(session.index) || session.index < 0 || session.index >= config.count ||
      !Number.isFinite(session.started) || !Array.isArray(session.order) ||
      session.order.length !== config.count || !session.answers || !Array.isArray(session.checked) ||
      new Set(session.order.map(item => item?.id)).size !== config.count) return false;
  const timerMatches = session.mode === 'exam'
    ? session.deadline === session.started + config.timer * 60_000
    : session.deadline === null;
  return timerMatches && session.order.every(item => {
    const question = questions.get(item?.id);
    return question && Array.isArray(item.options) && new Set(item.options).size === 4 &&
      item.options.every(id => question.options.some(option => option.id === id)) &&
      (!Object.hasOwn(session.answers, item.id) || item.options.includes(session.answers[item.id]));
  }) && session.checked.every(id =>
    Object.hasOwn(session.answers, id) && session.order.some(item => item.id === id));
}

export function calculateResult(session, questions, levelOrder, now = Date.now()) {
  let correct = 0;
  let skipped = 0;
  const levels = {};
  const categories = {};
  for (const {id} of session.order) {
    const question = questions.get(id);
    const answer = session.answers[id];
    const hit = answer === question.correctAnswerId;
    if (hit) correct++;
    if (!answer) skipped++;
    for (const [totals, key] of [[levels, question.level], [categories, question.category]]) {
      totals[key] ??= {correct: 0, count: 0};
      totals[key].count++;
      if (hit) totals[key].correct++;
    }
  }
  let placement = null;
  if (session.mode === 'placement') {
    for (const level of levelOrder) {
      const block = levels[level];
      if (!block || block.correct * 100 < block.count * 70) break;
      placement = level;
    }
  }
  return {
    correct,
    skipped,
    wrong: session.order.length - correct - skipped,
    percent: Math.round(correct * 100 / session.order.length),
    seconds: Math.max(0, Math.floor((now - session.started) / 1000)),
    categories,
    levels,
    placement,
  };
}

export function localDay(timestamp) {
  const d = new Date(timestamp);
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()].join('-');
}

export function trainingStats(history, now = Date.now()) {
  const days = new Set(history.map(entry => localDay(entry.ended)));
  const day = new Date(now);
  if (!days.has(localDay(day))) day.setDate(day.getDate() - 1);
  let streak = 0;
  while (days.has(localDay(day))) {
    streak++;
    day.setDate(day.getDate() - 1);
  }
  const scores = history.map(entry => entry.percent);
  return {
    count: scores.length,
    best: scores.reduce((maximum, score) => Math.max(maximum, score), 0),
    average: scores.length ? Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length) : 0,
    streak,
    latest: history.slice(-10).reverse(),
  };
}
