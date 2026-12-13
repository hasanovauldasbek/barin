const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const source = path.join(__dirname, '../source');
const files = ['engine', 'quality', 'learning52', 'protocol53', 'protocol27'];
const code = files.map(name => fs.readFileSync(path.join(source, name + '.js'), 'utf8')).join('\n');
const makeData = vm.runInNewContext(code + '\nmakeData');

const levels = [1, 201, 301, 501, 1000];
const practiceProtocol = 27;
const correctOption = item => item.choices[item.answer];

test('new group-intersection question grades six and explains how to reach it', () => {
  let matched = 0;
  for (let seed = 0; seed < 40; seed++) {
    const original = makeData('reading', 201, seed, 7).questions;
    const revised = makeData('reading', 201, seed, practiceProtocol).questions;
    assert.deepEqual(Array.from(revised, item => item.title), Array.from(original, item => item.title));
    for (const [index, question] of revised.entries()) {
      const legacy = original[index];
      if (question.title !== 'Пересечение групп') {
        assert.equal(JSON.stringify(question), JSON.stringify(legacy));
        continue;
      }
      matched++;
      const possible = [];
      for (let shared = 1; shared <= 15; shared++) {
        if (20 + 15 - shared < 30) possible.push(shared);
      }
      assert.match(question.study, /Хотя бы один сотрудник не владеет ни одним из двух языков/);
      assert.equal(correctOption(question), String(Math.min(...possible)));
      assert.equal(question.choices.length, 4);
      assert.deepEqual(Array.from(question.choices, Number).sort((a, b) => a - b), [5, 6, 7, 10]);
      assert.match(question.explain, /14.*9.*6.*1/);
      assert.equal(correctOption(legacy), '5');
      assert.match(legacy.study, /некоторые — ни одним/);
    }
  }
  assert.ok(matched > 0);
});

function independentSolution(item) {
  const [a, b, c] = item.prompt.match(/\d+/g).map(Number);
  const solve = {
    budget: () => b - a * c,
    rate: () => (a * b) * c,
    capacity: () => Math.floor((a + b - 1) / b),
    discount: () => a - a * b / 100,
    schedule: () => c + Math.max(a, b),
    average: () => 3 * a - b - c,
    ratio: () => (c * b) / a,
    constraints: () => Math.min(a, b),
  };
  return solve[item.family]();
}

function predictionCredit(distances, correctIndex) {
  const best = Math.min(...distances);
  return distances[correctIndex] === best ? 1 / distances.filter(distance => distance === best).length : 0;
}

test('practical logic grades four distinct plausible numbers without a fixed answer rank', () => {
  const byFamily = new Map();
  const positions = [0, 0, 0, 0];
  let closestToMean = 0;
  let closestPair = 0;
  for (let seed = 0; seed < 400; seed++) {
    for (const level of levels) {
      const original = makeData('applied', level, seed, 7).questions;
      const revised = makeData('applied', level, seed, practiceProtocol).questions;
      assert.equal(revised.length, 8);
      for (const [index, item] of revised.entries()) {
        assert.equal(item.prompt, original[index].prompt);
        const choices = Array.from(item.choices, Number);
        const expected = independentSolution(item);
        assert.equal(Number(correctOption(item)), expected, item.prompt);
        assert.equal(choices.length, 4);
        assert.equal(new Set(choices).size, 4);
        assert.ok(choices.every(n => Number.isSafeInteger(n) && n >= 0), item.prompt);
        if (!byFamily.has(item.family)) byFamily.set(item.family, [0, 0, 0, 0]);
        const rank = choices.filter(n => n < expected).length;
        byFamily.get(item.family)[rank]++;
        positions[item.answer]++;
        const mean = choices.reduce((sum, choice) => sum + choice, 0) / choices.length;
        closestToMean += predictionCredit(choices.map(choice => Math.abs(choice - mean)), item.answer);
        const nearest = choices.map(choice => Math.min(
          ...choices.filter(other => other !== choice).map(other => Math.abs(other - choice))
        ));
        closestPair += predictionCredit(nearest, item.answer);
      }
    }
  }
  assert.equal(byFamily.size, 8);
  for (const [family, counts] of byFamily) {
    assert.ok(Math.min(...counts) >= 250 && Math.max(...counts) <= 760, family + ': ' + counts.join(', '));
  }
  const total = [0, 0, 0, 0].map((_, rank) =>
    [...byFamily.values()].reduce((sum, counts) => sum + counts[rank], 0)
  );
  assert.ok(Math.max(...total) <= 4800, 'overall numerical rank: ' + total.join(', '));
  assert.ok(Math.max(...positions) <= 4800, 'overall button position: ' + positions.join(', '));
  assert.ok(closestToMean <= 5600 && closestPair <= 5600);
  console.log('16,000 keys; sorted ranks', total, 'and button positions', positions);
  console.log('Choice-only credit by proximity to the mean and nearest pair', closestToMean, closestPair);
});

test('legacy protocols reproduce the baseline exercises', () => {
  const fixtures = [
    [4, 'reading', '2f7597616619b711ac846545e9ca0a1f458a2dd9f90dab63a44f361c86bcc93b'],
    [4, 'applied', 'ee8931b5c6ead6c7dd356a1514051a9e27eee4f43a50c43b70b8485c87d11a54'],
    [5, 'reading', '2f7597616619b711ac846545e9ca0a1f458a2dd9f90dab63a44f361c86bcc93b'],
    [5, 'applied', 'ee8931b5c6ead6c7dd356a1514051a9e27eee4f43a50c43b70b8485c87d11a54'],
    [6, 'reading', '0035981f7781968c8bf56af5040a15dbe2a35621a10483cc662793ae5053d681'],
    [6, 'applied', '454a0475c90be80688c5214f782100c327ed0f35a59feca3219db8ceaa926ac4'],
    [7, 'reading', '17d9f01cf530b5535ad13dd4cc96ab338779f0d1c38971a540eab59b22b94914'],
    [7, 'applied', '454a0475c90be80688c5214f782100c327ed0f35a59feca3219db8ceaa926ac4'],
  ];
  for (const [protocol, type, expected] of fixtures) {
    const cases = [1, 201, 501, 1000].flatMap(level =>
      [0, 1, 413, 4294967295].map(seed => makeData(type, level, seed, protocol))
    );
    assert.equal(createHash('sha256').update(JSON.stringify(cases)).digest('hex'), expected, protocol + ' ' + type);
  }
});
