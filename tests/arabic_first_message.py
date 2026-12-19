"""Reading the example is optional and leaves any draft text untouched."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
AR = (ROOT / "ar.html").as_uri() + "#contact"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, False), (390, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR)
                example = page.locator(".contact-example-ar")
                note = page.locator("#contact-share-note-ar")
                await expect(note).to_be_visible()
                await expect(note).to_contain_text("غطّي أسماء العملاء وأرقامهم")
                await expect(note).to_contain_text("ما تبعث كلمات مرور أو بيانات عملاء.")
                await expect(note.locator("strong")).to_have_text(["شو تبعث؟", "ما تبعث"])
                assert await note.locator("p").evaluate_all("""items => items.every(el => {
                    const rect = el.getBoundingClientRect();
                    return rect.left >= 0 && rect.right <= innerWidth + 1 &&
                        el.scrollWidth <= el.clientWidth + 1;
                })""")
                if width <= 390:
                    boxes = await note.locator("p").evaluate_all("items => items.map(el => el.getBoundingClientRect().toJSON())")
                    assert boxes[0]["bottom"] <= boxes[1]["top"], (engine.name, width, boxes)
                entry = page.locator("#brief-extra" if scripts else "#brief-fallback a")
                await expect(entry).to_have_accessible_description(re.compile("رابط عام أو وصف قصير"))
                await expect(entry).to_be_visible()
                assert await note.evaluate("(note, entry) => Boolean(note.compareDocumentPosition(entry) & Node.DOCUMENT_POSITION_FOLLOWING)", await entry.element_handle())
                if engine.name == "chromium" and width == 390:
                    await page.locator(".contact-intro-ar").screenshot(path=output / "arabic-contact-safe-sharing-390.png", animations="disabled")
                message = example.locator("blockquote")
                await expect(message).to_be_hidden()
                if scripts:
                    form = page.get_by_role("form", name="مسودة رسالة")
                    intro = form.locator(".brief-form-intro")
                    draft_note = "بتراجع المسودة وبتعدّلها قبل ما تفتحها بالبريد. الموقع ما ببعت أو بحفظ إجاباتك."
                    await expect(form).to_have_accessible_description(draft_note)
                    await expect(intro.locator(".brief-note")).to_have_text(draft_note)
                    fields = form.locator(".brief-fields")
                    await expect(fields).to_be_visible()
                    assert await intro.evaluate("""(el, fields) =>
                        Boolean(el.compareDocumentPosition(fields) & Node.DOCUMENT_POSITION_FOLLOWING) &&
                        el.getBoundingClientRect().bottom <= fields.getBoundingClientRect().top""",
                                                await fields.element_handle())
                    audience = form.get_by_role("textbox", name="مين رح يستخدمه؟", exact=True)
                    need = form.get_by_role("textbox", name="شو المهمة اللي بدك تسهّلها؟", exact=True)
                    extra = form.locator("#brief-extra")
                    await expect(audience).to_have_attribute("required", "")
                    await expect(need).to_have_attribute("required", "")
                    await expect(extra).not_to_have_attribute("required", "")
                    await expect(form.locator(".brief-required")).to_have_text(["مطلوب", "مطلوب"])
                    await expect(form.locator(".brief-extra")).to_contain_text("اختياري")
                    if engine.name == "chromium":
                        await form.screenshot(path=output / "arabic-brief-required-390.png", animations="disabled")
                        await intro.screenshot(path=output / "arabic-draft-before-fields-390.png", animations="disabled")
                    await form.get_by_role("button", name="جهّز مسودة الرسالة").press("Enter")
                    await expect(audience).to_be_focused()
                    await expect(page.locator("#brief-preview")).to_be_hidden()
                    await need.fill("تنظيم الحجوزات")
                else:
                    await expect(page.locator("#brief-fallback a")).to_have_attribute("href", re.compile("^mailto:"))
                summary = example.locator("summary")
                await summary.focus()
                await expect(summary).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(message).to_contain_text("عندي محل صيانة")
                await expect(message).to_contain_text("الموظف يحدّث الحالة")
                await expect(note).to_be_visible()
                assert (await summary.bounding_box())["height"] >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await example.screenshot(path=output / "arabic-first-message-390.png", animations="disabled")
                await page.keyboard.press("Space")
                await expect(message).to_be_hidden()
                await expect(note).to_be_visible()
                if scripts:
                    await expect(page.locator("#brief-need")).to_have_value("تنظيم الحجوزات")
                    await expect(page.locator("#brief-preview")).to_be_hidden()
                await expect(page).to_have_url(AR)
                await summary.press("Enter")
                scope_hint = example.get_by_text("شو ممكن يتأجل؟", exact=True).locator("..")
                await expect(scope_hint).to_contain_text("رسائل التذكير ممكن تنضاف بعدين")
                assert await scope_hint.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                scope = example.get_by_role("link", name="شوف شو ممكن تشمل النسخة الأولى")
                await expect(scope).to_have_attribute("href", "#estimate-question-ar")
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
                    await example.screenshot(path=output / "contact-scope-shortcut-ar-390.png", animations="disabled")
                await scope.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#estimate-question-ar")
                estimate = page.locator("#estimate-question-ar")
                await expect(estimate).to_be_focused()
                choices = page.locator("#estimate-ar .estimate-choices")
                if not scripts:
                    await expect(choices).to_be_hidden()
                    await estimate.press("Enter")
                await expect(choices).to_be_visible()
                if scripts and engine.name == "chromium" and width == 390:
                    await choices.screenshot(path=output / "contact-scope-open-ar-390.png",
                                             animations="disabled")
                await page.go_back()
                await expect(page).to_have_url(AR)
                if scripts:
                    await expect(page.locator("#brief-need")).to_have_value("تنظيم الحجوزات")
                    await expect(page.locator("#brief-preview")).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: sample is keyboard-operated; privacy note remains visible")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
