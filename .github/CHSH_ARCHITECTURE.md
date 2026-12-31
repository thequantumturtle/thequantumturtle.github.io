# Alice & Bob's Quantum Challenge: architecture and scientific contract

Reference baseline: [merged PR #100](https://github.com/thequantumturtle/thequantumturtle.github.io/pull/100), 30 December 2026. Live learning page: [Alice & Bob's Quantum Challenge](https://thequantumturtle.github.io/learn/chsh-game/). This describes the current implementation and constraints for the next stage, not a claim of hardware execution or a complete quantum simulator.

## 1. What the experience teaches

The learner plays Alice; Bob is a teammate. An independent referee sends each player a private bit, then compares their answers. The game builds from local deterministic plans to single-qubit measurement, an openly observed shared state, four pre-agreed quantum settings and the competitive game. Open practice does not count toward competitive results.

## 2. Mathematical conventions

The model covers real linear measurement bases for the Bell state `|Φ+⟩ = (|00⟩ + |11⟩)/√2`. It is a classical simulation of these quantum probabilities, not actual quantum hardware, arbitrary complex-state simulation, or a loophole-free physical Bell test.

- Angles are **basis-vector angles in degrees**, not Bloch-sphere polar angles. The 0 vector is `(cos θ, sin θ)`, the 1 vector is `(-sin θ, cos θ)`; their directions differ by 90°. The probabilities have period 180°; a global sign is physically irrelevant. For this real great-circle convention a θ basis-vector turn corresponds to a 2θ Bloch-vector turn.
- A known single-qubit state prepared at angle s and measured at angle m has P(0) = cos²(s − m), P(1) = sin²(s − m), with trigonometric arguments converted from degrees. Alignment yields 100%/0%; a 45° gap yields 50%/50%; a 90° gap yields 0%/100%.
- For the Bell pair and measurement angles α, β, define E = cos(2(α − β)). P(00) = P(11) = (1 + E)/4; P(01) = P(10) = (1 − E)/4. Each player's marginal before measurement, for independently fixed settings, is 50%/50%; P(match) = (1 + E)/2 = cos²(α − β).
- Knowing Alice's bit a, Bob's conditional state direction is (α + 90° × a) modulo 180°. His predicted P(b=0 | a) follows the single-qubit formula with that direction and β. Once Alice's outcome is known, incompatible joint branches have zero weight, and compatible rows renormalize to sum to one. When both are known, the actual row has weight one in the known-information display.
- Bob without Alice's result cannot use the conditioned prediction. At known aligned settings, after Bob measures, he can infer Alice’s correlated bit; that inference is not evidence of a signal or control over the random result. His reduced state before his own measurement is maximally mixed; he sees a 50/50 distribution at any independently chosen fixed setting. An observer who knows Alice's result can update predictions without implying physical transmission, a preferred measurement order, or control of Bob's bit. Either can measure first. In the shared practice, the learner can control both settings; those controls do not represent a permitted communication strategy in CHSH.

| Relative basis-vector angle | Fresh pairs match | Fresh pairs differ | Joint distribution (00, 01, 10, 11) |
| --- | ---: | ---: | --- |
| 0° | 100% | 0% | 50%, 0%, 0%, 50% |
| 22.5° | 85.36% | 14.64% | 42.68%, 7.32%, 7.32%, 42.68% |
| 45° | 50% | 50% | 25%, 25%, 25%, 25% |
| 67.5° | 14.64% | 85.36% | 7.32%, 42.68%, 42.68%, 7.32% |
| 90° | 0% | 100% | 0%, 50%, 50%, 0% |

Probabilities and expected rates are theoretical; sampled frequencies fluctuate. A shared classical bit can match perfectly at one setting, so the aligned-pair demonstration alone does not establish quantum advantage.

### Competitive rules and settings

Each referee question x and y is independently uniform in {0,1}. Alice answers a and Bob answers b. The winning condition is `a XOR b = x AND y`.

| x | y | Win if |
| --- | --- | --- |
| 0 | 0 | Match |
| 0 | 1 | Match |
| 1 | 0 | Match |
| 1 | 1 | Differ |

A local deterministic strategy chooses a0, a1, b0, b1 answer bits before the round. The four parity constraints are inconsistent: XORing all left sides cancels each bit twice but XORing all right sides gives 1. Therefore no deterministic strategy satisfies all four. With independent uniform questions, the best classical expected win rate is 75%; shared randomness cannot improve that ceiling because it mixes such deterministic strategies.

The quantum plan chooses four basis angles a0, a1, b0, b1 before any questions, reused across the four question pairs. Only the player's own question selects their agreed setting. The pair win probability is (1 + (−1)^(xy) E)/2. Average it over all four equally likely pairs. The `QTMeasurement.OPTIMAL_SETTINGS` are Alice 0° and 45°; Bob 22.5° and −22.5°; the four relevant relative gaps are 22.5°, 22.5°, 22.5°, and 67.5° (last needs difference). The ideal quantum maximum is (2 + √2)/4 ≈ 85.36%. Not every quantum plan beats 75%, and a short classical or quantum sample can exceed or fall below its expectation. Do not claim experimental proof of Bell nonlocality from a classical simulator.

No players may communicate or choose their measurement setting based on the other player's question/result after separation. Every competitive round uses a fresh entangled pair. Do not reuse practice samples or allow the shared-observer view in competitive rounds.

## 3. Implementation map

| File | Actual responsibility |
| --- | --- |
| [`_pages/chsh-game.html`](../_pages/chsh-game.html) | Jekyll page (permalink `/learn/chsh-game/`); HTML, scoped CSS, classical/quantum controllers, chapter navigation, timers, sampling and statistics. The controller is still largely inline. |
| [`assets/js/qt-measurement.js`](../assets/js/qt-measurement.js) | Pure real-basis math, input validation and RNG-injectable sampling; browser global `QTMeasurement` plus CommonJS exports for tests. |
| [`assets/js/chsh-measurement-view.js`](../assets/js/chsh-measurement-view.js) | `ChshQvis` SVG/DOM instruments, probability channels, local and joint diagrams, measured indicators and pulses. Renders supplied permitted state; does not choose random outcomes. |
| [`assets/js/chsh-story.js`](../assets/js/chsh-story.js) | `ChshStage` presentation-only story scenes; filters already displayed values through `publicBits` by phase, updates captions and accessible summary. It does not own the rules or full game state. |
| [`tests/`](../tests/) and [workflow](workflows/chsh-browser-tests.yml) | Mathematical, DOM, story and Jekyll-built browser regression. |

### Model API and test seams

- `singleProbabilities(preparedAngle, measurementAngle)`, `sampleSingle(..., rng)`.
- `jointProbabilities(alpha, beta)`, `conditionalBobState(alpha, beta, aliceBit)`.
- `sampleAlice(rng)` draws exactly one unbiased bit in the guided pair lesson. `sampleBob(alpha, beta, aliceBit, rng)` draws parity at Bob's final setting. Do not call the latter at Alice's measurement.
- `sampleMeasurement(alpha, beta, rng)` makes the two independent draws needed to sample the joint distribution at fixed settings; used for batch practice and by `sampleRound`. Its internal ordering is a sampling convenience, not a causal claim.
- `pairWinProbability(x, y, settings)`, `expectedWinRate(settings)`, `sampleRound(x, y, settings, rng)`, `randomQuestionPair(rng)`. Reject invalid bits/non-finite angles/out-of-range RNG draws. The referee questions are independent of settings and outcomes.
- Sampling thresholds use RNG values in [0,1). Inject RNG for deterministic endpoints, transitions, and seeded statistical checks; test the same displayed distribution that the sampler actually uses.

### Guided lesson state and ownership

Page controller uses `data-match-view`, `data-journey-phase` and `data-lesson-step`; read exact identifiers before modifying code. `lessonAngle`/ `lessonBobAngle` select settings, `lessonPending` holds only disclosed Alice bit and captured angle A, `lessonLast` holds the completed pair, `lessonSamples` groups by actual `angleA|angleB`. Single-qubit calibration uses separate `singleSamples` keyed by `prepared|angle`. No practice sample becomes a competitive win.

| Lesson step | State / behavior | Editable settings |
| --- | --- | --- |
| `lesson-single` | Known prepared qubit, expected branch chances and repeat observations; preparation control opens after initial measurement via unlock. | Measuring angle, then preparation angle after unlock. |
| `lesson-receive` | Receive a fresh entangled pair, no assigned local pure directions. | None. |
| `ready` in `lesson-practice` | Fresh joint distribution; both marginals 50/50. First example starts fixed at 0° for each. | Both available for subsequent pairs. |
| `alice-measuring` → `alice-pulse` | Animate inlet; draw Alice only when the result is revealed; retain {a, angleA}. | Both disabled during animation. |
| `alice-result` | Alice known, Bob unmeasured; joint conditional distribution and Bob's predicted input arrow. | Alice locked to captured angle; Bob may change independently of outcome sampling. |
| `bob-measuring` → `bob-pulse` | Capture final Bob angle; draw Bob only at his reveal; commit exactly once under actual (A,B). | Both disabled during animation. |
| `pair-result` | Known measured row and both detectors; fresh-pair rate stays an expectation. | Both adjust for a fresh pair; changing a setting clears current-result highlight, preserves stored history. |
| `batch-measuring` | Eight fresh fixed-setting pairs; count only after sample commitment. | Locked during batch; no batch/plan while a pair awaits Bob. |
| `lesson-plan` | Alice’s settings are matrix row headers; Bob’s are column headers. Each setting selects the two linked question pairs and a persistent slider. The expected average and 75% marker update without sampling. The live pair inspector sits alongside the matrix and slider and shows which referee question picks each preset angle, the shortest basis-angle gap modulo 180°, and the fresh-pair joint distribution with exactly two winning paths marked. Their chance sum is the selected pair’s win probability; selecting an unrelated setting chooses the first linked pair, and selecting an unrelated pair selects its Alice setting. Selecting a linked pair retains the active setting. No angle changes on selection; hints and best-known settings are secondary. | Four shared settings, one active slider, until agreement. |

The first Alice result reveals both practice angle controls; subsequent turns allow setting Alice's basis before each fresh pair. Bob's arrow is the conditional direction inferred from the already-known Alice bit and her measured angle, not a new prepared direction selected by Bob. His slider changes only his tool angle and conditional chances. After his measurement, that arrow refers to the prior predicted input, not his final collapsed state.

Draw timing differs intentionally by activity: single-qubit calibration, fixed-setting batches and competitive rounds may sample internally at the action and reveal/commit after a guarded animation; the split guided pair specifically defers each draw to that player’s reveal, allowing Bob’s final setting to change between readings. The core invariant is no premature public result or duplicate commit, with no Bob draw before his own measurement in the split pair.

The practice joint diagram is primary: before measurement all four rows can carry probability; once Alice is known only the compatible two rows retain conditional weight; once Bob is known the measured row is highlighted and the column heading changes from Chance to Known. Local cards are supporting marginals of the shared prediction (known Alice 100%/0%; Bob conditional, then known). Fresh-pair expectation stays separate. `renderSingleExperiment` draws compact local cards; `renderJointSystem` draws joint branches; both update persistent SVGs. Keep source labels/angle numerals inside their allotted geometry, including long values at 320px width.

Timers (`journeyAfter`, `stopJourneyTimer` and token invalidation) guard chapter changes. During current pair animations the inlet lasts 500 ms and the result pulse/hold 1050 ms; reduced motion skips lengthy waits while retaining semantics. Leaving before reveal cancels an unseen sample; leaving after Alice's reveal retains her result, and after Bob's reveal retains the committed pair. Stable chapter navigation resumes the visible result; explicit back/reset actions may discard the in-progress pair as documented in the page. Avoid stale timer commits, accidental rerolls or scroll oscillation. Repeat/slider/measurement updates do not intentionally scroll; align on entry/re-entry only.

### Competitive state path

After agreement, `journeySettings` snapshots the four angles. `receive → separate → dealing → answer → measuring → result → comparison` is the quantum competition path. In the answer phase Alice sees only her own question and locked measurement setting; Bob's private question, setting and outcome are not passed into the visible renderer. Results become available at the referee's comparison only. Both competitive cards reuse the same compact local SVG measurement flow as guided practice: before reveal Alice sees her 50/50 local channels and locked basis, while Bob's compact private shell contains no actual basis, probability or outcome data. After reveal each card shows the known measured result (100%/0%), not its pre-measurement chances. No joint observer diagram is used in the competitive phase. `journeyPlayed` stores each committed manual referee result exactly once; `journeyLastRound` identifies the latest result. A visible wall represents continued separation; next round deals a fresh pair and private questions without replaying separation. The tally counts completed rounds, and `journeyTen` caches all manual rounds plus only enough simulated rounds to reach ten. Ten manual results automatically open the comparison. Chapter changes during measurement discard the unseen sample, retaining the private question and committed history. Back from the cached comparison reopens the last referee result without allowing further rounds in that match. The 1,000-round comparison samples fresh rounds. Classical comparison uses the fixed all-zero baseline for the same random questions, whose expectation is the classical optimum. The referee verdict names the actual question pair, required relation and measured answers, while the fresh-pair chance remains a prediction. The timed reveal does not intentionally scroll. Comparison shows expected rates separately from observed rates and counts; the final guided retry copies the agreed angles back into the planner, clears competitive results, and requires a new agreement. Competitive draws use `sampleRound`, not the adjustable guided-pair experiment.

In open planning only, `renderJointSystem` accepts a `winParity` option (0 for match, 1 for differ) and reserves a column for predicted WIN labels. It does not light any measured detectors. The selected pair shows both undirected tool 0 axes and their shortest gap; these are tool directions, not two prepared local qubit states. Win chances use the underlying joint model, not the rounded branch labels.

The draft four-setting plan lives in `lessonSettings`; `lessonPlanSetting` selects the active slider, and `lessonPair` selects the public pair preview. `journeySettings` is a copy taken at agreement. The guided ready screen recaps the four locked angles before separation; the recap is cleared before private questions arrive. The planner is disabled and its handlers are phase-guarded outside the planning stage. The classical scene uses `ChshStage.publicBits` to mask values by phase, including accessibility text. In a browser simulation central JS necessarily contains private model values; the boundary here is educational UI privacy, not cryptographic secrecy. Do not reveal private values as text, datasets, aria labels, hidden markup, animation timing or a conditional preview before they are allowed.

The page also retains optional older advanced/classical/quantum lab flows (e.g. `journeyToLab`, `selectMode`, `play` and `reset`). This reference focuses on the guided journey; preserve those alternate modes and exercise the existing core game regression when changing the shared controller or model.

## 4. Regression map and acceptance examples

| Test | Main checks |
| --- | --- |
| [`test_qt_measurement.js`](../tests/test_qt_measurement.js) | Angle conventions, normalization, exact limits, conditional sampling, deterministic bounds, seeded convergence, classical/quantum maxima and validation. |
| [`test_chsh_measurement_view.js`](../tests/test_chsh_measurement_view.js) | SVG identity/geometry, widths and labels, zero endpoints, conditional arrows, checks, privacy and reduced motion. |
| [`test_chsh_story.js`](../tests/test_chsh_story.js) | Story phases and public/private bit masking. |
| [`test_chsh_game.py`](../tests/test_chsh_game.py) | Core game, math integration and competitive scenarios on Jekyll build. |
| [`test_chsh_story_browser.py`](../tests/test_chsh_story_browser.py) | Five viewport sizes, guided flow, practice controls, state persistence, animations, scroll stability, navigation, private DOM and comparison. |

Specific regression: start with α=90°, β=0° and deterministic Alice=1. Her bit stays 1 as Bob turns β from 0° (predicted Bob=0 certain) to 45° (50/50) to 90° (predicted Bob=1 certain). No Bob draw happens during edits. The final sample is (1,1), logged at (90°,90°), not (90°,0°). The conditional predicted state direction stays 0°. A different history at (90°,0°) must be preserved.

For release follow the [engineering playbook](QUANTUM_TURTLE_ENGINEERING.md). Baseline PR #100 passed its [final browser CI](https://github.com/thequantumturtle/thequantumturtle.github.io/actions/runs/52712354608) and screenshot review; real iPhone Safari behavior was not independently verified by automated Chromium. Do not claim physical-device verification without a real-device playtest.

## 5. Four-setting planner acceptance criteria

The planner is open exploration with no samples, followed by agreement and private questions. Preserve the single and pair lessons, and revisit the result comparison in a separate stage. See the [instructor guide](CHSH_INSTRUCTOR_GUIDE.md) for the learning sequence. Verify the planner at each release:

- Make all four pre-agreed setting identities easy to locate; make it clear that editing a0 affects pairs 00 and 01, a1 affects 10 and 11, b0 affects 00 and 10, and b1 affects 01 and 11. Preserve the model's four settings rather than introducing independent settings per pair.
- With all angles 0°, the pair win chances are 100%, 100%, 100%, and 0%, averaging 75%. Setting a1 to 45° changes only 10 and 11 to 50%; setting b0 to 22.5° updates only 00 and 10. The best-known setting yields approximately 85.36% for each pair. Test selections, settings persistence and agreement snapshot without drawing practice or competitive samples while planning.
- Keep each question pair's match/differ requirement, live predicted joint channels and the overall predicted rate visible alongside the controls; use a single primary Agree action. The matrix positions Alice’s two settings at the row headers and Bob’s at the column headers.
- Test planner readability, stable controls, scrolling, privacy after agreement and accessibility at the five regression sizes. A deliberate manual scroll at 320px is acceptable. Inspect rendered shots and verify the actual phone experience before claiming Safari support.
