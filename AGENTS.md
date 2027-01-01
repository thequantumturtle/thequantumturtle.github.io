# The Quantum Turtle

These instructions apply to work in this repository. This is Daniel Justice's Jekyll/GitHub Pages website and an original, interactive quantum education platform. Preserve the existing teaching pages and site navigation.

## Before changing a learning tool

- Read [.github/QUANTUM_TURTLE_DESIGN.md](.github/QUANTUM_TURTLE_DESIGN.md) for the learning, visual, accessibility and interaction standards.
- Read [.github/QUANTUM_TURTLE_ENGINEERING.md](.github/QUANTUM_TURTLE_ENGINEERING.md) for workflow, test and release requirements. Use its lightweight, standard (default), or full-team tier; do not redo broad audits for a targeted fix.
- For CHSH, read [.github/CHSH_ARCHITECTURE.md](.github/CHSH_ARCHITECTURE.md); consult [.github/CHSH_INSTRUCTOR_GUIDE.md](.github/CHSH_INSTRUCTOR_GUIDE.md) when changing the lesson sequence or explanations.

## Non-negotiables

- Make the learner a participant: actions, observations, explanations, then optional formalism. Use plain, precise language, usually around a fifth-grade reading level where it does not sacrifice scientific accuracy.
- Keep the mathematical model, public state, rendering and controls distinct. Reuse existing helpers; extend tests when extending behavior.
- Never conflate observed results with predicted chances, conditionals with unconditioned local statistics, or a simulator with experimental hardware.
- Preserve mobile readability, safe touch targets, fixed-header visibility, intentional scrolling, keyboard and reduced-motion behavior. Do not hide private data merely with CSS.
- Treat the latest verified deployed UI as the visual and interaction baseline. Capture representative rendered screenshots before code changes; compare matched screens before and after with an independent reviewer. Preserve existing artwork, components, typography, colors, terminology, navigation and mobile layout; unintended design, interaction or educational regression blocks release even with green CI.
- Start from the latest master on a scoped branch. Do not make unrelated edits. Verify checks and obtain independent review appropriate to the risk before merging; follow the release checklist. Report actual evidence and any unverified behavior, especially on a real phone.

Checkpoint substantial work in GitHub early. At a substantial PR boundary, before a new learning stage, or when context recovery outweighs implementation, recommend a fresh conversation and provide a concise copyable handoff with the verified repository state and next task. Do not wait for context exhaustion.

Do not reveal private or personal data, including source photographs used as character references, in public documentation. Do not add dependencies or replace the site framework without a clear need and authorization.
