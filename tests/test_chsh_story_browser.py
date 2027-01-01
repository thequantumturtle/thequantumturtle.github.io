"""Rendered story, viewport fit, privacy and optional simulation regression."""
from pathlib import Path
from math import cos, sin, radians, isclose
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import unquote, urlsplit
import re
from playwright.sync_api import sync_playwright

url = Path("_site/learn/chsh-game/index.html").resolve().as_uri()
out = Path("test-artifacts")
out.mkdir(exist_ok=True)

@contextmanager
def served_site():
    # Keep the established file:// walkthroughs unchanged. The new visual
    # checks use an HTTP origin so absolute Jekyll asset URLs (notably main.css)
    # resolve correctly and the real fixed masthead and typography participate.
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

    handler = partial(QuietHandler, directory=str(Path("_site").resolve()))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/learn/chsh-game/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

def route_built_assets(page):
    # Production Pages can emit fully qualified site asset URLs; the local
    # build can emit root-relative URLs instead. In either case use bytes from
    # this candidate's _site, never the currently deployed version.
    asset_root = (Path("_site") / "assets").resolve()

    def serve(route):
        path = unquote(urlsplit(route.request.url).path).removeprefix("/assets/")
        asset = (asset_root / path).resolve()
        if asset.is_relative_to(asset_root) and asset.is_file():
            route.fulfill(path=str(asset))
        else:
            route.abort()

    page.route("https://thequantumturtle.github.io/assets/**", serve)

def snap(page, name):
    page.screenshot(path=str(out / f"{name}.png"))  # Preserve evidence even when a guard fails.
    if page.url.startswith("http") and page.locator(".qt-feedback-open").is_visible():
        # Enabled feedback occupies the theme's existing footer whitespace,
        # not lesson space. Hiding the launcher must not change page height.
        geometry=page.evaluate("""() => {
          const button=document.querySelector('.qt-feedback-open');
          const root=document.querySelector('#chsh').getBoundingClientRect();
          const footer=document.querySelector('.page__footer').getBoundingClientRect();
          const b=button.getBoundingClientRect(), height=document.documentElement.scrollHeight;
          button.hidden=true;
          const without=document.documentElement.scrollHeight;
          button.hidden=false;
          return {height,without,rootBottom:root.bottom,footerTop:footer.top,top:b.top,bottom:b.bottom,left:b.left,right:b.right,width:innerWidth};
        }""")
        assert geometry["height"]==geometry["without"],(name,geometry)
        assert geometry["top"]>=geometry["rootBottom"] and geometry["bottom"]<=geometry["footerTop"],(name,geometry)
        assert geometry["left"]>=0 and geometry["right"]<=geometry["width"],(name,geometry)
        if name.startswith(("430-","1280-")) and name.endswith(("-stage4-private","-stage4-referee","-stage4-ten")):
            heading=page.locator("#chsh h1").bounding_box()
            masthead=page.locator(".masthead").bounding_box()
            # The deployed desktop heading's line box starts 11px behind
            # the masthead, with its glyphs still readable. Prevent a larger
            # shift; matched screenshots independently check the actual text.
            assert heading["y"]+.30*heading["height"]>=masthead["y"]+masthead["height"]-2,(name,heading,masthead)

def assert_plan_preview(page,index,angles):
    """Cross-check the selected question mapping and the actual plotted distribution.

    The expected probabilities here are calculated independently of the page's
    model so a shared implementation error cannot make both sides of a test pass.
    """
    x,y=index>>1,index&1
    a,b=angles
    gap=min(abs(a-b)%180,180-abs(a-b)%180)
    assert page.locator("#chsh-plan-alice-question").inner_text()==f"If asked {x}"
    assert page.locator("#chsh-plan-bob-question").inner_text()==f"If asked {y}"
    assert page.locator("#chsh-plan-alice-angle").inner_text()==f"{a:g}°"
    assert page.locator("#chsh-plan-bob-angle").inner_text()==f"{b:g}°"
    assert page.locator("#chsh-plan-angle-gap").inner_text()==f"{gap:g}° apart"
    relative=page.locator("#chsh-plan-relative-angles")
    assert float(relative.get_attribute("data-angle-a"))==a
    assert float(relative.get_attribute("data-angle-b"))==b
    assert float(relative.get_attribute("data-gap"))==gap
    # The drawn measurement axes must agree with the selected angles, even
    # when the gap wraps across +90/-90. Measure the line vectors in the SVG
    # coordinate system (including any transforms), not just their data labels.
    drawn=relative.evaluate("""svg => {
      const basis=svg.getCTM().inverse();
      const lines=['a','b'].map(id=>{
        const line=svg.querySelector('#chsh-plan-relative-'+id);
        const tf=basis.multiply(line.getCTM());
        const p=new DOMPoint(line.x1.baseVal.value,line.y1.baseVal.value).matrixTransform(tf);
        const q=new DOMPoint(line.x2.baseVal.value,line.y2.baseVal.value).matrixTransform(tf);
        const angle=Math.atan2(p.y-q.y,q.x-p.x)*180/Math.PI;
        return {angle,length:Math.hypot(q.x-p.x,q.y-p.y),center:[(p.x+q.x)/2,(p.y+q.y)/2]};
      });
      const path=svg.querySelector('#chsh-plan-relative-arc'),d=path.getAttribute('d')||'';
      const length=d?path.getTotalLength():0;
      const samples=length?[0,.5,1].map(t=>{
        const p=path.getPointAtLength(t*length).matrixTransform(basis.multiply(path.getCTM()));
        const [cx,cy]=lines[0].center;
        return {angle:Math.atan2(cy-p.y,p.x-cx)*180/Math.PI,radius:Math.hypot(p.x-cx,p.y-cy)};
      }):[];
      return {lines,arc:{length,samples}};
    }""")
    for angle,line in zip(angles,drawn["lines"]):
        assert line["length"]>0
        assert abs((line["angle"]-angle+90)%180-90)<.05,(index,angles,drawn)
    assert all(abs(u-v)<.05 for u,v in zip(drawn["lines"][0]["center"],drawn["lines"][1]["center"]))
    arc=drawn["arc"]
    if not gap:
        assert arc["length"]==0
    else:
        assert arc["length"]>0 and len(arc["samples"])==3
        assert all(abs(sample["radius"]-18)<.2 for sample in arc["samples"]),arc
        assert abs(arc["length"]-18*radians(gap))<.5,(gap,arc)
        ends=[arc["samples"][0]["angle"],arc["samples"][-1]["angle"]]
        assert any(all(abs((actual-wanted+90)%180-90)<.1 for actual,wanted in zip(ends,order)) for order in (angles,angles[::-1])),(angles,arc)
    assert relative.locator("[marker-end], .chsh-single-flow-state-vector").count()==0
    local_text=page.locator("#chsh-plan-local-chances").inner_text()
    assert "50/50" in local_text
    assert "match or differ" in local_text
    match=cos(radians(a-b))**2
    differ=sin(radians(a-b))**2
    expected=[match/2,differ/2,differ/2,match/2]
    parity=x&y
    win_rows=["01","10"] if parity else ["00","11"]
    expected_win=differ if parity else match
    joint=page.locator("#chsh-plan-joint .chsh-system-flow")
    assert joint.get_attribute("data-stage")=="ready"
    assert joint.get_attribute("data-win-parity")==("differ" if parity else "match")
    assert joint.locator(".chsh-system-bit[data-lit=true]").count()==0
    assert joint.locator(".chsh-system-row[data-selected=true], .chsh-system-pulse").count()==0
    rows=joint.locator(".chsh-system-row[data-win=true]")
    assert rows.evaluate_all("(els)=>els.map(e=>e.dataset.pair)")==win_rows
    assert rows.locator(".chsh-system-win-tag").all_text_contents()==["WIN","WIN"]
    assert joint.locator(".chsh-system-row[data-win=false]").count()==2
    probabilities=joint.locator(".chsh-system-branch").evaluate_all("(els)=>els.map(e=>Number(e.dataset.probability))")
    assert len(probabilities)==4 and all(isclose(actual,wanted,abs_tol=1e-10) for actual,wanted in zip(probabilities,expected))
    assert abs(sum(probabilities)-1)<1e-10
    for marginal in (probabilities[0]+probabilities[1],probabilities[0]+probabilities[2]):
        assert isclose(marginal,.5,abs_tol=1e-10)
    assert abs(sum(p for bits,p in zip(("00","01","10","11"),probabilities) if bits in win_rows)-expected_win)<1e-10
    assert joint.locator(".chsh-system-percent").all_text_contents()==[f"{100*p:.2f}%" for p in expected]
    # Real rendered column separation, including full-width 50.00% labels.
    # Merely checking viewBox bounds misses collisions with neighboring bits.
    column_gaps=joint.evaluate("""svg => [...svg.querySelectorAll('.chsh-system-row')].map(row=>{
      const bits=[...row.querySelectorAll('.chsh-system-bit-box')].map(n=>n.getBBox());
      const chance=row.querySelector('.chsh-system-percent').getBBox();
      const win=row.querySelector('.chsh-system-win-tag').getBBox();
      return [bits[1].x-bits[0].x-bits[0].width,
        chance.x-bits[1].x-bits[1].width,win.x-chance.x-chance.width];
    })""")
    assert all(gap>=3 for row in column_gaps for gap in row),(index,angles,column_gaps)
    win=f"{100*expected_win:.2f}%"
    assert page.locator(f'[data-lesson-pair="{index}"] .chsh-plan-pair-win').inner_text()==win
    note=page.locator("#chsh-plan-preview-note").inner_text()
    assert all(bits in note for bits in win_rows) and win in note
    assert "chance" in note.lower()
    assert "win" in joint.get_attribute("aria-label").lower()

def fit(page, action, *, rule=True, scene="#chsh-story"):
    # Measure hitbox and story (not just visibility); account for the fixed masthead.
    details = page.evaluate("""({action,rule,scene}) => {
      const bounds = sel => {
        const e=document.querySelector(sel),r=e.getBoundingClientRect();
        return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:r.height,width:r.width};
      };
      const masthead=document.querySelector('.masthead');
      const header=masthead?Math.max(0,masthead.getBoundingClientRect().bottom):0;
      return {viewport:innerHeight,width:innerWidth,header,action:bounds(action),
        scene:bounds(scene),rule:rule?bounds('#chsh-goal-ribbon'):null};
    }""", {"action": action, "rule": rule, "scene": scene})
    print("VIEWPORT FIT", details)
    for label in ("action", "scene", "rule"):
        box=details[label]
        if box is None: continue
        assert box["top"] >= details["header"]-2, (label, details)
        assert box["bottom"] <= details["viewport"]+2, (label, details)
        assert box["left"] >= -1 and box["right"] <= details["width"]+1, (label, details)
    assert details["action"]["height"] >= 44, details
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

def tap_measure(page):
    button=page.locator("#chsh-lesson-measure")
    box=button.bounding_box()
    header=page.locator(".masthead").bounding_box()
    assert box["y"]>=header["y"]+header["height"]-2 and box["y"]+box["height"]<=page.viewport_size["height"]+2,(box,header)
    assert button.is_enabled()
    page.touchscreen.tap(box["x"]+box["width"]/2, box["y"]+box["height"]/2)

def align_experiment(page):
    page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-lesson-system').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-6,behavior:'instant'})""")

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
            window.journeyRngValues=[];
            const rng=()=>{window.journeyRandomCalls++;return window.journeyRngValues.shift()??0.99;};
            window.QTMeasurement={...model,
                randomQuestionPair:()=>model.randomQuestionPair(rng),
                sampleRound:(x,y,settings)=>model.sampleRound(x,y,settings,rng)};
        }""")
        page.locator("#chsh-finale-quantum").click()
        fit(page,"#chsh-single-angle",rule=False,scene="#chsh-journey-pair")
        fit(page,"#chsh-single-measure",rule=False,scene="#chsh-journey-pair")
        flow=page.locator("#chsh-journey-alice-tool .chsh-single-flow")
        assert flow.is_visible()
        assert flow.locator(".chsh-single-flow-state-vector").count()==1
        assert flow.locator(".chsh-single-flow-percent").all_text_contents()==["100%","0%"]
        # Number colors are distinct from the players and remain consistent on paths, axes and labels.
        assert flow.locator(".chsh-single-flow-branch").evaluate_all("(els)=>els.map(el=>getComputedStyle(el).stroke)")==["rgb(23, 111, 113)","rgb(135, 67, 109)"]
        assert flow.locator(".chsh-single-flow-axis").evaluate_all("(els)=>els.map(el=>getComputedStyle(el).stroke)")==["rgb(23, 111, 113)","rgb(135, 67, 109)"]
        assert flow.locator(".chsh-single-flow-percent").evaluate_all("(els)=>els.map(el=>getComputedStyle(el).fill)")==["rgb(18, 86, 88)","rgb(108, 49, 86)"]
        assert page.locator("#chsh-journey-pair .chsh-story-alice").count()==1
        assert page.locator("#chsh-journey-pair .chsh-story-alice").evaluate("(el)=>getComputedStyle(el,'::before').backgroundImage.includes('radial-gradient')")
        assert page.locator("#chsh-journey-pair .chsh-story-alice").evaluate("(el)=>getComputedStyle(el,'::before').clipPath.startsWith('path(')")
        # Actual SVG text boxes must not touch, including on the narrowest phone.
        first_line=[flow.locator(".chsh-single-flow-title").nth(i).bounding_box() for i in (0,2,4)]
        for left,right in zip(first_line,first_line[1:]):
            assert right["x"]-left["x"]-left["width"]>=3, (width,first_line)


        assert flow.locator(".chsh-single-flow-percent").first.evaluate("(el)=>parseFloat(getComputedStyle(el).fontSize)*el.getScreenCTM().a")>=12
        assert flow.evaluate("(el)=>el.scrollWidth<=el.clientWidth+1")
        assert page.locator("#chsh-single-prep-label").is_hidden()
        snap(page,f"{width}-single-qubit-lesson")
        page.locator("#chsh-lesson-skip").click()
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
        assert page.locator("#chsh-journey-bob-tool .chsh-qvis-channels").count()==0
        assert page.locator("#chsh-journey-pair .chsh-compact-local-flow").count()==2
        assert page.locator("#chsh-journey-y").inner_text()=="?"
        assert page.locator("#chsh-journey-pair .chsh-story-person:visible").count()==2
        assert page.locator("#chsh-journey-pair .chsh-single-flow-pair-ring:visible").count()==4
        assert page.locator("#chsh-journey-pair .chsh-single-flow-inlet-pulse").count()==0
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
        assert page.locator("#chsh-journey-pair .chsh-single-flow-inlet-pulse").count()==0
        assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit='true']").count()==2
        assert page.locator("#chsh-journey-divider").inner_text().startswith("Referee ·")
        assert page.locator("#chsh-quantum-outcome").get_attribute("data-won")=="true"
        assert page.locator("#chsh-quantum-outcome").inner_text().startswith("WIN")
        assert "need different answers" in page.locator("#chsh-quantum-outcome").inner_text()
        assert "Before measuring" in page.locator("#chsh-journey-pair-chance").inner_text()
        snap(page,f"{width}-quantum-result")
        page.evaluate("window.journeyRngValues=[0,0,0,0.99]")
        page.locator("#chsh-journey-repeat").click()
        assert story.is_hidden()
        assert page.evaluate("window.journeyRandomCalls") == 6
        assert "1/10 played · 1 won" in page.locator("#chsh-journey-divider").inner_text()
        assert page.locator("#chsh-journey-y").text_content() == "?"
        assert page.locator("#chsh-journey-b").text_content() == "?"
        assert page.locator("#chsh-quantum-outcome").text_content()==""
        assert page.locator("#chsh-journey-pair-chance").text_content()==""
        page.locator("#chsh-journey-measure").click()
        page.locator("#chsh-quantum-outcome").wait_for(state="visible")
        assert "2/10 played · 1 won" in page.locator("#chsh-journey-divider").inner_text()
        assert page.locator("#chsh-journey-compare").inner_text()=="Simulate 8 remaining rounds"
        page.locator("#chsh-journey-compare").click()
        assert page.evaluate("window.journeyRandomCalls")==40
        assert "You played 2 rounds" in page.locator("#chsh-comparison-note").inner_text()
        assert page.locator("#chsh-quantum-comparison").is_visible()
        assert page.locator(".chsh-qpair").is_hidden()
        assert page.locator("#chsh-quantum-ten span").count()==10
        assert page.locator("#chsh-quantum-ten span").evaluate_all("(rows)=>rows.slice(0,2).map(r=>r.dataset.win)")==["true","false"]
        assert page.locator("#chsh-classical-ten span").evaluate_all("(rows)=>rows.slice(0,2).map(r=>r.dataset.win)")==["false","true"]
        snap(page,f"{width}-comparison")
        assert page.locator("#chsh-classical-observed-bar").evaluate("(el)=>parseFloat(el.style.width)")==10
        assert page.locator("#chsh-quantum-observed-bar").evaluate("(el)=>parseFloat(el.style.width)")==90
        assert page.locator("#chsh-journey-adjust").is_hidden()
        page.locator("#chsh-journey-compare").click()
        assert page.locator("#chsh-quantum-journey-title").inner_text()=="Quantum challenge complete"
        assert page.locator("#chsh-comparison-insight").inner_text().startswith("Your expected rate is 10.36 percentage points above")
        assert page.locator("#chsh-journey-adjust").is_visible()
        assert page.locator("#chsh-journey-adjust").bounding_box()["height"]>=44
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        snap(page,f"{width}-stage4-complete")
        if width==390:
            # Play all ten manually. No simulation draws, repeat separation or duplicate commits.
            page.locator("#chsh-journey-adjust").click()
            page.locator("#chsh-lesson-agree").click()
            start=page.evaluate("window.journeyRandomCalls")
            page.locator("#chsh-journey-prepare").click()
            for i in range(10):
                page.locator("#chsh-journey-measure").wait_for(state="visible")
                assert f"{i}/10 played" in page.locator("#chsh-journey-divider").inner_text()
                assert page.locator("#chsh-journey-y").text_content()=="?"
                page.evaluate("""() => {
                    const measure=document.querySelector('#chsh-journey-measure');
                    measure.click();measure.click();
                }""")
                if i<9:
                    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
                    page.locator("#chsh-journey-repeat").click()
            page.locator("#chsh-quantum-comparison").wait_for(state="visible")
            assert page.evaluate("window.journeyRandomCalls")==start+40
            assert "You played all 10 rounds" in page.locator("#chsh-comparison-note").inner_text()
            assert page.locator("#chsh-quantum-ten span[data-win='true']").count()==10
            page.locator("#chsh-nav-back").click()
            assert "10/10 played" in page.locator("#chsh-journey-divider").inner_text()
            assert page.locator("#chsh-journey-repeat").is_hidden()
            page.locator("#chsh-journey-compare").click()
            assert page.evaluate("window.journeyRandomCalls")==start+40
            page.locator("#chsh-journey-compare").click()
            # Reset synchronously during preparation: even a pending timer cannot deal or sample.
            page.locator("#chsh-journey-adjust").click()
            page.locator("#chsh-lesson-agree").click()
            assert page.locator("#chsh-journey-quantum").text_content()==""
            assert page.locator("#chsh-quantum-ten span").count()==0
            assert page.locator("#chsh-quantum-observed-bar").evaluate("(el)=>el.style.width")=="0%"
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
    page.locator("#chsh-lesson-skip").click()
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
    assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit='true']").count()==0
    assert page.locator("#chsh-journey-alice-tool .chsh-single-flow-inlet-pulse").count()==1
    assert page.locator("#chsh-journey-bob-tool .chsh-single-flow-inlet-pulse").count()==0
    snap(page,"390-quantum-measuring")
    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
    assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit='true']").count()==2
    # A timed referee reveal must respect a deliberate manual scroll.
    page.locator("#chsh-journey-repeat").click()
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    scroll=page.evaluate("""() => {
        document.querySelector('#chsh-journey-measure').click();
        window.scrollTo({top:0,behavior:'instant'});
        return scrollY;
    }""")
    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
    assert abs(page.evaluate("scrollY")-scroll)<=1
    # Cancel a measurement in flight, then ensure its timer cannot expose results.
    page.locator("#chsh-journey-repeat").click()
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    page.evaluate("""() => {
        document.querySelector('#chsh-journey-measure').click();
        document.querySelector('#chsh-reset').click();
    }""")
    page.wait_for_timeout(650)
    assert page.locator("#chsh-quantum-journey").is_hidden()
    assert page.locator("#chsh-journey-y").text_content()=="?"
    assert page.locator("#chsh-journey-b").text_content()=="?"
    # Chapter navigation: skip classical, revisit intro/plan, and preserve stable outcomes.
    page=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    nav=page.locator("#chsh-chapters")
    assert nav.is_visible()
    assert nav.locator("[aria-current='step']").inner_text()=="Intro"
    assert page.locator("#chsh-nav-back").is_disabled()
    page.locator('[data-chapter="quantum"]').tap()
    assert nav.locator("[aria-current='step']").inner_text()=="Quantum"
    assert page.locator("#chsh").get_attribute("data-journey-phase")=="lesson-single"
    assert page.locator("#chsh-story").is_hidden()
    assert page.locator("#chsh-welcome").is_hidden()
    fit(page,"#chsh-single-angle",rule=False,scene="#chsh-journey-pair")
    snap(page,"390-direct-quantum-navigation")
    flow=page.locator("#chsh-journey-alice-tool .chsh-single-flow")
    page.evaluate("window.originalSingleFlow=document.querySelector('.chsh-single-flow')")
    for angle,labels in ((0,["100%","0%"]),(22.5,["85.4%","14.6%"]),(45,["50%","50%"]),(90,["0%","100%"])):
        page.locator("#chsh-single-angle").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
        assert flow.locator(".chsh-single-flow-percent").all_text_contents()==labels
        assert page.evaluate("window.originalSingleFlow===document.querySelector('.chsh-single-flow')")
        branches=flow.locator(".chsh-single-flow-branch")
        assert branches.count()==2
        widths=[float(b.get_attribute("stroke-width")) for b in branches.all()]
        assert abs(sum(widths)-28)<1e-8
        assert abs(widths[0]-28*float(labels[0][:-1])/100)<.02
        for bit in (0,1):
            label=flow.locator(f".chsh-single-flow-percent[data-bit='{bit}']").bounding_box()
            detector=flow.locator(f".chsh-single-flow-detector[data-bit='{bit}'] .chsh-single-flow-detector-box").bounding_box()
            assert label["x"]+label["width"]<=flow.bounding_box()["x"]+flow.bounding_box()["width"]+1
            assert label["x"]>=detector["x"]+detector["width"]-2, (angle,bit,label,detector)
        snap(page,f"390-single-basis-{angle}")
    assert flow.locator(".chsh-single-flow-state-vector").get_attribute("data-angle")=="0"
    assert page.locator("#chsh-single-prep-label").is_hidden()
    measure=page.locator("#chsh-single-measure")
    result=page.locator("#chsh-single-result")
    button_y=measure.bounding_box()["y"]
    for count in range(1,4):
        if count==2:
            measure.focus()
            measure.press("Enter")
        else:
            measure.tap()
        page.wait_for_function("(n)=>document.querySelector('#chsh-single-result').dataset.count===String(n)",arg=count)
        assert "Detector 1" in result.inner_text()
        assert result.locator(".chsh-single-last[data-bit='1']").count()==1
        assert result.locator(".chsh-single-count").all_text_contents()==["0: 0","1: "+str(count)]
        assert result.locator(".chsh-single-count").evaluate_all("(els)=>els.map(el=>getComputedStyle(el).color)")==["rgb(18, 86, 88)","rgb(108, 49, 86)"]
        assert result.get_attribute("data-zero")=="0"
        assert result.get_attribute("data-one")==str(count)
        assert measure.inner_text()=="Measure a fresh qubit"
        assert measure.is_enabled()
        if count==2:
            assert measure.evaluate("(el)=>document.activeElement===el")
        assert abs(measure.bounding_box()["y"]-button_y)<=2, "Repeat action moved after measurement"
        assert flow.locator(".chsh-single-flow-detector[data-bit='1'][data-lit='true']").count()==1
    assert flow.locator(".chsh-single-flow-pulse").count()==0 # reduce-motion omits the pulse
    assert "secondary" not in (measure.get_attribute("class") or "")
    snap(page,"390-repeated-single-measurements")
    # Samples are grouped by angle and retained when revisiting that angle.
    page.locator("#chsh-single-angle").evaluate("(el)=>{el.value=0;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert result.is_hidden()
    assert result.get_attribute("data-count")=="0"
    measure.tap()
    page.wait_for_function("document.querySelector('#chsh-single-result').dataset.count==='1'")
    assert result.get_attribute("data-zero")=="1"
    page.locator("#chsh-single-angle").evaluate("(el)=>{el.value=90;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert result.get_attribute("data-count")=="3"
    assert result.get_attribute("data-one")=="3"
    # Preparation is progressively unlocked; relative angles govern probabilities.
    page.locator("#chsh-single-unlock").tap()
    assert page.locator("#chsh-single-prep").is_visible()
    assert "measurement basis" in page.locator("#chsh-single-prompt").inner_text()
    prep=page.locator("#chsh-single-prep")
    prep.evaluate("(el)=>{el.value=90;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert flow.locator(".chsh-single-flow-state-vector").get_attribute("data-angle")=="90"
    assert flow.locator(".chsh-single-flow-percent").all_text_contents()==["100%","0%"]
    assert result.is_hidden()
    page.emulate_media(reduced_motion="no-preference")
    measure.tap()
    page.wait_for_function("document.querySelector('#chsh-single-result').dataset.count==='1'")
    assert result.get_attribute("data-zero")=="1"
    assert flow.locator(".chsh-single-flow-pulse[data-bit='0'] animateMotion").count()==1
    page.wait_for_timeout(280)
    snap(page,"390-single-sampled-channel")
    page.emulate_media(reduced_motion="reduce")
    for prepared,angle,labels in ((45,45,["100%","0%"]),(0,22.5,["85.4%","14.6%"]),(45,67.5,["85.4%","14.6%"]),(45,0,["50%","50%"])):
        prep.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",prepared)
        page.locator("#chsh-single-angle").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
        assert flow.locator(".chsh-single-flow-percent").all_text_contents()==labels
        assert flow.locator(".chsh-single-flow-state-vector").get_attribute("data-angle")==str(prepared)
        assert flow.locator(".chsh-single-flow-basis").get_attribute("data-angle")==str(angle)
        assert page.evaluate("window.originalSingleFlow===document.querySelector('.chsh-single-flow')")
    snap(page,"390-single-explore-both-settings")
    # Retain both settings and sample counts over chapter navigation.
    page.locator('[data-chapter="intro"]').tap()
    page.locator('[data-chapter="quantum"]').tap()
    assert page.locator("#chsh-single-prep").input_value()=="45"
    assert page.locator("#chsh-single-angle").input_value()=="0"
    assert flow.locator(".chsh-single-flow-percent").all_text_contents()==["50%","50%"]
    page.set_viewport_size({"width":320,"height":568})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#chsh-single-next").tap()
    assert page.locator("#chsh-story").get_attribute("data-phase")=="quantum-receive"
    fit(page,"#chsh-lesson-start",rule=False)
    # Full experiential path: fixed-setting samples, then the four agreed question settings.
    page.evaluate("""() => {
        window.lessonDraws=[];
        window.aliceDraws=[];
        const model=window.QTMeasurement;
        window.QTMeasurement={...model,
          sampleAlice:()=>{
            const bit=model.sampleAlice(()=>window.aliceDraws.length%2?.9:.1);
            window.aliceDraws.push(bit);
            return bit;
          },
          sampleBob:(a,b,bit)=>{
            window.lessonDraws.push([a,b]);
            return model.sampleBob(a,b,bit,()=>.1);
          },
          sampleMeasurement:(a,b)=>{
            window.lessonDraws.push([a,b]);
            let calls=0;
            return model.sampleMeasurement(a,b,()=>calls++===0?(window.lessonDraws.length%2?.1:.9):.1);
          }};
    }""")
    page.locator("#chsh-lesson-start").tap()
    assert page.locator("#chsh-journey-pair").is_visible()
    assert page.locator("#chsh-goal-ribbon").is_hidden()
    assert page.locator("#chsh-journey-pair .chsh-single-flow-pair-ring").count()==4
    assert page.locator("#chsh-journey-pair .chsh-single-flow[data-kind=local]").count()==2
    assert page.locator("#chsh-journey-pair .chsh-single-flow-state-vector:visible").count()==0
    assert page.locator("#chsh-lesson-next").is_hidden()
    assert page.locator("#chsh-lesson-actions").is_visible()
    assert page.locator("#chsh-journey-divider").is_hidden()
    assert page.locator("#chsh-journey-pair > section").first.get_attribute("id")=="chsh-lesson-system"
    assert page.locator("#chsh-lesson-angle").is_hidden()
    assert page.locator("#chsh-lesson-bob-angle").is_hidden()
    assert page.locator("#chsh-lesson-joint [data-stage='ready']").is_visible()
    fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
    for width,height in ((320,568),(390,844),(430,932),(768,1024),(1280,900)):
        page.set_viewport_size({"width":width,"height":height})
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        for party in ("alice","bob"):
            local=page.locator(f"#chsh-journey-{party}-tool .chsh-single-flow")
            assert local.is_visible()
            assert local.locator(".chsh-single-flow-branch").evaluate_all("(els)=>els.map(el=>getComputedStyle(el).stroke)")==["rgb(23, 111, 113)","rgb(135, 67, 109)"]
            assert local.locator(".chsh-single-flow-branch").evaluate_all("(els)=>els.map(el=>parseFloat(getComputedStyle(el).strokeWidth))")==[7,7]
            assert local.locator(".chsh-single-flow-percent").first.evaluate("(el)=>parseFloat(getComputedStyle(el).fontSize)*el.getScreenCTM().a")>=12
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        # Simulate intentional scrolling to the experiment after a viewport resize.
        page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-lesson-system').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-6,behavior:'instant'})""")
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        cards=page.locator("#chsh-journey-pair > .chsh-qcard")
        left,right=cards.evaluate_all("(els)=>els.map(el=>el.getBoundingClientRect().toJSON())")
        assert abs(left["y"]-right["y"])<=1 and left["x"]+left["width"]<=right["x"]+1,(width,left,right)
        assert left["y"]>=0 and right["y"]+right["height"]<=height+2,(width,left,right)
        assert page.locator("#chsh-lesson-joint .chsh-system-percent").first.evaluate("(el)=>parseFloat(getComputedStyle(el).fontSize)*el.getScreenCTM().a")>=12
        snap(page,f"{width}-entangled-joint-flow")
        snap(page,f"{width}-entangled-local-flow")
    page.set_viewport_size({"width":390,"height":844})
    page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-lesson-system').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-6,behavior:'instant'})""")
    snap(page,"390-before-conditioning")
    for index,(angle,expected,conditional) in enumerate((
        (0,"100%",["Bob 0: 100%","Bob 1: 0%"]),
        (22.5,"85.4%",["Bob 0: 14.6%","Bob 1: 85.4%"]),
        (45,"50%",["Bob 0: 50%","Bob 1: 50%"]),
        (67.5,"14.6%",["Bob 0: 85.4%","Bob 1: 14.6%"]),
        (90,"0%",["Bob 0: 0%","Bob 1: 100%"])
    )):
        page.locator("#chsh-lesson-angle").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
        assert page.locator("#chsh-lesson-joint .chsh-system-flow[data-stage=ready]").count()==1
        assert page.locator("#chsh-lesson-expectation").inner_text().startswith(f"Fresh pairs: {expected} match")
        joint=page.locator("#chsh-lesson-joint .chsh-system-branch")
        initial=[float(v) for v in joint.evaluate_all("(els)=>els.map(el=>el.dataset.probability)")]
        assert len(initial)==4 and abs(sum(initial)-1)<1e-10
        assert abs(initial[0]+initial[3]-float(expected[:-1])/100)<.001
        assert abs(initial[0]+initial[1]-.5)<1e-10 and abs(initial[0]+initial[2]-.5)<1e-10
        assert abs(initial[0]-initial[3])<1e-10 and abs(initial[1]-initial[2])<1e-10
        for party in ("alice","bob"):
            local=page.locator(f"#chsh-journey-{party}-tool .chsh-single-flow")
            assert local.locator(".chsh-single-flow-percent").all_text_contents()==["50%","50%"]
            assert local.get_attribute("data-status")=="ready"
            assert local.locator(".chsh-local-status").text_content()=="Not measured"
            assert local.locator(".chsh-measured-check:visible").count()==0
        align_experiment(page)
        before_scroll=page.evaluate("scrollY")
        tap_measure(page)
        page.locator("#chsh[data-lesson-step=alice-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
        assert abs(page.evaluate("scrollY")-before_scroll)<=1
        assert page.locator("#chsh-lesson-measure").inner_text()=="Watch Bob measure"
        assert page.locator("#chsh-lesson-angle").is_disabled()
        assert page.locator("#chsh-lesson-bob-angle").is_enabled()
        assert page.locator("#chsh-lesson-bob-angle").is_visible()
        assert page.locator("#chsh-journey-a").text_content()==str(index%2)
        assert page.locator("#chsh-journey-b").text_content()=="?"
        assert page.locator("#chsh-journey-bob-tool .chsh-single-flow-detector[data-lit='true']").count()==0
        conditioned=[value.split(": ")[1] for value in conditional]
        alice_local=page.locator("#chsh-journey-alice-tool .chsh-single-flow")
        bob_local=page.locator("#chsh-journey-bob-tool .chsh-single-flow")
        assert alice_local.get_attribute("data-status")=="measured"
        assert alice_local.locator(".chsh-local-status").text_content()==f"✓ Measured: {index%2}"
        assert alice_local.locator(".chsh-single-flow-percent").all_text_contents()==(["100%","0%"] if index%2==0 else ["0%","100%"])
        assert alice_local.locator(".chsh-measured-check:visible").count()==1
        assert bob_local.get_attribute("data-status")=="conditional"
        assert bob_local.get_attribute("data-source")=="conditional"
        assert bob_local.locator(".chsh-single-flow-state-vector").get_attribute("data-angle")==f"{(angle+90*(index%2))%180:g}"
        assert bob_local.locator(".chsh-single-flow-state-vector").is_visible()
        assert alice_local.get_attribute("data-source")=="pair"
        assert bob_local.locator(".chsh-local-status").text_content()==f"Given Alice’s {index%2}"
        assert bob_local.locator(".chsh-single-flow-percent").all_text_contents()==conditioned
        assert bob_local.locator(".chsh-measured-check:visible").count()==0
        assert "Bob alone still sees 50/50" in bob_local.get_attribute("aria-label")
        for local in (alice_local,bob_local):
            widths=local.locator(".chsh-single-flow-branch").evaluate_all("(els)=>els.map(el=>Number(el.getAttribute('stroke-width')))")
            displayed=[float(t.rstrip("%"))/100 for t in local.locator(".chsh-single-flow-percent").all_text_contents()]
            assert all(abs(w-14*p)<.008 for w,p in zip(widths,displayed)),(widths,displayed)
            assert local.locator(".chsh-single-flow-percent").evaluate_all("(els)=>els.every(e=>e.getBoundingClientRect().left>=e.closest('svg').querySelector('.chsh-single-flow-detector-box').getBoundingClientRect().right+1)")
        assert page.locator("#chsh-lesson-joint .chsh-system-row[data-compatible=false]").count()==2
        assert page.locator("#chsh-lesson-joint .chsh-measured-check:visible").count()==2
        assert page.locator("#chsh-lesson-joint .chsh-system-row-highlight:visible").count()==0
        labels=conditioned+["0%","0%"] if index%2==0 else ["0%","0%"]+conditioned
        assert page.locator("#chsh-lesson-joint .chsh-system-percent").all_text_contents()==labels
        assert page.locator("#chsh-lesson-joint .chsh-system-branch[data-selected=true]").count()==0
        actual=[float(v) for v in joint.evaluate_all("(els)=>els.map(el=>el.dataset.probability)")]
        assert abs(sum(actual)-1)<1e-10
        assert all(abs(float(label.rstrip("%"))/100-p)<.001 for label,p in zip(labels,actual))
        assert all(abs(w-28*p)<1e-10 for w,p in zip(joint.evaluate_all("(els)=>els.map(el=>Number(el.getAttribute('stroke-width')))"),actual))
        assert len(page.evaluate("window.lessonDraws"))==index
        assert len(page.evaluate("window.aliceDraws"))==index+1
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        snap(page,f"390-conditional-{angle}")
        # The stable intermediate state resumes without rerolling Alice or revealing Bob.
        if angle==22.5:
            page.set_viewport_size({"width":320,"height":568})
            page.locator('[data-chapter="intro"]').tap()
            page.locator('[data-chapter="quantum"]').tap()
            fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
            bob=page.locator("#chsh-journey-bob-tool .chsh-single-flow")
            assert bob.locator(".chsh-local-state-angle").text_content()=="112.5°"
            assert bob.locator(".chsh-local-state-angle").evaluate("""e => {
                const angle=e.getBoundingClientRect(),svg=e.closest('svg').getBoundingClientRect();
                const basis=e.closest('svg').querySelector('.chsh-single-flow-angle').getBoundingClientRect();
                return angle.left>=svg.left-0.5 && angle.right<=basis.left+0.5;
            }""")
            snap(page,"320-conditional-state")
            page.set_viewport_size({"width":390,"height":844})
            align_experiment(page)
            assert page.locator("#chsh-journey-a").text_content()=="1"
            assert page.locator("#chsh-journey-b").text_content()=="?"
            assert len(page.evaluate("window.lessonDraws"))==1
            assert len(page.evaluate("window.aliceDraws"))==2
        before_scroll=page.evaluate("scrollY")
        tap_measure(page)
        page.locator("#chsh[data-lesson-step=pair-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
        assert abs(page.evaluate("scrollY")-before_scroll)<=1
        page.locator("#chsh-lesson-results").wait_for(state="visible")
        assert len(page.evaluate("window.lessonDraws"))==index+1
        assert "1 of 1" in page.locator("#chsh-lesson-observed").inner_text() or "0 of 1" in page.locator("#chsh-lesson-observed").inner_text()
        assert page.locator("#chsh-lesson-samples .chsh-lesson-sample").count()==1
        if angle==0: assert page.locator("#chsh-lesson-samples [data-match='true']").count()==1
        if angle==90: assert page.locator("#chsh-lesson-samples [data-match='false']").count()==1
        assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit='true']").count()==2
        assert page.locator("#chsh-lesson-angle").is_visible()
        assert page.locator("#chsh-lesson-measure").evaluate("(el)=>el.nextElementSibling.id==='chsh-lesson-controls'")
        pair=page.locator("#chsh-journey-a").text_content()+page.locator("#chsh-journey-b").text_content()
        assert page.locator("#chsh-lesson-joint [data-stage=complete]").count()==1
        assert page.locator("#chsh-lesson-joint .chsh-system-chance-heading").text_content()=="Known"
        assert page.locator("#chsh-lesson-joint .chsh-system-branch[data-selected=true]").get_attribute("data-pair")==pair
        assert page.locator("#chsh-lesson-joint .chsh-system-percent").all_text_contents()==["100%" if p==pair else "0%" for p in ("00","01","10","11")]
        assert pair in page.locator("#chsh-lesson-state-label").inner_text()
        assert page.locator("#chsh-lesson-joint .chsh-system-row-highlight:visible").count()==1
        assert page.locator("#chsh-lesson-joint .chsh-measured-check:visible").count()==2
        assert page.locator("#chsh-lesson-joint .chsh-system-row[data-compatible=false]").count()==3
        for party,bit in zip(("alice","bob"),pair):
            local=page.locator(f"#chsh-journey-{party}-tool .chsh-single-flow")
            assert local.get_attribute("data-status")=="measured"
            assert local.locator(".chsh-local-status").text_content()==f"✓ Measured: {bit}"
            assert local.locator(".chsh-single-flow-percent").all_text_contents()==(["100%","0%"] if bit=="0" else ["0%","100%"])
            assert local.locator(".chsh-measured-check:visible").count()==1
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        assert page.locator("#chsh-lesson-bob-angle").is_visible()
        assert page.locator("#chsh-lesson-bob-angle").is_enabled()
        snap(page,f"390-lesson-{angle}")
        page.set_viewport_size({"width":320,"height":568})
        assert page.locator("#chsh-lesson-samples").evaluate("(el)=>el.scrollWidth<=el.clientWidth+1")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("window.lessonDraws")==[[0,0],[22.5,0],[45,0],[67.5,0],[90,0]]
    page.locator("#chsh-lesson-batch").tap()
    page.wait_for_function("document.querySelector('#chsh-lesson-observed').textContent.includes('0 of 9')")
    assert page.locator("#chsh-lesson-samples .chsh-lesson-sample").count()==8
    assert page.evaluate("window.lessonDraws.slice(5)")==[[90,0]]*8
    assert "0.0% expected to match" in page.locator("#chsh-lesson-observed").inner_text()
    # Alice measures first with Bob initially at zero. Change Bob's setting
    # twice while retaining Alice's bit and conditional input direction.
    bob_angle=page.locator("#chsh-lesson-bob-angle")
    assert bob_angle.is_visible() and bob_angle.is_enabled()
    page.locator("#chsh-lesson-measure").tap()
    page.locator("#chsh[data-lesson-step=alice-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
    assert bob_angle.is_enabled()
    assert page.locator("#chsh-lesson-angle").is_disabled()
    assert page.locator("#chsh-journey-a").text_content()=="1"
    assert page.locator("#chsh-journey-b").text_content()=="?"
    bob_local=page.locator("#chsh-journey-bob-tool .chsh-single-flow")
    assert bob_local.locator(".chsh-single-flow-percent").all_text_contents()==["100%","0%"]
    for angle,probs in ((45,["50%","50%"]),(90,["0%","100%"])):
        bob_angle.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
        assert page.locator("#chsh-journey-a").text_content()=="1"
        assert page.locator("#chsh-journey-b").text_content()=="?"
        assert page.locator("#chsh-lesson-angle").input_value()=="90"
        assert bob_local.locator(".chsh-single-flow-basis").get_attribute("data-angle")==str(angle)
        assert bob_local.locator(".chsh-single-flow-state-vector").get_attribute("data-angle")=="0"
        assert bob_local.locator(".chsh-single-flow-percent").all_text_contents()==probs
        assert page.locator("#chsh-lesson-joint .chsh-system-percent").all_text_contents()==["0%","0%"]+probs
        assert len(page.evaluate("window.lessonDraws"))==13
        assert len(page.evaluate("window.aliceDraws"))==6
    assert bob_local.get_attribute("data-status")=="conditional"
    assert bob_local.locator(".chsh-measured-check:visible").count()==0
    snap(page,"390-entangled-both-angles-conditional")
    page.locator("#chsh-lesson-measure").tap()
    page.locator("#chsh[data-lesson-step=pair-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
    page.locator("#chsh-lesson-results").wait_for(state="visible")
    assert page.evaluate("window.lessonDraws.at(-1)")==[90,90]
    assert "1 of 1" in page.locator("#chsh-lesson-observed").inner_text()
    assert page.locator("#chsh-lesson-samples [data-match='true']").count()==1
    snap(page,"390-entangled-both-angles-matched")
    # Revisit each pair of settings and keep their distinct samples.
    bob_angle.evaluate("(el)=>{el.value=0;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert "0 of 9" in page.locator("#chsh-lesson-observed").inner_text()
    bob_angle.evaluate("(el)=>{el.value=90;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    assert "1 of 1" in page.locator("#chsh-lesson-observed").inner_text()
    page.locator('[data-chapter="intro"]').tap()
    page.locator('[data-chapter="quantum"]').tap()
    assert bob_angle.input_value()=="90" and bob_angle.is_visible()
    assert "1 of 1" in page.locator("#chsh-lesson-observed").inner_text()
    page.set_viewport_size({"width":320,"height":568})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#chsh-lesson-next").tap()
    assert page.locator("#chsh-lesson-system").is_hidden()
    assert page.locator("#chsh-journey-pair").is_hidden()
    assert page.locator("#chsh-lesson-pairs [data-lesson-pair]").count()==4
    assert page.locator("#chsh-lesson-pairs [data-plan-setting]").count()==4
    assert page.locator("#chsh-lesson-plan-expected").inner_text()=="75.00% expected wins"
    wins=lambda:page.locator("#chsh-lesson-pairs .chsh-plan-pair-win").all_text_contents()
    assert wins()==["100.00%","100.00%","100.00%","0.00%"]
    # During planning and agreement, none of the shared model's samplers may run.
    # Once questions arrive, count independent question RNG calls and capture
    # exactly the committed settings used to sample each competitive round.
    page.evaluate("""() => {
        window.plannerDraws=0;window.committedSettings=[];window.questionDraws=0;
        const model=window.QTMeasurement;
        const rng=()=>{window.questionDraws++;return window.questionDraws%2===1?.9:.1;};
        window.QTMeasurement={...model,
            randomQuestionPair:()=>{window.plannerDraws++;return model.randomQuestionPair(rng);},
            sampleRound:(x,y,settings)=>{window.plannerDraws++;window.committedSettings.push({...settings});return model.sampleRound(x,y,settings);},
            sampleSingle:(...args)=>{window.plannerDraws++;return model.sampleSingle(...args);},
            sampleAlice:(...args)=>{window.plannerDraws++;return model.sampleAlice(...args);},
            sampleBob:(...args)=>{window.plannerDraws++;return model.sampleBob(...args);},
            sampleMeasurement:(...args)=>{window.plannerDraws++;return model.sampleMeasurement(...args);}
        };
    }""")
    # Each setting has exactly two linked pair cells. Exercise all four
    # setting identities at 45 degrees, return each to the aligned default.
    slider=page.locator("#chsh-plan-angle")
    def select_setting(key):
        page.locator(f'[data-plan-setting="{key}"]').tap()
        assert page.locator(f'[data-plan-setting="{key}"]').get_attribute("aria-pressed")=="true"
    def move_setting(angle):
        slider.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
    for key,indices in (("a0",[0,1]),("a1",[2,3]),("b0",[0,2]),("b1",[1,3])):
        select_setting(key)
        assert [int(i) for i in page.locator('[data-lesson-pair][data-linked="true"]').evaluate_all("(els)=>els.map(e=>e.dataset.lessonPair)")]==indices
        baseline=wins()
        move_setting(45)
        changed=[i for i,(before,after) in enumerate(zip(baseline,wins())) if before!=after]
        assert changed==indices
        assert all(wins()[i]=="50.00%" for i in indices)
        assert page.locator(f'[data-plan-setting="{key}"] strong').inner_text()=="45°"
        move_setting(0)
        assert wins()==baseline
    select_setting("a1")
    move_setting(45)
    assert wins()==["100.00%","100.00%","50.00%","50.00%"]
    assert page.locator("#chsh-lesson-plan-expected").inner_text()=="75.00% expected wins"
    select_setting("b0")
    move_setting(22.5)
    assert wins()==["85.36%","100.00%","85.36%","50.00%"]
    assert float(page.locator("#chsh-lesson-plan-expected").inner_text().split("%")[0])>75
    snap(page,"390-custom-question-settings")
    # Tab navigation and native range keyboard interaction remain usable.
    slider.focus()
    slider.press("ArrowRight")
    assert slider.input_value()=="25"
    slider.press("ArrowLeft")
    assert slider.input_value()=="22.5"
    assert slider.get_attribute("aria-valuetext")=="22.5 degrees"
    # Leaving the chapter must preserve draft values and selected control.
    page.locator('[data-chapter="intro"]').tap()
    assert slider.is_disabled()
    page.locator('[data-chapter="quantum"]').tap()
    assert slider.is_enabled() and slider.input_value()=="22.5"
    assert wins()==["85.36%","100.00%","85.36%","50.00%"]
    assert page.locator('[data-plan-setting="b0"]').get_attribute("aria-pressed")=="true"
    page.locator("#chsh-plan-hint summary").tap()
    page.locator("#chsh-lesson-plan-optimal").tap()
    assert "Best possible quantum" in page.locator("#chsh-lesson-plan-note").inner_text()
    assert wins()==["85.36%"]*4
    for index,angles in enumerate(((0,22.5),(0,-22.5),(45,22.5),(45,-22.5))):
        button=page.locator(f'[data-lesson-pair="{index}"]')
        button.tap()
        assert button.get_attribute("aria-pressed")=="true"
        assert "85.36% expected wins" in button.get_attribute("aria-label")
        assert page.locator("#chsh-plan-preview-details").is_visible()
        assert_plan_preview(page,index,angles)
    snap(page,"390-lesson-four-pairs")
    # Arbitrary shared presets must map to the correct pair and shortest
    # relative basis angle. Endpoints +90/-90 represent the same tool axis;
    # at 0°/90° some winning paths have zero chance but remain rule-marked.
    wrapped={"a0":-90,"a1":67.5,"b0":90,"b1":0}
    for key,angle in wrapped.items():
        select_setting(key)
        move_setting(angle)
    assert wins()==["100.00%","0.00%","85.36%","85.36%"]
    page.evaluate("""() => {
      window.planPreviewNodes=[...document.querySelectorAll('#chsh-plan-relative-angles, #chsh-plan-relative-a, #chsh-plan-relative-b, #chsh-plan-relative-arc, #chsh-plan-joint svg, #chsh-plan-joint .chsh-system-branch')];
    }""")
    for index in range(4):
        page.locator(f'[data-lesson-pair="{index}"]').tap()
        assert_plan_preview(page,index,(wrapped["a"+str(index>>1)],wrapped["b"+str(index&1)]))
        assert page.evaluate("""() => window.planPreviewNodes.every((node,i)=>node===document.querySelectorAll('#chsh-plan-relative-angles, #chsh-plan-relative-a, #chsh-plan-relative-b, #chsh-plan-relative-arc, #chsh-plan-joint svg, #chsh-plan-joint .chsh-system-branch')[i])""")
    # Nontrivial wrap: 165° directed angle becomes a 15° basis separation.
    select_setting("a0")
    move_setting(82.5)
    select_setting("b0")
    move_setting(-82.5)
    page.locator('[data-lesson-pair="0"]').tap()
    assert_plan_preview(page,0,(82.5,-82.5))
    assert page.evaluate("window.plannerDraws")==0
    page.locator("#chsh-lesson-plan-optimal").tap()
    assert wins()==["85.36%"]*4
    assert page.locator("#chsh-quantum-outcome").is_hidden()
    # Commit a deliberately non-optimal strategy; scoring must use exactly this setting set.
    select_setting("a1")
    move_setting(30)
    chosen_expected=page.locator("#chsh-lesson-plan-expected").inner_text().split(" ")[0]
    assert chosen_expected!="85.36%"
    assert page.evaluate("window.plannerDraws")==0
    page.locator("#chsh-lesson-agree").tap()
    assert page.evaluate("window.plannerDraws")==0
    assert slider.is_disabled() and page.locator("#chsh-lesson-plan").is_hidden()
    assert page.locator("#chsh-journey-agreement").is_visible()
    assert page.locator("#chsh-agreed-alice").inner_text()=="Q0 0° · Q1 30°"
    assert page.locator("#chsh-agreed-bob").inner_text()=="Q0 22.5° · Q1 -22.5°"
    assert page.locator("#chsh-agreed-expected").inner_text().startswith(chosen_expected)
    # Back returns to the exact draft, then agreement locks it again.
    page.locator("#chsh-nav-back").tap()
    assert slider.input_value()=="30" and slider.is_enabled()
    assert page.locator("#chsh-lesson-plan-expected").inner_text().startswith(chosen_expected)
    page.locator("#chsh-lesson-agree").tap()
    assert page.evaluate("window.plannerDraws")==0
    fit(page,"#chsh-journey-prepare")
    snap(page,"390-agreed-custom-settings")
    page.locator("#chsh-journey-prepare").tap()
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    assert page.evaluate("window.questionDraws")==2
    assert page.evaluate("window.plannerDraws")==1
    assert page.locator("#chsh-journey-agreement").is_hidden()
    assert page.locator("#chsh-agreed-bob").text_content()==""
    assert page.locator("#chsh-agreed-expected").text_content()==""
    assert page.locator("#chsh-quantum-outcome").text_content()==""
    assert page.locator("#chsh-journey-pair-chance").text_content()==""
    assert page.locator("#chsh-journey-x").text_content()=="1"
    assert page.locator("#chsh-journey-y").text_content()=="?"
    assert page.locator("#chsh-journey-b").text_content()=="?"
    assert page.locator("#chsh-journey-alice-tool .chsh-single-flow-basis").get_attribute("data-angle")=="30"
    assert page.locator("#chsh-journey-bob-tool .chsh-local-status").text_content()=="Basis private"
    assert page.locator("#chsh-journey-bob-tool .chsh-single-flow-axis").count()==0
    # Forged input and click events while separated cannot modify the accepted settings.
    slider.evaluate("(el)=>{el.value=-90;el.dispatchEvent(new Event('input',{bubbles:true}))}")
    page.locator("#chsh-lesson-plan-optimal").evaluate("(el)=>el.dispatchEvent(new Event('click',{bubbles:true}))")
    page.locator('[data-quantum-stage="plan"]').evaluate("(el)=>el.dispatchEvent(new Event('click',{bubbles:true}))")
    assert page.locator("#chsh-lesson-nav").is_hidden() and page.locator("#chsh-lesson-plan").is_hidden()
    assert page.locator("#chsh-journey-y").text_content()=="?"
    page.locator("#chsh-journey-measure").tap()
    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
    saved=page.locator("#chsh-quantum-outcome").inner_text()
    page.locator("#chsh-journey-compare").tap()
    sample=page.locator("#chsh-journey-quantum").inner_text()
    assert "10 won" in sample
    assert page.locator("#chsh-journey-expected").inner_text()==chosen_expected
    assert page.evaluate("window.committedSettings")==[{"a0":0,"a1":30,"b0":22.5,"b1":-22.5}]*10
    assert page.locator("#chsh-classical-ten span").count()==10
    assert page.locator("#chsh-quantum-ten span").count()==10
    assert page.locator("#chsh-quantum-ten span").first.get_attribute("data-win")==str(saved.startswith("WIN")).lower()
    snap(page,"390-ten-round-match")
    page.locator("#chsh-journey-compare").tap()
    assert "1,000 won" in page.locator("#chsh-journey-quantum").inner_text()
    assert page.evaluate("window.committedSettings.length")==1010
    assert page.evaluate("window.committedSettings.every(s=>s.a1===30 && s.b0===22.5 && s.b1===-22.5 && s.a0===0)")
    for kind in ("classical","quantum"):
        wins=int(page.locator(f"#chsh-journey-{kind}").inner_text().split(" / ")[0])
        bar=page.locator(f"#chsh-{kind}-observed-bar")
        assert isclose(bar.evaluate("(el)=>parseFloat(el.style.width)"),wins/10,abs_tol=.01)
    assert "expected wins" in page.locator("#chsh-comparison-insight").inner_text()
    snap(page,"390-thousand-round-sample")
    page.locator("#chsh-nav-back").tap()
    assert page.locator("#chsh-journey-quantum").inner_text()==sample
    page.locator('[data-chapter="intro"]').tap()
    assert page.locator("#chsh-welcome-title").inner_text()=="You are Alice."
    page.locator("#chsh-welcome-next").tap()
    page.locator("#chsh-nav-back").tap()
    assert page.locator("#chsh-welcome-title").inner_text()=="You are Alice."
    page.locator('[data-chapter="quantum"]').tap()
    assert page.locator("#chsh-quantum-comparison").is_visible()
    assert page.locator("#chsh-journey-quantum").inner_text()==sample
    page.locator("#chsh-nav-back").tap()
    assert page.locator("#chsh-quantum-comparison").is_hidden()
    assert page.locator("#chsh-quantum-outcome").inner_text()==saved
    page.locator('[data-chapter="classical"]').tap()
    assert nav.locator("[aria-current='step']").inner_text()=="Classical"
    assert "Bob gets question 0" in page.locator("#chsh-guided-prompt").inner_text()
    page.locator('[data-plan-answer="1"]').tap()
    page.locator('[data-plan-answer="0"]').tap()
    page.locator("#chsh-nav-back").tap()
    assert "Bob gets question 1" in page.locator("#chsh-guided-prompt").inner_text()
    assert page.locator('[data-plan-answer="0"]').get_attribute("aria-pressed")=="true"
    assert page.locator('[data-plan-slot="b0"] strong').inner_text()=="1"
    page.locator('[data-chapter="intro"]').tap()
    page.locator('[data-chapter="classical"]').tap()
    assert "Bob gets question 1" in page.locator("#chsh-guided-prompt").inner_text()
    for _ in range(3): page.locator('[data-plan-answer="0"]').tap()
    assert page.locator('[data-plan-slot="b0"] strong').inner_text()=="1"
    page.locator("#chsh-guided-start").tap()
    page.locator("#chsh-face-referee").tap()
    page.locator("#chsh-answer-0").wait_for(state="visible")
    question=page.locator("#chsh-x").text_content()
    # A pending question can be resumed, not rerolled or leaked.
    page.locator('[data-chapter="quantum"]').tap()
    assert page.locator("#chsh-quantum-outcome").inner_text()==saved
    assert page.locator("#chsh-quantum-outcome").is_visible()
    page.locator('[data-chapter="classical"]').tap()
    assert page.locator("#chsh-x").text_content()==question
    assert page.locator("#chsh-y").text_content()=="?"
    page.locator("#chsh-answer-0").tap()
    page.wait_for_function("document.querySelector('#chsh-story').dataset.phase==='result'")
    for _ in range(2):
        page.locator("#chsh-referee-deal").tap()
        page.locator("#chsh-answer-0").tap()
        page.wait_for_function("document.querySelector('#chsh-story').dataset.phase==='result'")
    page.locator("#chsh-finish-rounds").tap()
    page.locator("#chsh-finale").wait_for(state="visible")
    score=page.locator("#chsh-finale-score").inner_text()
    page.locator('[data-chapter="quantum"]').tap()
    page.locator('[data-chapter="classical"]').tap()
    assert page.locator("#chsh-finale").is_visible()
    assert page.locator("#chsh-finale-score").inner_text()==score
    # A switch during normal-motion quantum measurement cannot reveal the abandoned trial.
    page.emulate_media(reduced_motion="no-preference")
    page.locator('[data-chapter="quantum"]').tap()
    assert page.locator("#chsh-journey-repeat").is_hidden()
    page.locator("#chsh-journey-compare").tap()
    assert page.locator("#chsh-journey-quantum").inner_text()==sample
    page.locator("#chsh-journey-compare").tap()
    page.locator("#chsh-journey-adjust").tap()
    page.locator("#chsh-lesson-agree").tap()
    page.locator("#chsh-journey-prepare").tap()
    page.locator("#chsh-journey-measure").wait_for(state="visible")
    page.locator("#chsh-journey-measure").tap()
    page.locator("#chsh-quantum-outcome").wait_for(state="visible")
    page.locator("#chsh-journey-repeat").tap()
    page.evaluate("""() => {
        document.querySelector('#chsh-journey-measure').click();
        document.querySelector('[data-chapter="classical"]').click();
    }""")
    page.wait_for_timeout(650)
    assert page.locator("#chsh-finale").is_visible()
    assert page.locator("#chsh-journey-y").text_content()=="?"
    page.locator('[data-chapter="quantum"]').tap()
    assert page.locator("#chsh-journey-measure").is_visible()
    assert "1/10 played" in page.locator("#chsh-journey-divider").inner_text()
    assert not errors,errors
    # At the narrowest supported viewport, all chapter targets remain within the page.
    page.set_viewport_size({"width":320,"height":568})
    assert nav.evaluate("(el)=>el.scrollWidth<=el.clientWidth+1")
    for button in nav.locator("button").all():
        assert button.bounding_box()["height"]>=44
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    page.close()
    page=browser.new_page(viewport={"width":390,"height":844})
    page.goto(url)
    page.locator('[data-chapter="quantum"]').click()
    page.evaluate("""() => {
        document.querySelector('#chsh-single-measure').click();
        document.querySelector('[data-chapter="intro"]').click();
    }""")
    page.wait_for_timeout(650)
    page.locator('[data-chapter="quantum"]').click()
    assert page.locator("#chsh-single-result").is_hidden()
    assert page.locator("#chsh-single-measure").is_enabled()
    page.locator("#chsh-single-measure").click()
    page.locator("#chsh-single-next").click()
    page.locator("#chsh-lesson-start").click()
    page.evaluate("""() => {
        document.querySelector('#chsh-lesson-measure').click();
        document.querySelector('[data-chapter="intro"]').click();
    }""")
    page.wait_for_timeout(650)
    page.locator('[data-chapter="quantum"]').click()
    assert page.locator("#chsh-lesson-results").is_hidden()
    assert page.locator("#chsh-lesson-measure").is_enabled()
    assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit='true']").count()==0
    page.locator("#chsh-lesson-measure").click()
    page.locator("#chsh[data-lesson-step=alice-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
    alice=page.locator("#chsh-journey-a").text_content()
    page.evaluate("""() => {
        document.querySelector('#chsh-lesson-measure').click();
        document.querySelector('[data-chapter="intro"]').click();
    }""")
    page.wait_for_timeout(650)
    page.locator('[data-chapter="quantum"]').click()
    assert page.locator("#chsh-journey-a").text_content()==alice
    assert page.locator("#chsh-journey-b").text_content()=="?"
    assert page.locator("#chsh-lesson-results").is_hidden()
    page.locator("#chsh-lesson-measure").click()
    page.locator("#chsh-lesson-results").wait_for(state="visible")
    assert page.locator("#chsh-lesson-samples .chsh-lesson-sample").count()==1
    # Normal-motion phone playtest: both local tools and the joint plot stay
    # visible, measurement pulses never scroll, even while controls unlock.
    def tool_visible(party):
        box=page.locator(f"#chsh-journey-{party}-tool").bounding_box()
        header=page.locator(".masthead").bounding_box()
        viewport=page.viewport_size
        assert box["y"]>=header["y"]+header["height"]-2,(party,box,header)
        assert box["y"]+box["height"]<=viewport["height"]+2,(party,box,viewport)
    for width,height in ((390,844),(320,568)):
        page.set_viewport_size({"width":width,"height":height})
        measure=page.locator("#chsh-lesson-measure")
        page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-lesson-system').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-6,behavior:'instant'})""")
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        before=page.evaluate("scrollY")
        action_y=measure.bounding_box()["y"]
        def stable():
            assert abs(page.evaluate("scrollY")-before)<=1
            assert abs(measure.bounding_box()["y"]-action_y)<=2
            tool_visible("alice")
            tool_visible("bob")
        measure.click()
        stable()
        page.locator("#chsh[data-lesson-step=alice-measuring]").wait_for(state="attached")
        alice_flow=page.locator("#chsh-journey-alice-tool .chsh-single-flow")
        bob_flow=page.locator("#chsh-journey-bob-tool .chsh-single-flow")
        assert alice_flow.get_attribute("data-measuring")=="true"
        assert alice_flow.locator(".chsh-single-flow-inlet-pulse").count()==1
        assert bob_flow.get_attribute("data-measuring")=="false"
        tool_visible("alice")
        page.locator("#chsh[data-lesson-step=alice-pulse]").wait_for(state="attached")
        assert measure.is_disabled()
        assert page.locator("#chsh-lesson-joint [data-stage=alice]").count()==1
        assert page.locator("#chsh-lesson-joint .chsh-system-branch[data-selected=true]").count()==0
        stable()
        assert bob_flow.locator(".chsh-single-flow-detector[data-lit=true]").count()==0
        assert alice_flow.locator(".chsh-single-flow-pulse animateMotion").count()==1
        tool_visible("alice")
        page.wait_for_timeout(260)
        tool_visible("alice")
        snap(page,f"{width}-alice-pipeline")
        page.locator("#chsh[data-lesson-step=alice-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
        assert measure.is_enabled()
        assert page.locator("#chsh-lesson-angle").is_disabled()
        assert page.locator("#chsh-lesson-bob-angle").is_enabled()
        stable()
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        measure.click()
        page.locator("#chsh[data-lesson-step=bob-measuring]").wait_for(state="attached")
        assert page.locator("#chsh-lesson-bob-angle").is_disabled()
        assert bob_flow.get_attribute("data-measuring")=="true"
        assert bob_flow.locator(".chsh-single-flow-inlet-pulse").count()==1
        assert alice_flow.get_attribute("data-measuring")=="false"
        tool_visible("bob")
        page.locator("#chsh[data-lesson-step=bob-pulse]").wait_for(state="attached")
        assert measure.is_disabled()
        assert page.locator("#chsh-lesson-joint [data-stage=complete]").count()==1
        assert page.locator("#chsh-lesson-joint .chsh-system-pulse animateMotion").count()==1
        stable()
        assert bob_flow.locator(".chsh-single-flow-pulse animateMotion").count()==1
        assert alice_flow.locator(".chsh-single-flow-pulse").count()==0
        tool_visible("bob")
        page.wait_for_timeout(260)
        tool_visible("bob")
        snap(page,f"{width}-bob-pipeline")
        page.locator("#chsh[data-lesson-step=pair-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
        assert measure.is_enabled()
        stable()
        assert page.locator("#chsh-journey-pair .chsh-single-flow-detector[data-lit=true]").count()==2
        fit(page,"#chsh-lesson-measure",rule=False,scene="#chsh-lesson-joint")
        snap(page,f"{width}-pair-and-controls")
    # Deliberately scroll below the graph; click the actual onscreen button
    # instead of a locator action (which is allowed to scroll on our behalf).
    # Keep the current small viewport, avoiding resize-induced native scrolling.
    page.evaluate("""() => {
        const b=document.querySelector('#chsh-lesson-measure').getBoundingClientRect();
        const header=document.querySelector('.masthead').getBoundingClientRect().bottom;
        const desired=scrollY+b.top-header-18;
        const max=document.documentElement.scrollHeight-innerHeight-16;
        window.scrollTo({top:Math.min(desired,max),behavior:"instant"});
    }""")
    page.wait_for_timeout(100)
    manual_scroll=page.evaluate("scrollY")
    def click_without_scroll():
        box=page.locator("#chsh-lesson-measure").bounding_box()
        center=(box["x"]+box["width"]/2,box["y"]+box["height"]/2)
        assert page.evaluate("([x,y])=>Boolean(document.elementFromPoint(x,y)?.closest('#chsh-lesson-measure'))",center),box
        page.mouse.click(*center)
    click_without_scroll()
    page.locator("#chsh[data-lesson-step=alice-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
    assert abs(page.evaluate("scrollY")-manual_scroll)<=1,(manual_scroll,page.evaluate("scrollY"))
    click_without_scroll()
    page.locator("#chsh[data-lesson-step=pair-result][data-journey-phase=lesson-practice]").wait_for(state="attached")
    assert abs(page.evaluate("scrollY")-manual_scroll)<=1,(manual_scroll,page.evaluate("scrollY"))
    # Leaving after the first detector lights preserves the disclosed answer.
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#chsh-lesson-measure").click()
    page.locator("#chsh[data-lesson-step=alice-pulse]").wait_for(state="attached")
    alice=page.locator("#chsh-journey-a").text_content()
    page.evaluate("document.querySelector('[data-chapter=intro]').click()")
    page.locator('[data-chapter="quantum"]').click()
    assert page.locator("#chsh-journey-a").text_content()==alice
    assert page.locator("#chsh-journey-b").text_content()=="?"
    page.locator("#chsh-lesson-measure").click()
    page.locator("#chsh[data-lesson-step=bob-pulse]").wait_for(state="attached")
    answer=page.locator("#chsh-journey-b").text_content()
    page.evaluate("document.querySelector('[data-chapter=intro]').click()")
    page.locator('[data-chapter="quantum"]').click()
    assert page.locator("#chsh-journey-b").text_content()==answer
    assert "of 5 matched" in page.locator("#chsh-lesson-observed").inner_text()
    page.close()
    # A focused planner walkthrough at the five target CSS-pixel viewports.
    # Test geometry by manipulating only the persistent native slider, not
    # Playwright's locator clicks which may scroll the viewport on our behalf.
    with served_site() as styled_url:
        for width,height in ((320,568),(390,844),(430,932),(768,1024),(1280,900)):
            page=browser.new_page(viewport={"width":width,"height":height},has_touch=width<=768,is_mobile=width<=430,reduced_motion="reduce")
            route_built_assets(page)
            # Render the *enabled* layout even while the real service is
            # unconfigured. This test-only endpoint is never contacted.
            styled_html=Path("_site/learn/chsh-game/index.html").read_text()
            for attr,value in (("data-endpoint","https://test.supabase.co/rest/v1/rpc/qt_submit_learning_feedback"),
                               ("data-public-key","sb_publishable_test_only")):
                styled_html,count=re.subn(rf'{attr}=(?:"[^"]*"|\'[^\']*\')',f'{attr}="{value}"',styled_html,count=1)
                assert count==1,attr
            page.route(styled_url,lambda route:route.fulfill(content_type="text/html",body=styled_html))
            page.route("https://test.supabase.co/**",lambda route:route.abort())
            styles=[]
            page.on("response",lambda r:styles.append(r.status) if urlsplit(r.url).path=="/assets/css/main.css" else None)
            page.goto(styled_url)
            assert styles==[200],("Built site CSS request failed",styles)
            assert page.locator("link[href$='/assets/css/main.css']").evaluate("(el)=>Boolean(el.sheet)"),"Jekyll site CSS did not load"
            assert page.locator(".masthead").evaluate("(el)=>getComputedStyle(el).position")=="fixed","Styled masthead must participate in viewport fit"
            page.locator('[data-chapter="quantum"]').click()
            nav=page.locator("#chsh-lesson-nav")
            assert nav.is_visible()
            assert nav.locator('[aria-current="step"]').get_attribute("data-quantum-stage")=="single"
            for button in nav.locator("button").all():
                bounds=button.bounding_box()
                assert bounds["height"]>=44 and bounds["width"]>=44
            # Returning learners can reach the planner in two clicks from Intro,
            # without sampling a qubit or skipping directly to the optimal plan.
            page.evaluate("""() => {
                const model=window.QTMeasurement;
                window.shortcutSamples=0;
                const names=['sampleSingle','sampleAlice','sampleBob','sampleMeasurement','sampleRound','randomQuestionPair'];
                window.QTMeasurement={...model,...Object.fromEntries(names.map(name=>[name,(...args)=>{window.shortcutSamples++;return model[name](...args);}]))};
            }""")
            nav.locator('[data-quantum-stage="plan"]').click()
            assert nav.locator('[aria-current="step"]').get_attribute("data-quantum-stage")=="plan"
            assert page.locator("#chsh-lesson-plan-expected").inner_text()=="75.00% expected wins"
            assert page.evaluate("window.shortcutSamples")==0
            s=page.locator("#chsh-plan-angle")
            s.evaluate("(el)=>{el.value=30;el.dispatchEvent(new Event('input',{bubbles:true}))}")
            nav.locator('[data-quantum-stage="pair"]').click()
            assert page.locator("#chsh[data-journey-phase=lesson-practice]").count()==1
            nav.locator('[data-quantum-stage="plan"]').click()
            assert s.input_value()=="30" and page.evaluate("window.shortcutSamples")==0
            page.locator("#chsh-lesson-agree").click()
            assert nav.is_hidden()
            assert page.locator("#chsh-agreed-alice").inner_text()=="Q0 0° · Q1 30°"
            assert s.is_disabled()
            # A forged navigation event cannot reopen planning once locked.
            nav.locator('[data-quantum-stage="plan"]').evaluate("(el)=>el.dispatchEvent(new Event('click',{bubbles:true}))")
            assert page.locator("#chsh-journey-agreement").is_visible()
            page.locator("#chsh-nav-back").click()
            assert s.input_value()=="30" and s.is_enabled()
            s.evaluate("(el)=>{el.value=0;el.dispatchEvent(new Event('input',{bubbles:true}))}")
            nav.locator('[data-quantum-stage="single"]').click()
            assert page.evaluate("window.shortcutSamples")==0
            page.locator("#chsh-single-measure").click()
            page.locator("#chsh-single-next").click()
            page.locator("#chsh-lesson-start").click()
            page.locator("#chsh-lesson-measure").click()
            page.locator("#chsh[data-lesson-step=alice-result]").wait_for(state="attached")
            page.locator("#chsh-lesson-measure").click()
            page.locator("#chsh[data-lesson-step=pair-result]").wait_for(state="attached")
            page.locator("#chsh-lesson-next").click()
            planner=page.locator("#chsh-lesson-plan")
            assert planner.is_visible()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert planner.locator('[data-plan-setting][aria-pressed="true"] .chsh-plan-setting-state').inner_text()=="Editing"
            assert planner.locator('[data-plan-setting][aria-pressed="false"] .chsh-plan-setting-state').all_text_contents()==["Edit"]*3
            linked=planner.locator('[data-lesson-pair][data-linked="true"]')
            assert linked.count()==2
            assert linked.first.evaluate("(el)=>getComputedStyle(el).borderTopStyle")=="dashed"
            assert planner.locator('[data-plan-setting][aria-pressed="true"]').evaluate("(el)=>getComputedStyle(el).borderTopStyle")=="solid"
            assert planner.locator('.chsh-plan-inspect-state').all_text_contents()==["Inspect"]*3+["Viewing"]
            page.wait_for_timeout(80)
            snap(page,f"{width}-strategy-planner-entry")
            # Natural entry presents the matrix, active slider and joint
            # channels together. On the smallest phone, one deliberate scroll
            # may be required; slider and channels must still fit together.
            fit(page,"#chsh-plan-angle",rule=False,scene="#chsh-lesson-pairs")
            summary=page.locator(".chsh-plan-summary").bounding_box()
            assert summary["y"]+summary["height"]<=height+2,(width,summary)
            assert_plan_preview(page,3,(0,0))
            if width>320:
                fit(page,"#chsh-plan-angle",rule=False,scene="#chsh-plan-joint")
            else:
                page.locator("#chsh-plan-joint").scroll_into_view_if_needed()
                fit(page,"#chsh-plan-angle",rule=False,scene="#chsh-plan-joint")
            snap(page,f"{width}-strategy-integrated")
            # Capture an intentional manually aligned view too.
            page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-quantum-journey-title').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-8,behavior:'instant'})""")
            page.wait_for_timeout(80)
            snap(page,f"{width}-strategy-planner")
            for selector in ("#chsh-lesson-pairs button","#chsh-plan-angle","#chsh-lesson-agree"):
                for control in page.locator(selector).all():
                    rect=control.bounding_box()
                    assert rect["height"]>=44 and rect["width"]>=44,(width,selector,rect)
                    assert rect["x"]>=-1 and rect["x"]+rect["width"]<=width+1,(width,selector,rect)
            assert page.locator(".chsh-plan-pair-win").first.evaluate("(el)=>parseFloat(getComputedStyle(el).fontSize)")>=12
            # The new primary activity is the live prediction, not agreement.
            # Align the matrix deliberately to verify the workspace geometry.
            page.evaluate("""() => window.scrollBy({top:document.querySelector('#chsh-lesson-pairs').getBoundingClientRect().top-document.querySelector('.masthead').getBoundingClientRect().bottom-4,behavior:'instant'})""")
            fit(page,"#chsh-plan-angle",rule=False,scene="#chsh-lesson-pairs")
            if width>320: fit(page,"#chsh-plan-angle",rule=False,scene="#chsh-plan-joint")
            page.evaluate("""() => {
                window.plannerNodes=[document.querySelector('#chsh-plan-angle'),...document.querySelectorAll('#chsh-lesson-pairs button'),document.querySelector('#chsh-lesson-agree')];
                window.plannerBounds=window.plannerNodes.map(n=>[n.getBoundingClientRect().top,n.getBoundingClientRect().left,n.getBoundingClientRect().height]);
                window.plannerScroll=scrollY;
            }""")
            for angle in (2.5,45,-90,90,0):
                page.locator("#chsh-plan-angle").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
                page.wait_for_timeout(30)
                assert page.evaluate("""() => {
                    const nodes=[document.querySelector('#chsh-plan-angle'),...document.querySelectorAll('#chsh-lesson-pairs button'),document.querySelector('#chsh-lesson-agree')];
                    return nodes.every((node,i)=>node===window.plannerNodes[i]&&[node.getBoundingClientRect().top,node.getBoundingClientRect().left,node.getBoundingClientRect().height].every((v,j)=>Math.abs(v-window.plannerBounds[i][j])<=1))&&Math.abs(scrollY-window.plannerScroll)<=1;
                }"""),(width,angle,page.evaluate("""() => ({before:window.plannerBounds,after:window.plannerNodes.map(n=>[n.getBoundingClientRect().top,n.getBoundingClientRect().left,n.getBoundingClientRect().height]),scroll:[window.plannerScroll,scrollY]})"""))
            # Selection always shows a pair affected by the active slider.
            # Picking an unrelated setting or pair updates the linked selection
            # without drawing outcomes or changing any angles.
            page.locator('[data-plan-setting="b0"]').click()
            assert planner.locator('[data-lesson-pair][aria-pressed="true"]').get_attribute("data-lesson-pair")=="0"
            assert_plan_preview(page,0,(0,0))
            page.locator('[data-lesson-pair="3"]').click()
            assert planner.locator('[data-plan-setting][aria-pressed="true"]').get_attribute("data-plan-setting")=="a1"
            assert page.locator("#chsh-plan-angle").input_value()=="0"
            # No stale outcome indicators or moving controls during edits.
            preview_sample_count=page.evaluate("window.shortcutSamples")
            page.locator('[data-lesson-pair="3"]').click()
            assert planner.locator('[data-lesson-pair="3"] .chsh-plan-inspect-state').inner_text()=="Viewing"
            assert planner.locator('[data-lesson-pair][aria-pressed="true"]').count()==1
            assert planner.locator('[data-plan-setting][aria-pressed="true"] .chsh-plan-setting-state').inner_text()=="Editing"
            assert planner.locator('[data-lesson-pair][data-linked="true"]').count()==2
            joint=page.locator("#chsh-plan-joint .chsh-system-flow")
            assert joint.is_visible()
            assert_plan_preview(page,3,(0,0))
            # The open inspector must update in place too. Check scroll and
            # primary-control geometry both at the matrix and after intentional
            # manual scrolling to the detailed prediction.
            page.evaluate("""() => {
              window.plannerPreviewNodes=[document.querySelector('#chsh-plan-relative-angles'),...document.querySelectorAll('#chsh-plan-relative-angles line,#chsh-plan-relative-angles path,#chsh-plan-joint svg,#chsh-plan-joint .chsh-system-branch'),document.querySelector('#chsh-plan-angle'),document.querySelector('#chsh-lesson-agree')];
              window.plannerPreviewBounds=window.plannerPreviewNodes.slice(-2).map(n=>[n.getBoundingClientRect().top,n.getBoundingClientRect().left,n.getBoundingClientRect().height]);
              window.plannerPreviewScroll=scrollY;
            }""")
            for angle in (22.5,90,-90,67.5):
                page.locator("#chsh-plan-angle").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",angle)
                assert_plan_preview(page,3,(angle,0))
                assert page.evaluate("""() => {
                  const list=[document.querySelector('#chsh-plan-relative-angles'),...document.querySelectorAll('#chsh-plan-relative-angles line,#chsh-plan-relative-angles path,#chsh-plan-joint svg,#chsh-plan-joint .chsh-system-branch'),document.querySelector('#chsh-plan-angle'),document.querySelector('#chsh-lesson-agree')];
                  return list.every((node,i)=>node===window.plannerPreviewNodes[i])&&list.slice(-2).every((n,i)=>[n.getBoundingClientRect().top,n.getBoundingClientRect().left,n.getBoundingClientRect().height].every((v,j)=>Math.abs(v-window.plannerPreviewBounds[i][j])<=1))&&Math.abs(scrollY-window.plannerPreviewScroll)<=1;
                }"""),(width,angle)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            page.locator("#chsh-plan-preview-settings").scroll_into_view_if_needed()
            snap(page,f"{width}-strategy-relative-angles")
            joint.scroll_into_view_if_needed()
            # Inspect the actual rendered SVG label geometry, not just CSS.
            geometry=joint.evaluate("""svg => {
              const vb=svg.viewBox.baseVal;
              return [...svg.querySelectorAll('.chsh-system-percent,.chsh-system-win-tag')].map(n=>{
                const r=n.getBBox(),style=getComputedStyle(n),m=n.getScreenCTM();
                return {text:n.textContent,x:r.x,y:r.y,right:r.x+r.width,bottom:r.y+r.height,maxX:vb.x+vb.width,maxY:vb.y+vb.height,font:parseFloat(style.fontSize)*Math.hypot(m.a,m.b)};
              });
            }""")
            for box in geometry:
                assert box["x"]>=-1 and box["y"]>=-1 and box["right"]<=box["maxX"]+1 and box["bottom"]<=box["maxY"]+1,(width,box)
                if box["text"].endswith("%"):
                    assert box["font"]>=12,(width,box)
            manual_scroll=page.evaluate("scrollY")
            page.locator("#chsh-plan-angle").evaluate("(el)=>{el.value=45;el.dispatchEvent(new Event('input',{bubbles:true}))}")
            assert_plan_preview(page,3,(45,0))
            assert abs(page.evaluate("scrollY")-manual_scroll)<=1
            page.locator("#chsh-plan-angle").evaluate("(el)=>{el.value=67.5;el.dispatchEvent(new Event('input',{bubbles:true}))}")
            assert abs(page.evaluate("scrollY")-manual_scroll)<=1
            assert page.evaluate("window.shortcutSamples")==preview_sample_count
            snap(page,f"{width}-strategy-pair-preview")
            page.locator("#chsh-lesson-agree").click()
            assert page.locator("#chsh-journey-agreement").is_visible()
            assert page.locator("#chsh-agreed-alice").inner_text()=="Q0 0° · Q1 67.5°"
            assert page.locator("#chsh-plan-angle").is_disabled()
            fit(page,"#chsh-journey-prepare")
            snap(page,f"{width}-strategy-agreement")
            # Deterministic match/differ result and bad plan: all four angles are
            # locked before private questions. Sample observations can disagree
            # with expectations; returning to planning keeps the agreed values.
            page.evaluate("Math.random=()=>.99")
            page.locator("#chsh-journey-prepare").click()
            page.locator("#chsh-journey-measure").wait_for(state="visible")
            assert page.locator("#chsh-journey-y").text_content()=="?"
            assert page.locator("#chsh-journey-bob-tool .chsh-single-flow-axis").count()==0
            alice=page.locator("#chsh-journey-alice-tool .chsh-compact-local-flow")
            bob=page.locator("#chsh-journey-bob-tool .chsh-compact-local-flow")
            assert alice.get_attribute("data-status")=="ready"
            assert bob.get_attribute("data-private")=="true"
            assert bob.locator("[data-angle], [data-probability], [data-lit='true']").count()==0
            assert bob.locator(".chsh-single-flow-percent").all_text_contents()==["?","?"]
            assert alice.locator(".chsh-single-flow-percent").all_text_contents()==["50%","50%"]
            assert page.locator("#chsh-lesson-system").is_hidden()
            assert page.locator("#chsh-journey-pair .chsh-qvis-station").count()==0
            for flow in (alice,bob):
                labels=flow.evaluate("""svg=>[...svg.querySelectorAll('.chsh-single-flow-percent,.chsh-single-flow-angle,.chsh-local-status')].map(n=>{
                  const r=n.getBBox(),m=n.getScreenCTM(),sty=getComputedStyle(n),v=svg.viewBox.baseVal;
                  return {text:n.textContent,left:r.x,right:r.x+r.width,top:r.y,bottom:r.y+r.height,maxX:v.width,maxY:v.height,font:parseFloat(sty.fontSize)*Math.hypot(m.a,m.b)}
                })""")
                for label in labels:
                    assert label["left"]>=-1 and label["right"]<=label["maxX"]+1 and label["top"]>=-1 and label["bottom"]<=label["maxY"]+1,(width,label)
                    if label["text"].endswith("%"):
                        assert label["font"]>=12,(width,label)
            pair=page.locator("#chsh-journey-pair").bounding_box()
            header=page.locator(".masthead").bounding_box()
            assert pair["y"]>=header["y"]+header["height"]-2 and pair["y"]+pair["height"]<=height+2,(width,pair,header)
            snap(page,f"{width}-stage4-private")
            page.locator("#chsh-journey-measure").click()
            page.locator("#chsh-quantum-outcome").wait_for(state="visible")
            assert page.locator("#chsh-journey-divider").inner_text().startswith("Referee ·")
            assert bob.get_attribute("data-private") is None
            for flow in (alice,bob):
                assert flow.get_attribute("data-status")=="measured"
                assert flow.get_attribute("data-source")=="pair"
                assert flow.locator(".chsh-single-flow-axis").count()==2
                bit=flow.locator(".chsh-single-flow-detector[data-lit='true']").get_attribute("data-bit")
                assert flow.locator(".chsh-single-flow-percent").all_text_contents()==(["100%","0%"] if bit=="0" else ["0%","100%"])
                assert flow.locator(".chsh-single-flow-detector[data-lit='true'] .chsh-measured-check").is_visible()
            snap(page,f"{width}-stage4-referee")
            page.locator("#chsh-journey-compare").click()
            assert page.locator("#chsh-quantum-comparison").is_visible()
            assert page.locator("#chsh-quantum-ten span").count()==10
            ten_text=page.locator("#chsh-journey-quantum").inner_text()
            for kind in ("classical","quantum"):
                wins=int(page.locator(f"#chsh-journey-{kind}").inner_text().split(" / ")[0])
                assert isclose(page.locator(f"#chsh-{kind}-observed-bar").evaluate("(el)=>parseFloat(el.style.width)"),wins*10)
            # The two comparisons must align and have the same scale.
            for metric in (".chsh-compare-bar:not(.observed)",".chsh-compare-bar.observed"):
                left,right=page.locator("#chsh-quantum-comparison "+metric).all()
                l,r=left.bounding_box(),right.bounding_box()
                assert abs(l["y"]-r["y"])<=2 and abs(l["width"]-r["width"])<=2,(width,metric,l,r)
            snap(page,f"{width}-stage4-ten")
            page.locator("#chsh-journey-compare").click()
            assert page.locator("#chsh-comparison-insight").inner_text().startswith("Your expected rate is about the classical ceiling of 75%.")
            assert page.locator("#chsh-journey-adjust").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            snap(page,f"{width}-stage4-large")
            page.locator("#chsh-nav-back").click()
            assert page.locator("#chsh-journey-quantum").inner_text()==ten_text
            page.locator("#chsh-journey-compare").click()
            page.locator("#chsh-journey-adjust").click()
            assert page.locator("#chsh-lesson-plan").is_visible()
            assert page.locator("#chsh-plan-angle").input_value()=="67.5"
            assert page.locator("#chsh-plan-angle").is_enabled()
            assert page.locator("#chsh-journey-quantum").text_content()==""
            assert page.locator("#chsh-quantum-outcome").text_content()==""
            assert page.locator("#chsh-quantum-comparison").is_hidden()
            page.close()
    browser.close()
    print("PASS CHSH STORY: five viewport sizes, phase sequence, private inputs, touch targets, simulation, reset")
