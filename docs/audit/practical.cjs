const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = path.resolve(__dirname, '../../NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source');
const files = ['engine', 'quality', 'learning52', 'protocol53', 'visual-core', 'spatial-core', 'deductive-core', 'critical-cases'];
const code = files.map(name => fs.readFileSync(path.join(source, name + '.js'), 'utf8')).join('\n');
const app = vm.runInNewContext(
  code + '\n;({ makeData, curriculum, dayLevel, DAYS, IDS, SP15, DL16, CT17, reading: [...READING52, ...READING53], arguments: ARGUMENT_BANK });'
);
const levels = [1, 201, 301, 501, 1000];
const seedCount = 400;
const integers = text => [...text.matchAll(/\d+/g)].map(match => Number(match[0]));
const add = (map, key) => map.set(key, (map.get(key) ?? 0) + 1);

function solveApplied(item) {
  const [a, b, c] = integers(item.prompt);
  switch (item.family) {
    case 'budget': return b - a * c;
    case 'rate': return a * b * c;
    case 'capacity': return Math.floor((a + b - 1) / b);
    case 'discount': return a - a * b / 100;
    case 'schedule': return Math.max(a, b) + c;
    case 'average': return a * 3 - b - c;
    case 'ratio': return c / a * b;
    case 'constraints': return Math.min(a, b);
    default: throw new Error('Unknown applied family ' + item.family);
  }
}

function exactProbability(item) {
  const [a, b, c, d] = integers(item.prompt);
  if (item.family === 'conditional') {
    assert.equal(a, b + c);
    return [d, b];
  }
  const total = a + b;
  if (item.family === 'single') return [a, total];
  if (item.family === 'complement') return [b, total];
  // The balls are numbered. Enumerate every equally likely ordered draw.
  let hits = 0;
  let count = 0;
  for (let i = 0; i < total; i++) {
    for (let j = 0; j < total; j++) {
      if (item.family === 'without' && i === j) continue;
      const first = i < a;
      const second = j < a;
      hits += Number(item.family === 'atleast' ? first || second : first && second);
      count++;
    }
  }
  return [hits, count];
}
const tenthsPercent = (numerator, denominator) => Math.floor((2000 * numerator + denominator) / (2 * denominator));
const optionPercent = choice => Math.round(10 * Number(choice.replace('%', '').replace(',', '.')));

function shapeKey(points) {
  const origin = points[0].map((_, i) => Math.min(...points.map(point => point[i])));
  return points.map(point => point.map((value, i) => value - origin[i]).join(',')).sort().join(';');
}

function same2D(first, second) {
  const target = shapeKey(second);
  for (let turn = 0; turn < 4; turn++) {
    if (shapeKey(first) === target) return true;
    first = first.map(([x, y]) => [-y, x]);
  }
  return false;
}

// Generate the rigid rotations of a cube by composing quarter-turns about two axes.
const basis = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
const orientations = [basis];
const orientationKeys = new Set([String(basis)]);
for (const frame of orientations) {
  for (const turn of [([x, y, z]) => [x, -z, y], ([x, y, z]) => [z, y, -x]]) {
    const next = frame.map(turn);
    if (!orientationKeys.has(String(next))) {
      orientations.push(next);
      orientationKeys.add(String(next));
    }
  }
}
assert.equal(orientations.length, 24);

function same3D(first, second) {
  const target = shapeKey(second);
  return orientations.some(frame => shapeKey(first.map(point => frame[0].map(
    (_, i) => frame.reduce((sum, axis, j) => sum + axis[i] * point[j], 0)
  ))) === target);
}

function permutations(names) {
  if (!names.length) return [[]];
  return names.flatMap(name => permutations(names.filter(value => value !== name)).map(tail => [name, ...tail]));
}
const letterOrders = new Map();
const differenceInPairs = (a, b) => a.reduce((sum, x, i) =>
  sum + a.slice(i + 1).filter(y => b.indexOf(y) < b.indexOf(x)).length, 0
);

function solveOrder(item, orderStats) {
  const [constraints, question] = item.prompt.split('. ');
  const edges = [...constraints.matchAll(/([А-Д]) раньше ([А-Д])/g)].map(match => match.slice(1));
  assert.ok(edges.length >= 2);
  // Generate all orders using the actual labels, including labels absent from the constraints.
  const orderedLabels = [...item.names].sort().join('');
  if (!letterOrders.has(orderedLabels)) letterOrders.set(orderedLabels, permutations([...orderedLabels]));
  const all = letterOrders.get(orderedLabels);
  const isValid = order => edges.every(([a, b]) => order.indexOf(a) < order.indexOf(b));
  const valid = all.filter(isValid);
  const key = item.choices[item.answer];
  assert.ok(valid.length > 0);
  orderStats.withSeveralSchedules += Number(valid.length > 1);
  orderStats.maxSchedules = Math.max(orderStats.maxSchedules, valid.length);

  if (item.family === 'valid' || item.family === 'invalid') {
    const expected = item.choices.filter(option => isValid(option.split(' → ')) === (item.family === 'valid'));
    assert.deepEqual(Array.from(expected), [key]);
    if (item.family === 'invalid') {
      orderStats.invalidItems++;
      const options = item.choices.map(option => option.split(' → '));
      const distances = options.map(a => options.reduce((sum, b) => sum + differenceInPairs(a, b), 0));
      const farthest = Math.max(...distances);
      if (distances.filter(value => value === farthest).length === 1) {
        orderStats.uniqueOutliers++;
        orderStats.correctOutliers += Number(distances[item.answer] === farthest);
      }
    }
    return;
  }
  const target = question.match(/ ([А-Д])\?$/)[1];
  const pos = valid.map(order => order.indexOf(target));
  const value = item.family === 'earliest'
    ? 1 + Math.min(...pos)
    : item.names.filter(name => valid.every(order => order.indexOf(name) < order.indexOf(target))).length;
  assert.equal(Number(key), value, item.prompt);
}

const scheduleOrders = new Map([4, 6, 7].map(n => [n, permutations(Array.from({ length: n }, (_, i) => i))]));
function acceptsSchedule(order, rules) {
  const positions = new Map(order.map((value, position) => [value, position]));
  return rules.every(([rule, a, b]) => {
    if (rule === 'pos') return positions.get(a) === b;
    const distance = positions.get(b) - positions.get(a);
    switch (rule) {
      case 'before': return distance > 0;
      case 'next': return distance === 1;
      case 'adj': return Math.abs(distance) === 1;
      case 'apart': return Math.abs(distance) > 1;
      default: throw new Error('Unknown schedule constraint ' + rule);
    }
  });
}

const results = {
  applied: { checked: 0, numberRankOnly: 0 },
  rotation: { checked2D: 0, checked3D: 0 },
  probability: { checked: 0, midpointItems: 0, filledWithExtreme: 0, midpointDown: 0, deviationsFromHalfUp: 0 },
  order: {
    checked: 0, withSeveralSchedules: 0, maxSchedules: 0, invalidItems: 0,
    uniqueOutliers: 0, correctOutliers: 0, checkedAcademy: 0, academyWithSeveralSchedules: 0,
  },
};
const roundingExamples = new Map();
for (let seed = 0; seed < seedCount; seed++) {
  for (const level of levels) {
    const applied = app.makeData('applied', level, seed, 7).questions;
    assert.equal(applied.length, 8);
    for (const item of applied) {
      const key = Number(item.choices[item.answer]);
      assert.equal(key, solveApplied(item), item.prompt);
      assert.equal(new Set(item.choices).size, 4);
      const sorted = item.choices.map(Number).sort((a, b) => a - b);
      results.applied.numberRankOnly += Number(sorted[1] === key);
      results.applied.checked++;
    }

    const rotation = app.makeData('rotation', level, seed, 7).questions;
    assert.equal(rotation.length, 10);
    assert.equal(rotation.filter(item => item.same).length, 5);
    for (const item of rotation) {
      const equivalent = same2D(item.shapeA, item.shapeB);
      assert.equal(item.same, equivalent);
      assert.equal(item.choices[item.answer], equivalent ? 'Да, только поворот' : 'Нет, зеркальное отражение');
      results.rotation.checked2D++;
    }

    const probabilities = app.makeData('probability', level, seed, 7).questions;
    assert.equal(probabilities.length, 8);
    for (const item of probabilities) {
      const [hits, count] = exactProbability(item);
      const answer = tenthsPercent(hits, count);
      const given = optionPercent(item.choices[item.answer]);
      assert.ok(Math.abs(hits / count - item.fraction) < 1e-12, item.prompt);
      const atMidpoint = (2000 * hits) % count === 0 && (1000 * hits) % count !== 0;
      results.probability.checked++;
      results.probability.midpointItems += Number(atMidpoint);
      results.probability.filledWithExtreme += Number(item.choices.some(choice => ['0,0%', '100,0%'].includes(choice)));
      if (given !== answer) {
        results.probability.deviationsFromHalfUp++;
        results.probability.midpointDown += Number(atMidpoint && given === answer - 1);
        roundingExamples.set(item.prompt, { markedCorrect: given / 10, halfUp: answer / 10 });
      }
    }

    const order = app.makeData('order', level, seed, 7).questions;
    assert.equal(order.length, 8);
    for (const item of order) {
      solveOrder(item, results.order);
      results.order.checked++;
    }
  }

  for (const level of [1, 3, 5]) {
    for (const variant of [true, false]) {
      const item = app.SP15.make(seed, 'rotation', level, variant);
      assert.equal(item.expected, Number(same3D(item.a, item.b)));
      results.rotation.checked3D++;
    }
    if (seed < 80) {
      const item = app.DL16.make(seed, 'schedule', level);
      const valid = scheduleOrders.get(item.n).filter(order => acceptsSchedule(order, item.rules));
      assert.equal(valid.length, item.count);
      assert.ok(valid.length > 0);
      for (const order of valid) assert.ok(app.DL16.evaluate(item, order));
      results.order.checkedAcademy++;
      results.order.academyWithSeveralSchedules += Number(valid.length > 1);
    }
  }
}

function appearancesInCourse(type, identify) {
  const appearances = new Map();
  let lessons = 0;
  let seenAllBy;
  const bankSize = type === 'reading' ? app.reading.length : app.arguments.length;
  for (let day = 1; day <= app.DAYS; day++) {
    const position = app.curriculum(day, 'balanced').indexOf(type);
    if (position < 0) continue;
    const seed = (day * 10007 + app.IDS.indexOf(type) * 9973 + 123 + position * 37) >>> 0;
    const items = app.makeData(type, app.dayLevel(day), seed, 7).questions;
    lessons++;
    for (const item of items) add(appearances, identify(item));
    if (appearances.size === bankSize) seenAllBy ??= day;
  }
  return { lessons, seenAllBy, appearances };
}

function correctOptionLength(items) {
  let strictlyLongest = 0;
  let tiedForLongest = 0;
  for (const { key, alternatives } of items) {
    const maxAlternative = Math.max(...alternatives.map(text => text.length));
    strictlyLongest += Number(key.length > maxAlternative);
    tiedForLongest += Number(key.length === maxAlternative);
  }
  return { strictlyLongest, tiedForLongest };
}

const readingCourse = appearancesInCourse('reading', item => item.title);
const argumentCourse = appearancesInCourse('arguments', item => item.prompt);
function coverage(course) {
  const { appearances, ...rest } = course;
  const counts = [...appearances.values()];
  return { ...rest, prompts: counts.length, presentations: counts.reduce((a, b) => a + b, 0),
    min: Math.min(...counts), max: Math.max(...counts) };
}

const groupProblem = app.reading.find(([title]) => title === 'Пересечение групп');
const [n, firstLanguage, secondLanguage] = integers(groupProblem[1].replace('Двадцать', '20').replace('пятнадцать', '15'));
const feasibleIntersections = Array.from({ length: Math.min(firstLanguage, secondLanguage) + 1 }, (_, i) => i)
  .filter(both => both > 0 && n - (firstLanguage + secondLanguage - both) > 0);
assert.ok(feasibleIntersections.length);

const learnedPairs = new Map(app.CT17.cases.filter(c => c.school === 'argument').map(c => [c.id.slice(1), [...c.keys]]));
const heldOutCases = app.CT17.cases.filter(c => c.school !== 'argument');
const matchedChecks = heldOutCases.filter(c => app.CT17.score(c, {
  first: 1, last: 2, checks: learnedPairs.get(c.id.slice(1)),
})[1]).length;

console.log(JSON.stringify({
  seeds: [0, seedCount - 1],
  levels,
  ...results,
  roundingExamples: [...roundingExamples],
  reading: {
    bank: app.reading.length,
    lengthCue: correctOptionLength(app.reading.map(([, , , key, alternatives]) => ({ key, alternatives }))),
    course: coverage(readingCourse),
    groupProblem: {
      calculatedMinimum: Math.min(...feasibleIntersections),
      markedCorrect: Number(groupProblem[3]),
      choices: [groupProblem[3], ...groupProblem[4]].map(Number),
      scheduledPresentations: readingCourse.appearances.get(groupProblem[0]),
    },
  },
  critical: {
    baseBank: app.arguments.length,
    baseLengthCue: correctOptionLength(app.arguments.map(([, , key, a, b, c]) => ({ key, alternatives: [a, b, c] }))),
    course: coverage(argumentCourse),
    academyCases: app.CT17.cases.length,
    usuallyInsufficientAtFirst: app.CT17.cases.filter(c => c.first === 1).length,
    checksFromCaseId: { correct: matchedChecks, heldOut: heldOutCases.length },
  },
}, null, 2));
