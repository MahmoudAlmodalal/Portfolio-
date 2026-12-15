"""Start a new local enquiry only after confirming the current draft can clear."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
MANUAL = "مرحبا محمود، خلّينا نبدأ بترتيب الفواتير لفريق صغير."


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 320, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#example-doc-sorter-ar")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                await page.get_by_role("article", name="Doc-sorter", exact=True).get_by_role(
                    "link", name="بدي مشروع مشابه").press("Enter")
                audience = page.get_by_label("مين رح يستخدمه؟")
                need = page.get_by_label("شو المهمة اللي بدك تسهّلها؟")
                await audience.fill("فريق المواعيد")
                await need.fill("تنظيم الطلبات")
                await page.locator("#brief-extra").fill("مراجعة تجريبية")
                submit = page.get_by_role("button", name="جهّز مسودة الرسالة")
                await submit.press("Enter")
                draft = page.locator("#brief-draft")
                await expect(draft).to_have_value(re.compile("Doc-sorter"))
                await draft.fill(MANUAL)
                reset = page.get_by_role("button", name="ابدأ مسودة جديدة", exact=True)
                await expect(reset).to_have_accessible_description("ما بتنمسح المسودة الحالية إلا إذا أكّدت.")
                await expect(page.locator("#brief-restart-note")).to_be_visible()
                layout = await reset.evaluate("""el => {
                    const panel = el.closest('.brief-preview');
                    const actions = panel.querySelector('.brief-draft-actions').getBoundingClientRect();
                    const restart = el.getBoundingClientRect();
                    return {gap: restart.top - actions.bottom, height: restart.height};
                }""")
                assert layout["gap"] >= 12 and layout["height"] >= 43.99, layout
                if engine.name == "chromium" and width == 390:
                    await page.locator(".brief-restart").screenshot(
                        path=output / "arabic-draft-new-draft-warning-390.png", animations="disabled")
                await reset.press("Enter")
                panel = page.get_by_role("group", name="تمسح المسودة الحالية؟")
                cancel = panel.get_by_role("button", name="خلّي المسودة", exact=True)
                accept = panel.get_by_role("button", name="امسح وابدأ من جديد", exact=True)
                await expect(cancel).to_be_focused()
                await expect(draft).to_have_value(MANUAL)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await panel.screenshot(path=output / "arabic-draft-restart-390.png", animations="disabled")
                await cancel.press("Enter")
                await expect(panel).to_be_hidden()
                await expect(reset).to_be_focused()
                await expect(draft).to_have_value(MANUAL)
                await expect(audience).to_have_value("فريق المواعيد")
                await reset.press("Enter")
                await page.keyboard.press("Tab")
                await expect(accept).to_be_focused()
                await accept.press("Enter")
                await expect(page.locator("#brief-preview")).to_be_hidden()
                await expect(page.locator("#brief-example")).to_be_hidden()
                await expect(audience).to_be_focused()
                for field in (draft, audience, need, page.locator("#brief-extra")):
                    await expect(field).to_have_value("")
                await expect(page.locator("#brief-email")).to_have_attribute("href", "mailto:ghg17273@gmail.com")
                await expect(page.locator("#brief-reset-status")).to_contain_text("انمسحت المسودة من هالصفحة")
                await audience.fill("فريق جديد")
                await need.fill("ترتيب الملفات")
                await submit.press("Enter")
                await expect(draft).to_be_focused()
                assert "Doc-sorter" not in await draft.input_value()
                await expect(page).to_have_url(URL + "#contact")
                await page.close()
                print(f"{engine.name} {width}px: restart requires confirmation and preserves draft on cancel")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
