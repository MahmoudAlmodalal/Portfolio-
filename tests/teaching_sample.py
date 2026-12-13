"""The teaching sample points to the real Arabic outline without requiring JS."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUTLINE = "https://github.com/MahmoudAlmodalal/Ai_agents/blob/main/README.md"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "index.html").as_uri() + "#experience")
                note = page.locator("article.about-note").filter(
                    has=page.get_by_role("heading", name="Explain by doing", exact=True)
                )
                sample = note.get_by_text("beginners pick one task", exact=False)
                link = note.get_by_role("link", name="Read the workshop outline (Arabic)")
                await expect(sample).to_be_visible()
                await expect(link).to_have_attribute("hreflang", "ar")
                await expect(link).to_have_attribute("target", "_blank")
                await expect(link).to_have_attribute("href", OUTLINE)
                await link.focus()
                await expect(link).to_be_focused()
                assert await link.evaluate("el => el.offsetHeight") >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (390, 1440):
                    await note.screenshot(path=output / f"teaching-sample-{width}.png", animations="disabled")
                # Check the link without opening an external tab.
                await page.close()
                print(f"{engine.name} {width}px: readable Arabic outline label, correct destination and keyboard focus")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
