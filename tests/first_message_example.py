"""A visitor can read a sample without starting or replacing their email."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "index.html").as_uri() + "#contact")
                contact = page.locator("#contact")
                example = contact.locator(".contact-message-example")
                summary = example.locator("summary")
                draft = contact.get_by_role("link", name="Start a project email")
                note = contact.locator("#contact-first-message-note")
                await expect(note).to_be_visible()
                await expect(note.locator("strong")).to_have_text(["Before you share:", "Leave out"])
                cards = await note.locator("p").evaluate_all("""items => items.map(el => ({
                    ...el.getBoundingClientRect().toJSON(), fits: el.scrollWidth <= el.clientWidth + 1,
                }))""")
                assert len(cards) == 2 and all(c["left"] >= 0 and c["right"] <= width + 1 and c["fits"]
                                               for c in cards), (engine.name, width, cards)
                if width <= 390:
                    assert cards[0]["bottom"] <= cards[1]["top"], (engine.name, width, cards)
                await expect(draft).to_have_accessible_description(re.compile("Hide customer names and numbers"))
                assert await note.evaluate("(note, draft) => Boolean(note.compareDocumentPosition(draft) & Node.DOCUMENT_POSITION_FOLLOWING)", await draft.element_handle())
                if engine.name == "chromium" and width == 390:
                    await contact.locator(".contact-email-start").screenshot(
                        path=output / "english-contact-safe-sharing-390.png", animations="disabled")
                original = await draft.get_attribute("href")
                assert original.startswith("mailto:")
                await expect(example.locator("blockquote")).to_be_hidden()
                await summary.scroll_into_view_if_needed()
                assert await summary.evaluate("el => el.offsetHeight") >= 44
                await summary.press("Enter")
                await expect(summary).to_be_focused()
                await expect(example).to_have_attribute("open", "")
                await expect(example.get_by_text("Example only. Write it in your own words.")).to_be_visible()
                await expect(example.locator("blockquote")).to_contain_text("pick a class and request a time online")
                await expect(draft).to_have_attribute("href", original)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (320, 1440):
                    await example.screenshot(path=output / f"first-client-message-{width}.png", animations="disabled")
                success = example.locator(".contact-example-check")
                await expect(success).to_contain_text("Request received")
                await expect(success.locator("dt")).to_have_text(['Customer', 'Staff'])
                await expect(success.locator("dd")).to_have_text(['Sees “Request received.”', 'See the same request waiting for confirmation.'])
                assert await success.locator("dl > div").evaluate_all(
                    "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)")
                assert await success.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await success.screenshot(path=output / "first-message-check-en-390.png", animations="disabled")
                scope_hint = example.get_by_text("What can wait?", exact=True).locator("..")
                await expect(scope_hint).to_contain_text("Add online payments later if needed.")
                assert await scope_hint.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                scope = example.get_by_role("link", name="See what to include in the first version")
                await expect(scope).to_have_attribute("href", "#estimate-question")
                assert (await scope.bounding_box())["height"] >= 44
                # Keep the arrow beside the last word when the link wraps.
                assert await scope.evaluate("""el => {
                    const text = el.firstChild;
                    const last = document.createRange();
                    last.setStart(text, text.length - 1);
                    last.setEnd(text, text.length);
                    const word = last.getBoundingClientRect();
                    const arrow = el.querySelector('span').getBoundingClientRect();
                    return Math.abs(word.top - arrow.top) < 3 &&
                        Math.min(Math.abs(word.right - arrow.left), Math.abs(word.left - arrow.right)) < 24;
                }""")
                if engine.name == "chromium" and width == 390:
                    await example.screenshot(path=output / "contact-scope-shortcut-en-390.png", animations="disabled")
                await scope.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#estimate-question")
                estimate = page.locator("#estimate-question")
                await expect(estimate).to_be_focused()
                choices = page.locator("#estimate-en .estimate-choices")
                if not scripts:
                    await expect(choices).to_be_hidden()
                    await estimate.press("Enter")
                await expect(choices).to_be_visible()
                if scripts and engine.name == "chromium" and width == 390:
                    await choices.screenshot(path=output / "contact-scope-open-en-390.png",
                                             animations="disabled")
                await page.go_back()
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#contact")
                await expect(draft).to_have_attribute("href", original)
                await summary.press("Enter")
                await expect(example.locator("blockquote")).to_be_hidden()
                timing = contact.locator("#contact-timing-en")
                await expect(timing).to_contain_text("fixed or flexible")
                await expect(timing.locator(".contact-timing-sample")).to_have_text(
                    "“Before enrolment opens” is fixed. “Sometime next month” is flexible.")
                assert await timing.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await timing.screenshot(path=output / "contact-timing-en-390.png", animations="disabled")
                if scripts:
                    await page.goto((ROOT / "ar.html").as_uri() + "#contact")
                    arabic_example = page.locator(".contact-example-ar details")
                    success = arabic_example.locator(".contact-example-check")
                    await expect(success).to_be_hidden()
                    await arabic_example.locator("summary").press("Enter")
                    await expect(success).to_contain_text("طلب صيانة وهمي")
                    await expect(success).to_contain_text("جاهز للاستلام")
                    await expect(success.locator("dt")).to_have_text(['الموظف', 'الزبون'])
                    await expect(success.locator("dd")).to_have_text(['بيحدّث الحالة إلى «جاهز للاستلام».', 'بيشوف نفس الحالة بدون ما يتصل.'])
                    assert await success.locator("dl > div").evaluate_all(
                        "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)")
                    assert await success.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await success.screenshot(path=output / "first-message-check-ar-390.png", animations="disabled")
                    field = page.locator("#brief-extra")
                    arabic_hint = page.locator("#brief-timing-ar")
                    await expect(arabic_hint).to_have_text("لو ذكرت موعد، احكي إذا ثابت أو ممكن يتغيّر.")
                    await expect(field).to_have_accessible_description(re.compile("إذا ثابت أو ممكن يتغيّر"))
                    await expect(field).to_have_accessible_description(re.compile("قبل ما يفتح التسجيل"))
                    await expect(page.locator("#brief-timing-example-ar")).to_contain_text("خلال الشهر الجاي")
                    assert await page.locator(".brief-timing-note").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    assert await field.evaluate("el => !el.required")
                    assert await arabic_hint.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await page.locator(".brief-timing-note").screenshot(
                            path=output / "contact-timing-ar-390.png", animations="disabled")
                for language, file, label, expected in (
                    ("en", "index.html", "What happens after I send a message?",
                     ("scope, timing and price", "doesn’t commit you to anything")),
                    ("ar", "ar.html", "شو بصير بعد ما أبعث الرسالة؟",
                     ("الشغل والمدة والسعر", "ما بتلزمك بإشي")),
                ):
                    link = (ROOT / file).as_uri() + "#contact"
                    await page.goto(link)
                    next_steps = page.locator("#contact .contact-what-next")
                    reveal = next_steps.get_by_text(label, exact=True)
                    steps = next_steps.get_by_role("list", include_hidden=True)
                    note_for_next = next_steps.locator(".contact-next-note")
                    await expect(steps).to_be_hidden()
                    await expect(note_for_next).to_be_hidden()
                    assert await reveal.evaluate("el => el.offsetHeight") >= 44
                    await reveal.press("Enter")
                    await expect(next_steps).to_have_attribute("open", "")
                    await expect(reveal).to_be_focused()
                    rows = steps.get_by_role("listitem")
                    await expect(rows).to_have_count(2)
                    if engine.name == "chromium":
                        assert await rows.evaluate_all("""items => items.every(el =>
                            getComputedStyle(el, '::marker').color === getComputedStyle(el).color
                        )""")
                    await expect(rows.nth(1)).to_contain_text(expected[0])
                    await expect(note_for_next).to_contain_text(expected[1])
                    assert await steps.evaluate("""(el) => {
                        const [first, second] = Array.from(el.children, li => li.getBoundingClientRect());
                        const note = el.nextElementSibling.getBoundingClientRect();
                        return first.bottom <= second.top && second.bottom <= note.top;
                    }""")
                    await expect(page).to_have_url(link)
                    await expect(next_steps.locator("a, button, form")).to_have_count(0)
                    assert await next_steps.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width in (390, 1440):
                        await next_steps.screenshot(path=output / f"contact-what-next-{language}-{width}.png",
                                                    animations="disabled")
                    await reveal.press("Enter")
                    await expect(steps).to_be_hidden()
                    await expect(note_for_next).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: example opens by keyboard; customer draft untouched")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
