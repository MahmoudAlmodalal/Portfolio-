"""Check the first-version budgeting example and contact route in Arabic."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#process-ar")
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                card = page.locator("#estimate-ar")
                question = card.locator("summary")
                next_step = card.get_by_role("link", name="احكِ لي شو لازم يكون بالنسخة الأولى")
                await expect(next_step).to_be_hidden()
                await question.focus()
                await page.keyboard.press("Enter")
                await expect(card).to_have_attribute("open", "")
                await expect(card.locator("li").nth(0)).to_contain_text("طلب حجز")
                await expect(card.locator("li").nth(1)).to_contain_text("الدفع من الموقع")
                overflow = await page.evaluate("""() => {
                    if (document.documentElement.scrollWidth === innerWidth) return [];
                    return [...document.querySelectorAll('body *')].flatMap(el => {
                        const box = el.getBoundingClientRect();
                        return box.width && (box.left < -1 || box.right > innerWidth + 1)
                            ? [[el.tagName, el.id, String(el.className), Math.round(box.left), Math.round(box.right)]] : [];
                    }).slice(0, 12);
                }""")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth"), overflow
                if engine.name == "chromium" and width in (390, 1440):
                    await card.screenshot(path=output / f"arabic-estimate-{width}.png", animations="disabled")
                await page.keyboard.press("Tab")
                await expect(next_step).to_be_focused()
                assert (await next_step.bounding_box())["height"] >= 44
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                await expect(page.get_by_role("heading", name="شو بدك يصير أسهل في مشروعك؟")).to_be_in_viewport()
                if scripts:
                    await expect(page.locator("#brief-form")).to_be_visible()
                else:
                    await expect(page.locator("#arabic-contact-email")).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: example and contact route work")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
