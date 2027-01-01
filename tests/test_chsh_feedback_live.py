"""Opt-in release smoke test; sends ONE real, clearly marked synthetic feedback row.
Serve the candidate Jekyll build at the production origin in a real Chromium
context. Only the verified feedback endpoint is allowed to access the network.
Never run ordinary CI against the private production service.
"""
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

site = Path("_site").resolve()
origin = "https://thequantumturtle.github.io"
url = f"{origin}/learn/chsh-game/"
html = (site / "learn/chsh-game/index.html").read_text()
endpoint = re.search(r'data-endpoint=["\']([^"\']+)["\']', html).group(1)
key = re.search(r'data-public-key=["\']([^"\']+)["\']', html).group(1)
assert re.fullmatch(r"https://[a-z0-9]+\.supabase\.co/rest/v1/rpc/qt_submit_learning_feedback", endpoint)
assert re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key)
table = endpoint.removesuffix("/rpc/qt_submit_learning_feedback") + "/responses"
run_id = os.environ["GITHUB_RUN_ID"]
attempt = os.environ["GITHUB_RUN_ATTEMPT"]
assert run_id.isdigit() and attempt.isdigit()
marker = f"QT_CHSH_RELEASE_SMOKE_{run_id}_{attempt}"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844},
                            reduced_motion="reduce")
    # Avoid synthetic GA events and never load the previous live page.
    page.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{get:()=>true});")

    def route(r):
        u = urlsplit(r.request.url)
        if r.request.url == url:
            r.fulfill(content_type="text/html", body=html)
        elif u.scheme == "https" and u.hostname == urlsplit(origin).hostname and u.path.startswith("/assets/"):
            asset = (site / unquote(u.path.lstrip("/"))).resolve()
            if asset.is_relative_to(site / "assets") and asset.is_file():
                r.fulfill(path=str(asset))
            else:
                r.abort()
        elif r.request.url == endpoint or r.request.url.split("?")[0] == table:
            r.continue_()
        else:
            r.abort()

    page.route("**/*", route)
    page.goto(url)
    expect(page.locator(".qt-feedback-open")).to_be_visible()
    page.locator(".qt-feedback-open").click()
    expect(page.locator(".qt-feedback-context")).to_contain_text("Introduction")
    page.locator("#qt-feedback-category").select_option("helpful")
    page.locator("#qt-feedback-comment").fill(marker)
    print(f"Submitting one synthetic row: {marker}", flush=True)
    with page.expect_response(lambda response: response.url == endpoint and
                              response.request.method == "POST", timeout=20000) as response:
        page.locator(".qt-feedback-send").click()
    reply = response.value
    assert reply.status == 200, f"RPC status {reply.status}"
    assert reply.json() is True, "RPC must return boolean true only"
    expect(page.locator(".qt-feedback-status")).to_contain_text("Thank you")
    expect(page.locator(".qt-feedback-send")).to_be_disabled()

    # Negative REST tests use only the unique synthetic marker; they cannot
    # target existing learner rows. Private-schema requests must be rejected.
    result = page.evaluate("""async ({table,endpoint,key,marker})=>{
      const payload={application:'chsh',version:'1.0.0',stage:'intro',
                     screen:'role',category:'helpful',comment:marker};
      const base={apikey:key,'Accept':'application/json'};
      const filter='?comment=eq.'+encodeURIComponent(marker);
      const denied={};
      for(const method of ['GET','POST','PATCH','DELETE']){
        const headers={...base,[method==='GET'?'Accept-Profile':'Content-Profile']:'qt_feedback_private'};
        const options={method,headers,credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'};
        if(method==='POST'||method==='PATCH'){
          headers['Content-Type']='application/json';
          options.body=JSON.stringify(method==='POST'?payload:{category:'other'});
        }
        const response=await fetch(table+(method==='POST'?'':filter),options);
        denied[method]=response.status;
      }
      const bad=await fetch(endpoint,{method:'POST',headers:{...base,'Content-Type':'application/json'},
        credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store',body:JSON.stringify({
          p_application:'chsh',p_version:'1.0.0',p_stage:'intro',p_screen:'answer',
          p_category:'helpful',p_comment:marker})});
      return {denied,rejected:bad.status===200&&(await bad.json())===false};
    }""", {"table": table, "endpoint": endpoint, "key": key, "marker": marker})
    assert all(status in (401, 403, 404, 406) for status in result["denied"].values()), result["denied"]
    assert result["rejected"], "Invalid stage/screen must be rejected"
    print("HTTP success, browser receipt and denied direct table operations:", result)
    print(f"Owner must confirm receipt and remove only {marker}")
    browser.close()
