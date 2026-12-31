# CHSH classroom guide (instructor draft)

**Activity:** [Alice & Bob's Quantum Challenge](https://thequantumturtle.github.io/learn/chsh-game/)  
**Audience:** curious beginners through introductory quantum computing courses, including CMU 17-617. No quantum programming prerequisite; a bit of probability is helpful.  
**Suggested duration:** 30–45 minutes (flexible). This draft describes the current lesson and proposes facilitation prompts; not all exercises are built-in tasks.

## Learning objectives

By the end, learners should be able to:

1. Explain the CHSH game's win rule and why local pre-agreed classical plans cannot win all four possible question pairs.
2. Change a single-qubit measurement basis and distinguish a chance from a measured outcome.
3. Explain why two entangled qubits can have correlated outcomes even though each player’s unconditioned local result is random.
4. Distinguish a shared conditional prediction from information an individual player knows, and explain why entanglement does not send a message.
5. Choose four measurement settings before private questions arrive, compare predicted and sampled win rates, and explain the ideal quantum advantage without claiming that every sample or every setting exhibits it.

## Lesson at a glance

| Time | Experience | Prompt and expected insight |
| --- | --- | --- |
| 5 min | **Meet Alice, Bob and the referee.** Read the rules. | “When do the players need to match? When do they need to differ?” Match except question pair 1,1. Each sees only their own question when separated. |
| 5–7 min | **Classical plan.** Try to win all four question pairs by agreeing on two answers each. | “Can you make all four work at once? Why not?” Local predetermined answers can satisfy at most three of four uniformly likely pairs. |
| 5–7 min | **Measure a qubit.** Begin at 0° and turn the tool to 45° and 90°. Repeat shots and unlock the prepared state after the first result. | “Can you make either bit certain? What controls the chance?” Only the relative basis-vector angle matters for this real-basis example. |
| 7–10 min | **Share an entangled pair.** Examine the four joint branches, then measure Alice, adjust Bob and measure Bob. Sample more at fixed settings. | “Which result is known now? Which are still possible? What changes as Bob turns?” The shared prediction updates, while Bob’s own premeasurement probabilities remain 50/50 without Alice’s result. |
| 5–7 min | **Plan four settings.** Select a setting in the row/column matrix, change its measurement angle, and notice the two outlined question pairs and live joint prediction. Try to beat 75%; optional hints and best-known angles are below the agreement button. | “Why can’t you choose an angle separately for every pair?” Each player has only two agreed settings, selected by their own private question. Same settings recur in multiple pairs. |
| 3–5 min | **Play the quantum game and compare samples.** Choose settings, agree before questions, play one trial, compare ten and 1,000 rounds. | “Does 10/10 prove the strategy is perfect? Does a loss disprove it?” Sample frequencies fluctuate around expectations; ideal quantum expected rate is about 85.36% versus classical 75%. |

## Hands-on investigation: fixed settings and conditional results

1. At aligned 0°/0°, predict possible pairs **00 or 11**. Ask why each separate qubit has a 50/50 chance before measurement, yet results always match.
2. Measure Alice, then turn Bob's tool while Alice's angle stays locked. Try matching, 45° apart and 90° apart within the available range (choose Alice at 0° or 90° if needed). Watch the conditional branch widths. Ask the learner to predict Bob's result or chance before pressing his measure button.
3. Reset to a fresh pair; use several measurements at fixed settings. Record both the expectation and observed count. With 22.5° separation, approximately 85.4% are expected to match; eight more pairs need not produce this exact frequency.
4. Ask whether Bob can tell from his own results whether Alice measured or which angle she chose. No: his local premeasurement chances stay 50/50 at a fixed setting. If they know they used the same angle, Bob can infer Alice’s bit from his own measured bit, but Alice cannot choose that random bit to send him a message. The shared display includes Alice’s known bit; it is not a message to Bob. Either player may physically measure first; the simulator presents Alice first for clarity.
5. Ask if always matching with aligned tools is already proof of quantum advantage. No. A shared random classical bit can do that too. The four-question constraint is what makes this game informative.

## Common misconceptions and responses

| Misconception | Response |
| --- | --- |
| A wide channel means part of the qubit physically split into that path. | Width represents chance. A measurement produces one result. |
| The 100% after a detector lit means that result was certain before measuring. | It is now known; the original predicted chance may have been 50% or another value. |
| Each entangled half has its own hidden prepared arrow before measurement. | The shared Bell state cannot be described as two independently prepared pure states. The local reduced states are maximally mixed. |
| Bob's conditional arrow is a message from Alice. | It represents a prediction by an observer who knows Alice's outcome. Bob’s local statistics do not reveal Alice’s choice or whether she measured. At known aligned settings he can infer her correlated bit after measuring his own, but neither controls that random bit. |
| In the competitive game Bob can adjust his tool using Alice's result as in practice. | Practice exposes both settings and the shared observer view. The competition forbids communication and uses settings agreed before private questions. |
| The number 85.36% is a guarantee or an exact result of every quantum strategy. | It is the ideal maximum expected win rate in this game, using optimal settings. Actual finite samples vary; poor settings may not beat 75%. |
| The browser demonstrates actual quantum hardware or proves Bell nonlocality experimentally. | This is a classical simulation of the ideal quantum outcome distribution. Physical Bell tests require real experiments and assumptions/controls. |

## Math extension for university learners

Use the conventions and derivations in the [CHSH scientific contract](CHSH_ARCHITECTURE.md). Ask students to derive single-qubit probabilities using inner products, derive P(match) for the Bell state, and XOR the four classical parity constraints to show their inconsistency. Evaluate the four angle gaps at Alice's 0°/45° and Bob's 22.5°/−22.5°, and verify the mean win probability (2 + √2)/4.

Optional: have students compute the CHSH correlation S = E00 + E01 + E10 − E11 and connect the uniform game win rate P(win) = 1/2 + S/8. The classical magnitude bound 2 gives 75% for the best sign choice; the quantum maximum 2√2 yields about 85.36%. Explain basis-vector angles versus Bloch-sphere angles to avoid a factor-of-two error. Keep the measurement model real-valued for this exercise.

## Exit ticket

1. Why does a classical deterministic plan fail at least one of the four question pairs?
2. With two tools 45° apart, what chance do fresh Bell pairs have of matching?
3. If Alice measured 0 and both tools are aligned, what is Bob's conditional chance of 0? What was Bob's local chance before measuring without Alice's result?
4. Why is the four-setting plan agreed before the referee hands out questions?
5. Why can the observed ten-round result exceed or fall below the predicted chance?

**Answer key:** 1. The parity constraints contradict each other. 2. 50%. 3. 100% conditioned on Alice's 0; 50% unconditioned. 4. The winning strategy must be local, not changed in response to the other player's private information. 5. Sampling variation.

After the referee reveals a round, ask the learner to identify the required relation and explain the verdict from the two answers. Compare the 10-round and fresh 1,000-round observed bars with the expected rates, even if the observed ordering is surprising. At completion, try a different strategy using the same four-angle planner. The ideal maximum is a predicted average, not a guarantee; the browser is a simulation, not a physical Bell test.

## Hands-on investigation: discover four settings

1. Begin with all four angles aligned at 0°. Explain why three pairs win with 100% chance, one with 0%, yielding a 75% expected average. Each player can choose only their own question’s preset measurement setting.
2. Select Alice’s question 1 setting and try 45°. Ask which two cells changed: 1,0 falls to 50%, while 1,1 rises to 50%. The average remains 75%.
3. Try moving Bob’s question 0 and question 1 settings separately. Can you improve the average while sacrificing a little chance in the easy match pairs? Select an individual question pair in the matrix to inspect it: which preset does each referee question select? Compare the two measurement bases and their relative gap; add the two marked winning paths (00 and 11 for match; 01 and 10 for differ). The local answers each stay 50/50, while their relationship changes. Nothing is sampled while planning.
4. If learners need guidance, open the hint. After experimentation, compare their plan with the best-known angles (or discover an equivalent rotated plan): three 22.5° gaps for the match pairs, one 67.5° gap for the differ pair. All four expected win chances are about 85.36%, not guaranteed wins.
5. Agree on the selected settings before separating. Each player’s private question selects one locked setting; neither can choose their angle based on the other’s question or result. The next round measures a fresh pair.
