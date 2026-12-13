"""Reproduce the audit cases in the standalone build with an isolated browser profile."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "NEURO" / "NEURO-STUDIO-CODEX" / "WORKSPACE" / "NEURO-Studio-6.0.1"
PAGE_URL = "http://neuro.test/?neurotest=1"


def open_exercise(page, exercise, level, mode="practice"):
    page.evaluate(
        "([exercise, level, mode]) => NEURO_TEST.start([exercise], mode, null, level)",
        [exercise, level, mode],
    )
    page.locator('[data-act="begin"]').click()


def submit(page, answer):
    page.locator("#answer").fill(str(answer))
    page.locator("#answerForm button").click()


def last_record(page):
    return page.evaluate("NEURO_TEST.db.records.at(-1)")


def pick_by_layout(labels):
    features = [label.split(": ", 1)[1] for label in labels]
    dominant = [Counter(features[parity::2]).most_common(1)[0][0] for parity in range(2)]
    positions = [i for i, pair in enumerate(features) if pair != dominant[i % 2]]
    assert len(positions) == 1
    return positions[0]


def verify_words(page):
    open_exercise(page, "words", 1)
    words = page.locator(".wordgrid span").all_text_contents()
    assert len(words) == 30
    page.locator('[data-act="hide"]').click()
    assert page.locator(".wordgrid").count() == 0
    extra = "зуркан бельтана фишуан роттама чосвер"
    submit(page, " ".join(words[:15] + [words[0], extra]))
    record = last_record(page)
    assert (record["correct"], record["total"], record["errors"], record["accuracy"]) == (15, 35, 20, 43)
    assert page.locator(".recall-review.hit span").count() == 15
    assert page.locator(".recall-review.miss span").count() == 15
    assert page.locator(".recall-review.extra span").count() == 5
    print("PASS words: 15/30 recalled and 5 intrusions produce 43% in the summary")


def verify_math(page):
    open_exercise(page, "math", 1)
    expected = page.evaluate("NEURO_TEST.data.questions[0].answer")
    submit(page, expected + 1)
    feedback = page.locator('.question-frame [role="status"]').inner_text()
    assert "Разбор ошибки" in feedback and f"ожидается: {expected}" in feedback
    page.locator('[data-act="nextq"]').click()
    submit(page, page.evaluate("NEURO_TEST.data.questions[1].answer"))
    assert page.evaluate("NEURO_TEST.run.task.correct") == 1
    print("PASS math: wrong answer feedback and subsequent correct submission")


def verify_count(page):
    open_exercise(page, "count", 1)
    page.locator('[data-act="countdone"]').click()
    before = page.evaluate("NEURO_TEST.run.task.elapsed")
    page.wait_for_timeout(200)
    assert page.evaluate("NEURO_TEST.run.task.elapsed") == before
    submit(page, 0)
    count = last_record(page)
    assert count["type"] == "count" and count["accuracy"] is None
    assert count["errors"] == 0 and count["seconds"] <= 2, count
    print(f"PASS count: immediate self-report saved in {count['seconds']} s; timer stops before entry")


def verify_digits(page):
    open_exercise(page, "digits", 201, "test")
    assert page.locator("#serialPosition").inner_text() == "1 / 4"
    page.locator('[data-act="hide"]').click()
    assert page.locator("#serialDigit").count() == 0
    assert page.evaluate("NEURO_TEST.run.task.phase") == "answer"
    assert page.evaluate("NEURO_TEST.run.task.phaseStart") < 4
    print("PASS digits: control accepts early hiding; four-second sequence was incomplete")


def verify_search(page):
    open_exercise(page, "search", 501, "test")
    for _ in range(8):
        buttons = page.locator('button[data-act^="odd:"]')
        labels = buttons.evaluate_all("(items) => items.map(item => item.getAttribute('aria-label'))")
        buttons.nth(pick_by_layout(labels)).click()
    record = last_record(page)
    assert record["type"] == "search" and record["correct"] == record["total"] == 8
    print("PASS search: 8/8 from board layout alone")


def verify_switch(page):
    open_exercise(page, "switch", 1, "test")
    for _ in range(24):
        num = int(page.locator(".question-frame .question").inner_text())
        page.locator(f'[data-act="choice:{num % 2}"]').click()
    record = last_record(page)
    assert record["type"] == "switch" and record["total"] == 24 and record["metrics"] is None
    assert len(record["review"]) == 24
    print(f"PASS switch: parity-only strategy yielded {record['correct']}/24; no per-condition times saved")


def verify_go_no_go(page):
    anchor = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
    page.clock.install(time=anchor)
    page.clock.pause_at(anchor + timedelta(seconds=2))

    def block(false_alarms):
        page.evaluate("NEURO_TEST.start(['inhibition'], 'practice', null, 1)")
        page.locator('[data-act="begin"]').dispatch_event("click")
        remaining = false_alarms
        for _ in range(32):
            page.clock.run_for(550)
            respond = page.locator('[data-act="gonow"]')
            assert respond.count() == 1
            if page.locator(".go-figure circle").count() == 1:
                respond.dispatch_event("click")
            elif remaining > 0:
                respond.dispatch_event("click")
                remaining -= 1
            else:
                page.clock.run_for(1850)
        return last_record(page)

    always_press = block(8)
    assert (always_press["correct"], always_press["total"], always_press["accuracy"]) == (24, 32, 75)
    assert always_press["metrics"]["nogo"]["correct"] == 0
    for _ in range(2):
        with_false_alarms = block(3)
        assert (with_false_alarms["correct"], with_false_alarms["accuracy"]) == (29, 91)
        assert with_false_alarms["metrics"]["nogo"]["correct"] == 5
    page.evaluate("NEURO_TEST.start(['inhibition'], 'practice')")
    new_level = page.evaluate("NEURO_TEST.run.queue[0].level")
    assert new_level > 1
    page.clock.resume()
    print(f"PASS Go/No-go: always press 75%; two blocks with 3/8 false alarms advance to level {new_level}")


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

        verify_words(page)
        verify_math(page)
        verify_count(page)
        verify_digits(page)
        verify_search(page)
        verify_switch(page)
        verify_go_no_go(page)

        page.reload()
        page.wait_for_function("Boolean(window.NEURO_TEST)")
        records = page.evaluate("NEURO_TEST.db.records")
        assert any(record["type"] == "count" and record["accuracy"] is None for record in records)
        assert sum(
            record["type"] == "inhibition" and record.get("metrics", {}).get("nogo", {}).get("correct") == 5
            for record in records
        ) == 2
        assert not errors, errors
        print("PASS: records survive reload without page errors")
        browser.close()


if __name__ == "__main__":
    main()
