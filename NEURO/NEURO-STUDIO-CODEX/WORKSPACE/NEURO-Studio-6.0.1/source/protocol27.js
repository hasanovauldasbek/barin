// Protocol 27 changes questions in reading and applied logic. Protocols 4–7 remain available for replay.
const BASE_PRACTICE_PROTOCOL = 7;
const REVISED_PRACTICE_PROTOCOL = 27;
const currentPracticeProtocol = type => type === 'reading' || type === 'applied'
  ? REVISED_PRACTICE_PROTOCOL : BASE_PRACTICE_PROTOCOL;

const appliedMistakes = {
  budget({ a, b, n }) {
    const unit = b * 100;
    const cost = a * unit;
    const allocated = cost + n;
    return [allocated, allocated - unit, cost, n - unit, n + unit];
  },
  rate({ a, b, c }) {
    return [a * b, b * c, a * c, (a - 1) * b * c, a * b * (c - 1), a * b * (c + 1), a * (b + 1) * c];
  },
  capacity({ a, b, c, n }) {
    const guests = a * b + c;
    return [Math.floor(guests / b), Math.ceil(guests / (b + 1)), Math.ceil(guests / (b - 1)), n + 1];
  },
  discount({ a, b, n }) {
    const price = a * 1000;
    return [price - n, price, price + (price - n), n - a * 50, n + a * 50, n - b * 50, n + b * 50];
  },
  schedule({ a, b, c, n }) {
    return [Math.max(a, b), Math.min(a, b), Math.min(a, b) + c, a + b, a + b + c, n + c, n + 2 * c];
  },
  average({ a, b, n }) {
    const mean = a + b;
    return [mean, 3 * mean, 3 * mean - a, 3 * mean - b, n - a, n - b, n + a, n + b];
  },
  ratio({ a, b, c, n }) {
    const batches = c;
    return [a, b * batches, batches, a * b * batches, n - a, n + a, n - b, n + b];
  },
  constraints({ a, b }) {
    const mismatch = Math.abs(a - b);
    return [Math.max(a, b), a + b, mismatch, Math.floor((a + b) / 2), Math.ceil((a + b) / 2)];
  },
};

function revisedAppliedDistractors(family, values, random) {
  const { n } = values;
  const unit = family === 'budget' ? 100 : family === 'discount' ? 50 : 1;
  const candidates = [...new Set(appliedMistakes[family](values))].filter(answer => answer >= 0 && answer !== n);
  const lower = shuffle(candidates.filter(answer => answer < n), random);
  const higher = shuffle(candidates.filter(answer => answer > n), random);
  // Vary the answer's numerical rank independently of the order of the buttons.
  const lowerCount = ri(random, 0, Math.min(3, Math.floor(n / unit)));
  const higherCount = 3 - lowerCount;
  // Nearby errors in the same unit fill gaps when several plausible calculations coincide.
  for (let offset = unit; lower.length < lowerCount || higher.length < higherCount; offset += unit) {
    if (lower.length < lowerCount && n - offset >= 0 && !lower.includes(n - offset)) lower.push(n - offset);
    if (higher.length < higherCount && !higher.includes(n + offset)) higher.push(n + offset);
  }
  return [...lower.slice(0, lowerCount), ...higher.slice(0, higherCount)];
}

function reviseReadingQuestion(question) {
  if (question.title !== 'Пересечение групп') return question;
  return {
    ...question,
    study: 'В отделе 30 сотрудников. Двадцать владеют английским, пятнадцать — узбекским. Хотя бы один сотрудник не владеет ни одним из двух языков. Руководитель ищет минимально возможное число людей, владеющих обоими языками.',
    choices: question.choices.map(choice => ({ '0': '5', '5': '6', '10': '7', '15': '10' })[choice]),
    explain: 'Хотя бы один сотрудник не знает ни одного языка, поэтому хотя бы один язык знают не более 29 человек. Вычитание 20 + 15 − 29 даёт минимум 6. Например, 14 знают только английский, 9 — только узбекский, 6 — оба языка, 1 — ни одного.',
  };
}

const makeDataBefore27 = makeData;
makeData = function (type, level, seed, protocol = BASE_PRACTICE_PROTOCOL) {
  if (protocol !== REVISED_PRACTICE_PROTOCOL) return makeDataBefore27(type, level, seed, protocol);
  if (type === 'applied') {
    // Keep question selection and the original four-option shuffle on their own seeded stream.
    const distractorRandom = rng((seed ^ 0x6d2b79f5) >>> 0);
    return applied52(level, rng(seed), (family, values) => revisedAppliedDistractors(family, values, distractorRandom));
  }
  const data = makeDataBefore27(type, level, seed, BASE_PRACTICE_PROTOCOL);
  return type === 'reading' ? { ...data, questions: data.questions.map(reviseReadingQuestion) } : data;
};
