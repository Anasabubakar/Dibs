"""Run under Xvfb with installed Chrome and Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def exercise(browser, url):
    context = browser.new_context()
    page = context.new_page()
    page.goto(url)
    with context.expect_page() as opened:
        page.click("#open")
    worker = opened.value
    worker.wait_for_load_state()
    # Playwright normally gives every page synthetic focus, even hidden tabs.
    for tab in (worker, page):
        session = context.new_cdp_session(tab)
        session.send("Emulation.setFocusEmulationEnabled", {"enabled": False})
    page.bring_to_front()
    page.wait_for_function("document.hasFocus()")
    worker.wait_for_function("document.hidden && !document.hasFocus()", polling=100)
    start = page.locator("#start")
    field = page.locator("#typing")
    status = page.locator("[role=status]")
    start.click()
    field.press("Escape")
    expect(status).to_contain_text("Stopped")
    start.click()
    field.press("Tab")
    expect(status).to_contain_text("Interrupted")
    start.click()
    sample = page.locator("#sample").inner_text()
    page.keyboard.type(sample, delay=225)
    expect(status).to_contain_text("Passed", timeout=15000)
    expect(field).to_have_value(sample)
    expect(worker.locator("#reply")).to_have_value("Round 10")
    assert page.evaluate("localStorage.length") == 0
    print(status.inner_text())
    worker.close()
    start.click()
    expect(status).to_contain_text("timed out", timeout=8000)
    expect(start).to_be_enabled()
    context.close()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="browser")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with pw.chromium.launch(channel="chrome", headless=False) as browser:
                exercise(browser, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
