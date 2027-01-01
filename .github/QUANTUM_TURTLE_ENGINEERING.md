# Quantum Turtle engineering and release playbook

Apply this workflow to interactive learning tools. [AGENTS.md](../AGENTS.md) is the entry point; [the design guide](QUANTUM_TURTLE_DESIGN.md) sets the learning and visual standards. Keep these references small and current; implementation and tests remain the source of exact behavior.

## 1. Development loop

1. Define one learning objective, the intended audience, the key action, and a measurable improvement. Reproduce the reported issue in the current version before changing it when practical.
2. Establish the mathematical/physical model and invariants, including terminology, units, allowed settings, private/public information, and the meaning of probabilities and observations. Use a pure, independently testable calculation layer.
3. Plan the interaction and mobile layout. Identify stable, intermediate and terminal states, which settings are editable, what triggers a sample, and what happens on repeat, cancel, reset or navigation.
4. Inspect the authoritative current master, related files and existing regression tests. Confirm the deployed implementation and capture representative baseline screenshots before changing the UI; retain exact commit, viewport, state and scroll evidence. Work in a scoped branch/PR, protect existing pages, and avoid unrelated formatting, dependencies or broad redesigns.
5. Implement and test incrementally. Preserve the API and DOM structure where possible; move reusable pure physics or view logic into modules when it reduces coupling. Let each visual state derive from actual committed state rather than a timer or CSS trick.
6. Review the rendered experience and science; obtain an independent review appropriate to the risk before merging. Test deployment and solicit targeted human/phone feedback.

For substantial changes, checkpoint the scoped candidate in a draft PR early enough to recover work if the local environment is interrupted. A checkpoint is not a release; update it with the reviewed, tested head before merging.

### Choose a development tier

Start with the standard tier unless the work clearly qualifies for a smaller or larger scope. Count functional roles, including the lead, rather than automatically launching a swarm. Explicit user requirements and release gates override the tier defaults.

| Tier | Suitable changes | Team and review | Validation |
| --- | --- | --- | --- |
| Lightweight | Contained copy, labels, spacing, style, or docs-only fixes; no scientific/state change. | One implementer; focused self-review of the diff. | Relevant automated regression and affected mobile/desktop views; docs-only checks for documentation. |
| Standard (default) | Interaction refinements, educational improvements, scoped behavior fixes. | Lead implementer plus one independent reviewer covering science, UX and QA as applicable. | Targeted tests and relevant existing automated suite; inspect affected mobile and desktop screenshots, including all supported narrow widths for phone layout changes. |
| Full team | New learning stages, model/state/privacy changes, architectural changes or broad high-risk work. | Lead/learning developer, independent educational reviewer, independent QA. | Full relevant deterministic and rendered regression, five supported viewport sizes, independent review of learning and release readiness. |

Escalate if a supposedly small change alters probabilities, sampling, locks, private information, navigation/state, shared components broadly, or cannot be verified with the planned review. The team size is a resource budget, not permission to compromise scientific invariants or test evidence. A passing CI run is not independent code review. Do not use self-review where a user, project rule or identified risk calls for independent review.

Give reviewers only the exact base/head, scoped diff, acceptance criteria, relevant reference sections and raw test artifacts; do not give them the intended verdict. Keep one integration owner and avoid overlapping edits. Run narrow checks before the relevant CI suite, reuse verified exact-head evidence rather than repeating full runs, and inspect the specific changed screenshots. Monitor CI without tight polling; use the wait time for other scoped work.

## 2. Structure and state

The website uses static Jekyll/GitHub Pages; respect the existing permalink and relative asset conventions. Do not test only a raw source HTML file: Liquid/layout processing and the site header can affect script behavior, sizing and focus. The existing [README](../README.md) describes local Jekyll and Docker setup. GitHub Pages’ compressed production HTML can collapse inline JavaScript to a single line. Use block comments in inline scripts (or external script files), and verify syntax and browser behavior with the compressed production build.

- Pure model: inputs, probability distributions, validation and deterministic RNG injection. No DOM, animations, timers or presentation in the model.
- State/controller: capture settings at the moment they become locked; reveal a sample only when measured; commit once; cancel stale callbacks by token/phase guard. Separate historical samples from forthcoming settings and keep counts keyed to actual settings.
- Presentation: pass only information permitted by the current view. Use explicit `data-*` states and semantic labels; calculate positions and widths from the same probability data. Prefer persistent DOM/SVG nodes for slider interactions, stable touch targets and no gratuitous scroll.
- Navigation: entering a screen may explicitly focus/align; subsequent input and measurement updates should maintain viewport and action geometry. Cancel an unseen measurement on exit; preserve already disclosed results; do not count or draw twice.
- Progressive disclosure: keep exact units, known/unknown results and scientific qualifications visible when needed. Explain the advanced theory separately.

For CHSH, use the [architecture](CHSH_ARCHITECTURE.md) rather than duplicating its rules here. Reuse the shared model and visualizations where they fit, but avoid broad refactors of the current working page. The existing inline page controller is substantial; extract it incrementally only with a regression-protected behavior change or isolated mechanical refactor.

## 3. Test strategy

| Layer | Evidence |
| --- | --- |
| Model | Exact limits, arbitrary-angle results, valid/invalid inputs, normalization, sampling thresholds, unbiased, remote-setting-independent marginals and seeded convergence. |
| State | Draw counts and final settings, lock/unlock transitions, reveal ordering, reset/navigation, interrupted animations, no duplicate samples, no premature information. |
| View | Probability labels and branch widths agree, zero and one endpoints, persistent SVG, known states/checkmarks, private masking in DOM and accessible summaries, reduced motion. |
| Browser | Jekyll-built site, full story walkthrough, competitive game, keyboard/focus, visible primary action and science display, touch targets, no horizontal overflow, no unintentional scroll. |
| Visual/physical | Inspect CI screenshots at the relevant stages and widths; verify the deployed page and ask a human to test Safari or other real devices where relevant. |

Existing CHSH regression commands, from the repository root:

```bash
node --test tests/test_qt_measurement.js
node tests/test_chsh_measurement_view.js
node --test tests/test_chsh_story.js
bundle exec jekyll build
# If missing: python -m pip install playwright; python -m playwright install chromium --with-deps
python tests/test_chsh_game.py
python tests/test_chsh_story_browser.py
```

CI uses [`.github/workflows/chsh-browser-tests.yml`](workflows/chsh-browser-tests.yml), the GitHub Pages Jekyll build action and Chromium; its artifact `chsh-story-screenshots` contains the rendered viewports. Use the workflow result for the exact PR head. The focused planner viewport test serves the built site over local HTTP and maps any fully qualified site asset URLs to the same local build; this verifies the styled masthead without loading deployed assets. Tests also exist for the other learning tools (see [tests](../tests/) and [.github/workflows](workflows/)); run appropriate suites if modifying shared code. If the local environment lacks the needed runtime, use the existing CI and state the limitation. Do not claim a test ran unless it actually completed.

Docs-only PRs need link/path validation, content review, and unchanged runtime diff; the CHSH workflow uses path filters, so it may not trigger. Do not present a previous CI run as a new one. Developer guides in `.github/` are excluded by the current Jekyll config; root Markdown files (including AGENTS.md) may be copied as static files, so keep all public-repository documentation suitable for public viewing. If a doc change also alters a workflow, config, executable or a published lesson, validate the affected paths.

## 4. Release checklist

Attach evidence to the PR or a concise report. Check only what was actually verified.

- [ ] Latest master used; one scoped change and clear learning objective or bug.
- [ ] Scientific invariants, angle units, private/public boundary, accessibility and current copy reviewed.
- [ ] Targeted deterministic regression plus relevant existing tests pass on the exact head, with commands/run links.
- [ ] Jekyll-built browser tests pass; compare matched before/after screenshots from the authoritative deployed baseline and exact candidate head. Independent reviewer confirms only intended visual, interaction and educational changes; any unintended regression blocks release even when CI passes.
- [ ] Repeated taps, angle changes, navigation, interrupted animation and reduced motion checked as applicable; no unexpected focus/scroll or clipping.
- [ ] Review appropriate to the selected tier and risk completed (independent where required); findings resolved or explicitly identified. No manufactured reviewer claim.
- [ ] User-authorized merge of the verified head only; keep main/master and unrelated work intact. Confirm merge result and deployment status separately.
- [ ] Verify the deployed experience; identify real-device Safari/phone playtest as pending until performed. If no UI/runtime code changed, mark applicable UI checks as not needed.
- [ ] Note any remaining concern, tradeoff or decision made without explicit guidance. Update the relevant reference if the lesson learned changes our standard.

## 5. Feedback and maintenance

Make user playtests short and precise: identify one journey, expected visual/state response, settings, and device(s). Ask for screenshots or a recording when motion is the problem. Diagnose the experience, not just the reported symptom. Add a regression that would have caught the defect and compare the new rendered screen against the stable baseline.

Keep anonymous feedback private and separate from analytics. Collect only purpose-bound allowlisted application/version/stage/screen metadata and optional learner-provided feedback. Verify the receiving service and access controls before enabling collection; a mocked POST is not proof of private production storage. Never put private keys or feedback contents in public code, analytics or public issues.

### Analytics hygiene

For manual development or agent/browser QA on the production site, enter through a URL with `qt_dev=1` (use `&qt_dev=1` if there are already query parameters). This opts the current tab into GA4 debug mode across same-origin navigation until the tab closes or a URL with `qt_dev=0` clears the marker. Local loopback previews are also debug traffic. With no opt-in the public page uses the original analytics configuration; public campaign URLs must never carry the development flag. The tab marker contains only a one-bit setting, not an identifier or feedback. If storage is blocked, include the option on each test page.

Before enabling permanent exclusion, configure the GA4 Developer Traffic data filter in **Testing** mode. Verify the tagged page view and learning events appear in DebugView and are identified by the test filter, while a clean browser and the public LinkedIn campaign link remain unmarked. Only activate after owner approval and successful verification, because excluded future data cannot be recovered. The filter cannot retroactively cleanse historical data; use report segments as estimates and do not exclude all ChatGPT referrals. See [GA4 developer traffic filters](https://support.google.com/analytics/answer/13296662) and run `node --test tests/test_ga4_developer_mode.js` before changing the shared analytics provider. Do not send synthetic feedback to the private production database for routine QA; analytics debug mode affects analytics only.

Do not overwrite the last working experience when attempting a risky redesign. Preserve a known-good commit or PR for rollback; avoid force-pushing shared branches. Record exact failed checks, fix and rerun on the new head. Never weaken tests simply to get a green run. Keep work and release reports honest and concise.

## 6. Agent handoff

For implementation, ask a learning developer to follow this playbook and the design/subject reference. For QA, hand over the exact commit, scope, expected interactions and test artifacts. QA independently checks the scientific model, state, visuals and release evidence, and reports severity, reproduction, evidence and suggested minimal fixes. QA does not implicitly change or merge the code. Keep the current repository references authoritative rather than copying an old version into each prompt.

### Conversation boundaries and recoverable handoffs

A conversation is a temporary working space; GitHub and the current project guides are the durable record. Keep this protocol and the subject references concise. Do not repeat the entire history, guides or unchanged diffs in every review. Checkpoint early on a scoped branch/draft PR, recording completed work, tests and remaining checks.

At a substantial PR boundary, before a new learning stage, or whenever rising context/recovery overhead makes continuing inefficient, explicitly recommend starting a fresh conversation. Do not rely on knowing a remaining token count. Ideally finish the current scoped release and confirm deployment first; if interrupted, leave an accurate checkpoint rather than claiming completion.

Offer Daniel a concise copyable continuation prompt with:
- Repository, current baseline/master SHA, branch/PR and exact candidate SHA if unfinished.
- One next learning objective or defect; what to preserve and the specific acceptance criteria.
- Relevant reference paths, tier and review roles; evidence links, tests already passed, and unverified checks or blockers.
- Actual merge and deployment state, next action, and any targeted real-device playtest.

Use that prompt to resume from current GitHub state. Recheck the exact head and changed files before trusting prior evidence; do not recreate work that is already committed or repeat independent checks that still apply to the same head.
