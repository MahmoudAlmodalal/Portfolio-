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
                        # Wait for a fresh layout after the deep link and text preference.
                        # WebKit may align an old fragment position once more during reflow.
                        await page.wait_for_function("""el => {
                            const box = el.getBoundingClientRect();
                            const header = document.getElementById('site-nav').getBoundingClientRect().bottom;
                            const dock = document.getElementById('mobile-dock').getBoundingClientRect();
                            const bottom = dock.height ? Math.min(innerHeight, dock.top) : innerHeight;
                            const fits = box.top >= header && box.bottom <= bottom;
                            const startsBelowHeader = box.height >= bottom - header &&
                                box.top >= header + 8 && box.top <= header + 28;
                            const hit = document.elementFromPoint(box.left + box.width / 2,
                                (Math.max(box.top, header) + Math.min(box.bottom, bottom)) / 2);
                            if ((fits || startsBelowHeader) && el.contains(hit)) return true;
                            const desired = header + Math.max(16, (bottom - header - box.height) / 2);
                            window.scrollTo({top: scrollY + box.top - desired, behavior: 'instant'});
                            return false;
                        }""", arg=await text.element_handle())
                        # The hit test above requires real visible content, not just
                        # an IntersectionObserver entry that can lag on WebKit.
                        if engine.name != "webkit":
                            await expect(text).to_be_in_viewport()
                        if engine.name == "chromium" and width == 320 and scripts:
                            await page.screenshot(path=output / "narrow-case-reading-320-200pct.png",
                                                  animations="disabled")
                        if engine.name == "chromium" and width == 390:
                            await page.screenshot(path=output / "narrow-case-reading-390.png",
                                                  animations="disabled")
                        print(engine.name, width, scale, scripts, round((await text.bounding_box())["width"]),
                              "px available to text", flush=True)
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
