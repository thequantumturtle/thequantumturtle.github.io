# Quantum Turtle interaction design

A short reference for contributors and coding agents. Apply this to interactive learning pages without changing unrelated site behavior.

## Visual clarity
- Treat the learner as a participant. Show characters, objects, and actions before explaining abstractions.
- Make each state follow naturally from the last. Animate only when motion communicates causality; support reduced motion.
- Keep one main decision visible. Consolidate duplicate labels, instructions, scores, and controls; use progressive disclosure for advanced material.
- Mobile first: test on 320×568, 390×844 and 430×932, then tablet and desktop. Preserve readable text and at least 44px primary touch targets. Check actual viewport bounds, including the fixed site header.
- Use concise plain language. Distinguish an observed outcome from a prediction.

## CHSH-specific invariants
- The learner is Alice. Bob is a teammate; the referee distributes independent private questions and compares answers.
- Agree on the strategy (or measurement settings) before separate random questions arrive. No messages between Alice and Bob after separation.
- Win on matching answers except for question pair (1,1), when different answers win.
- The maximum classical expected win rate is 75%; the ideal quantum maximum is approximately 85.36%. A finite sample may differ from its expectation.
- Use a fresh entangled pair per quantum trial. Each player has an unbiased local result and cannot choose that result or learn the other's question. This is a classical browser simulation of joint quantum probabilities, not quantum hardware.
- Keep unrevealed values out of the visible interface and accessibility summaries. The presentation layer reads only public state.

## Efficient development and release
- Start from the latest master and make one scoped PR on an isolated branch. Preserve prior stable releases, existing pages, and the shared measurement model.
- Choose the smallest team: one engineer for a fix, independent specialist plus engineering/QA for targeted experiences, full swarm only for major work.
- Reference these invariants and only relevant files; avoid repeated broad audits. Add tests that cover the changed behavior.
- Run existing Node model/view tests and Jekyll-built Chromium regression before merging. Independent review must precede merge; verify deployed behavior afterwards. Record failures and limitations honestly. Agent playtests and emulated viewports supplement, not replace, human and physical-device testing.
