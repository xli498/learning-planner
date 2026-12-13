"""Optional browser regression suite. Run with python test_study.py."""
from pathlib import Path
import shutil


def exercise(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 860})
    page.set_default_timeout(3500)
    page.route("http://localhost/index.html", lambda route: route.fulfill(
        path=Path(__file__).with_name("index.html"), content_type="text/html",
    ))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://localhost/index.html")
    page.click(".starters button:nth-child(3)")
    page.check("#privacy")
    page.click('[onclick="saveGoal()"]')
    page.fill("#quickTask", "复习笔记")
    page.press("#quickTask", "Enter")
    assert page.inner_text("#loadNote").startswith("今天待做 30 分钟")
    page.click("#nextTask button:first-child")
    assert page.is_visible("#timer")
    page.click("#pauseClock")
    frozen = page.inner_text("#clock")
    page.wait_for_timeout(1100)
    assert page.inner_text("#clock") == frozen
    page.click("#pauseClock")
    page.evaluate("deadline = Date.now() - 1; tick()")
    assert page.inner_text("#clock") == "00:00"
    assert page.evaluate("state.tasks[0].status") == "in-progress"
    page.click("#finishClock")
    assert page.inner_text("#ringLabel") == "100%"
    page.click("#toast button")
    assert page.inner_text("#ringLabel") == "0%"
    page.evaluate("showScreen('library')")
    page.fill("#taskDate", page.evaluate("tomorrow()"))
    page.fill("#knowledgePoint", "阅读")
    page.fill("#quantity", "读完 5 页")
    page.click('[onclick="addTask()"]')
    assert page.is_visible("#agenda")
    page.reload()
    assert page.inner_text("#week div:nth-child(2) span") == "45"
    page.once("dialog", lambda d: d.dismiss())
    page.click("#otherDays button")
    assert page.is_visible("#agenda")
    page.once("dialog", lambda d: d.accept())
    page.click("#otherDays button")
    assert not page.is_visible("#agenda")
    assert page.inner_text("#week div:first-child span") == "75"
    page.evaluate("state.tasks[0].scheduledDate='2020-01-01'; save()")
    assert "未完成" in page.inner_text("#agenda")
    assert page.evaluate("isValidImport(state)")
    assert not errors, errors
    page.close()


def main():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (390, 1440):
            exercise(browser, width)
        browser.close()


if __name__ == "__main__":
    main()
