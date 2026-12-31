"""CHSH game smoke tests against the Jekyll-built page, using a real browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path("_site/learn/chsh-game/index.html")
assert page_path.is_file(), "Jekyll CHSH page not generated"

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda err: errors.append(err.stack or str(err)))
    page.goto(page_path.resolve().as_uri())
    if errors:
        # Preserve diagnostics only on failure, without relaxing the guard.
        print("PAGE ERRORS", errors)
        print("SCRIPTS", page.evaluate("""() => [...document.scripts].map(s=>({src:s.src,length:s.textContent.length,tail:s.src?"":s.textContent.slice(-180)}))"""))
        if any("Unexpected end of input" in error for error in errors):
            artifacts = Path("test-artifacts")
            artifacts.mkdir(exist_ok=True)
            (artifacts / "chsh-build-failure.html").write_bytes(page_path.read_bytes())
    assert not errors, repr(errors)
    # First-time visitor sees a single guided call to action.
    assert page.locator("#chsh-welcome").is_visible()
    assert page.locator("#chsh-story").get_attribute("data-phase") == "alone"
    assert page.locator("#chsh-welcome-next").inner_text() == "Meet Bob"
    assert page.locator(".chsh-board").is_hidden()
    assert page.locator("#chsh-lab").is_hidden()
    page.locator("#chsh-welcome-next").click()
    assert "Meet Bob." in page.locator("#chsh-welcome-title").inner_text(), repr(errors)
    assert page.locator("#chsh-story").get_attribute("data-phase") == "meet"
    assert page.locator("#chsh-welcome-next").inner_text() == "Meet the referee"
    assert page.locator(".chsh-board").is_hidden()
    page.locator("#chsh-welcome-next").click()
    assert "referee has two questions" in page.locator("#chsh-welcome-title").inner_text()
    assert page.locator("#chsh-story").get_attribute("data-phase") == "referee"
    assert page.locator("#chsh-welcome-next").inner_text() == "Plan with Bob"
    assert page.locator(".chsh-board").is_hidden()
    page.locator("#chsh-welcome-next").click()
    assert page.locator("#chsh-welcome").is_hidden()
    assert page.locator(".chsh-board").is_visible()
    assert page.locator("#chsh-guided-plan").is_visible()
    assert page.locator("#chsh-goal-ribbon").is_visible()
    assert "MATCH" in page.locator("#chsh-goal-ribbon").inner_text()
    assert "DIFFER" in page.locator("#chsh-goal-ribbon").inner_text()
    assert page.locator(".chsh-guided-goal").is_hidden()  # rule shown once in ribbon
    assert page.locator("#chsh-story").get_attribute("data-phase") == "plan"
    assert page.locator("#chsh-modes").count() == 0  # mode choice is not a first action
    assert page.locator(".chsh-modes").is_hidden()
    assert page.locator("#chsh-classical").is_hidden()
    assert "If Bob gets question 0" in page.locator("#chsh-guided-prompt").inner_text()
    for step, answer in enumerate(("1", "0", "1", "0")):
        assert f"{step + 1} OF 4" in page.locator("#chsh-guided-step").inner_text()
        page.locator('[data-plan-answer="' + answer + '"]').click()
        assert "answer " + answer in page.locator("#chsh-guided-confirmation").inner_text()
        slot = ("b0", "b1", "a0", "a1")[step]
        assert page.locator('[data-plan-slot="' + slot + '"] strong').inner_text() == answer
        assert "chsh-slot-filled" in page.locator('[data-plan-slot="' + slot + '"]').get_attribute("class")
        assert page.locator("#chsh-plan-progress").inner_text() == f"{step + 1} / 4 agreed"
        if step == 0:
            assert page.locator(".chsh-flying-answer").count() == 1
            assert page.locator("#chsh-story").get_attribute("data-phase") == "plan"
    assert page.locator("#chsh-guided-summary").is_visible()
    assert "question 0 → 1" in page.locator("#chsh-guided-summary-text").inner_text()
    assert page.locator("#chsh-match-start").is_hidden()
    page.locator("#chsh-guided-review").click()
    assert page.locator("#chsh-classical").is_visible()
    # After the guided intro, planning must visually precede the playing board.
    assert page.locator("#chsh-setup").bounding_box()["y"] < page.locator(".chsh-referee").bounding_box()["y"]
    assert page.locator(".chsh-match").bounding_box()["y"] < page.locator(".chsh-players").bounding_box()["y"]
    for key in ("a0", "b0"):
        page.locator("#chsh-c" + key).click()
    assert page.locator("#chsh-expected").text_content() == "75.00%"
    assert page.locator("#chsh-bound").text_content() == "75.00%"
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    assert page.locator("#chsh .chsh-players").count() == 1
    assert page.locator("#chsh-score-round").inner_text() == "0 / 25"
    assert page.locator("#chsh-reveal").is_hidden()
    assert page.locator("#chsh-setup").is_visible()
    assert page.locator("#chsh-setup").evaluate("(el) => el.compareDocumentPosition(document.querySelector('.chsh-match')) & Node.DOCUMENT_POSITION_FOLLOWING") != 0
    assert "Agree on a strategy together" in page.locator("#chsh-round-feedback").inner_text()
    assert page.locator("#chsh-lab").is_visible()
    if errors:
        print("PAGE ERROR DETAILS:", repr(errors))
        print("PAGE SCRIPT INFO:", page.evaluate("() => [...document.scripts].map(s => ({src:s.src, len:s.textContent.length, tail:s.textContent.slice(-140)}))"))
    assert not errors, repr(errors)

    # Deterministic classical strategy: zero output loses only on x=y=1.
    # Predetermine the two question bits for a single round.
    page.evaluate("Math.random = () => 0.99")
    page.locator("#chsh-round").click()
    assert page.locator("#chsh-x").inner_text() == "1"
    assert page.locator("#chsh-y").inner_text() == "?"
    assert page.locator("#chsh-a").inner_text() == "?"
    assert page.locator("#chsh-b").inner_text() == "?"
    assert page.locator("#chsh-answer-panel").is_visible()
    assert page.locator("#chsh-round").is_disabled()
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    assert "Only Alice sees" in page.locator("#chsh-round-feedback").inner_text()
    page.locator('[data-alice-answer="0"]').click()
    assert page.locator("#chsh-verdict-explanation").is_visible()
    assert page.locator("#chsh-referee-result").is_hidden()
    assert page.locator("#chsh-match-start").is_disabled()
    assert page.locator("#chsh-batch").is_disabled()
    page.wait_for_function("() => document.querySelector('#chsh-referee-result').hidden === false", timeout=6000)
    assert "MUST BE DIFFERENT" in page.locator("#chsh-verdict-rule").inner_text()
    assert page.locator("#chsh-verdict-symbol").inner_text() == "="
    assert page.locator("#chsh-y").inner_text() == "1"
    assert page.locator("#chsh-a").inner_text() == "0"
    assert page.locator("#chsh-b").inner_text() == "0"
    assert page.locator("#chsh-answer-panel").is_hidden()
    assert "LOSS" in page.locator("#chsh-status").inner_text()
    assert "LOSS" in page.locator("#chsh-round-feedback").inner_text()
    assert "chsh-loss" in page.locator("#chsh-round-feedback").get_attribute("class")
    assert "chsh-reveal-bit" in page.locator("#chsh-x").get_attribute("class")
    assert page.locator("#chsh-actual").text_content() == "0.00%"
    assert "changed from the plan" in page.locator("#chsh-sample-note").text_content()
    assert page.locator("#chsh-pairs tr").nth(3).locator("td").nth(3).text_content() == "0.0%"

    page.locator("#chsh-ca0").click()
    assert "chsh-answer-flip" in page.locator("#chsh-ca0").get_attribute("class")
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    assert page.locator("#chsh-expected").text_content() == "25.00%"
    page.locator("#chsh-ca0").click()
    assert page.locator("#chsh-expected").text_content() == "75.00%"

    # Quantum optimal settings: Tsirelson bound; outcomes are sampled.
    assert page.evaluate("typeof QTMeasurement.sampleRound === 'function'")
    assert page.evaluate("typeof ChshQvis.renderInstrument === 'function'")
    page.locator('[data-mode="quantum"]').click()
    assert page.locator("#chsh-expected").text_content() == "85.36%"
    assert page.locator("#chsh-bound").text_content() == "85.36%"
    assert page.locator("#chsh-qa1").input_value() == "45"
    assert page.locator("#chsh-angle-expected").inner_text() == "85.36%"
    assert "above the classical ceiling" in page.locator("#chsh-angle-comparison").inner_text()
    assert page.locator("[data-practice-pair] .chsh-pair-win").all_inner_texts() == ["85.4%"] * 4
    page.locator('[data-practice-pair="3"]').click()
    assert "Need different" in page.locator("#chsh-pair-selected").inner_text()
    assert "Match 14.6%" in page.locator("#chsh-pair-correlation").inner_text()
    assert "Differ 85.4%" in page.locator("#chsh-pair-correlation").inner_text()
    assert page.locator("#chsh-pair-alice .chsh-single-flow-basis").evaluate("(el) => el.style.getPropertyValue('--flow-angle')") == "-45deg"
    assert "0: 50%" in page.locator("#chsh-pair-correlation").inner_text()
    assert "1: 50%" in page.locator("#chsh-pair-correlation").inner_text()
    page.evaluate("""() => {
        let seed = 123456789;
        Math.random = () => {
            seed = (1664525 * seed + 1013904223) >>> 0;
            return seed / 4294967296;
        };
    }""")
    page.locator("#chsh-lab summary").first.click()
    page.locator("#chsh-batch").click()
    assert page.locator("#chsh-count").text_content() == "1,000 rounds"
    actual = float(page.locator("#chsh-actual").text_content().strip("%"))
    assert 78 < actual < 92, f"Quantum sampling unexpected: {actual}"
    assert page.locator("#chsh-pairs tr").count() == 4

    # Changing quantum measurements clears results, and prediction follows angles.
    page.locator("#chsh-qa1").fill("0")
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    assert page.locator("#chsh-expected").text_content() != "85.36%"
    page.locator("#chsh-optimal").click()
    assert page.locator("#chsh-expected").text_content() == "85.36%"

    # Challenge mode hides optimal button, starts with no quantum advantage.
    page.locator('[data-mode="challenge"]').click()
    assert page.locator("#chsh-optimal").is_hidden()
    assert page.locator("#chsh-angle-hint").is_visible()
    assert page.locator("#chsh-angle-expected").inner_text() == "75.00%"
    assert page.locator("#chsh-expected").text_content() == "75.00%"
    assert page.locator("[data-practice-pair] .chsh-pair-win").all_inner_texts() == ["100.0%","100.0%","100.0%","0.0%"]
    page.locator('[data-practice-pair="3"]').click()
    page.evaluate("Math.random = () => 0.01")
    page.locator("#chsh-pair-sample").click()
    assert "100 matched and 0 differed" in page.locator("#chsh-pair-sample-note").inner_text()
    assert "100 measured pairs" in page.locator("#chsh-pair-correlation").inner_text()
    assert page.locator("#chsh-pair-alice .chsh-qvis-detector[data-lit='true']").inner_text() == "0"
    assert page.locator("#chsh-pair-bob .chsh-qvis-detector[data-lit='true']").inner_text() == "0"
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    page.locator("#chsh-qb1").fill("90")
    assert page.locator('[data-practice-pair="3"]').get_attribute("aria-pressed") == "true"
    assert "100 measured pairs" not in page.locator("#chsh-pair-correlation").inner_text()
    assert "Differ 100%" in page.locator("#chsh-pair-correlation").inner_text()
    page.locator("#chsh-pair-sample").click()
    assert "0 matched and 100 differed" in page.locator("#chsh-pair-sample-note").inner_text()
    assert page.locator("#chsh-pair-bob .chsh-qvis-detector[data-lit='true']").inner_text() == "1"
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    page.locator("#chsh-qb1").fill("0")
    # Changing a slider selects a pair that actually uses that setting.
    page.locator('[data-practice-pair="0"]').click()
    page.locator("#chsh-qa1").fill("45")
    assert page.locator('[data-practice-pair="2"]').get_attribute("aria-pressed") == "true"
    assert "Match 50%" in page.locator("#chsh-pair-correlation").inner_text()
    assert "Differ 50%" in page.locator("#chsh-pair-correlation").inner_text()
    assert page.locator("#chsh-discovery-next").is_hidden()
    for k, val in [("a1", "45"), ("b0", "22.5"), ("b1", "-22.5")]:
        page.locator("#chsh-q"+k).fill(val)
    assert page.locator("#chsh-expected").text_content() == "85.36%"
    assert page.locator("#chsh-count").text_content() == "0 rounds"
    assert page.locator("#chsh-discovery-next").is_visible()
    page.locator("#chsh-match-length").select_option("10")
    page.locator("#chsh-discovery-next").click()
    assert page.locator("#chsh-pair-sample").is_disabled()
    assert page.locator("#chsh-round").is_enabled()
    for _ in range(10):
        page.locator("#chsh-round").click()
    assert "MATCH COMPLETE" in page.locator("#chsh-status").inner_text()
    assert page.locator("#chsh-quantum-replay-match").is_visible()
    page.locator("#chsh-quantum-replay-match").click()
    assert page.locator("#chsh-score-round").inner_text() == "0 / 10"
    assert page.locator("#chsh-qa1").input_value() == "45"
    for _ in range(10):
        page.locator("#chsh-round").click()
    page.locator("#chsh-quantum-long-sample").click()
    assert page.locator("#chsh-count").text_content() == "1,000 rounds"
    assert page.locator("#chsh-score-round").inner_text() == "1,000"
    assert page.locator("#chsh-expected").text_content() == "85.36%"
    assert not errors, repr(errors)

    # Iteration 2: all 16 classical deterministic assignments satisfy exactly 1 or 3 pairs.
    page.locator('[data-mode="classical"]').click()
    for mask in range(16):
        for index, key in enumerate(("a0", "a1", "b0", "b1")):
            expected_bit = (mask >> index) & 1
            button = page.locator("#chsh-c"+key)
            if int(button.inner_text()) != expected_bit:
                button.click()
        expected = float(page.locator("#chsh-expected").text_content().strip("%"))
        assert expected in (25.0, 75.0), (mask, expected)
        assert page.locator(".chsh-puzzle-cell[data-satisfied='true']").count() == int(expected / 25)

    # Match is locked after commitment and advances one round per click.
    page.locator("#chsh-reset").click()
    page.locator("#chsh-match-length").select_option("10")
    page.locator("#chsh-match-start").click()
    assert page.locator("#chsh-setup").is_hidden()
    assert "SEPARATED" in page.locator("#chsh-round-feedback").inner_text()
    assert page.locator("#chsh-ca0").is_disabled()
    assert "Alice (you)" in page.locator(".chsh-player").first.inner_text()
    assert "Bob (computer)" in page.locator(".chsh-player").nth(1).inner_text()
    assert page.locator('[data-mode="quantum"]').is_disabled()
    assert page.locator("#chsh-match-length").is_disabled()
    assert page.locator("#chsh-batch").is_disabled()
    for round_number in range(1, 11):
        page.locator("#chsh-round").click()
        assert page.locator("#chsh-y").inner_text() == "?"
        assert page.locator("#chsh-answer-panel").is_visible()
        assert page.locator("#chsh-count").text_content() == f"{round_number - 1} round" + ("" if round_number == 2 else "s")
        x = page.locator("#chsh-x").inner_text()
        page.locator('[data-alice-answer="' + page.locator("#chsh-c" + "a" + x).text_content() + '"]').click()
        page.wait_for_function("(n) => document.querySelector('#chsh-count').textContent === n", arg=f"{round_number} round" + ("" if round_number == 1 else "s"), timeout=6500)
        assert page.locator("#chsh-count").text_content() == f"{round_number} round" + ("" if round_number == 1 else "s")
    assert "MATCH COMPLETE" in page.locator("#chsh-status").inner_text()
    assert page.locator("#chsh-reveal").is_visible()
    assert page.locator("#chsh-reveal").get_attribute("open") is not None
    assert page.locator("#chsh-score-round").inner_text() == "10 / 10"
    assert page.locator("#chsh-setup").is_visible()
    assert page.locator("#chsh-round").is_disabled()
    assert page.locator("#chsh-ca0").is_enabled()
    page.locator("#chsh-reset").click()
    assert page.locator("#chsh-reveal").is_hidden()
    assert page.locator("#chsh-round").is_enabled()
    assert page.locator("#chsh-match-start").is_enabled()
    assert page.locator("#chsh-count").text_content() == "0 rounds"

    # Quantum match locks measurement sliders and preserves theoretical prediction.
    page.locator('[data-mode="quantum"]').click()
    page.locator("#chsh-match-length").select_option("10")
    page.locator("#chsh-match-start").click()
    assert page.locator("#chsh-qa1").is_disabled()
    assert page.locator("#chsh-expected").text_content() == "85.36%"
    page.locator("#chsh-reset").click()
    assert page.locator("#chsh-qa1").is_enabled()
    assert not errors, repr(errors)

    phone = browser.new_page(viewport={"width": 390, "height": 844})
    phone_errors = []
    phone.on("pageerror", lambda e: phone_errors.append(str(e)))
    phone.goto(page_path.resolve().as_uri())
    assert phone.locator("#chsh-welcome-next").inner_text() == "Meet Bob"
    assert phone.locator(".chsh-board").is_hidden()
    for _ in range(3):
        phone.locator("#chsh-welcome-next").click()
    assert phone.locator(".chsh-board").is_visible()
    assert phone.locator("#chsh-guided-plan").is_visible()
    assert phone.locator(".chsh-modes").is_hidden()
    for _ in range(4):
        phone.locator('[data-plan-answer="0"]').click()
    assert phone.locator("#chsh-guided-start").is_visible()
    # Match controls are deliberately hidden during guided planning.
    phone.locator("#chsh-match-length").evaluate("(el) => { el.value = '10'; }")
    phone.locator("#chsh-guided-start").click()
    assert phone.locator("#chsh-guided-plan").is_hidden()
    assert phone.locator(".chsh-match").is_hidden()
    assert phone.locator("#chsh-match-start").is_hidden()
    assert phone.locator("#chsh-match-length").input_value() == "10"
    assert phone.locator("#chsh-separation").is_visible()
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "separate"
    phone.wait_for_function("Number(getComputedStyle(document.querySelector('.chsh-story-divider')).opacity) >= .99")
    assert "chsh-separation-active" in phone.locator("#chsh-separation").get_attribute("class")
    assert phone.locator(".chsh-referee").is_hidden()  # only the separation action is visible
    assert phone.locator("#chsh-separation").get_attribute("aria-hidden") is None
    assert phone.locator("#chsh-match-start").is_disabled()
    assert phone.locator("#chsh-setup").is_hidden()
    assert phone.locator("#chsh-face-referee").is_visible()
    assert phone.locator("#chsh-face-referee").inner_text() == "Receive my first question"
    phone.evaluate("Math.random = () => 0.99")
    phone.locator("#chsh-face-referee").click()
    assert phone.locator("#chsh-separation").is_hidden()
    assert phone.locator(".chsh-match").is_hidden()
    assert phone.locator("#chsh-goal-ribbon").is_visible()
    assert phone.locator(".chsh-ref-person").is_hidden()  # replaced by persistent referee
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "dealing"
    assert phone.locator("#chsh-story .chsh-story-referee").is_visible()
    assert phone.locator("#chsh-referee-deal").is_hidden()
    assert phone.locator("#chsh-referee-deal").is_disabled()
    assert phone.locator("#chsh-deal-stage").is_hidden()
    assert phone.locator("#chsh-deal-x").inner_text() == "?"
    assert phone.locator("#chsh-deal-y").inner_text() == "?"
    assert phone.locator("#chsh-alice-delivery").inner_text() == "Sealed"
    assert phone.locator("#chsh-answer-panel").is_hidden()
    assert "chsh-handout-active" in phone.locator("#chsh-referee").get_attribute("class")
    assert phone.locator(".chsh-story-question-flight").first.evaluate("(el) => getComputedStyle(el).animationName") == "chsh-story-deal"
    assert phone.locator(".chsh-story-question-flight").count() == 2
    assert phone.locator("#chsh-story-y").inner_text() == "Private"
    phone.wait_for_function("() => document.querySelector('#chsh-deal-x').textContent === '1'", timeout=6000)
    assert phone.locator("#chsh-alice-delivery").inner_text() == "Delivered to Alice"
    assert phone.locator("#chsh-deal-bob strong").inner_text() == "?"
    assert phone.locator("#chsh-deal-bob-status").inner_text() == "Private"
    assert "chsh-handout-finished" in phone.locator("#chsh-deal-stage").get_attribute("class")
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "answer"
    assert phone.locator("#chsh-story-x").inner_text() == "1"
    assert phone.locator("#chsh-story-y").inner_text() == "Private"
    assert phone.locator("#chsh-story-b").inner_text() == "Private"
    assert phone.locator("#chsh-referee-deal").is_disabled()
    assert phone.locator("#chsh-y").inner_text() == "?"
    assert phone.locator("#chsh-answer-panel").is_visible()
    assert phone.locator("#chsh-answer-title").inner_text() == "Your question is 1."
    assert phone.locator("#chsh-answer-1").is_disabled()
    assert phone.locator("#chsh-answer-0").inner_text() == "Send answer 0"
    assert phone.locator("#chsh-answer-0").evaluate("(el) => document.activeElement === el")
    phone.locator('[data-alice-answer="0"]').click()
    assert phone.locator("#chsh-verdict-explanation").is_visible()
    assert phone.locator("#chsh-referee-result").is_hidden()
    assert phone.locator("#chsh-referee-deal").is_disabled()
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "judging"
    assert phone.locator("#chsh-story-y").inner_text() == "Private"
    assert phone.locator(".chsh-story-answer-flight").first.evaluate("(el) => getComputedStyle(el).animationName") == "chsh-story-submit"
    phone.wait_for_function("() => document.querySelector('#chsh-referee-result').hidden === false", timeout=6500)
    assert "MUST BE DIFFERENT" in phone.locator("#chsh-verdict-rule").inner_text()
    assert phone.locator("#chsh-referee-result").is_visible()
    assert phone.locator("#chsh-deal-y").inner_text() == "1"
    assert phone.locator("#chsh-deal-bob-status").inner_text() == "Revealed"
    assert "LOSS" in phone.locator("#chsh-referee-result").inner_text()
    assert phone.locator("#chsh-referee-deal").is_enabled()
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "result"
    assert phone.locator("#chsh-story-y").inner_text() == "1"
    assert phone.locator("#chsh-story-b").inner_text() == "0"
    assert phone.locator("#chsh-referee-deal").inner_text() == "Deal the next questions"
    assert phone.locator("#chsh-goal-ribbon").is_visible()
    assert "MATCH" in phone.locator("#chsh-goal-ribbon").inner_text()
    # Complete the guided 10-round match and verify the ending is a single screen.
    for _ in range(9):
        phone.locator("#chsh-referee-deal").click()
        phone.wait_for_function("() => !document.querySelector('#chsh-answer-panel').hidden", timeout=6500)
        phone.locator('[data-alice-answer="0"]').click()
        phone.wait_for_function("() => !document.querySelector('#chsh-referee-deal').disabled || document.querySelector('#chsh-finale').hidden === false", timeout=6500)
    phone.wait_for_function("() => !document.querySelector('#chsh-finale').hidden", timeout=6500)
    assert phone.locator("#chsh-finale").is_visible()
    assert phone.locator("#chsh-story").is_hidden()
    assert "10 rounds" in phone.locator("#chsh-finale-score").inner_text()
    assert phone.locator("#chsh-finale-track span").count() == 10
    assert phone.locator(".chsh-referee").is_hidden()
    assert phone.locator("#chsh-lab").is_hidden()
    assert phone.locator("#chsh-goal-ribbon").is_visible()
    assert phone.locator("#chsh-finale-more").is_visible()
    assert phone.locator("#chsh-finale-more").get_attribute("open") is None
    assert phone.locator("#chsh-guided-proof > div").count() == 4
    assert phone.locator("#chsh-guided-proof > div[data-win='false']").count() == 1
    assert "75% expected" in phone.locator("#chsh-guided-proof-summary").inner_text()
    # The primary next step teaches quantum measurement before exposing advanced settings.
    phone.locator("#chsh-finale-quantum").click()
    phone.locator("#chsh-lesson-skip").click()
    assert phone.locator("#chsh-quantum-journey").is_visible()
    assert phone.locator("#chsh-finale").is_hidden()
    assert phone.locator("#chsh-journey-y").text_content() == "?"
    assert phone.locator("#chsh-journey-b").text_content() == "?"
    assert phone.locator("#chsh-journey-x").text_content() == "?"
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "quantum-receive"
    assert phone.locator(".chsh-story-qubit:visible").count() == 2
    assert phone.locator("#chsh-journey-measure").is_hidden()
    assert phone.locator("#chsh-journey-pair").is_hidden()
    phone.locator("#chsh-journey-prepare").click()
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "quantum-separate"
    assert phone.locator("#chsh-journey-prepare").is_disabled()
    phone.wait_for_function("document.querySelector('#chsh-story').dataset.phase === 'quantum-dealing'")
    assert phone.locator("#chsh-story-y").text_content() == "Private"
    assert phone.locator("#chsh-journey-x").text_content() == "?"
    phone.locator("#chsh-journey-measure").wait_for(state="visible")
    assert phone.locator("#chsh-story").is_hidden()
    assert phone.locator("#chsh-journey-x").inner_text() == "1"
    assert phone.locator("#chsh-journey-alice-tool .chsh-single-flow-basis").evaluate("(el) => el.style.getPropertyValue('--flow-angle')") == "-45deg"
    assert phone.locator("#chsh-journey-bob-tool [data-private='true']").is_visible()
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-axis").count() == 0
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-detector[data-lit='true']").count() == 0
    phone.set_viewport_size({"width": 320, "height": 720})
    assert phone.locator(".chsh-qpair > span").evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
    assert phone.locator(".chsh-qpair").evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
    phone.set_viewport_size({"width": 390, "height": 844})
    assert phone.locator("#chsh-journey-compare").is_hidden()
    assert phone.locator("#chsh-quantum-comparison").is_hidden()
    phone.locator("#chsh-journey-measure").click()
    phone.locator("#chsh-quantum-outcome").wait_for(state="visible")
    assert phone.locator("#chsh-journey-y").inner_text() == "1"
    assert phone.locator("#chsh-quantum-outcome").is_visible()
    assert "LOSS" in phone.locator("#chsh-quantum-outcome").inner_text() or "WIN" in phone.locator("#chsh-quantum-outcome").inner_text()
    assert "85.36%" in phone.locator("#chsh-journey-pair-chance").inner_text()
    assert phone.locator("#chsh-journey-alice-tool .chsh-single-flow-detector[data-lit='true']").get_attribute("data-bit") == phone.locator("#chsh-journey-a").inner_text()
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-detector[data-lit='true']").get_attribute("data-bit") == phone.locator("#chsh-journey-b").inner_text()
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-axis").count() == 2
    phone.locator("#chsh-journey-repeat").click()
    assert phone.locator("#chsh-journey-y").text_content() == "?"
    assert phone.locator("#chsh-journey-b").text_content() == "?"
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-axis").count() == 0
    assert phone.locator("#chsh-journey-bob-tool .chsh-single-flow-detector[data-lit='true']").count() == 0
    assert phone.locator("#chsh-journey-pair-chance").is_hidden()
    assert phone.locator("#chsh-story").get_attribute("data-phase") == "quantum-receive"
    assert phone.locator(".chsh-story-qubit:visible").count() == 2
    phone.locator("#chsh-journey-prepare").click()
    phone.locator("#chsh-journey-measure").click()
    phone.evaluate("""() => {
        let seed = 123456789;
        Math.random = () => {
            seed = (1664525 * seed + 1013904223) >>> 0;
            return seed / 4294967296;
        };
    }""")
    phone.locator("#chsh-journey-compare").click()
    assert phone.locator("#chsh-quantum-comparison").is_visible()
    assert "10 won" in phone.locator("#chsh-journey-quantum").inner_text()
    phone.locator("#chsh-journey-compare").click()
    assert "1,000 won" in phone.locator("#chsh-journey-classical").inner_text()
    assert "85.36%" in phone.locator("#chsh-quantum-comparison").inner_text()
    assert "1,000 won" in phone.locator("#chsh-journey-quantum").inner_text()
    classical_sample = int(phone.locator("#chsh-journey-classical").inner_text().split(" / ")[0])
    quantum_sample = int(phone.locator("#chsh-journey-quantum").inner_text().split(" / ")[0])
    assert 700 < classical_sample < 800 and 800 < quantum_sample < 910
    assert quantum_sample > classical_sample
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    phone.locator("#chsh-comparison-more summary").click()
    phone.locator("#chsh-journey-discover").click()
    assert phone.locator("#chsh-quantum-journey").is_hidden()
    assert phone.locator("#chsh-angle-expected").inner_text() == "75.00%"
    assert phone.locator("#chsh-pair-practice").is_visible()
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    phone.locator('[data-practice-pair="3"]').click()
    phone.locator("#chsh-pair-sample").click()
    assert phone.locator("#chsh-pair-correlation .chsh-qvis-sample-total").is_visible()
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    phone.locator('[data-mode="quantum"]').click()
    assert phone.locator("#chsh-angle-expected").inner_text() == "85.36%"
    # Replay the guided flow in reduced-motion mode (no multi-second timer dependency).
    phone.reload()
    phone.emulate_media(reduced_motion="reduce")
    for _ in range(3):
        phone.locator("#chsh-welcome-next").click()
    for _ in range(4):
        phone.locator('[data-plan-answer="0"]').click()
    phone.locator("#chsh-guided-start").click()
    phone.evaluate("Math.random = () => 0.01")
    phone.locator("#chsh-face-referee").click()
    for index in range(10):
        phone.locator("#chsh-answer-0").click(timeout=3000)
        if index < 9:
            phone.locator("#chsh-referee-deal").click(timeout=3000)
    phone.locator("#chsh-finale-again").click(timeout=3000)
    assert phone.locator("#chsh-finale").is_hidden()
    assert phone.locator("#chsh-referee-deal").is_visible()
    assert phone.locator("#chsh-score-round").inner_text() == "0 / 10"
    phone.emulate_media(reduced_motion="reduce")
    assert phone.locator(".chsh-story-question-flight").first.evaluate("(el) => getComputedStyle(el).animationName") == "none"
    phone.locator("#chsh-reset").click()
    assert phone.locator("#chsh-setup").is_visible()
    phone.locator("#chsh-guided-review").click() if phone.locator("#chsh-guided-review").is_visible() else None
    assert phone.locator("#chsh-setup").bounding_box()["y"] < phone.locator(".chsh-referee").bounding_box()["y"]
    assert phone.locator(".chsh-match").is_visible()  # leaving guided play restores advanced setup
    phone.locator('[data-mode="quantum"]').click()
    phone.locator("#chsh-round").click()
    assert phone.locator("#chsh-count").text_content() == "1 round"
    assert phone.locator("#chsh-score-wins").is_visible()
    assert phone.locator("#chsh-players").count() == 0  # class-based player grid
    assert phone.locator(".chsh-players").is_visible()
    assert phone.locator("#chsh-round-feedback").is_visible()
    phone.emulate_media(reduced_motion="reduce")
    assert phone.locator("#chsh-separation").evaluate("(el) => getComputedStyle(el).animationName") == "none"
    assert phone.locator("#chsh-round-feedback").evaluate("(el) => getComputedStyle(el).animationName") == "none"
    assert not phone_errors, repr(phone_errors)
    browser.close()
    print("PASS CHSH: classical logic, quantum bound and sampling, angle inputs, challenge and mobile")


