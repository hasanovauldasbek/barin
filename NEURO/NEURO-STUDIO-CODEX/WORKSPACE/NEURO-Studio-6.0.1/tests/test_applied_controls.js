const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const source = path.join(__dirname, '../source');
const files = ['engine', 'quality', 'learning52', 'protocol53', 'protocol27', 'protocol28', 'critical-cases'];
const code = files.map(name => path.join(source, name + '.js'))
  .map(file => fs.readFileSync(file, 'utf8')).join('\n');
const { makeData, CT17, IDS } = vm.runInNewContext(code + '\n;({ makeData, CT17, IDS })');
const levels = [1, 201, 301, 501, 1000];
const key = item => item.choices[item.answer];
const digest = data => createHash('sha256').update(JSON.stringify(data)).digest('hex');

function countOutcomes(item) {
  const [a, b, c, d] = item.prompt.match(/\d+/g).map(Number);
  if (item.family === 'conditional') {
    assert.equal(a, b + c);
    return [d, b];
  }
  const balls = [...Array(a).fill(true), ...Array(b).fill(false)];
  if (item.family === 'single') return [a, balls.length];
  if (item.family === 'complement') return [b, balls.length];

  let total = 0;
  let wanted = 0;
  for (const [i, first] of balls.entries()) {
    for (const [j, second] of balls.entries()) {
      if (item.family === 'without' && i === j) continue;
      wanted += Number(item.family === 'atleast' ? first || second : first && second);
      total++;
    }
  }
  return [wanted, total];
}

test('probability rounds from exact counts and preserves four distinct options', () => {
  const seedFromDay77 = (77 * 10007 + IDS.indexOf('probability') * 9973 + 123) >>> 0;
  const audited = makeData('probability', 1000, seedFromDay77, 28).questions[7];
  assert.match(audited.prompt, /^В коробке 7 красных и 13 синих/);
  assert.equal(key(audited), '12,3%');
  let midpoint = 0;
  let items = 0;
  for (const level of levels) {
    for (let seed = 0; seed < 400; seed++) {
      const revised = makeData('probability', level, seed, 28).questions;
      assert.equal(revised.length, 8);
      for (const item of revised) {
        const [wanted, total] = countOutcomes(item);
        const scaled = 1000 * wanted;
        const remainder = scaled % total;
        midpoint += Number(2 * remainder === total);
        const tenths = Math.floor(scaled / total) + Number(2 * remainder >= total);
        const expected = Math.floor(tenths / 10) + ',' + tenths % 10 + '%';
        assert.equal(key(item), expected, item.prompt);
        assert.equal(new Set(item.choices).size, 4);
        assert.ok(item.choices.every(choice => choice !== '0,0%' && choice !== '100,0%'));
        assert.match(item.prompt, /половину округлите вверх/);
        items++;
      }
    }
  }
  assert.equal(items, 16000);
  assert.equal(midpoint, 440);
  console.log(items, 'exact probability keys and', midpoint, 'midpoints');
});

test('order verification shows a single schedule with a neutral, balanced question', () => {
  let verified = 0;
  let satisfied = 0;
  let other = 0;
  for (const level of levels) {
    for (let seed = 0; seed < 400; seed++) {
      const original = makeData('order', level, seed, 7).questions;
      const revised = makeData('order', level, seed, 28).questions;
      assert.equal(revised.length, 8);
      for (const [index, item] of revised.entries()) {
        if (!['valid', 'invalid'].includes(original[index].family)) {
          assert.equal(JSON.stringify(item), JSON.stringify(original[index]));
          other++;
          continue;
        }
        assert.equal(item.family, 'check-order');
        const match = item.prompt.match(/Порядок ([А-Д](?: → [А-Д])+)\./);
        assert.ok(match, item.prompt);
        const shown = match[1].split(' → ');
        const edges = [...item.prompt.matchAll(/([А-Д]) раньше ([А-Д])/g)].map(m => m.slice(1));
        assert.ok(edges.length >= 2);
        assert.equal(shown.length, original[index].names.length);
        assert.deepEqual(shown.slice().sort(), Array.from(original[index].names).sort());
        const wrong = edges.filter(([a, b]) => shown.indexOf(a) > shown.indexOf(b));
        assert.deepEqual(Array.from(item.choices).sort(), ['Да, все выполнены', 'Нет, есть нарушения'].sort());
        assert.equal(key(item), wrong.length ? 'Нет, есть нарушения' : 'Да, все выполнены');
        for (const edge of wrong) assert.ok(item.explain.includes(edge.join(' раньше ')), item.explain);
        verified++;
        satisfied += Number(wrong.length === 0);
      }
    }
  }
  assert.equal(verified + other, 16000);
  assert.ok(verified >= 7500);
  assert.ok(satisfied / verified >= 0.47 && satisfied / verified <= 0.53);
  console.log(verified, 'single-schedule questions,', satisfied, 'acceptable schedules,', other, 'unchanged items');
});

test('the six-case pattern predicts no more than 20 percent of the shuffled check pairs', () => {
  const oldOrder = [0, 1, 2, 3];
  const cases = Array.from(CT17.cases);
  const sampleSize = 200;
  const presentation = (seed, index) => Array.from(
    CT17.checkOrder?.((seed * 31337 + index * 9973) >>> 0) ?? oldOrder
  );
  const visiblePair = (c, order) => order.flatMap((id, i) => c.keys.includes(id) ? [i] : []).join();
  const distinctOrders = new Set();
  let correct = 0;
  for (let seed = 0; seed < sampleSize; seed++) {
    const pairs = cases.map((c, i) => {
      const order = presentation(seed, i);
      assert.deepEqual(order.slice().sort(), oldOrder);
      distinctOrders.add(order.join());
      return visiblePair(c, order);
    });
    for (let i = 6; i < pairs.length; i++) correct += Number(pairs[i] === pairs[i % 6]);
  }
  assert.ok(correct <= sampleSize * (cases.length - 6) * 0.20, correct);
  assert.equal(distinctOrders.size, 24);
  assert.deepEqual(presentation(34, 4), presentation(34, 4));
  console.log(correct, 'case-number predictions out of', sampleSize * (cases.length - 6));
});

test('critical assessment stores the shown order with canonical check IDs and accepts legacy observations', () => {
  const scenario = CT17.byId('D06');
  const old = {
    version: 1, caseId: scenario.id, kind: 'control', first: scenario.first, last: scenario.last,
    checks: Array.from(scenario.keys), conf1: 60, conf2: 80, note: 'Анализ', ms: 123,
  };
  assert.equal(JSON.stringify(CT17.sanitize(old)), JSON.stringify(old));
  const revised = { ...old, version: 2, checkOrder: [2, 1, 3, 0] };
  const saved = CT17.sanitize(revised);
  assert.ok(saved);
  assert.equal(saved.version, 2);
  assert.deepEqual(Array.from(saved.checkOrder), revised.checkOrder);
  assert.deepEqual(Array.from(saved.checks), old.checks);
  assert.deepEqual(Array.from(CT17.score(scenario, saved)), [true, true, true]);
  assert.equal(CT17.sanitize({ ...revised, checkOrder: [0, 0, 2, 3] }), null);
  assert.equal(CT17.sanitize({ ...revised, checkOrder: [0, 1, 2] }), null);
  assert.equal(CT17.sanitize({ ...revised, checkOrder: [0, 1, 2, 5] }), null);
});

test('previous probability and order questions and the critical case bank reproduce their baseline', () => {
  const original = {
    probability: [
      '2a88077a0d5d4ce22948e90e370018191818d75fd55ae743bdd7ffeaf5727cd7',
      '7c6b69f2f5a88aa13ecdd0a3b8e2a6f4c235382c7860975f509276cec0304460',
    ],
    order: [
      '584f71e21971c1d1da382d06ec5163d6fe3365725916d360d435085ca42125be',
      'a11f7c0583ae66ab351121d1fd0bdce7ba80a5b1d0802d7a97264af029694141',
    ],
  };
  for (const type of Object.keys(original)) {
    for (const protocol of [4, 5, 6, 7, 27]) {
      const items = [1, 201, 501, 1000].flatMap(level =>
        [0, 1, 413, 4294967295].map(seed => makeData(type, level, seed, protocol))
      );
      assert.equal(digest(items), original[type][Number(protocol !== 4)], type + ' ' + protocol);
    }
  }
  assert.equal(digest(CT17.cases), 'a9cdc94f135492f9532ce79693995bec1334987cc24dd224ded988eb7a8826b5');
});
