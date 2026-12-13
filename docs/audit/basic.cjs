const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = path.resolve(__dirname, '../../NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source');
const files = ['engine', 'quality', 'learning52', 'protocol53', 'kelly-math', 'kelly-words'];
const code = files.map(name => fs.readFileSync(path.join(source, name + '.js'), 'utf8')).join('\n');
const { makeData, curriculum, DAYS, IDS, DICT, KMath, KWords } = vm.runInNewContext(
  code + '\n;({ makeData, curriculum, DAYS, IDS, DICT, KMath, KWords });'
);

const norm = word => word.toLowerCase().replace(/ё/g, 'е');
const mean = values => values.reduce((sum, value) => sum + value, 0) / values.length;
const overlappingWords = (first, second) => first.filter(word => second.includes(word)).length;
const levels = [1, 201, 501, 701, 1000];
const seedCount = 500;
const operators = {
  '+': (left, right) => left + right,
  '−': (left, right) => left - right,
  '×': (left, right) => left * right,
  '÷': (left, right) => left / right,
};

let arithmeticItems = 0;
let mirroredItems = 0;
let digitItems = 0;
let leadingZeroAnswers = 0;
let searchBoards = 0;
let conjunctionBoards = 0;
let pickedByLayout = 0;
let switchItems = 0;
let parityOnlyHits = 0;
let switchBlocksAt90 = 0;
let goNoGoItems = 0;
const testedWindowsMs = [];

function checkArithmetic(items, expectedPerOperator) {
  const counts = new Map();
  const prompts = new Set();
  for (const { prompt, answer } of items) {
    const parts = /^(\d+) ([+−×÷]) (\d+)$/.exec(prompt);
    assert.ok(parts, prompt);
    const [, a, operator, b] = parts;
    const expected = operators[operator](Number(a), Number(b));
    assert.ok(Number.isInteger(expected));
    assert.equal(answer, expected, prompt);
    assert.ok(!prompts.has(prompt), 'Exact repeat: ' + prompt);
    if ((operator === '+' || operator === '×') && a !== b && prompts.has(b + ' ' + operator + ' ' + a)) {
      mirroredItems++;
    }
    prompts.add(prompt);
    counts.set(operator, (counts.get(operator) ?? 0) + 1);
    arithmeticItems++;
  }
  for (const operator of Object.keys(operators)) assert.equal(counts.get(operator), expectedPerOperator);
}

function pickByLayout(board) {
  const byParity = [new Map(), new Map()];
  board.forEach((pair, i) => {
    const values = byParity[i % 2];
    const key = pair.join(',');
    values.set(key, (values.get(key) ?? 0) + 1);
  });
  const dominant = byParity.map(values => [...values].sort((a, b) => b[1] - a[1])[0][0]);
  const candidates = [];
  board.forEach((pair, i) => {
    if (pair.join(',') !== dominant[i % 2]) candidates.push(i);
  });
  return candidates.length === 1 ? candidates[0] : -1;
}

for (let seed = 0; seed < seedCount; seed++) {
  const sheet = KMath.generate(seed, 40);
  checkArithmetic(sheet.map(({ x, op, y, z }) => ({ prompt: [x, op, y].join(' '), answer: z })), 10);

  for (const [levelIndex, level] of levels.entries()) {
    const arithmetic = makeData('math', level, seed, 7).questions;
    checkArithmetic(arithmetic, 5);
    const digitLength = [3, 4, 6, 7, 9][levelIndex];
    const digits = makeData('digits', level, seed, 7).questions;
    assert.equal(digits.length, 6);
    assert.equal(new Set(digits.map(q => q.str)).size, 6);
    for (const question of digits) {
      assert.equal(question.str.length, digitLength);
      assert.equal(question.limit, digitLength);
      assert.equal(question.sequential, true);
      assert.match(question.str, /^[0-9]+$/);
      assert.equal(question.answer, Array.from(question.str).reverse().join(''));
      digitItems++;
      leadingZeroAnswers += Number(question.answer.startsWith('0'));
    }
    assert.equal(makeData('count', level, seed, 7).target, 120);

    const search = makeData('search', level, seed, 7).questions;
    assert.equal(search.length, 8);
    for (const question of search) {
      const { size, target, goal, board, family } = question;
      assert.equal(board.length, size * size);
      const matches = board.map((pair, i) => pair.join() === goal.join() ? i : -1).filter(i => i >= 0);
      assert.deepEqual(Array.from(matches), [target]);
      searchBoards++;
      if (family === 'conjunction') {
        conjunctionBoards++;
        pickedByLayout += Number(pickByLayout(board) === target);
      }
    }

    const { questions } = makeData('switch', level, seed, 7);
    let changes = 0;
    let hits = 0;
    questions.forEach(({ rule, num, answer, switched }, i) => {
      assert.notEqual(num, 5);
      assert.equal(answer, rule === 0 ? num % 2 : Number(num > 5));
      assert.equal(Boolean(switched), i > 0 && rule !== questions[i - 1].rule);
      changes += Number(Boolean(switched));
      hits += Number(num % 2 === answer);
    });
    assert.equal(changes, Math.floor((questions.length - 1) / 2));
    switchItems += questions.length;
    parityOnlyHits += hits;
    switchBlocksAt90 += Number(Math.round(100 * hits / questions.length) >= 90);

    const goNoGo = makeData('inhibition', level, seed, 7);
    assert.equal(goNoGo.gap, 500);
    assert.equal(goNoGo.questions.length, 32);
    assert.equal(goNoGo.questions.filter(q => q.stimulus === 0 && q.answer === 0).length, 24);
    assert.equal(goNoGo.questions.filter(q => q.stimulus === 1 && q.answer === 1).length, 8);
    assert.ok(goNoGo.window >= 1100 && goNoGo.window <= 1800);
    goNoGoItems += goNoGo.questions.length;
    if (seed === 0) testedWindowsMs.push(goNoGo.window);
  }
}

const wordLists = [];
for (let day = 1; day <= DAYS; day++) {
  const queue = curriculum(day, 'balanced');
  const position = queue.indexOf('words');
  if (position < 0) continue;
  // Reproduce the course seed rule in source/session.js.
  const seed = (day * 10007 + IDS.indexOf('words') * 9973 + 123 + position * 37) >>> 0;
  const list = makeData('words', 1, seed, 7).words.map(norm);
  assert.equal(list.length, 30);
  assert.equal(new Set(list).size, 30);
  wordLists.push(list);
}
const reuses = wordLists.slice(1).map((list, i) => overlappingWords(list, wordLists[i]));
const distinctWords = new Set(wordLists.flat()).size;
const kellyOriginal = KWords.generate(1, 30);
const kellyWithAvoid = KWords.generate(1, 30, kellyOriginal);

console.log(JSON.stringify({
  levels,
  seeds: [0, seedCount - 1],
  wordLists: {
    total: wordLists.length,
    poolSize: new Set(DICT.map(norm)).size,
    distinctWords,
    consecutiveOverlap: { min: Math.min(...reuses), mean: Number(mean(reuses).toFixed(2)), max: Math.max(...reuses) },
    kellySameSeedOverlapWithAvoid: overlappingWords(kellyOriginal.map(norm), kellyWithAvoid.map(norm)),
  },
  arithmeticItems,
  mirroredItems,
  digitItems,
  leadingZeroAnswers,
  searchBoards,
  conjunctionBoards,
  pickedByLayout,
  switchItems,
  parityOnlyHits,
  switchBlocksAt90,
  goNoGoItems,
  testedWindowsMs,
}, null, 2));
