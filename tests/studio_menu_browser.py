"""Real Chromium smoke test for exported Studio EDL controls."""
import json,shutil,tempfile
from pathlib import Path
from studio.menu import generate
from playwright.sync_api import sync_playwright

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);menu=root/"menu.html"
        manifest={"schema":1,"profile":"music","formats":["horizontal","vertical"],
                  "clips":[{"file":"clip.mp4","in":0,"out":1}],"audio":{"mode":"master","file":"song.wav"},
                  "caption_mode":"karaoke","lyrics_alignment":{"file":"alignment.json","reviewed":True}}
        generate(manifest,menu)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=shutil.which("chromium") or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(menu.as_uri());assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.select_option("#captions","off");assert page.locator("#alignment").is_hidden() and page.locator("#sample").is_hidden()
            page.uncheck("#watermark");assert page.locator("#mark").is_hidden()
            page.check("#watermark");page.select_option("#mark-size","large")
            page.select_option("#preview-format","vertical");assert page.locator("#frame").evaluate("e=>e.classList.contains('vertical')")
            page.select_option("#position","top-left");assert page.locator("#mark").evaluate("e=>e.style.left==='9%'")
            page.locator("#segment").fill("5")
            with page.expect_download() as event:page.get_by_role("button",name="Exportar configuración JSON").click()
            path=event.value.path();config=json.loads(Path(path).read_text())
            assert config["caption_mode"]=="off" and config["segment_seconds"]==5
            assert config["watermark_style"]["size"]=="large" and config["watermark_style"]["position"]=="top-left"
            assert config["clips"]==manifest["clips"] and config["audio"]==manifest["audio"]
            page.select_option("#captions","karaoke");page.uncheck("#reviewed");page.get_by_role("button",name="Exportar configuración JSON").click()
            assert "Revisa" in page.locator("#status").inner_text()
            page.set_viewport_size({"width":1280,"height":800});assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors,errors
            from os import environ
            if environ.get("STUDIO_MENU_SCREENSHOT"):page.screenshot(path=environ["STUDIO_MENU_SCREENSHOT"],full_page=True)
            browser.close()
    print(json.dumps({"browser":"Chromium","passed":True,"checks":["mobile overflow","off hides lyrics","watermark toggle","size","format","position","segment","JSON preserves EDL","review gating","desktop overflow","zero JS errors"]}))

if __name__=="__main__":main()
