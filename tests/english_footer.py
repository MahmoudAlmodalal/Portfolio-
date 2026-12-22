"""English navigation uses Services consistently and remains reachable without JS."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
AR = (ROOT / "ar.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 780},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                entry = HOME + "#references"
                await page.goto(entry)
                if width == 1440:
                    primary = page.get_by_role("navigation", name="Primary navigation")
                    service = primary.get_by_role("link", name="Services", exact=True)
                    await expect(service).to_have_attribute("href", "#skills")
                    await service.focus()
                    await expect(service).to_be_focused()
                    if engine.name == "chromium":
                        await primary.screenshot(path=output / "english-header-services-1440.png",
                                                 animations="disabled")
                    await service.press("Enter")
                    await expect(page).to_have_url(HOME + "#skills")
                    await expect(page.locator("#services-title")).to_be_in_viewport()
                    await page.goto(entry)
                footer = page.get_by_role("contentinfo")
                nav = footer.get_by_role("navigation", name="Footer navigation")
                destinations = (
                    ("Explore projects", HOME + "#projects", "#projects h2"),
                    ("Services", HOME + "#skills", "#services-title"),
                    ("How projects work", HOME + "#process", "#process-title"),
                    ("Discuss a project", HOME + "#contact", ".contact-title"),
                    ("أمثلة الأعمال بالعربي", AR + "#samples", "#samples-heading"),
                    ("Back to top", HOME + "#hero-title", "#hero-title"),
                )
                for label, url, title in destinations:
                    link = nav.get_by_role("link", name=label, exact=True)
                    await link.focus()
                    await expect(link).to_be_focused()
                    assert await link.evaluate("""a => {
                        const b = a.getBoundingClientRect();
                        return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                    }""")
                    if label == "أمثلة الأعمال بالعربي":
                        await expect(link).to_have_attribute("hreflang", "ar")
                    if label == "How projects work" and engine.name == "chromium":
                        await footer.screenshot(path=output / f"english-footer-routes-{width}.png",
                                                    animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(url)
                    await expect(page.locator(title)).to_be_in_viewport()
                    if label == "How projects work":
                        await expect(page.locator("#process")).to_be_focused()
                    await page.go_back()
                    await expect(page).to_have_url(entry)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px no scripts: six native footer routes and keyboard focus")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
