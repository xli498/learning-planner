"""Run with Playwright for Python and Chromium: python test_import.py."""
import json
import shutil
from pathlib import Path



def import_plan(page, plan, expected):
    page.evaluate("document.getElementById('toast').textContent = ''")
    page.set_input_files("#importFileLibrary", {
        "name": "backup.json", "mimeType": "application/json",
        "buffer": json.dumps(plan).encode(),
    })
    page.wait_for_function("document.getElementById('toast').textContent !== ''")
    message = page.locator("#toast").text_content()
    assert expected in message, message


def main():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        context = browser.new_context()
        page = context.new_page()
        page.on("dialog", lambda dialog: dialog.accept())
        context.route("http://localhost/index.html", lambda route: route.fulfill(
            path=Path(__file__).with_name("index.html"), content_type="text/html",
        ))
        page.goto("http://localhost/index.html")
        page.evaluate("""() => {
            state.goal.name = '原计划';
            state.subjects.push({id: 's1', name: '数学'});
            save();
            quickTask.value = '复习';
            quickAddTask();
        }""")
        original = page.evaluate("state")
        assert len(original["tasks"]) == 1
        backup = page.evaluate("state")
        backup["goal"]["name"] = "考研"
        page.evaluate("() => { Storage.prototype.setItem = () => { throw Error('quota') } }")
        plain = page.evaluate("blank()")
        import_plan(page, plain, "未覆盖")
        assert page.evaluate("state") == original
        import_plan(page, backup, "未覆盖")
        assert page.evaluate("state") == original
        page.reload()
        assert page.evaluate("state") == original
        import_plan(page, dict(backup, tasks=backup["tasks"] * 2), "无效")
        task = dict(backup["tasks"][0], scheduledDate="2025-02-29")
        import_plan(page, dict(backup, tasks=[task]), "无效")
        other = dict(backup, subjects=backup["subjects"] + [{"id": "s2", "name": "英语"}],
                     materials=[{"id": "m1", "subjectId": "s2", "name": "词典", "role": "primary"}],
                     tasks=[dict(backup["tasks"][0], materialId="m1")])
        import_plan(page, other, "无效")
        assert page.evaluate("state") == original
        page.evaluate("done(state.tasks[0].id)")
        import_plan(page, backup, "成功")
        assert page.evaluate("undoTask") is None
        restored = page.evaluate("state")
        assert restored["goal"]["name"] == "考研"
        assert len(restored["materials"]) == 1
        page.reload()
        assert page.evaluate("state") == restored
        other_page = page.context.new_page()
        other_page.goto(page.url)
        page.evaluate("state.goal.name = '新计划'; save()")
        other_page.wait_for_selector("#storageNotice")
        assert not other_page.evaluate("state.goal.name = '过时计划'; save()")
        assert page.evaluate("JSON.parse(localStorage.getItem(KEY)).goal.name") == "新计划"
        other_page.close()
        page.evaluate("localStorage.setItem(KEY, '{bad')")
        page.reload()
        assert page.is_visible("#backupSource")
        assert not page.evaluate("save()")
        assert page.evaluate("localStorage.getItem(KEY)") == "{bad"
        with page.expect_download() as download:
            page.click("#backupSource")
        assert download.value.path().read_text() == "{bad"
        import_plan(page, restored, "成功")
        page.reload()
        assert page.evaluate("state") == restored
        assert page.is_hidden("#storageNotice")
        browser.close()


if __name__ == "__main__":
    main()
