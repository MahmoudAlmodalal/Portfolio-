"""Visitors can expand or reduce the view directly from the count."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#projects"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                toggle = page.locator("#project-results-toggle")
                count = page.locator("#project-count")
                lower = page.locator("#projects-toggle-btn")
                cards = page.locator(".project-card:visible")
                await expect(toggle).to_have_accessible_name("Show all results")
                await expect(count).to_have_text("Showing 10 of 24 projects")
                await expect(cards).to_have_count(10)
                await toggle.focus()
                if engine.name == "chromium" and width == 390:
                    await page.locator(".project-filter-summary").screenshot(
                        path=output / "results-compact-controls-390.png", animations="disabled"
                    )
                await toggle.press("Enter")
                await expect(toggle).to_have_accessible_name("Show fewer results")
                await expect(toggle).to_be_focused()
                await expect(toggle).to_have_attribute("aria-expanded", "true")
                await expect(lower).to_have_attribute("aria-expanded", "true")
                await expect(count).to_have_text("Showing 24 of 24 projects")
                await expect(cards).to_have_count(24)
                if engine.name == "chromium" and width == 390:
                    await page.locator(".project-filter-summary").screenshot(
                        path=output / "results-expanded-controls-390.png", animations="disabled"
                    )
                await toggle.press("Enter")
                await expect(toggle).to_have_attribute("aria-expanded", "false")
                await expect(lower).to_have_attribute("aria-expanded", "false")
                await expect(count).to_have_text("Showing 10 of 24 projects")
                await page.get_by_role("searchbox", name="Find a project").fill("Phone Sales")
                await expect(toggle).to_be_hidden()
                await expect(count).to_have_text("Showing 1 of 1 project")
                await expect(cards).to_have_count(1)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
            plain = await browser.new_page(java_script_enabled=False)
            await plain.route("https://**/*", lambda route: route.abort())
            await plain.goto(URL)
            await expect(plain.locator("#project-results-toggle")).to_be_hidden()
            await expect(plain.locator(".project-card:visible")).to_have_count(24)
            await plain.close()
            print(f"{engine.name}: top and end controls agree, 10 -> 24 -> 10, narrow search and no-script browsing preserved")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
