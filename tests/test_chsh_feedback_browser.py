"""Jekyll-built CHSH feedback/engagement tests. All feedback transport is mocked."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
import re

root=Path("_site").resolve()
html=(root/"learn/chsh-game/index.html").read_text()
endpoint="https://test.supabase.co/rest/v1/rpc/qt_submit_learning_feedback"
key="sb_publishable_test_only"
# CI does not read production feedback configuration or transmit real messages.
def replace_attr(source,name,value):
    changed,count=re.subn(rf'{name}=(?:"[^"]*"|\'[^\']*\')',f'{name}="{value}"',source,count=1)
    assert count==1,name
    return changed
enabled_html=replace_attr(replace_attr(html,"data-endpoint",endpoint),"data-public-key",key)
disabled_html=replace_attr(replace_attr(html,"data-endpoint",""),"data-public-key","")
out=Path("test-artifacts");out.mkdir(exist_ok=True)
handler=partial(SimpleHTTPRequestHandler,directory=str(root))
server=ThreadingHTTPServer(("127.0.0.1",0),handler)
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/learn/chsh-game/"

def open_feedback(page,label):
    page.locator(".qt-feedback-open").click()
    expect(page.locator("dialog.qt-feedback-dialog")).to_be_visible()
    expect(page.locator(".qt-feedback-context")).to_contain_text(label)

def close_feedback(page):
    page.locator(".qt-feedback-close").click()
    expect(page.locator("dialog.qt-feedback-dialog")).not_to_be_visible()
    expect(page.locator(".qt-feedback-open")).to_be_focused()

def events(page):
    return page.evaluate("""()=>(window.dataLayer||[]).map(e=>Array.from(e)).filter(e=>e[0]==='event'&&String(e[1]).startsWith('qt_'))""")

try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width,height in ((320,568),(390,844),(1280,900)):
            page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
            requests=[];errors=[];responses=[False,True]
            page.on("pageerror",lambda error:errors.append(str(error)))
            def route(r):
                u=urlsplit(r.request.url)
                if r.request.url==url:
                    r.fulfill(content_type="text/html",body=enabled_html)
                elif r.request.url==endpoint:
                    if r.request.method=="OPTIONS":
                        r.fulfill(status=204,headers={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"POST","Access-Control-Allow-Headers":"apikey,content-type,accept"})
                    else:
                        requests.append(r.request.post_data_json)
                        success=responses.pop(0) if responses else True
                        r.fulfill(status=200 if success else 503,content_type="application/json",body="true" if success else "false",headers={"Access-Control-Allow-Origin":"*"})
                elif u.hostname=="thequantumturtle.github.io" and u.path.startswith("/assets/"):
                    asset=root/u.path.lstrip("/")
                    if asset.is_file():r.fulfill(path=str(asset))
                    else:r.abort()
                elif u.hostname=="127.0.0.1":
                    r.continue_()
                else:r.abort()
            page.route("**/*",route)
            page.goto(url)
            open_feedback(page,"Introduction")
            assert page.locator(".qt-feedback-open").bounding_box()["height"]>=44
            dialog=page.locator("dialog.qt-feedback-dialog")
            box=dialog.bounding_box()
            assert box["x"]>=0 and box["x"]+box["width"]<=width and box["y"]>=0 and box["y"]+box["height"]<=height
            page.screenshot(path=str(out/f"{width}-feedback-dialog.png"))
            page.locator("#qt-feedback-category").select_option("confusing")
            page.locator("#qt-feedback-comment").fill("Synthetic browser test")
            page.locator(".qt-feedback-send").click()
            expect(page.locator(".qt-feedback-status")).to_contain_text("couldn’t confirm")
            expect(page.locator("#qt-feedback-comment")).to_have_value("Synthetic browser test")
            page.locator(".qt-feedback-send").click()
            expect(page.locator(".qt-feedback-status")).to_contain_text("Thank you")
            expect(page.locator(".qt-feedback-send")).to_be_disabled()
            assert len(requests)==2 and requests[0]==requests[1]=={
                "p_application":"chsh","p_version":"1.0.0","p_stage":"intro","p_screen":"role",
                "p_category":"confusing","p_comment":"Synthetic browser test"}
            close_feedback(page)
            if width!=390:
                assert not errors,errors
                page.close();continue
            page.locator('[data-chapter="quantum"]').click()
            open_feedback(page,"Stage 1")
            expect(page.locator(".qt-feedback-context")).to_contain_text("Single-qubit practice")
            close_feedback(page)
            page.locator("#chsh-single-measure").click()
            expect(page.locator("#chsh-single-next")).to_be_visible()
            page.locator("#chsh-single-next").click()
            page.locator("#chsh-lesson-start").click()
            open_feedback(page,"Stage 2")
            close_feedback(page)
            measure=page.locator("#chsh-lesson-measure")
            measure.click()
            expect(measure).to_have_text("Watch Bob measure")
            measure.click()
            expect(page.locator("#chsh-lesson-next")).to_be_enabled()
            expect(page.locator("#chsh-lesson-next")).to_be_visible()
            page.locator("#chsh-lesson-next").click()
            open_feedback(page,"Stage 3")
            close_feedback(page)
            page.locator("#chsh-plan-hint summary").click()
            page.wait_for_function("()=>window.dataLayer.some(e=>e[0]==='event'&&e[1]==='qt_learning_help')")
            page.locator("#chsh-lesson-agree").click()
            page.locator("#chsh-journey-prepare").click()
            expect(page.locator("#chsh-journey-measure")).to_be_visible()
            assert page.locator("#chsh-journey-y").text_content()=="?"
            open_feedback(page,"Stage 4")
            expect(page.locator(".qt-feedback-context")).to_contain_text("Private question")
            page.locator("#qt-feedback-category").select_option("helpful")
            page.locator(".qt-feedback-send").click()
            expect(page.locator(".qt-feedback-status")).to_contain_text("Thank you")
            assert requests[-1]=={"p_application":"chsh","p_version":"1.0.0","p_stage":"quantum_game","p_screen":"answer","p_category":"helpful","p_comment":""}
            close_feedback(page)
            assert page.locator("#chsh-journey-y").text_content()=="?"
            page.locator("#chsh-journey-measure").click()
            expect(page.locator("#chsh-quantum-outcome")).to_be_visible()
            page.locator("#chsh-journey-compare").click()
            page.locator("#chsh-journey-compare").click()
            expect(page.locator("#chsh-comparison-title")).to_have_text("1,000 fresh rounds")
            page.locator("#chsh-journey-compare").click()
            captured=events(page)
            assert len([e for e in captured if e[1]=="qt_learning_start"])==1,captured
            assert len([e for e in captured if e[1]=="qt_stage_complete"])==4,captured
            assert len([e for e in captured if e[1]=="qt_learning_complete"])==1,captured
            assert len([e for e in captured if e[1]=="qt_learning_help"])==1,captured
            assert all(set(e[2])=={"application","app_version","stage","screen"} for e in captured)
            assert "Synthetic browser test" not in str(captured)
            assert not errors,errors
            page.close()
        # Unconfigured endpoint stays disabled; the game remains usable without analytics.
        page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
        page.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{get:()=>true});")
        page.route("**/*",lambda r:r.fulfill(content_type="text/html",body=disabled_html) if r.request.url==url else (r.continue_() if urlsplit(r.request.url).hostname=="127.0.0.1" else r.abort()))
        page.goto(url)
        open_feedback(page,"Introduction")
        expect(page.locator(".qt-feedback-send")).to_be_disabled()
        expect(page.locator(".qt-feedback-status")).to_contain_text("not available")
        close_feedback(page)
        page.locator('[data-chapter="quantum"]').click()
        page.locator("#chsh-single-measure").click()
        expect(page.locator("#chsh-single-next")).to_be_visible()
        assert events(page)==[]
        browser.close()
finally:
    server.shutdown()
    server.server_close()
print("CHSH feedback form, acknowledged/failing transport, context, privacy and engagement passed")
