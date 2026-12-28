"""Rendered story, viewport fit, privacy and optional simulation regression."""
from pathlib import Path
from playwright.sync_api import sync_playwright

url = Path("_site/learn/chsh-game/index.html").resolve().as_uri()
out = Path("test-artifacts")
out.mkdir(exist_ok=True)

def snap(page, name):
    page.screenshot(path=str(out / f"{name}.png"))

def fit(page, action, *, rule=True):
    # Measure hitbox and story (not just visibility); account for the fixed masthead.
    details = page.evaluate("""({action,rule}) => {
      const bounds = sel => {
        const e=document.querySelector(sel),r=e.getBoundingClientRect();
        return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:r.height,width:r.width};
      };
      const masthead=document.querySelector('.masthead');
      const header=masthead?Math.max(0,masthead.getBoundingClientRect().bottom):0;
      return {viewport:innerHeight,width:innerWidth,header,action:bounds(action),
        scene:bounds('#chsh-story'),rule:rule?bounds('#chsh-goal-ribbon'):null};
    }""", {"action": action, "rule": rule})
    print("VIEWPORT FIT", details)
    for label in ("action", "scene", "rule"):
        box=details[label]
        if box is None: continue
        assert box["top"] >= details["header"]-2, (label, details)
        assert box["bottom"] <= details["viewport"]+2, (label, details)
        assert box["left"] >= -1 and box["right"] <= details["width"]+1, (label, details)
    assert details["action"]["height"] >= 44, details
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    for width,height in ((390,844),(430,932),(768,1024),(1280,900),(320,568)):
        page=browser.new_page(viewport={"width":width,"height":height},has_touch=width<=768,is_mobile=width<=430,reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url)
        story=page.locator("#chsh-story")
        page.evaluate("window.originalChshStory = document.querySelector('#chsh-story')")
        assert story.get_attribute("data-phase") == "alone"
        for phase in ("meet","referee","plan"):
            page.locator("#chsh-welcome-next").click()
            assert story.get_attribute("data-phase")==phase
        fit(page,'[data-plan-answer="0"]')
        snap(page,f"{width}-plan")
        for _ in range(4):
            page.locator('[data-plan-answer="0"]').click()
        snap(page,f"{width}-plan-complete")
        fit(page,"#chsh-guided-start")
        page.locator("#chsh-guided-start").click()
        assert story.get_attribute("data-phase")=="separate"
        fit(page,"#chsh-face-referee")
        snap(page,f"{width}-separate")
        page.evaluate("Math.random = () => 0.99")
        page.locator("#chsh-face-referee").click()
        page.locator("#chsh-answer-0").wait_for(state="visible")
        page.wait_for_function("document.querySelector('#chsh-story').dataset.phase === 'answer'")
        assert page.locator("#chsh-story-x").inner_text()=="1"
        assert page.locator("#chsh-story-y").inner_text()=="Private"
        assert page.locator("#chsh-story-b").inner_text()=="Private"
        assert page.locator("#chsh-answer-1").is_hidden()
        assert page.locator("#chsh-answer-0").evaluate("(el) => document.activeElement === el")
        fit(page,"#chsh-answer-0")
        snap(page,f"{width}-answer")
        assert page.evaluate("window.originalChshStory === document.querySelector('#chsh-story')")
        for i in range(3):
            if width<=430: page.locator("#chsh-answer-0").tap()
            else: page.locator("#chsh-answer-0").press("Enter")
            page.wait_for_function("document.querySelector('#chsh-story').dataset.phase === 'result'")
            assert page.locator("#chsh-story-y").inner_text()=="1"
            assert page.locator("#chsh-story-b").inner_text()=="0"
            assert "LOSS" in page.locator("#chsh-referee-result").inner_text()
            fit(page,"#chsh-referee-deal")
            if i==0: snap(page,f"{width}-verdict")
            if i<2:
                assert page.locator("#chsh-finish-rounds").is_hidden()
                page.locator("#chsh-referee-deal").click()
                page.locator("#chsh-answer-0").wait_for(state="visible")
        assert page.locator("#chsh-finish-rounds").inner_text()=="Simulate remaining 7 rounds"
        page.locator("#chsh-finish-rounds").click()
        assert page.locator("#chsh-finale").is_visible()
        assert page.locator("#chsh-finale-score").inner_text()=="You won 0 of 10 rounds"
        assert page.locator("#chsh-finale-track span").count()==10
        assert "7 rounds simulated" in page.locator("#chsh-finale-message").inner_text()
        assert "75% expected" in page.locator("#chsh-guided-proof-summary").inner_text()
        assert story.is_hidden()
        snap(page,f"{width}-finale")
        # Count draws from the simulator, not unrelated scripts on the built site.
        page.evaluate("""() => {
            window.journeyRandomCalls=0;
            const model=window.QTMeasurement;
            const rng=()=>{window.journeyRandomCalls++;return 0.99;};
            window.QTMeasurement={...model,
                randomQuestionPair:()=>model.randomQuestionPair(rng),
                sampleRound:(x,y,settings)=>model.sampleRound(x,y,settings,rng)};
        }""")
        page.locator("#chsh-finale-quantum").click()
        assert story.get_attribute("data-phase") == "quantum-receive"
        assert page.locator(".chsh-story-qubit:visible").count() == 2
        assert page.evaluate("window.originalChshStory === document.querySelector('#chsh-story')")
        assert page.evaluate("window.journeyRandomCalls") == 0
        assert page.locator("#chsh-journey-pair").is_hidden()
        fit(page,"#chsh-journey-prepare")
        snap(page,f"{width}-quantum-receive")
        page.locator("#chsh-journey-prepare").click()
        page.locator("#chsh-journey-measure").wait_for(state="visible")
        assert story.is_hidden()
        assert page.evaluate("window.journeyRandomCalls") == 2
        assert page.locator("#chsh-journey-bob-tool [data-private='true']").is_visible()
        assert page.locator("#chsh-journey-y").inner_text()=="?"
        assert page.locator("#chsh-journey-pair .chsh-story-person:visible").count()==2
        assert page.locator("#chsh-journey-pair .chsh-journey-input:visible").count()==2
        assert page.locator("#chsh-journey-pair .chsh-journey-input").first.evaluate("(el)=>getComputedStyle(el).animationName")== "none"
        snap(page,f"{width}-quantum")
        if width in (390,430):
            bounds=page.locator("#chsh-journey-measure").bounding_box()
            header=page.locator(".masthead").bounding_box()
            print("QUANTUM ACTION", width, bounds, header)
            assert bounds["height"]>=44 and bounds["y"]+bounds["height"]<=height+1, (width,bounds)
            assert bounds["y"]>=header["y"]+header["height"]-2, (width,bounds,header)
        page.locator("#chsh-journey-measure").click()
        assert page.evaluate("window.journeyRandomCalls") == 4
        page.locator("#chsh-quantum-outcome").wait_for(state="visible")
        assert page.locator("#chsh-journey-pair .chsh-journey-input").count()==0
        assert page.locator("#chsh-journey-pair .chsh-qvis-detector[data-lit='true']").count()==2
        snap(page,f"{width}-quantum-result")
        page.locator("#chsh-journey-repeat").click()
        assert story.get_attribute("data-phase") == "quantum-receive"
        assert page.evaluate("window.journeyRandomCalls") == 4
        assert page.locator("#chsh-journey-y").text_content() == "?"
        assert page.locator("#chsh-journey-b").text_content() == "?"
        page.locator("#chsh-journey-prepare").click()
        page.locator("#chsh-journey-measure").click()
        page.locator("#chsh-journey-compare").click()
        assert page.locator("#chsh-quantum-comparison").is_visible()
        assert page.locator(".chsh-qpair").is_hidden()
        snap(page,f"{width}-comparison")
        if width==390:
            # Reset synchronously during preparation: even a pending timer cannot deal or sample.
            page.locator("#chsh-journey-repeat").click()
            page.evaluate("""() => {
                document.querySelector('#chsh-journey-prepare').click();
                document.querySelector('#chsh-reset').click();
            }""")
            page.wait_for_timeout(120)
            assert story.is_hidden()
            assert page.locator("#chsh-quantum-journey").is_hidden()
            assert page.locator("#chsh-journey-x").text_content()=="?"
            assert page.locator("#chsh-journey-y").text_content()=="?"
        assert not errors, errors
        page.close()
    # Reset during delivery. Old timers must not reveal a private bit or change score.
    page=browser.new_page(viewport={"width":390,"height":844})
    page.goto(url)
    for _ in range(3): page.locator("#chsh-welcome-next").click()
    for _ in range(4): page.locator('[data-plan-answer="0"]').click()
    page.locator("#chsh-guided-start").click()
    page.locator("#chsh-face-referee").click()
    page.locator("#chsh-reset").click()
    page.wait_for_timeout(2100)
    assert page.locator("#chsh-story").is_hidden()
    assert page.locator("#chsh-count").text_content()=="0 rounds"
    assert page.locator("#chsh-y").text_content()=="?"
    # Cancellation during judging must also clear pending reveal and keep scores at zero.
    page.reload()
    for _ in range(3): page.locator("#chsh-welcome-next").click()
    for _ in range(4): page.locator('[data-plan-answer="0"]').click()
    page.locator("#chsh-guided-start").click()
    page.locator("#chsh-face-referee").click()
    page.locator("#chsh-answer-0").click()
    assert page.locator("#chsh-story").get_attribute("data-phase")=="judging"
    page.locator("#chsh-reset").click()
    page.wait_for_timeout(2400)
    assert page.locator("#chsh-story").is_hidden()
    assert page.locator("#chsh-count").text_content()=="0 rounds"
    assert page.locator("#chsh-y").text_content()=="?"
    # Normal-motion run with screenshots of actual question delivery and local measurement.
    page.reload()
    page.emulate_media(reduced_motion="reduce")
    for _ in range(3): page.locator("#chsh-welcome-next").click()
    for _ in range(4): page.locator('[data-plan-answer="0"]').click()
    page.locator("#chsh-guided-start").click()
    page.locator("#chsh-face-referee").click()
    for i in range(3):
        page.locator("#chsh-answer-0").click()
        page.wait_for_function("document.querySelector('#chsh-story').dataset.phase==='result'")
        if i<2: page.locator("#chsh-referee-deal").click()
    page.locator("#chsh-finish-rounds").click()
    page.emulate_media(reduced_motion="no-preference")
    page.locator("#chsh-finale-quantum").click()
    assert page.locator(".chsh-story-qubit").first.evaluate("(el)=>getComputedStyle(el).animationName")=="chsh-pair-distribute"
    snap(page,"390-pair-distribution")
    page.locator("#chsh-journey-prepare").click()
    page.wait_for_function("document.querySelector('#chsh-story').dataset.phase==='quantum-dealing'")
    assert page.locator(".chsh-story-divider span").is_hidden()
    assert page.locator("#chsh-story-caption").is_visible()
    snap(page,"390-quantum-delivery")
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    page.locator("#chsh-journey-measure").click()
    assert page.locator("#chsh").get_attribute("data-journey-phase")=="measuring"
    assert page.locator("#chsh-journey-measure").is_disabled()
    assert page.locator("#chsh-journey-y").text_content()=="?"
    assert page.locator("#chsh-journey-b").text_content()=="?"
    assert page.locator("#chsh-journey-pair .chsh-qvis-detector[data-lit='true']").count()==0
    assert page.locator(".chsh-journey-input").first.evaluate("(el)=>getComputedStyle(el).animationName")=="chsh-qubit-enter"
    snap(page,"390-quantum-measuring")
    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
    assert page.locator("#chsh-journey-pair .chsh-qvis-detector[data-lit='true']").count()==2
    # Cancel a second measurement in flight, then ensure its timer cannot expose results.
    page.locator("#chsh-journey-repeat").click()
    page.locator("#chsh-journey-prepare").click()
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    page.evaluate("""() => {
        document.querySelector('#chsh-journey-measure').click();
        document.querySelector('#chsh-reset').click();
    }""")
    page.wait_for_timeout(650)
    assert page.locator("#chsh-quantum-journey").is_hidden()
    assert page.locator("#chsh-journey-y").text_content()=="?"
    assert page.locator("#chsh-journey-b").text_content()=="?"
    browser.close()
    print("PASS CHSH STORY: five viewport sizes, phase sequence, private inputs, touch targets, simulation, reset")
