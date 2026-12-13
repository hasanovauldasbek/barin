from pathlib import Path
import json

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "http://neuro.test"
URL = ORIGIN + "/?neurotest=1"
HTML = (ROOT / "NEURO-Studio-5.html").read_text(encoding="utf-8")


def click(page, action):
    page.locator(f'[data-act="{action}"]').first.click()


def open_page(browser, errors, entries=None):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(5000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())

    def respond(route):
        if route.request.is_navigation_request() and route.request.url == URL:
            route.fulfill(body=HTML, content_type="text/html; charset=utf-8")
        else:
            route.abort()

    page.route("**/*", respond)
    if entries:
        values = json.dumps({key: json.dumps(value) for key, value in entries.items()})
        page.add_init_script(f"""
            if (location.origin === "{ORIGIN}") {{
                for (const [key, value] of Object.entries({values})) localStorage.setItem(key, value);
            }}
        """)
    page.goto(URL)
    page.wait_for_function("Boolean(window.NEURO_TEST)")
    return page


def question(page):
    return page.evaluate("NEURO_TEST.data.questions[NEURO_TEST.run.task.i]")


def choose_key(page):
    click(page, f'choice:{question(page)["answer"]}')


def probability(page):
    page.evaluate("NEURO_TEST.start(['probability'], 'practice', 77, 1000)")
    snapshot = page.evaluate("NEURO_TEST.run")
    assert snapshot["protocol"] == 28
    click(page, "begin")
    for _ in range(7):
        choose_key(page)
        click(page, "nextq")
    frame = page.locator(".question-frame")
    assert "7 красных и 13 синих" in frame.inner_text()
    frame.get_by_role("button", name=". 12,3%").click()
    feedback = frame.locator('[role="status"]').inner_text()
    assert "Верно" in feedback and "ожидается: 12,3%" in feedback
    click(page, "nextq")
    print("PASS exact midpoint in the live exercise controls", flush=True)
    return snapshot


def order_and_mixed_queue(page):
    page.evaluate("NEURO_TEST.start(['order', 'reading', 'math'], 'test', 1, 501)")
    click(page, "begin")
    frame = page.locator(".question-frame")
    assert "Порядок" in frame.locator(".question").inner_text()
    assert frame.locator(".choices button").count() == 2
    shown = question(page)
    page.reload()
    page.wait_for_function("Boolean(window.NEURO_TEST)")
    click(page, "resume")
    click(page, "unpause")
    assert page.evaluate("NEURO_TEST.run.protocol") == 28
    assert question(page) == shown
    for _ in range(8):
        choose_key(page)
    click(page, "nexttask")
    click(page, "begin")
    for _ in range(6):
        click(page, "hide")
        choose_key(page)
    click(page, "nexttask")
    click(page, "begin")
    for _ in range(20):
        page.locator("#answer").fill(str(question(page)["answer"]))
        page.locator("#answerForm button").click()
    print("PASS schedule check and completion of the mixed queue", flush=True)


def critical(page):
    page.evaluate("NEURO_TEST.action('nav:critical516');NEURO_TEST.action('ctStart:D06:control')")
    click(page, "ctVerdict:1")
    click(page, "ctConf:60")
    click(page, "ctNext")
    checks = page.locator('[data-act^="ctCheck:"]')
    check_order = checks.evaluate_all(
        "(buttons) => buttons.map(b => Number(b.dataset.act.split(':')[1]))"
    )
    assert sorted(check_order) == [0, 1, 2, 3]
    assert page.evaluate("NEURO_TEST.ctState.run.checkOrder") == check_order
    page.get_by_role("button", name="Количество дефектов в партии", exact=True).click()
    page.get_by_role("button", name="Частота ложных сигналов среди исправных", exact=True).click()
    click(page, "ctNext")
    click(page, "ctVerdict:2")
    click(page, "ctConf:80")
    click(page, "ctNext")
    record = page.evaluate("NEURO_TEST.ctState.result")
    assert record["correct"] == 3
    assert record["protocol"] == 29
    assert record["metrics"]["critical"]["version"] == 2
    assert record["metrics"]["critical"]["checkOrder"] == check_order
    assert "✓ Выбор проверок" in page.locator(".ct-feedback").nth(1).inner_text()
    print("PASS shuffled check labels grade by their identity and save display order", flush=True)
    return record


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge")
    errors = []
    page = open_page(browser, errors)
    print(f"Edge {browser.version}", flush=True)
    old_run = probability(page)
    order_and_mixed_queue(page)
    new_case = critical(page)

    page.reload()
    page.wait_for_function("Boolean(window.NEURO_TEST)")
    records = page.evaluate("NEURO_TEST.db.records")
    assert {r["type"]: (r["protocol"], r["correct"]) for r in records} == {
        "probability": (28, 8), "order": (28, 8), "reading": (27, 6), "math": (7, 20),
        "arguments": (29, 3),
    }
    restored = next(r for r in records if r["protocol"] == 29)
    assert restored["metrics"]["critical"] == new_case["metrics"]["critical"]

    old_case = json.loads(json.dumps(new_case))
    old_case["protocol"] = 17
    old_case["id"] = "legacy-D06"
    old_case["metrics"]["critical"]["version"] = 1
    del old_case["metrics"]["critical"]["checkOrder"]
    old_run["protocol"] = 27
    old_run["queue"].insert(0, {"type": "reading", "level": 1000, "seed": 1})
    old_run["index"] = 1
    old_run["task"].update(phase="answer", i=7, correct=7, total=7)
    old_page = open_page(browser, errors, {
        "neuro-studio-v5": {"schema": 4, "records": [old_case]},
        "neuro-studio-v5-session": old_run,
    })
    click(old_page, "resume")
    click(old_page, "unpause")
    assert old_page.evaluate("NEURO_TEST.run.protocol") == 27
    assert question(old_page)["choices"][question(old_page)["answer"]] == "12,2%"
    choose_key(old_page)
    click(old_page, "nextq")
    assert old_page.evaluate("NEURO_TEST.db.records.at(-1).protocol") == 7

    old_page.evaluate("NEURO_TEST.action('nav:critical516');NEURO_TEST.action('ctHistory')")
    click(old_page, "ctOpen:legacy-D06")
    assert "✓ Выбор проверок" in old_page.locator(".ct-feedback").nth(1).inner_text()
    old_page.evaluate("NEURO_TEST.action('nav:stats')")
    click(old_page, "review:legacy-D06")
    assert "✓ Выбор проверок" in old_page.locator(".ct-feedback").nth(1).inner_text()
    assert not errors, errors
    print("PASS new records survive reload; protocol 27 resumes with the old probability key; protocol 17 reopens", flush=True)
    browser.close()
