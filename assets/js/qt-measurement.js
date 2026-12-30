/* Real-basis measurements of the two-qubit Bell state |Φ+>.
 *
 * Input angles are basis-vector angles in degrees, NOT Bloch-sphere angles.
 * A local outcome bit identifies a basis vector; 0 = (cos θ, sin θ),
 * 1 = (-sin θ, cos θ). All pair outcomes are sampled centrally from the
 * joint distribution. This is a classical simulation of quantum statistics,
 * not a physical measurement or a protocol for sending information.
 */
(function (root) {
  "use strict";

  const OPTIMAL_SETTINGS = Object.freeze({ a0: 0, a1: 45, b0: 22.5, b1: -22.5 });
  const CLASSICAL_MAX = 3 / 4;
  const QUANTUM_MAX = (2 + Math.SQRT2) / 4;
  const DEG_TO_RAD = Math.PI / 180;

  function basisAngle(angle, name) {
    if (typeof angle !== "number" || !Number.isFinite(angle)) {
      throw new TypeError(name + " must be a finite numeric angle in degrees");
    }
    return angle;
  }

  function bit(value, name) {
    if (value !== 0 && value !== 1) {
      throw new RangeError(name + " must be 0 or 1");
    }
    return value;
  }

  function checkSettings(settings) {
    if (!settings || typeof settings !== "object") {
      throw new TypeError("settings must supply the four numeric angles a0, a1, b0, b1");
    }
    for (const key of ["a0", "a1", "b0", "b1"]) {
      basisAngle(settings[key], key);
    }
  }

  function draw(rng) {
    if (typeof rng !== "function") throw new TypeError("rng must be a function");
    const result = rng();
    if (typeof result !== "number" || !Number.isFinite(result) || result < 0 || result >= 1) {
      throw new RangeError("rng must return a number in [0, 1)");
    }
    return result;
  }

  function basisVectors(angleDegrees) {
    const radians = (basisAngle(angleDegrees, "angleDegrees") % 360) * DEG_TO_RAD;
    const c = Math.cos(radians);
    const s = Math.sin(radians);
    return [[c, s], [-s, c]];
  }

  function correlation(alphaDegrees, betaDegrees) {
    // Reduce each angle before subtracting to keep the calculation finite
    // even for very large finite inputs; E has a period of 180 degrees.
    const alpha = basisAngle(alphaDegrees, "alphaDegrees") % 180;
    const beta = basisAngle(betaDegrees, "betaDegrees") % 180;
    return Math.cos(2 * (alpha - beta) * DEG_TO_RAD);
  }

  // A separate, known pure real-basis qubit, not a half of an entangled pair.
  function singleProbabilities(preparedAngle, measurementAngle) {
    const p0 = (1 + correlation(preparedAngle, measurementAngle)) / 2;
    return { p0, p1: 1 - p0 };
  }

  function sampleSingle(preparedAngle, measurementAngle, rng = Math.random) {
    return draw(rng) < singleProbabilities(preparedAngle, measurementAngle).p0 ? 0 : 1;
  }

  // In the real-basis |Φ+> model, conditioning on Alice's known outcome
  // gives Bob the corresponding basis vector (up to an irrelevant sign).
  // Bob's unconditioned reduced state remains I/2 for either measurement.
  function conditionalBobState(alphaDegrees, betaDegrees, aliceBit) {
    bit(aliceBit, "aliceBit");
    const alpha = basisAngle(alphaDegrees, "alphaDegrees") % 180;
    const stateAngle = ((alpha + 90 * aliceBit) % 180 + 180) % 180;
    return { stateAngle, ...singleProbabilities(stateAngle, betaDegrees) };
  }

  function jointProbabilities(alphaDegrees, betaDegrees) {
    // E = P(same) - P(different). The two outcomes of each parity are
    // equally likely because each reduced quantum state is maximally mixed.
    const e = correlation(alphaDegrees, betaDegrees);
    const same = (1 + e) / 4;
    const different = (1 - e) / 4;
    return { p00: same, p01: different, p10: different, p11: same };
  }

  // For the guided exploration only: first reveal one unbiased bit, then
  // apply the final Bob setting to the conditional distribution. No Bob
  // outcome is sampled until his own measurement.
  function sampleAlice(rng = Math.random) {
    return draw(rng) < 0.5 ? 0 : 1;
  }

  function sampleBob(alphaDegrees, betaDegrees, aliceBit, rng = Math.random) {
    bit(aliceBit, "aliceBit");
    const pSame = (1 + correlation(alphaDegrees, betaDegrees)) / 2;
    return draw(rng) < pSame ? aliceBit : 1 - aliceBit;
  }

  function sampleMeasurement(alphaDegrees, betaDegrees, rng = Math.random) {
    const pSame = (1 + correlation(alphaDegrees, betaDegrees)) / 2;

    // Two fresh independent draws: the first selects Alice's unbiased
    // outcome; the second selects parity for this central joint sample.
    // This draw order is a sampling convenience, not a signal sent
    // from Alice to Bob, nor a time ordering of physical measurements.
    const a = draw(rng) < 0.5 ? 0 : 1;
    const b = draw(rng) < pSame ? a : 1 - a;
    return { a, b };
  }

  function pairCorrelation(x, y, settings) {
    bit(x, "x");
    bit(y, "y");
    checkSettings(settings);
    return correlation(settings["a" + x], settings["b" + y]);
  }

  function pairWinProbability(x, y, settings) {
    const e = pairCorrelation(x, y, settings);
    // CHSH winning condition: a XOR b = x AND y.
    return (1 + ((x & y) ? -e : e)) / 2;
  }

  function expectedWinRate(settings) {
    let total = 0;
    for (let x = 0; x < 2; x++) {
      for (let y = 0; y < 2; y++) {
        total += pairWinProbability(x, y, settings);
      }
    }
    // Referee's two questions are independent and uniformly random.
    return total / 4;
  }

  function sampleRound(x, y, settings, rng = Math.random) {
    bit(x, "x");
    bit(y, "y");
    checkSettings(settings);
    const { a, b } = sampleMeasurement(settings["a" + x], settings["b" + y], rng);
    return { a, b, won: (a ^ b) === (x & y) };
  }

  function randomQuestionPair(rng = Math.random) {
    // Independent referee draws, with no dependence on measurement settings.
    return { x: draw(rng) < 0.5 ? 0 : 1, y: draw(rng) < 0.5 ? 0 : 1 };
  }

  const api = Object.freeze({
    OPTIMAL_SETTINGS, CLASSICAL_MAX, QUANTUM_MAX,
    basisVectors, correlation, singleProbabilities, sampleSingle, conditionalBobState, jointProbabilities, sampleAlice, sampleBob, sampleMeasurement,
    pairCorrelation, pairWinProbability, expectedWinRate, sampleRound,
    randomQuestionPair
  });

  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.QTMeasurement = api;
})(globalThis);
