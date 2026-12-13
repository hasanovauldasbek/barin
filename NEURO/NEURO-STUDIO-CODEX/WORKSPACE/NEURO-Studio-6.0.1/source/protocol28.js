// Protocol 28 updates two exercises while keeping the versions of other tasks in a mixed session.
const CONTROLS_PRACTICE_PROTOCOL = 28;

function practiceProtocolForSession(type, protocol) {
  if (protocol === CONTROLS_PRACTICE_PROTOCOL) {
    if (type === 'probability' || type === 'order') return CONTROLS_PRACTICE_PROTOCOL;
    return practiceProtocol27(type);
  }
  if (protocol === REVISED_PRACTICE_PROTOCOL) return practiceProtocol27(type);
  return protocol || 4;
}

function currentPracticeProtocol(type) {
  return practiceProtocolForSession(type, CONTROLS_PRACTICE_PROTOCOL);
}

function verifyPresentedOrder(question, random) {
  const keyIsValid = question.family === 'valid';
  const useKey = keyIsValid === (random() < 0.5);
  const candidates = question.choices.filter((_, index) => (index === question.answer) === useKey);
  const shown = candidates[ri(random, 0, candidates.length - 1)];
  const order = shown.split(' → ');
  const violations = question.edges.filter(([before, after]) => order.indexOf(before) > order.indexOf(after));
  const constraints = question.edges.map(edge => edge.join(' раньше ')).join('; ');
  const yes = 'Да, все выполнены';
  const no = 'Нет, есть нарушения';
  const explanation = violations.length
    ? 'Нарушены зависимости: ' + violations.map(edge => edge.join(' раньше ')).join(', ') + '.'
    : 'Этот порядок удовлетворяет каждому ограничению.';
  return qChoice(
    `Условия: ${constraints}. Порядок ${shown}. Все ограничения выполнены?`,
    violations.length ? no : yes, [violations.length ? yes : no], explanation,
    'check-order', random, { edges: question.edges, names: question.names }
  );
}

const makeDataBefore28 = makeData;
makeData = function (type, level, seed, protocol = BASE_PRACTICE_PROTOCOL) {
  if (protocol !== CONTROLS_PRACTICE_PROTOCOL) return makeDataBefore28(type, level, seed, protocol);
  if (type === 'probability') return probabilityPractice(level, rng(seed), true);
  if (type === 'order') {
    const data = makeDataBefore28(type, level, seed, BASE_PRACTICE_PROTOCOL);
    const presentation = rng((seed ^ 0xa3d7e549) >>> 0);
    return {
      ...data,
      questions: data.questions.map(question =>
        ['valid', 'invalid'].includes(question.family) ? verifyPresentedOrder(question, presentation) : question
      ),
    };
  }
  return makeDataBefore28(type, level, seed, practiceProtocolForSession(type, protocol));
};
