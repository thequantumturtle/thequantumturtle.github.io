# CHSH v1.0 release candidate

**Target release:** January 1, 2027. **Version:** 1.0.0.

**Baseline:** master `a02404feb90fe9eb94cb220a3c91ee9d0008c18a` (PR #109), exact-master [browser run 53019857356](https://github.com/thequantumturtle/thequantumturtle.github.io/actions/runs/53019857356), artifact `chsh-story-screenshots`. Live CHSH: [/learn/chsh-game/](https://thequantumturtle.github.io/learn/chsh-game/).

## Changes for release

- Optional secondary Give feedback control in the pre-existing space immediately below every CHSH screen (no added page height), including the intro and classical challenge, all four quantum stages and the advanced lab. The modal identifies the screen as it was when opened; it never interrupts gameplay or requires feedback to continue.
- Category and optional feedback up to 1,000 characters. No name, email, account, player outcomes, angle values, session identifier or browser storage. A receipt is displayed only after the private endpoint confirms acceptance.
- Preserve all scientific model behavior, visuals, mobile layout and existing navigation; compare same-state screenshot evidence with the baseline. See the [scientific contract](CHSH_ARCHITECTURE.md), [instructor guide](CHSH_INSTRUCTOR_GUIDE.md) and [release standards](QUANTUM_TURTLE_ENGINEERING.md).
- The existing GA4 tracker receives a small allowlist of aggregate engagement events, without feedback content. No competing analytics dependency.

## Private backend: required before enabling feedback

GitHub Pages is static. Do **not** use public GitHub issues, GA events, mailto, a service key in the browser, or an unaudited feedback table.

1. Daniel or a trusted project owner signs into Supabase and confirms the project intended for this data (the existing Quantum Turtle project can be reused without changing BB84).
2. In the SQL editor execute [001_private_feedback.sql](feedback/001_private_feedback.sql) in that project, then [002_verify_private_feedback.sql](feedback/002_verify_private_feedback.sql) as owner. The second script rolls back synthetic test rows. Review results; never enable if an unauthorized role can read, modify or delete responses. Keep `qt_feedback_private` outside the exposed schemas.
3. Use a **browser-publishable** Supabase key (prefix `sb_publishable_`), not a secret/service-role/JWT credential. Set only the verified project URL ending in `/rest/v1/rpc/qt_submit_learning_feedback` and the browser-publishable key under `learning_feedback` in `_config.yml`. Leave both empty if unavailable. Verify the config before deployment. Do not include actual responses or secret keys in any GitHub issue, commit, or artifact.
4. In a real browser at the candidate origin verify successful POST receipt, failed request behavior, and no anonymous direct API read/update/delete/insert. The release-only CI step runs `tests/test_chsh_feedback_live.py` in Chromium against the built candidate at its production origin (not against the deployed page); the actual external endpoint is not mocked. Routine tests mock transport. On future manual runs, opt in using the `live_feedback` workflow input. Each live run sends one synthetic comment `QT_CHSH_RELEASE_SMOKE_<run id>_<attempt>`; owner verifies receipt by exact comment match, and removes only that synthetic row. Verify preflight/HTTPS and no production data returned by the RPC. If permission checks or receipt fail, leave configuration blank and block feedback activation.
5. Verify the exact deployed build after merge and test a synthetic submission and private receipt again. Recheck that GA receives no comment/category/feedback identifier; provider logs may still contain transport metadata.

The SQL records only an internal numeric row key, UTC receipt date, application, version, stage, screen, category and comment. Only database owner/authorized administrators read via the private schema. The anonymous role has execute permission on the narrowly validated insert RPC only, and no table permissions. An initial 2,000 accepted submissions/day global cap bounds storage without IP tracking; it is not protection against concentrated spam, so monitor and revise if necessary. A lost response may cause a duplicate if a visitor retries. Treat free text as untrusted; view as text and never publish or execute it. Owner approved 90 days for raw comments and the 2,000/day cap. Review and remove expired raw comments manually: `delete from qt_feedback_private.responses where received_on < ((now() at time zone 'UTC')::date - 90);` Run as owner only after reviewing the deletion count. No automated deletion is installed.

For reuse, include `_includes/learning-feedback.html`, load `assets/css/qt-learning-feedback.css` and `assets/js/qt-learning-feedback.js`, provide an application/version and allowlisted context mapping, and mount with the context callback. Expand server allowlist for the new application/version before enabling. Only one instance is intended per page. The page must reserve at least 56px between its content and footer; the launcher uses that existing space, not an overlay on the lesson. If the service is unconfigured, the launcher is hidden. No new frontend dependencies.

## Engagement interpretation

GA4 existing property, custom event fields: `application`, `app_version`, `stage`, `screen`. Register these as event-scoped custom dimensions if not already present. Filter application=chsh and app_version=1.0.0. Use event counts, not user identity. No new identifier, cookie or browser storage is added. Existing GA4 may use cookies/standard client and technical data; the added custom events respect GPC/DNT and gracefully do nothing if no tracker. Ad blockers, reloads, skipped stages, consent/privacy and failed transport affect coverage.

| Event | Meaning |
| --- | --- |
| `qt_learning_start` | Once per instrumented page load, first public screen. |
| `qt_stage_enter` | First observed entry to each stage per page load. Intro/classical/advanced are separately identified. |
| `qt_screen_view` | First observed visit to each distinct allowlisted screen per page load. |
| `qt_stage_complete` | Once per stage per load: committed single measurement, committed pair with both results, agreed four-setting plan (not Skip), and rendered 1,000-round comparison. |
| `qt_learning_complete` | All four quantum stage completion actions took place in one uninterrupted page load; not proof of mastery. |
| `qt_learning_help` | First opening of strategy hint on that page load. |

Estimate stage completion as stage-complete count / stage-enter count for the same version/stage/date range. Estimate full completion as learning-complete / learning-start. Screen visits and hint use identify potential friction, not definitive difficulty or causality. User may enter stages out of order; do not interpret as a strict linear funnel. Compare private category counts independently (aggregate counts by stage/screen), never join individual feedback with analytics. After launch, verify receipt in GA4 Realtime/DebugView, then use Explorations or event reports with the registered dimensions.

## Release gates

- [ ] Exact candidate-level independent review and all relevant CI passed; screenshots matched to deployed baseline at 320, 390, 430, 768 and 1280 CSS px.
- [ ] Private endpoint installed and permission/receipt checks confirmed; no secrets published.
- [x] Owner approves feedback retention, access and abuse limits (December 31, 2026).
- [ ] GA4 custom events verified in the property; owner understands coverage limitations.
- [ ] Authorized reviewed head merged and Pages deployment verified; targeted phone Safari playtest remains distinct from emulated Chromium.
- [ ] Public release announced only when Daniel accepts remaining limitations.

**Current status:** the owner-authorized existing project was restored and the private migration and rollback-only database permission tests passed; private schema is not exposed. The candidate now contains only its intended public endpoint and browser-publishable key. Live HTTPS receipt, configured-candidate CI and exact-head review must pass before merge, followed by deployment and GA verification. Ordinary enabled-layout screenshot tests use synthetic browser-only configuration and never submit real feedback. No announcement, tag or completed release is implied.
