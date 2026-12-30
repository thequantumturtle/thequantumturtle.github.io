"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const q = require("../assets/js/qt-measurement.js");

function close(actual, expected, tolerance = 1e-12) {
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    `expected ${actual} ≈ ${expected} (tolerance ${tolerance})`
  );
}

function seededRng(seed) {
  // Numerical Recipes LCG; deterministic for repeatable statistical tests.
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function sequenceRng(...values) {
  let index = 0;
  return () => {
    assert.ok(index < values.length, "sampler asked for an unexpected extra draw");
    return values[index++];
  };
}

test("classic browser script and CommonJS expose the same API", () => {
  const source = fs.readFileSync(path.join(__dirname, "../assets/js/qt-measurement.js"), "utf8");
  const browserContext = vm.createContext({});
  vm.runInContext(source, browserContext);
  assert.deepEqual(Object.keys(browserContext.QTMeasurement), Object.keys(q));
  close(browserContext.QTMeasurement.expectedWinRate(q.OPTIMAL_SETTINGS), q.QUANTUM_MAX);
  assert.ok(Object.isFrozen(q.OPTIMAL_SETTINGS));
  assert.ok(Object.isFrozen(q));
});

test("angles are real basis-vector degrees with the correct double-angle correlation", () => {
  const [u, v] = q.basisVectors(45);
  close(u[0], Math.SQRT1_2);
  close(u[1], Math.SQRT1_2);
  close(v[0], -Math.SQRT1_2);
  close(v[1], Math.SQRT1_2);
  for (const [alpha, beta, expected] of [
    [0, 0, 1],
    [30, 30, 1],
    [0, 45, 0],
    [22.5, -22.5, 0],
    [0, 90, -1],
    [-45, 45, -1],
    [0, 180, 1],
    [180, 270, -1],
    [0, -22.5, Math.SQRT1_2],
    [45, -22.5, -Math.SQRT1_2]
  ]) {
    close(q.correlation(alpha, beta), expected);
    close(q.correlation(beta, alpha), expected);
  }
  assert.ok(Number.isFinite(q.correlation(Number.MAX_VALUE, -Number.MAX_VALUE)));
});

test("known pure qubit probabilities and single fresh draw agree with the Born rule", () => {
  for (const [angle,p0] of [[0,1],[22.5,q.QUANTUM_MAX],[45,.5],[67.5,1-q.QUANTUM_MAX],[90,0],[180,1]]) {
    const p=q.singleProbabilities(0,angle);
    close(p.p0,p0);close(p.p1,1-p0);
  }
  for(let prepared=-90;prepared<=90;prepared+=15)for(let angle=-90;angle<=90;angle+=2.5){
    const [state]=q.basisVectors(prepared),[basis]=q.basisVectors(angle);
    const amplitude=state[0]*basis[0]+state[1]*basis[1];
    close(q.singleProbabilities(prepared,angle).p0,amplitude*amplitude);
  }
  assert.equal(q.sampleSingle(0,0,sequenceRng(.999)),0);
  assert.equal(q.sampleSingle(0,90,sequenceRng(0)),1);
  assert.equal(q.sampleSingle(0,45,sequenceRng(.1)),0);
  assert.equal(q.sampleSingle(0,45,sequenceRng(.9)),1);
  assert.throws(()=>q.sampleSingle(0,NaN),TypeError);
  assert.throws(()=>q.sampleSingle(0,0,()=>1),RangeError);
});

test("conditional Bob state reproduces every Bell joint probability and the 50/50 local marginal", () => {
  for (let alpha = -90; alpha <= 90; alpha += 2.5) {
    for (let beta = -90; beta <= 90; beta += 2.5) {
      const joint = q.jointProbabilities(alpha, beta);
      const a0 = q.conditionalBobState(alpha, beta, 0);
      const a1 = q.conditionalBobState(alpha, beta, 1);
      for (const [a, conditional] of [[0,a0],[1,a1]]) {
        assert.ok(conditional.stateAngle >= 0 && conditional.stateAngle < 180);
        close(q.correlation(alpha+90*a,conditional.stateAngle),1);
        close(conditional.p0,2*joint["p"+a+"0"]);
        close(conditional.p1,2*joint["p"+a+"1"]);
      }
      close((a0.p0+a1.p0)/2,.5);
      close((a0.p1+a1.p1)/2,.5);
    }
  }
  assert.deepEqual(q.conditionalBobState(0,0,0),{stateAngle:0,p0:1,p1:0});
  assert.deepEqual(q.conditionalBobState(0,0,1),{stateAngle:90,p0:0,p1:1});
  assert.throws(()=>q.conditionalBobState(0,0,2),RangeError);
  assert.throws(()=>q.conditionalBobState(NaN,0,0),TypeError);
  assert.throws(()=>q.conditionalBobState(0,NaN,0),TypeError);
});

test("joint distribution matches Born probabilities for the real-basis |Φ+> state", () => {
  // Exhaustive grid through all available 2.5-degree slider values.
  for (let alpha = -90; alpha <= 90; alpha += 2.5) {
    for (let beta = -90; beta <= 90; beta += 2.5) {
      const alice = q.basisVectors(alpha);
      const bob = q.basisVectors(beta);
      const p = q.jointProbabilities(alpha, beta);
      let sum = 0;
      for (let a = 0; a < 2; a++) {
        for (let b = 0; b < 2; b++) {
          // Project the Bell state onto the tensor product of the chosen
          // basis vectors; amplitude is the vector dot product / sqrt(2).
          const amplitude = (alice[a][0] * bob[b][0] + alice[a][1] * bob[b][1]) / Math.SQRT2;
          close(p["p" + a + b], amplitude * amplitude);
          assert.ok(p["p" + a + b] >= 0 && p["p" + a + b] <= 1);
          sum += p["p" + a + b];
        }
      }
      close(sum, 1);
      close(p.p00 + p.p01, 0.5); // Alice's marginal is independent of beta.
      close(p.p00 + p.p10, 0.5); // Bob's marginal is independent of alpha.
      close(p.p10 + p.p11, 0.5);
      close(p.p01 + p.p11, 0.5);
      close(p.p00 + p.p11 - p.p01 - p.p10, q.correlation(alpha, beta));
    }
  }
});

test("CHSH win rule and known setting strategies", () => {
  const optimal = q.OPTIMAL_SETTINGS;
  for (let x = 0; x <= 1; x++) {
    for (let y = 0; y <= 1; y++) {
      close(q.pairCorrelation(x, y, optimal), (x & y) ? -Math.SQRT1_2 : Math.SQRT1_2);
      close(q.pairWinProbability(x, y, optimal), q.QUANTUM_MAX);
    }
  }
  close(q.expectedWinRate(optimal), q.QUANTUM_MAX);
  close(q.expectedWinRate({ a0: 0, a1: 0, b0: 0, b1: 0 }), q.CLASSICAL_MAX);
  close(q.expectedWinRate({ a0: 0, a1: 0, b0: 90, b1: 90 }), 0.25);
  close(q.QUANTUM_MAX, Math.cos(Math.PI / 8) ** 2);

  // Check that a full strategy grid obeys Tsirelson's bound in both directions.
  for (let a0 = -90; a0 <= 90; a0 += 22.5) {
    for (let a1 = -90; a1 <= 90; a1 += 22.5) {
      for (let b0 = -90; b0 <= 90; b0 += 22.5) {
        for (let b1 = -90; b1 <= 90; b1 += 22.5) {
          const w = q.expectedWinRate({ a0, a1, b0, b1 });
          assert.ok(w <= q.QUANTUM_MAX + 1e-12);
          assert.ok(w >= 1 - q.QUANTUM_MAX - 1e-12);
        }
      }
    }
  }
});

test("four shared settings affect only their own two CHSH question pairs", () => {
  const zero = { a0: 0, a1: 0, b0: 0, b1: 0 };
  const wins = settings => [0, 1, 2, 3].map(i => q.pairWinProbability(i >> 1, i & 1, settings));
  assert.deepEqual(wins(zero), [1, 1, 1, 0]);
  const dependencies = { a0: [0, 1], a1: [2, 3], b0: [0, 2], b1: [1, 3] };
  for (const [key, indices] of Object.entries(dependencies)) {
    const changed = wins({ ...zero, [key]: 45 });
    const actual = changed.flatMap((v, i) => Math.abs(v - wins(zero)[i]) > 1e-12 ? [i] : []);
    assert.deepEqual(actual, indices);
    for (const i of indices) close(changed[i], .5);
  }
  const partial = { ...zero, a1: 45, b0: 22.5 };
  const expected = wins(partial);
  close(expected[0], q.QUANTUM_MAX);
  close(expected[1], 1);
  close(expected[2], q.QUANTUM_MAX);
  close(expected[3], .5);
  close(q.expectedWinRate(partial), expected.reduce((a, b) => a + b) / 4);
});

test("all local deterministic strategies obey the 75% ceiling", () => {
  let optimalCount = 0;
  for (let table = 0; table < 16; table++) {
    const answers = [table & 1, (table >> 1) & 1, (table >> 2) & 1, (table >> 3) & 1];
    let won = 0;
    for (let x = 0; x <= 1; x++) {
      for (let y = 0; y <= 1; y++) {
        won += Number((answers[x] ^ answers[2 + y]) === (x & y));
      }
    }
    assert.ok(won / 4 <= q.CLASSICAL_MAX);
    if (won === 3) optimalCount++;
  }
  assert.equal(optimalCount, 8);
});

test("exact sample edges for perfectly correlated and anticorrelated bases", () => {
  assert.deepEqual(q.sampleMeasurement(0, 0, sequenceRng(0, 0.99999)), { a: 0, b: 0 });
  assert.deepEqual(q.sampleMeasurement(0, 0, sequenceRng(0.5, 0.99999)), { a: 1, b: 1 });
  assert.deepEqual(q.sampleMeasurement(0, 90, sequenceRng(0, 0)), { a: 0, b: 1 });
  assert.deepEqual(q.sampleMeasurement(0, 90, sequenceRng(0.5, 0)), { a: 1, b: 0 });
  for (const aDraw of [0.1, 0.9]) {
    for (const bDraw of [0.1, 0.9]) {
      const result = q.sampleRound(1, 1, q.OPTIMAL_SETTINGS, sequenceRng(aDraw, bDraw));
      assert.equal(result.won, result.a !== result.b);
    }
  }
  assert.deepEqual(q.randomQuestionPair(sequenceRng(0, 0.5)), { x: 0, y: 1 });
  assert.deepEqual(q.randomQuestionPair(sequenceRng(0.5, 0)), { x: 1, y: 0 });
});

test("seeded measurement samples match theoretical joint outcomes and independent local marginals", () => {
  const rng = seededRng(20261227);
  const n = 50000;
  for (let x = 0; x < 2; x++) {
    for (let y = 0; y < 2; y++) {
      for (const settings of [
        q.OPTIMAL_SETTINGS,
        { a0: -40, a1: 72.5, b0: 15, b1: -82.5 }
      ]) {
        const probs = q.jointProbabilities(settings["a" + x], settings["b" + y]);
        const counts = { p00: 0, p01: 0, p10: 0, p11: 0, won: 0 };
        for (let i = 0; i < n; i++) {
          const { a, b, won } = q.sampleRound(x, y, settings, rng);
          counts["p" + a + b]++;
          counts.won += Number(won);
          assert.equal(won, (a ^ b) === (x & y));
        }
        for (const key of Object.keys(probs)) close(counts[key] / n, probs[key], 0.012);
        close((counts.p00 + counts.p01) / n, 0.5, 0.012);
        close((counts.p00 + counts.p10) / n, 0.5, 0.012);
        close(counts.won / n, q.pairWinProbability(x, y, settings), 0.012);
      }
    }
  }
});

test("independent uniform questions and batch samples converge on the expected optimal advantage", () => {
  const rng = seededRng(824193);
  const n = 200000;
  const counts = [0, 0, 0, 0];
  let quantumWins = 0;
  let classicalWins = 0;
  for (let i = 0; i < n; i++) {
    const { x, y } = q.randomQuestionPair(rng);
    counts[x * 2 + y]++;
    classicalWins += Number(!(x & y));
    quantumWins += Number(q.sampleRound(x, y, q.OPTIMAL_SETTINGS, rng).won);
  }
  for (const count of counts) close(count / n, 0.25, 0.006);
  close(quantumWins / n, q.QUANTUM_MAX, 0.006);
  close(classicalWins / n, q.CLASSICAL_MAX, 0.006);
  assert.ok(quantumWins > classicalWins);
});

test("invalid angles, question bits, settings and random draws fail explicitly", () => {
  for (const invalid of [null, "0", NaN, Infinity, -Infinity, undefined, {}]) {
    assert.throws(() => q.correlation(invalid, 0), TypeError);
    assert.throws(() => q.jointProbabilities(0, invalid), TypeError);
  }
  for (const invalid of [null, "0", NaN, -1, 2, true, undefined]) {
    assert.throws(() => q.pairWinProbability(invalid, 0, q.OPTIMAL_SETTINGS), RangeError);
    assert.throws(() => q.sampleRound(0, invalid, q.OPTIMAL_SETTINGS), RangeError);
  }
  for (const invalid of [null, undefined, {}, { a0: 0, a1: 45, b0: 22.5, b1: "22.5" }]) {
    assert.throws(() => q.expectedWinRate(invalid), TypeError);
  }
  for (const invalid of [1, -0.1, NaN, Infinity, "0.2", undefined]) {
    assert.throws(() => q.sampleMeasurement(0, 0, () => invalid), RangeError);
  }
  assert.throws(() => q.randomQuestionPair(null), TypeError);
  assert.throws(() => q.sampleMeasurement(0, 0, () => 1), RangeError);
});

test("guided measurements defer Bob's outcome until his final setting", () => {
  assert.equal(q.sampleAlice(() => 0), 0);
  assert.equal(q.sampleAlice(() => .4999), 0);
  assert.equal(q.sampleAlice(() => .5), 1);
  assert.equal(q.sampleAlice(() => .9999), 1);
  for (const a of [0, 22.5, 45, 90, -45]) {
    for (const bit of [0, 1]) {
      assert.equal(q.sampleBob(a, a, bit, () => .9999), bit);
      assert.equal(q.sampleBob(a, a + 90, bit, () => 0), 1 - bit);
      for (const b of [0, 17.5, 32.5, 45, 90, -45]) {
        const p = q.conditionalBobState(a, b, bit).p0;
        let count = 0;
        for (let i = 0; i < 1000; i++) {
          count += Number(q.sampleBob(a, b, bit, () => (i + .5) / 1000) === 0);
        }
        close(count/1000, p, .001);
      }
    }
  }
  assert.throws(() => q.sampleAlice(() => 1), RangeError);
  assert.throws(() => q.sampleBob(0, 0, 2), RangeError);
  assert.throws(() => q.sampleBob(0, NaN, 0), TypeError);
});
