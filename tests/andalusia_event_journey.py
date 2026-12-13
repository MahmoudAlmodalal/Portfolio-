"""A bilingual case explains two roles and labels the saved public view."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#case-andalusia"
AR = (ROOT / "ar.html").as_uri() + "#example-andalusia-ar"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(EN)
                card = page.locator("#case-andalusia")
                block = card.locator(".event-journey")
                await expect(block.get_by_role("listitem").locator("strong")).to_have_text(["Content team", "Visitor"])
                await expect(block).to_contain_text("not the editing screen")
                if engine.name == "chromium" and width == 390:
                    await block.screenshot(path=output / "andalusia-event-example-en-390.png", animations="disabled")
                await card.get_by_role("link", name="المثال بالعربي").press("Enter")
                await expect(page).to_have_url(AR)
                ar_card = page.locator("#example-andalusia-ar")
                rtl = ar_card.locator(".event-journey")
                await expect(rtl.get_by_role("listitem").locator("strong")).to_have_text(["فريق المحتوى", "الزائر"])
                await expect(rtl).to_contain_text("مش لشاشة التعديل")
                assert await rtl.evaluate("el => getComputedStyle(el).direction === 'rtl'")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await rtl.screenshot(path=output / "andalusia-event-example-ar-390.png", animations="disabled")
                await ar_card.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN)
                await expect(block).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: both roles and reciprocal language routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
