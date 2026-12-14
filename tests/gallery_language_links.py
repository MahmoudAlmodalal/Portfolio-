"""Language choices are available with the work, not only in the footer."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#projects"
AR = (ROOT / "ar.html").as_uri() + "#samples"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR)
                for section, heading, lang, label, url, dest_section in (
                    ("#samples", "#samples-heading", "en", "شوف أعمال أكثر بالإنجليزي", EN, "#projects"),
                    ("#projects", "#projects h2", "ar", "أمثلة مختارة بالعربي", AR, "#samples"),
                ):
                    await expect(page.locator(heading)).to_be_in_viewport()
                    switch = page.locator(section).get_by_role("link", name=label, exact=True)
                    await expect(switch).to_have_attribute("hreflang", lang)
                    await switch.focus()
                    await expect(switch).to_be_focused()
                    assert await switch.evaluate("""a => {
                        const b = a.getBoundingClientRect();
                        return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                    }""")
                    if engine.name == "chromium" and width == 390:
                        if lang == "en":
                            await page.locator(heading).scroll_into_view_if_needed()
                            await page.screenshot(path=output / "gallery-language-ar-390.png", animations="disabled")
                        else:
                            await page.locator(".projects-heading").screenshot(
                                path=output / "gallery-language-en-390.png", animations="disabled")
                    await switch.press("Enter")
                    await expect(page).to_have_url(url)
                    await expect(page.locator(dest_section)).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.go_back()
                await expect(page).to_have_url(EN)
                await expect(page.locator("#projects h2")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px: both native gallery shortcuts and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
