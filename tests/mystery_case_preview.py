"""Visitors can distinguish the fictional game, saved image, and contribution."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-ok-fbi"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, True), (320, False)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                card = page.get_by_role("article", name="OK FBI", exact=True)
                story = card.locator(".comparison-example")
                await expect(card.locator(".project-desc")).to_contain_text("fictional cases")
                await expect(story).to_contain_text("puts together a theory")
                await expect(story).to_contain_text("not the signed-in game")
                await expect(card.locator(".case-access-note")).to_contain_text("I helped improve and test")
                frame = card.locator(".project-card-img")
                await expect(frame).to_have_attribute("href", "https://okfbi.com/")
                await expect(card.get_by_role("link", name="View website")).to_have_attribute(
                    "href", "https://okfbi.com/")
                await frame.scroll_into_view_if_needed()
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                             arg=await frame.locator("img").element_handle())
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scripts:
                    await card.screenshot(path=output / "fictional-mystery-example-390.png",
                                          animations="disabled")
                if scripts:
                    await frame.press("Enter")
                    modal = page.get_by_role("dialog", name="OK FBI")
                    await expect(modal).to_contain_text("It does not show the signed-in game.")
                    await page.keyboard.press("Escape")
                    await expect(frame).to_be_focused()
                assert page.url == URL
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
