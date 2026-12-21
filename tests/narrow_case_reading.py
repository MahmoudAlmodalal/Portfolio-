"""Preserve room for project captions and demos at 200% text on a narrow phone."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "index.html").as_uri()
CASES = (
    ("case-electricalpower-voltgrid", ".voltgrid-reading-points"),
    ("case-quick-tasks", ".quick-tasks-states"),
    ("case-bookhaven", ".bookshop-loan-choices"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale, scripts in ((320, 200, True), (320, 200, False), (390, 100, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for slug, selector in CASES:
                    await page.goto(PAGE + "#" + slug)
                    if scale == 200:
                        await page.locator("html").evaluate(
                            "el => el.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    card = page.locator("#" + slug)
                    text = card.locator(selector)
                    await expect(text).to_be_visible()
                    assert await text.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        const card = el.closest('.project-card').getBoundingClientRect();
                        return b.width >= 220 && b.left >= card.left && b.right <= card.right &&
                               el.scrollWidth <= el.clientWidth + 1 &&
                               [...el.querySelectorAll('dt, dd')].every(row =>
                                   row.scrollWidth <= row.clientWidth + 1);
                    }"""), (engine.name, width, scale, scripts, slug, await text.bounding_box())
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if slug.endswith("voltgrid"):
                        # Screenshot placement is not a user journey in this
                        # test. The per-engine assertions above verify actual
                        # rendered width, not a simulated scrolling action.
                        if engine.name == "chromium" and scripts:
                            # Resolve the case's lazy preview before placing the
                            # text, so image load cannot undo the screenshot scroll.
                            image = card.locator("img")
                            await image.scroll_into_view_if_needed()
                            await asyncio.wait_for(image.evaluate("el => el.decode()"), timeout=10)
                            await text.scroll_into_view_if_needed()
                            await expect(text).to_be_in_viewport()
                            filename = "narrow-case-reading-320-200pct.png" if width == 320 else "narrow-case-reading-390.png"
                            await page.screenshot(path=output / filename, animations="disabled")
                        print(engine.name, width, scale, scripts, round((await text.bounding_box())["width"]),
                              "px available to text", flush=True)
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
