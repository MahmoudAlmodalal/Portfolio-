"""The Arabic footer keeps navigation available even without scripts."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                for label, suffix, destination in (
                    ("ارجع لبداية الصفحة", "ar.html#hero-title", "#hero-title"),
                    ("أمثلة الأعمال بالعربي", "ar.html#samples", "#samples-heading"),
                    ("معرض الأعمال الكامل بالإنجليزي", "index.html#projects", "#projects h2"),
                ):
                    page = await browser.new_page(viewport={"width": width, "height": 600},
                                                  reduced_motion="reduce", java_script_enabled=False)
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto((ROOT / "ar.html").as_uri() + "#contact")
                    footer = page.get_by_role("contentinfo")
                    nav = footer.get_by_role("navigation", name="روابط آخر الصفحة")
                    link = nav.get_by_role("link", name=label, exact=True)
                    await link.scroll_into_view_if_needed()
                    assert await link.evaluate("link => link.offsetHeight") >= 44
                    if engine.name == "chromium" and label == "ارجع لبداية الصفحة" and width in (390, 1440):
                        await footer.screenshot(path=output / f"arabic-footer-nav-{width}.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(re.compile(re.escape(suffix) + r"$"))
                    await expect(page.locator(destination)).to_be_in_viewport()
                    if suffix.startswith("ar.html"):
                        await expect(page.locator("#" + suffix.split("#")[1])).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
                print(f"{engine.name} {width}px without scripts: all three Arabic footer routes reach their headings")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
