"""Tell clients a saved image apart from a sketch or a live site."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = (ROOT / "ar.html").as_uri()
CASES = (
    ("شوف مثال EduTracker", "example-edutracker-ar", "EduTracker", "مش من سجلّ الطلاب"),
    ("شوف مثال الحجز", "example-booking-ar", "2Wash", "لقطة محفوظة"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for label, fragment, name, caption in CASES:
                    await page.goto(BASE)
                    if scale == 200:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    guide = page.locator(".sample-preview-guide")
                    summary = guide.get_by_text("شو بتورجي الصور؟", exact=True)
                    await expect(guide).not_to_have_attribute("open", "")
                    await summary.focus()
                    await expect(summary).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(guide).to_have_attribute("open", "")
                    await expect(guide.locator("dt")).to_have_text(["لقطة محفوظة", "رسم توضيحي"])
                    await expect(guide).to_contain_text("مش شاشة شغّالة أو سجلّ عملاء")
                    for control in await guide.get_by_role("link").all():
                        b = await control.bounding_box()
                        assert b and b["height"] >= 44 and b["x"] >= 0 and b["x"] + b["width"] <= width + 1
                    if engine.name == "chromium" and width == 390 and name == "EduTracker":
                        await guide.screenshot(path=output / "arabic-gallery-preview-guide-390.png", animations="disabled")
                    link = guide.get_by_role("link", name=label, exact=True)
                    await link.focus()
                    await expect(link).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(BASE + "#" + fragment)
                    card = page.get_by_role("article", name=name, exact=True)
                    await expect(card).to_have_attribute("id", fragment)
                    await expect(card).to_be_in_viewport()
                    await expect(card.locator("figcaption")).to_contain_text(caption)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px text {scale}% scripts={scripts}: both local examples")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
