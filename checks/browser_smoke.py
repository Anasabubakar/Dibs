"""Run in headed Chrome under Xvfb with Selenium and ChromeDriver."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from time import sleep

from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait


def exercise(driver, url):
    wait = WebDriverWait(driver, 15)
    driver.get(url)
    original = driver.current_window_handle
    driver.find_element(By.ID, "open").click()
    wait.until(lambda d: len(d.window_handles) == 2)
    worker = next(handle for handle in driver.window_handles if handle != original)
    driver.switch_to.window(original)
    start = driver.find_element(By.ID, "start")
    field = driver.find_element(By.ID, "typing")
    status = driver.find_element(By.CSS_SELECTOR, "[role=status]")
    wait.until(lambda d: start.is_enabled())
    start.click()
    field.send_keys(Keys.ESCAPE)
    assert "Stopped" in status.text
    start.click()
    field.send_keys(Keys.TAB)
    assert "Interrupted" in status.text
    start.click()
    sample = driver.find_element(By.ID, "sample").text
    for char in sample:
        assert driver.switch_to.active_element == field
        ActionChains(driver).send_keys(char).perform()
        sleep(0.18)
    wait.until(lambda d: "Passed" in status.text, "Unexpected trial result")
    print(status.text)
    assert "10 hidden" in status.text
    assert field.get_property("value") == sample
    assert driver.execute_script("return localStorage.length") == 0
    driver.switch_to.window(worker)
    assert driver.find_element(By.ID, "reply").get_property("value") == "Round 10"
    driver.close()
    driver.switch_to.window(original)
    start.click()
    wait.until(lambda d: "timed out" in status.text)
    assert start.is_enabled()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="browser")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with webdriver.Chrome() as chrome:
                exercise(chrome, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
