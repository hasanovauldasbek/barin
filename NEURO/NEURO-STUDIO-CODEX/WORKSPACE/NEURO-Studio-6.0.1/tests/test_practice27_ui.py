from pathlib import Path
import json

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGE_URL = "http://neuro.test/?neurotest=1"
PAGE_ORIGIN = "http://neuro.test"


def act(page, name):
    page.locator(f'[data-act="{name}"]').first.click()


def question(page):
    return page.evaluate("NEURO_TEST.data.questions[NEURO_TEST.run.task.i]")


def choose_key(page):
    act(page, f'choice:{question(page)["answer"]}')


def choose_text(page, expected):
    page.locator(".question-frame").get_by_role(
        "button", name=f". {expected}"
    ).click()


def load(browser, html, errors, fixture=None):
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.set_default_timeout(5000)

    def respond(route):
        if route.request.is_navigation_request() and route.request.url == PAGE_URL:
            route.fulfill(body=html, content_type="text/html; charset=utf-8")
        else:
            route.abort()

    page.route("**/*", respond)
    if fixture:
        page.add_init_script(f"""
        if (location.origin === {json.dumps(PAGE_ORIGIN)}) {{
            localStorage.setItem('neuro-studio-v5-session', JSON.stringify({json.dumps(fixture)}));
        }}
        """)
    page.goto(PAGE_URL)
    page.wait_for_function("Boolean(window.NEURO_TEST)")
    return page


with sync_playwright() as playwright:
    html = (ROOT / "NEURO-Studio-5.html").read_text(encoding="utf-8")
    browser = playwright.chromium.launch(channel="msedge")
    errors = []
    page = load(browser, html, errors)
    print(f"Edge {browser.version}", flush=True)

    # The course seed from day 5 puts the group intersection at index 3.
    page.evaluate("NEURO_TEST.start(['reading'], 'practice', 5, 201)")
    assert page.evaluate("NEURO_TEST.run.protocol") == 27
    legacy = page.evaluate("NEURO_TEST.run")
    legacy["protocol"] = 7
    legacy["task"].update(phase="answer", i=3, correct=3, total=3)
    act(page, "begin")
    for index in range(6):
        if index == 3:
            assert "Хотя бы один сотрудник не владеет ни одним из двух языков" in page.locator(".question-frame").inner_text()
        act(page, "hide")
        if index == 3:
            assert question(page)["title"] == "Пересечение групп"
            choose_text(page, "6")
            notice = page.locator('.question-frame [role="status"]').inner_text()
            assert "Верно" in notice and "ожидается: 6" in notice
        else:
            choose_key(page)
        act(page, "nextq")

    page.evaluate("NEURO_TEST.start(['applied', 'math'], 'test', null, 201)")
    act(page, "begin")
    for _ in range(8):
        choose_key(page)
    act(page, "nexttask")
    act(page, "begin")
    for _ in range(20):
        page.locator("#answer").fill(str(question(page)["answer"]))
        page.locator("#answerForm").get_by_role("button", name="Проверить").click()
    page.reload()
    page.wait_for_function("Boolean(window.NEURO_TEST)")
    records = page.evaluate("NEURO_TEST.db.records")
    actual = {record["type"]: (record["protocol"], record["correct"]) for record in records}
    assert actual == {"reading": (27, 6), "applied": (27, 8), "math": (7, 20)}, actual
    print("PASS new key, grading, mixed queue and protocol round-trip", flush=True)

    old_page = load(browser, html, errors, legacy)
    act(old_page, "resume")
    act(old_page, "unpause")
    assert old_page.evaluate("NEURO_TEST.run.protocol") == 7
    assert set(question(old_page)["choices"]) == {"0", "5", "10", "15"}
    assert "некоторые — ни одним" in question(old_page)["study"]
    choose_text(old_page, "5")
    assert "Верно" in old_page.locator('.question-frame [role="status"]').inner_text()
    assert not errors, errors
    print("PASS protocol 7 session resumes with its original key and choices")
    browser.close()
