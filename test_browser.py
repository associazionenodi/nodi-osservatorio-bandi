from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import json,base64,hashlib,re

def main():
    encoded=re.search(r'data:image/webp;base64,([^"]+)',Path("nodi-logo.svg").read_text()).group(1)
    assert hashlib.sha256(base64.b64decode(encoded)).hexdigest()=="4418448aa118b35c371d9ba262d779e54bbf1651c873ab9350277f3839b701a5"
    server=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width,height in [(1440,1000),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
            page.wait_for_selector("#results .grant-kpis",timeout=30000)
            assert page.locator("#results .grant-kpi").count()>=4
            assert page.locator("#results article.item").count()<=12
            assert page.locator(".brandline img").evaluate("(e)=>e.complete && e.naturalWidth>0")
            assert not page.locator("#technical").evaluate("(e)=>e.open")
            assert not page.locator(".advanced").evaluate("(e)=>e.open")
            assert not page.locator("#sourceRegistry").evaluate("(e)=>e.open")
            page.locator("#sourceRegistry > summary").click()
            assert page.locator("#sourceRegistry").evaluate("(e)=>e.open")
            page.locator("#sourceRegistry > summary").click()
            outer=page.locator("#results .card-details").first
            assert not outer.evaluate("(e)=>e.open")
            outer.locator(":scope > summary").click()
            detail=page.locator("#results .compact-detail").first
            assert not detail.evaluate("(e)=>e.open")
            detail.locator("summary").click()
            assert detail.evaluate("(e)=>e.open")
            detail.locator("summary").click()
            if page.locator(".load-more").count():
                before=page.locator("#results article.item").count()
                page.locator(".load-more").click()
                assert page.locator("#results article.item").count()>before
            sim=page.locator("#results .sim").first
            sim.evaluate("(e)=>{e.closest('details').open=true;e.closest('.grant-section').open=true;e.closest('.card-details').open=true}")
            sim.locator('[data-sim="cost"]').fill("10000")
            sim.locator('[data-sim="rate"]').fill("80")
            sim.locator('[data-sim="cap"]').fill("5000")
            sim.locator('[data-sim="advance"]').fill("40")
            assert sim.locator("[data-sim-result]").get_attribute("data-grant")=="5000"
            assert sim.locator("[data-sim-result]").get_attribute("data-residual")=="8000"
            page.select_option("#procedure","Da verificare")
            assert page.locator("#procedure").input_value()=="Da verificare"
            page.click("#reset")
            assert page.locator("#procedure").input_value()==""
            page.locator("#technical > summary").click()
            page.locator("#template-demo summary").click()
            assert page.locator("#template-demo").evaluate("(e)=>e.open")
            assert page.locator("#template-demo .grant-kpi").count()>=4
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2"),"overflow orizzontale"
            assert not errors,errors
            Path("qa").mkdir(exist_ok=True)
            page.screenshot(path=f"qa/template-{width}.png",full_page=False)
            page.close()
        browser.close()
    server.shutdown()
    print("Browser desktop e mobile: OK")

if __name__ == '__main__':
    main()
