"""Verify the Arabic handover checklist opens by keyboard with and without scripts."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#process-ar"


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
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                faq = page.locator("#handover-ar")
                title = faq.locator("summary")
                checklist = faq.get_by_role("list")
                await expect(title).to_have_text("كيف بنجرّب الموقع وبنستلمه؟")
                await expect(checklist).to_be_hidden()
                await title.focus()
                await page.keyboard.press("Enter")
                await expect(faq).to_have_attribute("open", "")
                rows = checklist.get_by_role("listitem")
                await expect(rows).to_have_count(3)
                for i, step in enumerate(("طلب حجز تجريبي", "الموعد الجديد", "حسابات الإدارة")):
                    await expect(rows.nth(i)).to_contain_text(step)
                assert (await title.bounding_box())["height"] >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scale == 100:
                    await faq.screenshot(path=output / f"arabic-handover-checklist-{width}.png", animations="disabled")
                await expect(title).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(checklist).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: three handover checks, native disclosure")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
