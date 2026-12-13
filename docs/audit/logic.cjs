const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = path.resolve(__dirname, '../../NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source');
const files = ['engine', 'quality', 'learning52', 'protocol53', 'deductive-core'];
const code = files.map(name => fs.readFileSync(path.join(source, name + '.js'), 'utf8')).join('\n');
const { makeData, DL16, BENCH, BENCH_LEVEL } = vm.runInNewContext(
  code + '\n;({ makeData, DL16, BENCH, BENCH_LEVEL });'
);

const levels = [1, 201, 301, 501, 601, 1000];
const seedCount = 400;
const symbols = ['P', 'Q', 'R', 'S'];
const permutations = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
const classLabels = ['Вывод обязателен', 'Вывод невозможен', 'Недостаточно данных'];
const truthLabels = ['Обязательно истинен', 'Обязательно ложен', 'Не определяется'];
const printClasses = [
  [/^Все ([АБВ]) входят в ([АБВ])$/, 'all'],
  [/^Ни один элемент ([АБВ]) не входит в ([АБВ])$/, 'none'],
  [/^Некоторые элементы ([АБВ]) входят в ([АБВ])$/, 'some'],
  [/^Некоторые элементы ([АБВ]) не входят в ([АБВ])$/, 'not'],
];
const matchingWasonCards = new Map([
  ['Если на лицевой стороне гласная, то на обороте чётное число.', ['А', '7']],
  ['Если на лицевой стороне красная метка, то на обороте число больше 5.', ['Красная', '3']],
  ['Если сотрудник вошёл в архив, у него есть разрешение.', ['Вошёл', 'Разрешения нет']],
  ['Если документ отправлен, он зарегистрирован.', ['Отправлен', 'Не зарегистрирован']],
  ['Если карта отмечена кругом, с другой стороны стоит знак плюс.', ['Круг', 'Минус']],
  ['Если заказ срочный, его отметили в журнале.', ['Срочный', 'Отметки нет']],
  ['Если помещение закрыто на ремонт, на двери есть предупреждение.', ['Ремонт', 'Предупреждения нет']],
  ['Если образец принят, у него есть номер.', ['Принят', 'Номера нет']],
]);
const distinct = items => new Set(items).size;
const constant = values => distinct(values) === 1;
const span = n => Array.from({ length: n }, (_, i) => i);

function possibleNextTerms(terms) {
  const answers = [];
  const diffs = terms.slice(1).map((n, i) => n - terms[i]);
  if (constant(diffs)) answers.push(terms.at(-1) + diffs[0]);
  const ratio = terms[1] / terms[0];
  if (Number.isInteger(ratio) && ratio > 1 && terms.slice(1).every((n, i) => n === terms[i] * ratio)) {
    answers.push(terms.at(-1) * ratio);
  }
  if (diffs.every((n, i) => n === diffs[i % 2])) answers.push(terms.at(-1) + diffs[diffs.length % 2]);
  const change = diffs[1] - diffs[0];
  if (diffs.every((n, i) => n === diffs[0] + i * change)) answers.push(terms.at(-1) + diffs.at(-1) + change);
  if ([0, 1].every(i => terms[i + 4] - terms[i + 2] === terms[i + 2] - terms[i])) {
    answers.push(2 * terms[4] - terms[2]);
  }
  if (terms.slice(2).every((n, i) => n === terms[i] + terms[i + 1])) answers.push(terms.at(-2) + terms.at(-1));
  const root = Math.sqrt(terms[0]);
  if (Number.isInteger(root) && terms.every((n, i) => n === (root + i) ** 2)) {
    answers.push((root + terms.length) ** 2);
  }
  return [...new Set(answers)].sort((a, b) => a - b);
}

const models = span(255).map(i => {
  const individuals = span(8).filter(j => (i + 1) & (1 << j));
  return span(3).map(group => new Set(individuals.filter(person => (person >> group) & 1)));
});

function categorical([op, a, b], groups) {
  const left = [...groups[a]];
  const inRight = member => groups[b].has(member);
  if (op === 'all') return left.every(inRight);
  if (op === 'none') return !left.some(inRight);
  if (op === 'some') return left.some(inRight);
  return !left.every(inRight);
}

function parseCategorical(sentence) {
  for (const [pattern, op] of printClasses) {
    const match = pattern.exec(sentence);
    if (match) return [op, 'АБВ'.indexOf(match[1]), 'АБВ'.indexOf(match[2])];
  }
  throw new Error('Unknown categorical sentence: ' + sentence);
}

function classification(outcomes) {
  assert.ok(outcomes.length > 0);
  const count = outcomes.filter(Boolean).length;
  return count === outcomes.length ? 0 : count === 0 ? 1 : 2;
}

function canonicalCategory(premises, conclusion) {
  return permutations.map(perm => {
    const convert = ([op, x, y]) => {
      const a = perm[x];
      const b = perm[y];
      return op === 'none' || op === 'some'
        ? op + Math.min(a, b) + Math.max(a, b)
        : op + a + b;
    };
    return premises.map(convert).sort().join(',') + '|' + convert(conclusion);
  }).sort()[0];
}

function parseFormula(input) {
  assert.match(input, /^[PQR¬∧∨→()\s]+$/);
  const tokens = input.replace(/\s/g, '');
  let offset = 0;
  function parse() {
    const start = tokens[offset++];
    if (symbols.includes(start)) return start;
    if (start === '¬') return ['¬', parse()];
    assert.equal(start, '(');
    const left = parse();
    const op = tokens[offset++];
    assert.ok(['∧', '∨', '→'].includes(op));
    const right = parse();
    assert.equal(tokens[offset++], ')');
    return [op, left, right];
  }
  const result = parse();
  assert.equal(offset, tokens.length);
  return result;
}

function values(n) {
  return span(2 ** n).map(i => Object.fromEntries(symbols.slice(0, n).map(
    (variable, j) => [variable, (i >> (n - 1 - j)) & 1]
  )));
}

function evalFormula(expression, assignment) {
  if (typeof expression === 'string') return assignment[expression];
  const [operator, x, y] = expression;
  const left = evalFormula(x, assignment);
  if (operator === '¬') return 1 - left;
  const right = evalFormula(y, assignment);
  const table = { '∧': '0001', '∨': '0111', '→': '1101', '↔': '1001' };
  return Number(table[operator][2 * left + right]);
}

function baseWasonSelection(prompt, cards) {
  const wantsVowel = prompt.includes('гласная буква') && !prompt.includes('согласная буква');
  const wantsEven = prompt.includes('стороне чётное число');
  return Array.from(cards, (face, index) => {
    const canViolate = /^\d+$/.test(face)
      ? (Number(face) % 2 === 0) !== wantsEven
      : 'АЕИОУЫЭЮЯЁ'.includes(face) === wantsVowel;
    return canViolate ? index : -1;
  }).filter(i => i !== -1);
}

function matrixFollowsRule(cells) {
  const rows = span(3).map(i => cells.slice(3 * i, 3 * i + 3));
  const cols = span(3).map(i => rows.map(row => row[i]));
  const feature = (items, column) => items.map(v => v[column]);
  const shapesPerRow = rows.every(row => constant(feature(row, 0)));
  const colorsPerRow = rows.every(row => constant(feature(row, 1)));
  const shapesPerCol = cols.every(col => constant(feature(col, 0)));
  const colorsPerCol = cols.every(col => constant(feature(col, 1)));
  const is123 = items => feature(items, 2).join() === '1,2,3';
  if (shapesPerRow && constant(feature(cells, 1)) && rows.every(is123)) return true;
  if (shapesPerCol && colorsPerCol && cols.every(is123)) return true;
  if (shapesPerRow && colorsPerRow && rows.every(row => row[2][2] === row[0][2] + row[1][2])) return true;
  if (shapesPerCol && colorsPerRow && distinct(feature(rows[0], 0)) === 3
    && distinct(feature(cols[0], 1)) === 3 && rows.every((row, i) => row.every(
      (cell, j) => cell[2] === 1 + ((cells[0][2] - 1 + i + j) % 3)
    ))) return true;
  if (constant(feature(cells, 2)) && [...rows, ...cols].every(
    line => distinct(feature(line, 0)) === 3 && distinct(feature(line, 1)) === 3
  )) return true;
  return shapesPerRow && colorsPerCol && rows.every(row => feature(row, 2).join() === '3,2,1');
}

function optionWithMajorityOfEachFeature(options) {
  const majorities = span(3).map(feature => {
    const counts = new Map();
    for (const option of options) counts.set(option[feature], (counts.get(option[feature]) ?? 0) + 1);
    return [...counts].find(([, count]) => count >= 3)?.[0];
  });
  return options.findIndex(option => option.every((value, i) => value === majorities[i]));
}

const results = {
  sequence: { checked: 0, multipleNextWithinFamilies: 0 },
  deduct: { checked: 0, changedIfAllGroupsInhabited: 0, noModelIfAllGroupsInhabited: 0, blocksWithRenamedDuplicates: 0 },
  conditional: { checked: 0, necessarilyTrue: 0, necessarilyFalse: 0, underdetermined: 0 },
  wason: { checked: 0, sameAcrossLevels: 0 },
  matrix: {
    checked: 0,
    uniqueWithinFamilies: 0,
    solvedFromOptions: 0,
    solvedFromOptionsAtBenchmarkLevel: 0,
    benchmarkLevelItems: 0,
  },
  academy: { syllogism: 0, counter: 0, wason: 0 },
};
const sequencePrompts = new Set();
const conditionalPrompts = new Set();
const wasonRules = new Set();
const wasonScenarios = new Set();
const conditionalCounts = {};
let emptySetsExample;

for (let seed = 0; seed < seedCount; seed++) {
  const firstWason = JSON.stringify(makeData('wason', 1, seed, 7));
  for (const level of levels) {
    const sequence = makeData('sequence', level, seed, 7).questions;
    assert.equal(sequence.length, 8);
    for (const item of sequence) {
      const parts = item.prompt.split(' · ');
      assert.equal(parts.pop(), '?');
      assert.ok(parts.length === 6 && parts.every(n => /^\d+$/.test(n)));
      const expected = possibleNextTerms(parts.map(Number));
      assert.ok(expected.includes(item.answer), item.prompt);
      results.sequence.checked++;
      results.sequence.multipleNextWithinFamilies += Number(expected.length > 1);
      sequencePrompts.add(item.prompt);
    }

    const deduct = makeData('deduct', level, seed, 7).questions;
    assert.equal(deduct.length, 8);
    const signatures = new Set();
    for (const item of deduct) {
      const [description, conclusion] = item.prompt.slice(0, -1).split('. Вывод: ');
      const premises = description.split('. ').map(parseCategorical);
      const claim = parseCategorical(conclusion);
      const compatible = models.filter(groups => premises.every(formula => categorical(formula, groups)));
      const label = classification(compatible.map(groups => categorical(claim, groups)));
      assert.equal(item.choices[item.answer], classLabels[label], item.prompt);
      const inhabited = compatible.filter(groups => groups.every(set => set.size > 0));
      if (!inhabited.length) {
        results.deduct.noModelIfAllGroupsInhabited++;
      } else {
        const alternative = classification(inhabited.map(groups => categorical(claim, groups)));
        if (alternative !== label) {
          results.deduct.changedIfAllGroupsInhabited++;
          emptySetsExample ??= { prompt: item.prompt, answer: classLabels[label], withNoEmptyGroup: classLabels[alternative] };
        }
      }
      signatures.add(canonicalCategory(premises, claim));
      results.deduct.checked++;
    }
    results.deduct.blocksWithRenamedDuplicates += Number(signatures.size < deduct.length);

    const conditional = makeData('conditional', level, seed, 7).questions;
    const counts = [0, 0, 0];
    for (const item of conditional) {
      const [premiseText, claimText] = item.prompt.slice('Посылки: '.length, -4).split('. Вывод ');
      const premises = premiseText.split('; ').map(parseFormula);
      const conclusion = parseFormula(claimText.trim());
      const compatible = values(3).filter(row => premises.every(formula => evalFormula(formula, row)));
      const label = classification(compatible.map(row => evalFormula(conclusion, row)));
      assert.equal(item.choices[item.answer], truthLabels[label], item.prompt);
      counts[label]++;
      results.conditional.checked++;
      results.conditional[['necessarilyTrue', 'necessarilyFalse', 'underdetermined'][label]]++;
      conditionalPrompts.add(item.prompt);
    }
    conditionalCounts[level] = counts;

    const wason = makeData('wason', level, seed, 7);
    assert.equal(wason.questions.length, 5);
    results.wason.sameAcrossLevels += Number(JSON.stringify(wason) === firstWason);
    for (const item of wason.questions) {
      assert.equal(new Set(item.cards).size, 4);
      assert.deepEqual(baseWasonSelection(item.prompt, item.cards), Array.from(item.expected), item.prompt);
      wasonRules.add(item.prompt);
      results.wason.checked++;
    }

    const matrices = makeData('matrix', level, seed, 7).questions;
    assert.equal(matrices.length, 8);
    for (const item of matrices) {
      assert.equal(new Set(item.figures.map(String)).size, 4);
      const valid = Array.from(item.figures, (figure, index) => matrixFollowsRule([...item.matrix, figure]) ? index : -1)
        .filter(i => i !== -1);
      assert.ok(valid.includes(item.answer), item.family);
      const withoutMatrix = optionWithMajorityOfEachFeature(item.figures) === item.answer;
      results.matrix.checked++;
      results.matrix.uniqueWithinFamilies += Number(valid.length === 1);
      results.matrix.solvedFromOptions += Number(withoutMatrix);
      if (level === BENCH_LEVEL) {
        results.matrix.benchmarkLevelItems++;
        results.matrix.solvedFromOptionsAtBenchmarkLevel += Number(withoutMatrix);
      }
    }
  }

  for (const level of [1, 3, 5]) {
    const syllogism = DL16.make(seed, 'syllogism', level);
    const ops = ['all', 'none', 'some', 'not'];
    const premises = Array.from(syllogism.premises, ([op, a, b]) => [ops[op], a, b]);
    const [conOp, a, b] = syllogism.concl;
    const conclusion = [ops[conOp], a, b];
    const compatible = models.filter(groups => premises.every(formula => categorical(formula, groups)));
    assert.equal(syllogism.models, compatible.length);
    assert.equal(syllogism.expected, Number(compatible.every(groups => categorical(conclusion, groups))));
    results.academy.syllogism++;

    const counter = DL16.make(seed, 'counter', level);
    const violations = values(counter.n).flatMap((row, i) => counter.p.every(f => evalFormula(f, row))
      && !evalFormula(counter.c, row) ? [i] : []);
    assert.deepEqual(Array.from(counter.expected), violations);
    results.academy.counter++;

    const cards = DL16.make(seed, 'wason', level);
    const necessary = matchingWasonCards.get(cards.rule);
    assert.ok(necessary, cards.rule);
    const expected = Array.from(cards.cards, (face, i) => necessary.includes(face) ? i : -1).filter(i => i >= 0);
    assert.deepEqual(Array.from(cards.expected), expected);
    for (const subset of span(16)) {
      const choice = span(4).filter(i => subset & (1 << i));
      assert.equal(DL16.evaluate(cards, choice), choice.join() === expected.join());
    }
    wasonScenarios.add(cards.rule);
    results.academy.wason++;
  }
}

assert.ok(BENCH.includes('matrix'));
console.log(JSON.stringify({
  seeds: [0, seedCount - 1],
  levels,
  benchmarkLevel: BENCH_LEVEL,
  ...results,
  distinctSequencePrompts: sequencePrompts.size,
  distinctConditionalPrompts: conditionalPrompts.size,
  conditionalCounts,
  emptySetsExample,
  distinctBaseWasonRules: wasonRules.size,
  distinctAcademyWasonScenarios: wasonScenarios.size,
}, null, 2));
