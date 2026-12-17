"""Real Chromium lesson interaction checks against a rendered Academy folder."""
import argparse
import functools
import http.server
import json
import threading
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("--screenshot",type=Path)
    a=p.parse_args()
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(a.directory.resolve())))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=shutil.which("chromium") or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":390,"height":844})
            errors=[]; page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/lesson.html")
            page.wait_for_function("document.querySelector('video').readyState >= 1")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("video").evaluate("v => v.currentTime=2.2")
            page.locator("#quiz").wait_for(state="visible")
            assert page.locator("video").evaluate("v=>v.paused")
            page.locator("#options button").nth(0).click()
            assert "Inténtalo" in page.locator("#feedback").inner_text()
            page.locator("#options button").nth(1).click()
            assert page.locator("#continue").is_visible()
            assert page.locator("#progress").get_attribute("value")=="1"
            if a.screenshot: page.screenshot(path=str(a.screenshot))
            page.locator("#continue").click()
            page.locator("#quiz").wait_for(state="hidden")
            page.locator("#reset").click()
            assert page.locator("#progress").get_attribute("value")=="0"
            page.set_viewport_size({"width":1280,"height":800})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors,errors
            print(json.dumps({"browser":"Chromium","checks":["metadata","mobile no horizontal overflow","timed pause","incorrect feedback","correct feedback","progress","resume","reset","desktop no horizontal overflow","no runtime errors"],"passed":10}))
            browser.close()
    finally:
        server.shutdown();server.server_close()

if __name__=="__main__":main()
