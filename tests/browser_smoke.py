"""Check the real, built survey chart and plain HTML tow logs at a project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screens = ROOT / "browser-checks"
    screens.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "trawldeck")
        server = ThreadingHTTPServer(("127.0.0.1",0), partial(QuietHandler,directory=temporary))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/trawldeck/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROME_BINARY"))
                page = browser.new_page(viewport={"width":1280,"height":930})
                errors = []
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(url+"results/squid-2017/")
                assert "6,150 squid" in page.inner_text(".calculation")
                assert "703.86 kg" in page.inner_text(".calculation")
                assert page.locator(".log-brand img").evaluate("e=>e.naturalWidth>0")
                page.set_viewport_size({"width":320,"height":800})
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.locator(".log-brand").click()
                assert page.url == url
                assert page.locator(".identity img").evaluate("e=>e.naturalWidth>0")
                page.set_viewport_size({"width":1280,"height":930})
                for width in (1280,320):
                    page.set_viewport_size({"width":width,"height":900})
                    page.goto(url)
                    page.wait_for_selector("#weigh-in")
                    assert "234 pieces" in page.inner_text("#net-left")
                    assert "41 pieces" in page.inner_text("#net-right")
                    assert "NED2020025-67" in page.inner_text("#net-key")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.click("#by-weight")
                    assert "19.75 kg" in page.inner_text("#net-left")
                    assert "54.79 kg" in page.inner_text("#net-right")
                    assert "measure=kg" in page.url and "pair=4511.2550" in page.url
                    page.goto(page.locator("#net-share").evaluate("a=>a.href"))
                    page.wait_for_selector('#by-weight[aria-pressed="true"]')
                    page.click("#net-right")
                    assert page.url.endswith("#catch-2550")
                    assert "American lobster" in page.inner_text("#rows tr:target")
                    page.click("#back-net")
                    page.locator("#net-pickers summary").click()
                    page.select_option("#net-a","11")
                    assert "6.83 kg" in page.inner_text("#net-left")
                    assert "pair=11.2550" in page.url
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.click("#next-net")
                    assert page.input_value("#tow") != "NED2020025-67"
                    assert page.input_value("#tow") in page.inner_text("#net-key")
                    page.click("#try-tie")
                    page.wait_for_selector('#by-weight[aria-pressed="true"]')
                    assert page.inner_text(".net-lines").count("8 kg")==2
                    page.click("#by-pieces")
                    assert "34 pieces" in page.inner_text("#net-left")
                    assert "1 piece" in page.inner_text("#net-right")
                    for _ in range(4):
                        page.click("#next-tie")
                    assert page.inner_text(".net-lines").count("2 kg")==2
                    page.click("#by-pieces")
                    assert "22 pieces" in page.inner_text("#net-left")
                    assert "1 piece" in page.inner_text("#net-right")
                    page.locator("#net-source summary").click()
                    assert "SPEC 40" in page.inner_text("#net-evidence")
                    assert "SETNO 37" in page.inner_text("#net-evidence")
                    assert page.locator("#net-source a").first.get_attribute("href").endswith("SUMMER_csv.zip")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.click("#try-net")
                    page.wait_for_selector("#net-left")
                    assert "Capelin" in page.inner_text("#net-left")
                    page.click("#by-weight")
                    assert "232.406 kg" in page.inner_text("#net-right")
                    assert "fractional" in page.inner_text("#net-scope")
                page.set_viewport_size({"width":1280,"height":930})
                page.goto(url+"?year=1970&tow=ATC1970175-1&taxon=10")
                page.wait_for_function("document.querySelector('#tow').value === 'ATC1970175-1'")
                assert page.locator("#depth").inner_text() == "85.954 m"
                assert "44.891" in page.locator("#bars").inner_text()
                page.wait_for_selector("#timeline")
                assert "99 of 134" in page.inner_text("#insight")
                assert page.locator("#summers button").count() >= 54
                assert "2021" in page.inner_text("#coverage-warning")
                page.locator("#summers button").first.focus()
                page.keyboard.press("ArrowRight")
                page.wait_for_function("document.activeElement.title.startsWith('1971')")
                page.get_by_role("button", name="Lobster",exact=True).click()
                page.locator("#summers button[title^='2023']").click()
                page.wait_for_function("document.querySelector('#insight').textContent.includes('85 of 225')")
                page.get_by_role("button",name="Largest across all summers").click()
                page.wait_for_function("document.querySelector('#tow').value === 'TEL2018023-62'")
                assert "615.592" in page.inner_text("#map-result")
                page.reload()
                page.wait_for_selector("#timeline")
                assert page.locator("#taxon").input_value() == "2550"
                page.locator("#rows tr.highlight button").first.click()
                assert page.locator("#tow").input_value() == "TEL2018023-62"
                page.goto(url+"?year=1970&tow=ATC1970175-1")
                page.wait_for_selector("#dots circle")
                assert page.locator("#taxon").input_value()==""
                assert page.locator("#dots circle").count() > 100
                page.screenshot(path=str(screens/"desktop.png"))
                page.locator("#taxon").select_option("10")
                assert page.locator("#tow option").count() < 140
                page.locator("#year").select_option("2023")
                page.wait_for_function("document.querySelector('#tow').value.startsWith('TEL2023')")
                page.locator("#taxon").select_option("351")
                page.locator("#year").select_option("2022")
                page.wait_for_selector("#no-matches")
                assert page.locator("#taxon").input_value() == "351"
                assert page.locator("#tow").is_disabled()
                assert page.locator("#dots circle").count() == 0
                assert page.locator("#selected-dot circle").count() == 0
                assert page.locator("#share").is_hidden()
                assert page.locator("#weigh-in").is_hidden()
                assert "No 2022 tow" in page.locator("#status").inner_text()
                assert page.locator("#depth").inner_text() == "—"
                assert "taxon=351" in page.url and "tow=" not in page.url
                page.reload()
                page.wait_for_selector("#no-matches")
                assert page.locator("#taxon").input_value() == "351"
                page.locator("#next-match button").click()
                page.wait_for_function("!document.querySelector('#tow').disabled")
                assert page.locator("#taxon").input_value()=="351"
                page.locator("#year").select_option("2021")
                page.wait_for_function("document.querySelector('#status').textContent.includes('No 2021 tow')")
                page.locator("#year").select_option("2023")
                page.wait_for_function("!document.querySelector('#tow').disabled")
                assert page.locator("#taxon").input_value() == "351"
                assert page.locator("#dots circle").count() > 0
                page.locator("#year").select_option("2022")
                page.wait_for_selector("#no-matches")
                page.locator("#show-all").click()
                assert page.locator("#taxon").input_value() == ""
                assert page.locator("#tow").is_enabled()
                assert page.locator("#dots circle").count() > 10
                page.locator("#year").select_option("2023")
                page.wait_for_function("document.querySelector('#tow').value.startsWith('TEL2023')")
                page.locator("#taxon").select_option("")
                page.locator("#tow").select_option("TEL2023010-1")
                assert "Not recorded" in page.locator("#temperatures").inner_text()
                target = page.locator("#share").get_attribute("href")
                page.goto(target)
                page.wait_for_function("document.querySelector('#tow').value === 'TEL2023010-1'")
                page.set_viewport_size({"width":360,"height":800})
                page.goto(url)
                page.wait_for_selector("#dots circle")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("#year").bounding_box()["y"] < 800
                page.screenshot(path=str(screens/"mobile.png"),full_page=True)
                page.get_by_role("button",name="All tows",exact=True).click()
                page.locator("#year").select_option("1970")
                page.wait_for_function("document.querySelector('#tow').value.startsWith('ATC1970')")
                page.locator("#tow").select_option("ATC1970175-44")
                assert "235.915 m" in page.locator("#depth").inner_text()
                page.locator("#dots circle").nth(4).click(force=True)
                assert page.locator("#tow").input_value() != "ATC1970175-44"
                if (ROOT/"records/effort.json").exists():
                    tow = page.locator("#tow").input_value()
                    page.locator("#effort-link").click()
                    page.wait_for_selector("#effort-bars button")
                    assert page.locator("#research").is_hidden()
                    assert page.locator("#effort-bars button").count() == 12
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.locator("#area").select_option("island")
                    assert page.locator("#effort-map").get_attribute("href").endswith("west.svg")
                    page.locator("#first-year").select_option("2024")
                    page.locator("#second-year").select_option("2023")
                    page.locator("#fleet").select_option("trawlers")
                    page.locator("#effort-bars button").nth(5).click()
                    assert page.locator("#month-name").inner_text()=="June"
                    target = page.locator("#effort-share").get_attribute("href")
                    page.screenshot(path=str(screens/"effort-phone.png"),full_page=True)
                    page.locator("#survey-link").click()
                    assert page.locator("#tow").input_value()==tow
                    page.set_viewport_size({"width":1280,"height":930})
                    page.goto(url+target)
                    page.wait_for_selector("#effort-bars button")
                    assert page.locator("#effort-table tr").count()==12
                    assert page.locator("#area").input_value()=="island"
                    assert page.locator("#fleet").input_value()=="trawlers"
                    assert page.locator("#month-name").inner_text()=="June"
                    assert "Powered by Global Fishing Watch." in page.locator(".effort-credit").inner_text()
                    page.screenshot(path=str(screens/"effort-desktop.png"),full_page=True)
                plain = browser.new_context(java_script_enabled=False).new_page()
                plain.goto(url+"results/bay-of-fundy-1970/")
                assert "44.891" in plain.locator("tbody").inner_text()
                assert plain.get_by_text("Open this tow on the chart").count() == 1
                plain.goto(url+"results/cod-and-lobster/")
                assert "99 of 134" in plain.inner_text("main")
                assert "85 · 37.8%" in plain.inner_text("main")
                assert len(plain.locator("tbody tr").all()) >= 54
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print("Desktop, mobile, map, taxon and year filters, shared tow, missing measurements and static log checked.")


if __name__ == "__main__":
    main()
