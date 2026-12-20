"""The preview guide's language switch opens the same guide, not the home page."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#preview-guide-title"
AR = (ROOT / "ar.html").as_uri() + "#sample-preview-guide-title"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR)
                for url, next_url, language, label in (
                    (AR, EN, "en", "Preview guide in English"),
                    (EN, AR, "ar", "دليل المعاينة بالعربي"),
                ):
                    summary = page.locator("summary:target")
                    await expect(summary).to_be_visible()
                    await expect(summary).to_have_css("outline-style", "solid")
                    guide = summary.locator("..")
                    if not scripts:
                        await expect(guide).not_to_have_attribute("open", "")
                        await summary.press("Enter")
                    await expect(guide).to_have_attribute("open", "")
                    await expect(guide.locator("dt").first).to_be_visible()
                    switch = guide.get_by_role("link", name=label)
                    await expect(switch).to_have_attribute("hreflang", language)
                    await expect(switch).to_have_attribute("lang", language)
                    await switch.focus()
                    await expect(switch).to_be_focused()
                    box = await switch.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
                    if engine.name == "chromium" and width == 390:
                        await switch.screenshot(path=output / f"preview-guide-language-to-{language}-390.png",
                                                animations="disabled")
                    if engine.name == "chromium" and scripts:
                        await guide.screenshot(path=output / f"preview-guide-open-from-link-{language}-1440.png",
                                               animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(next_url)
                    assert len(page.context.pages) == 1
                await expect(page.locator("#sample-preview-guide-title:target")).to_be_visible()
                await page.close()
                print(f"{engine.name}: both guide languages linked at {width}px")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
