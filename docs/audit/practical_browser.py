"""Browser reproductions for the practical reasoning audit in an isolated profile."""
from itertools import combinations

from playwright.sync_api import sync_playwright

from basic_browser import PAGE_URL, STUDIO, last_record, open_exercise
from logic_browser import click, current_question


def open_item(page, exercise, level, day, index):
    # The day selects a reproducible seed for a single exercise.
    page.evaluate(
        "([exercise, level, day]) => NEURO_TEST.start([exercise], 'practice', day, level)",
        [exercise, level, day],
    )
    click(page, "begin")
    for _ in range(index):
        if exercise == "reading":
            click(page, "hide")
        answer = current_question(page)["answer"]
        click(page, f"choice:{answer}")
        click(page, "nextq")


def verify_applied(page):
    open_exercise(page, "applied", 201, "test")
    hidden = page.add_style_tag(content=".question-frame .question { display: none !important; }")
    choices = page.locator(".question-frame .choices button")
    for _ in range(8):
        assert not page.locator(".question-frame .question").is_visible()
        values = [
            int(label.split(". ", 1)[1])
            for label in choices.evaluate_all("(items) => items.map(item => item.getAttribute('aria-label'))")
        ]
        choices.nth(values.index(sorted(values)[1])).click()
    hidden.evaluate("(style) => style.remove()")
    result = last_record(page)
    assert result["type"] == "applied" and result["correct"] == result["total"] == 8
    print("PASS applied: second-smallest option earns 8/8 with prompts hidden")


def verify_reading(page):
    open_item(page, "reading", 201, 5, 3)
    frame = page.locator(".question-frame")
    item = current_question(page)
    assert item["title"] == "Пересечение групп"
    assert "а некоторые — ни одним" in frame.inner_text()
    click(page, "hide")
    assert "а некоторые — ни одним" not in frame.inner_text()
    labels = frame.locator(".choices button").evaluate_all(
        "(items) => items.map(item => item.getAttribute('aria-label').split('. ', 2)[1])"
    )
    assert set(labels) == {"0", "5", "10", "15"}
    click(page, f"choice:{labels.index('5')}")
    review = frame.locator('[role="status"]').inner_text()
    assert "Верно" in review and "если каждый владеет хотя бы одним языком" in review
    assert "а некоторые — ни одним" in frame.inner_text()
    print("PASS reading: inconsistent answer 5 is accepted; feasible minimum 6 is absent")


def verify_rotation(page):
    open_exercise(page, "rotation", 201)
    assert page.locator(".rotation-pair svg").count() == 2
    item = current_question(page)
    click(page, f'choice:{1 - item["answer"]}')
    assert page.locator('.review-retained [data-correct="true"]').count() == 1

    page.evaluate("NEURO_TEST.action('nav:spatial514')")
    page.evaluate("NEURO_TEST.action('spSetup:control:rotation')")
    click(page, "spStart")
    assert page.locator(".sp-pair svg").count() == 2
    assert page.locator(".sp-orbit").count() == 0
    assert page.evaluate("NEURO_TEST.spState.run.count") == 20
    page.evaluate("NEURO_TEST.action('spAbort')")

    page.evaluate("NEURO_TEST.action('spSetup:studio:rotation')")
    click(page, "spStart")
    assert page.locator(".sp-orbit").count() == 2
    page.evaluate("NEURO_TEST.action('spAbort')")
    print("PASS rotation: feedback in 2D; both 3D models rotate in studio and are fixed in control")


def verify_midpoint(page, day, index, counts, expected, alternative):
    open_item(page, "probability", 1000, day, index)
    frame = page.locator(".question-frame")
    assert frame.locator(".question").inner_text().startswith(counts)
    labels = frame.locator(".choices button").evaluate_all(
        "(items) => items.map(item => item.getAttribute('aria-label').split('. ', 2)[1])"
    )
    assert expected in labels and alternative not in labels
    click(page, f"choice:{labels.index(expected)}")
    review = frame.locator('[role="status"]').inner_text()
    assert "Верно" in review and f"ожидается: {expected}" in review


def verify_probability(page):
    verify_midpoint(page, 77, 7, "В коробке 7 красных и 13 синих", "12,2%", "12,3%")
    verify_midpoint(page, 2, 5, "В коробке 5 красных и 15 синих", "6,3%", "6,2%")
    print("PASS probability: 12.25% is rounded down while 6.25% is rounded up")


def disagreements(first, second):
    positions = {item: i for i, item in enumerate(second)}
    return sum(positions[a] > positions[b] for a, b in combinations(first, 2))


def verify_order(page):
    open_item(page, "order", 501, 1, 0)
    frame = page.locator(".question-frame")
    question = frame.locator(".question")
    assert "Какой порядок НЕДОПУСТИМ?" in question.inner_text()
    hidden = page.add_style_tag(content=".question-frame .question { display: none !important; }")
    assert not question.is_visible()
    buttons = frame.locator(".choices button")
    labels = buttons.evaluate_all("(items) => items.map(item => item.getAttribute('aria-label').slice(3))")
    orders = [label.split(" → ") for label in labels]
    totals = [sum(disagreements(order, other) for other in orders) for order in orders]
    assert totals.count(max(totals)) == 1
    buttons.nth(totals.index(max(totals))).click()
    hidden.evaluate("(style) => style.remove()")
    assert "Верно" in frame.locator('[role="status"]').inner_text()
    print("PASS order: the most dissimilar option is accepted with the constraints hidden")


def verify_critical(page):
    page.evaluate("NEURO_TEST.action('nav:critical516')")
    page.evaluate("NEURO_TEST.action('ctStart:D06:control')")
    case_id = page.get_by_text("РАССЛЕДОВАНИЕ · D06", exact=True)
    assert case_id.count() == 1
    click(page, "ctVerdict:1")
    click(page, "ctConf:60")
    click(page, "ctNext")
    # The A06 feedback positions also work on the unseen D06 check phase.
    click(page, "ctCheck:0")
    click(page, "ctCheck:1")
    click(page, "ctNext")
    click(page, "ctVerdict:2")
    click(page, "ctConf:80")
    click(page, "ctNext")
    assert "✓ Выбор проверок" in page.locator(".ct-feedback").nth(1).inner_text()
    result = last_record(page)
    assert result["protocol"] == 17 and result["metrics"]["critical"]["kind"] == "control"
    assert result["correct"] == result["total"] == 3
    print("PASS critical: the A06 check positions score on D06 in control")


def main():
    html = (STUDIO / "NEURO-Studio-5.html").read_text(encoding="utf-8")

    def route_request(route):
        if route.request.url == PAGE_URL and route.request.is_navigation_request():
            route.fulfill(body=html, content_type="text/html; charset=utf-8")
        else:
            route.abort()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        print(f"Edge {browser.version}", flush=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())
        page.route("**/*", route_request)
        page.goto(PAGE_URL)
        page.wait_for_function("Boolean(window.NEURO_TEST)")

        verify_applied(page)
        verify_reading(page)
        verify_rotation(page)
        verify_probability(page)
        verify_order(page)
        verify_critical(page)

        page.reload()
        page.wait_for_function("Boolean(window.NEURO_TEST)")
        records = page.evaluate("NEURO_TEST.db.records")
        assert any(r["type"] == "applied" and r["correct"] == 8 for r in records)
        assert any(r["protocol"] == 17 and r["metrics"]["critical"]["caseId"] == "D06" for r in records)
        assert not errors, errors
        print("PASS: the applied and critical records survive reload")
        browser.close()


if __name__ == "__main__":
    main()
