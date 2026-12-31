# Quantum Turtle interaction and visual design

The source of truth for learning-page design. Apply it across interactive quantum tools, without changing unrelated site behavior. The current CHSH lesson is a reference implementation, not a requirement that every future activity look identical.

## 0. Preserve the current experience

- On an existing learning tool, the latest verified deployed implementation is authoritative, not an earlier mockup, PR, screenshot or remembered layout. Record the deployed version and current master before changes.
- Capture representative baseline screenshots at the relevant stages and viewport sizes before editing. Reuse the existing components and original artwork; preserve measurement diagrams, typography, palette, terminology, scientific model and mobile layout. Change only what the task requires.
- Match the same screen, state, viewport and scroll position in before-and-after screenshots. Independently inspect the rendered comparison, including unaffected stages. Treat unintended visual, interaction and educational regressions as release blockers regardless of automated test results. Preserve known-good geometry and restore rather than redesign when fixing a regression.

## 1. Learning experience

- Start with one learning objective and a question the learner can answer by doing something.
- Make the learner a participant. Show characters, objects and actions before abstract terminology. Reveal the next control when the learner has enough context to use it.
- Show action → observable consequence → a short explanation → opportunity to try again. Animate only when motion communicates a cause or a sequence.
- Give the learner one primary decision at each stage; separate secondary actions and advanced explanations. Avoid repeated headings, scoreboards, instructions and status messages.
- Keep the relevant scientific system visually primary. Supporting displays explain it rather than compete with it. In the entangled-pair lesson, show the joint distribution above the two local views.
- Show the winning condition when the learner must reason about it. Keep the agreed strategy or settings visible when planning; do not reveal information that a player must not know.
- Prefer short sentences, concrete subjects and active verbs (Joseph Williams' clarity principles, adapted for the audience). Aim for a fifth-grade reading level where feasible; explain necessary terms rather than sacrificing precision. Use “chance,” “measurement angle,” “match,” and “differ” before the formal terminology. Introduce a measurement basis through its 0 and 1 directions; distinguish the basis from a player’s selected setting. Distinguish prediction, observation and sample frequency.

## 2. Semantic palette

These are established CHSH reference colors from the current page and SVG renderer. Reuse meaning first; do not introduce an alternate palette for another lesson without a reason. Color values describe the current reference, not a mandate for hard-coded CSS. Prefer variables/tokens when implementing new shared components.

| Meaning | Reference color | Treatment |
| --- | --- | --- |
| Outcome 0 | `#176f71` teal | Dark `#125658`; light `#e1f2ef`; solid measurement axis |
| Outcome 1 | `#87436d` plum | Dark `#6c3156`; light `#f3e6ef`; dashed perpendicular axis |
| Joint state / shared prediction | `#80659e` purple | Light joint panel `#f7f3fc` |
| Known/prepared or conditional input direction | `#a86027` orange | Arrow shows state direction, not measurement setting |
| Alice | soft green | Keep participant identity distinct from outcome color |
| Bob | soft blue | Keep participant identity distinct from outcome color |
| Main action | `#365d49` forest green | Clear verb and appropriate contrast |
| Neutral lesson/control panel | `#f8f2e3` warm cream | Quiet background, readable dark ink |

The 0/1 colors identify the **bit**, not a player, a match, a win, or a desirable answer. Match/differ and win/loss need their own labels and semantic treatment. Color never carries essential information alone; use numerals, text, solid/dashed lines, outlines or checkmarks too. Verify actual contrast for text, icons and focus indicators, including compact mobile labels.

## 3. Reusable visual vocabulary

| Element | Purpose and behavior |
| --- | --- |
| Alice, Bob and referee | Consistent stylized characters make agency and role visible. Preserve their distinguishing silhouettes, role labels and panel colors. Use the existing original artwork/markup; do not publish personal reference photos. |
| Prepared state | Orange vector, angle in degrees, and reference axes for a known real-basis qubit. Pair symbol instead of a made-up vector when a subsystem has no pure prepared direction. |
| Entangled pair | Interlocking rings represent the shared source, not a pair of independent prepared vectors or a communication link. |
| Measurement basis | Rotatable basis with a solid 0 axis and perpendicular dashed 1 axis. Label the measurement angle, distinct from the state angle. |
| Probability channels | Smooth branches with width proportional to probability. Keep outcomes and numeric percentages visible even at zero; use a faint dashed zero branch rather than a misleading positive width. A thick branch is a chance, not a physical stream or a split qubit. |
| Detector | Outline for possible outcome; solid/high-contrast fill plus checkmark and text for known measured result. Animate one sampled outcome along its path; do not animate all possibilities as outcomes. |
| Joint display | Four labeled branches 00, 01, 10, 11; normalize to the current known information. Highlight incompatible branches as unavailable; after both readings show the known pair rather than suggesting the observed bit was certain beforehand. |
| Local display | In the joint-observer practice, show each marginal of the current shared distribution; after Alice's reading show Bob's conditional prediction with explicit context. Do **not** imply that Bob can see Alice's result or that he receives a message. |
| Counts and history | Show observed numerator/denominator and expected chance separately, for the same settings. A finite sample can differ from the expectation. |

Use the implementation in [`assets/js/chsh-measurement-view.js`](../assets/js/chsh-measurement-view.js) as a starting point. Prefer stable SVG geometry changed in place to rebuilding the entire screen for each slider tick. Keep related geometry and labels responsive and accessible. Reuse only the parts that fit the scientific model of the new activity.

## 4. Mobile, accessibility and motion

- Design at 320×568 first, then 390×844, 430×932, 768×1024 and 1280×900 CSS pixels. Treat these as regression viewports, not physical-device equivalents.
- Keep the primary action and science visualization within usable viewport bounds where feasible; account for the fixed masthead and changing mobile browser chrome. On narrow phones prefer one intentional manual scroll to tiny text or automatic back-and-forth jumps.
- Preserve at least 44px primary touch targets. Keep essential probability numerals comfortably legible; the current compact CHSH tests require at least 12 CSS px for rendered probability text. Check actual SVG bounding boxes, not only font-size declarations.
- Avoid moving the primary action while a measurement runs. Choose a scroll target only on explicit screen/chapter entry when needed; repeat actions, slider changes and result reveals must not fight the learner's manual scroll. Use focus with `preventScroll` where appropriate.
- Keep sliders and controls in stable positions. Label ready, measured/locked, measuring or next-pair settings; do not use opacity alone to communicate state.
- Show input progression, then exactly one output pulse and detector reveal; preserve a disclosed result across navigation. Provide reduced motion without changing measurement semantics, and a usable keyboard/focus path.
- Ensure semantic control labels, meaningful accessible SVG summaries and appropriate live updates. Never place unrevealed competitive information in visual, text, accessibility or hidden DOM state; a central simulation is not a security boundary.
- Inspect screenshots and test on a real phone before claiming mobile Safari behavior is verified. Review the screenshot after every layout change, including long percentages/angles, clipping, alignment and overflow.

## 5. Related references

- [Engineering and release playbook](QUANTUM_TURTLE_ENGINEERING.md): workflow, validation, independent review and release evidence.
- [CHSH architecture and scientific invariants](CHSH_ARCHITECTURE.md): model, angle convention, states, information boundaries and tests.
- [CHSH instructor guide](CHSH_INSTRUCTOR_GUIDE.md): classroom sequence and explanation.
