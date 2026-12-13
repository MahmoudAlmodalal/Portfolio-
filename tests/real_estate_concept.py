"""Visitors can find the housing concept and discuss it without confusing it for inventory."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASE = "#case-real-estate-landing-page"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + ("#projects" if scripts else CASE))
                card = page.locator(CASE)
                if scripts:
                    await page.get_by_role("searchbox", name="Find a project").fill("عقارات")
                    await expect(page.locator(".project-card:visible")).to_have_count(1)
                await expect(card.get_by_text("Concept illustration", exact=True)).to_be_visible()
                await expect(card.locator(".case-access-note")).to_contain_text("not a live search or current inventory")
                assert (await card.get_by_role("link", name="View on Mostaql").get_attribute("href")).startswith("https://mostaql.com/portfolio/3416259-")
                action = card.get_by_role("link", name="Plan a similar property page")
                await action.scroll_into_view_if_needed()
                assert await action.evaluate("el => el.offsetHeight") >= 44
                photo = card.locator("img")
                await photo.scroll_into_view_if_needed()
                await page.wait_for_function("(sel) => {const img = document.querySelector(sel); return img.complete && img.naturalWidth > 0;}", arg=CASE + " img")
                if engine.name == "chromium" and width == 390 and scripts:
                    await card.screenshot(path=output / "property-design-concept-390.png", animations="disabled")
                await action.focus()
                await page.keyboard.press("Enter")
                if scripts:
                    await expect(page.get_by_role("heading", name="What would make work easier?")).to_be_in_viewport()
                    await expect(page.locator("#contact-example-name")).to_have_text("Real Estate Landing Page")
                else:
                    await expect(page).to_have_url(URL + "#contact")
                    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: honest labels and contact route")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
