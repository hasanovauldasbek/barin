"""Browser reproductions for the five logic exercises using the standalone build."""
from collections import Counter

from playwright.sync_api import sync_playwright

from basic_browser import PAGE_URL, STUDIO, last_record, open_exercise, submit


def click(page, action):
    page.locator(f'[data-act="{action}"]').click()


def current_question(page):
    return page.evaluate("NEURO_TEST.data.questions[NEURO_TEST.run.task.i]")


def verify_sequence(page):
    open_exercise(page, "sequence", 1)
    question = current_question(page)
    while question["family"] != "arithmetic":
        submit(page, question["answer"])
        click(page, "nextq")
        question = current_question(page)
    shown = page.locator(".question-frame .question").inner_text()
    terms = [int(part) for part in shown.split(" · ")[:-1]]
    expected = terms[-1] + terms[1] - terms[0]
    assert len(terms) == 6
    # Adding C(n-1, 6) to the arithmetic rule preserves terms 1–6 and adds 1 to term 7.
    submit(page, expected + 1)
    review = page.locator('.question-frame [role="status"]').inner_text()
    assert "Разбор ошибки" in review and f"ожидается: {expected}" in review
    assert "не определяет единственное математическое продолжение" in review
    print("PASS sequence: competing continuation is rejected; the review qualifies its key")


def verify_deduction(page):
    open_exercise(page, "deduct", 201)
    frame = page.locator(".question-frame")
    assert frame.locator(".choices button").count() == 3
    assert "Пустые множества допустимы" not in frame.inner_text()
    click(page, f'choice:{current_question(page)["answer"]}')
    review = frame.locator('[role="status"]').inner_text()
    assert "Верно" in review and "Пустые множества допустимы" in review
    print("PASS deduction: empty-set convention appears in the feedback")


def verify_conditionals(page):
    open_exercise(page, "conditional", 201)
    question = current_question(page)
    while question["classification"] != 2:
        click(page, f'choice:{question["answer"]}')
        click(page, "nextq")
        question = current_question(page)
    frame = page.locator(".question-frame")
    frame.get_by_role("button", name="Обязательно истинен").click()
    review = frame.locator('[role="status"]').inner_text()
    assert "Разбор ошибки" in review and "Не определяется" in review
    assert "Контрпример:" in review and "таблицы истинности" in review
    print("PASS conditional: wrong entailment receives a counterexample")


def verify_wason(page):
    open_exercise(page, "wason", 201)
    for index in range(4):
        click(page, f"wasonmark:{index}")
    click(page, "wasoncheck")
    assert page.locator(".question-frame .feedback.wrong").count() == 1
    assert page.locator('.review-retained [data-correct="true"]').count() == 2
    click(page, "nextq")
    question = current_question(page)
    for index, face in enumerate(question["cards"]):
        # The second exercise asks about a consonant followed by an odd number.
        if (face.isdigit() and int(face) % 2 == 0) or face in "БГДКМ":
            click(page, f"wasonmark:{index}")
    click(page, "wasoncheck")
    assert page.evaluate("NEURO_TEST.run.task.correct") == 1

    page.evaluate("NEURO_TEST.action('nav:deductive515')")
    click(page, "dlSetup:control:wason")
    assert page.get_by_text("Для правила P → Q необходимо проверить P и ¬Q", exact=False).count() == 1
    click(page, "dlStart")
    scenarios = set()
    for _ in range(10):
        scenarios.add(page.locator("#dlQuestion h3").inner_text())
        click(page, "dlSkip")
    assert len(scenarios) <= 8
    result = last_record(page)
    assert result["protocol"] == 16 and result["metrics"]["deductive"]["kind"] == "control"
    assert result["total"] == 10
    print("PASS Wason: exact selection checked; academy control previews the answer rule and repeats scenarios")


def verify_matrices(page):
    open_exercise(page, "matrix", 201, "test")
    page.add_style_tag(content=".question-frame .matrix { display: none !important; }")
    matrix = page.locator(".question-frame .matrix")
    choices = page.locator(".question-frame .choices button")
    for _ in range(8):
        assert matrix.count() == 1 and not matrix.is_visible()
        labels = choices.evaluate_all("(buttons) => buttons.map(btn => btn.getAttribute('aria-label'))")
        features = [label.split(". ", 1)[1].split(" / ") for label in labels]
        majority = [Counter(column).most_common(1)[0] for column in zip(*features)]
        assert [count for _, count in majority] == [3, 3, 3]
        target = [value for value, _ in majority]
        choices.nth(features.index(target)).click()
    record = last_record(page)
    assert record["type"] == "matrix" and record["mode"] == "test" and record["level"] == 201
    assert record["correct"] == record["total"] == 8
    print("PASS matrices: 8/8 at benchmark level with the matrix hidden")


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

        verify_sequence(page)
        verify_deduction(page)
        verify_conditionals(page)
        verify_wason(page)
        verify_matrices(page)

        page.reload()
        page.wait_for_function("Boolean(window.NEURO_TEST)")
        records = page.evaluate("NEURO_TEST.db.records")
        assert records[-1]["type"] == "matrix" and records[-1]["correct"] == 8
        assert any(
            record["protocol"] == 16 and record["metrics"]["deductive"]["mode"] == "wason"
            for record in records
        )
        assert not errors, errors
        print("PASS: both control records survive reload")
        browser.close()


if __name__ == "__main__":
    main()
