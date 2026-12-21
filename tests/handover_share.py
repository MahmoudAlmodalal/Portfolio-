"""Share the checklist only, including when clipboard access is blocked."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("en", "index.html", "handover-question", "Copy checklist link", "Checklist link copied."),
    ("ar", "ar.html", "handover-question-ar", "انسخ رابط قائمة التسليم", "تم نسخ رابط قائمة التسليم."),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for js in (False, True):
                page = await browser.new_page(viewport={"width": 390, "height": 844},
                                              java_script_enabled=js, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for lang, filename, target, name, confirmation in CASES:
                    url = (ROOT / filename).as_uri()
                    await page.goto(url + "?sample=ignore#" + target)
                    title = page.locator("#" + target)
                    guide = title.locator("..")
                    if not js:
                        await expect(guide).not_to_have_attribute("open", "")
                        await title.press("Enter")
                    await expect(guide).to_have_attribute("open", "")
                    await expect(guide.locator(".handover-checklist li").first).to_be_visible()
                    reply = guide.locator(".handover-reply-check")
                    await expect(reply).to_be_visible()
                    for phrase in (("ردّ على الطلب التجريبي", "الرد وصل للإيميل اللي كتبه الزبون", "مش لصندوق بريد فريقك")
                                   if lang == "ar" else ("Reply to the test request", "address entered",
                                                         "not your own inbox")):
                        await expect(reply).to_contain_text(phrase)
                    await expect(reply.locator("a,button,input")).to_have_count(0)
                    assert await reply.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if not js and engine.name == "chromium":
                        await reply.screenshot(path=output / f"handover-share-recipient-reply-{lang}-390.png",
                                               animations="disabled")
                    if js and engine.name == "chromium":
                        await expect(title).to_be_in_viewport()
                        await page.screenshot(path=output / f"handover-share-recipient-{lang}-390.png",
                                              animations="disabled")
                    box = guide.locator("[data-handover-copy]")
                    direct = box.locator("[data-checklist-link]")
                    button = box.get_by_role("button", name=name)
                    field = box.get_by_role("textbox")
                    if not js:
                        await expect(direct).to_be_visible()
                        await expect(direct).to_have_attribute("href", "#" + target)
                        await expect(direct).to_have_css("min-height", "46px")
                        height = (await direct.bounding_box())["height"]
                        assert height >= 44, (engine.name, lang, js, height)
                        await expect(button).to_have_count(0)
                        continue
                    await expect(direct).to_be_hidden()
                    await expect(button).to_have_css("min-height", "46px")
                    height = (await button.bounding_box())["height"]
                    assert height >= 44, (engine.name, lang, js, height)
                    await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                        configurable: true, value: {writeText: async value => { window.checklistCopy = value; }}
                    })""")
                    await button.press("Enter")
                    await expect(box.get_by_role("status")).to_have_text(confirmation)
                    assert await page.evaluate("window.checklistCopy") == url + "#" + target
                    await expect(button).to_be_focused()
                    if engine.name == "chromium":
                        await box.screenshot(path=output / f"handover-share-{lang}-390.png", animations="disabled")
                    await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                        configurable: true, value: {writeText: async () => { throw Error('Denied'); }}
                    })""")
                    await button.press("Enter")
                    await expect(field).to_have_value(url + "#" + target)
                    await expect(field).to_be_focused()
                    assert await field.evaluate("el => el.readOnly && el.selectionStart === 0 && el.selectionEnd === el.value.length")
                    assert await box.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    assert len(page.context.pages) == 1
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
