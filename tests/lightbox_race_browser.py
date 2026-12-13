"""Verify gallery navigation with out-of-order loads in real Chromium."""
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright, expect


ROOT = Path(__file__).resolve().parents[1]
URL = os.getenv("PORTFOLIO_URL", (ROOT / "index.html").as_uri())
CURRENT = "images/live/2wash-partner-dashboard.webp"


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
        )
        for width in (320, 390, 768, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 900})
            await page.add_init_script("""
              window.galleryLoads = [];
              window.Image = class {
                set src(value) {
                  window.galleryLoads.push({ value, finish: () => this.onload?.() });
                }
              };
            """)
            await page.goto(URL)
            trigger = page.get_by_role("link", name="View 2Wash screenshots")
            await trigger.focus()
            await page.keyboard.press("Enter")
            await expect(page.get_by_role("dialog", name="2Wash")).to_be_visible()
            await page.keyboard.press("ArrowRight")
            await expect(page.locator("#lightbox-counter")).to_have_text("2 / 2")
            await page.evaluate("galleryLoads[1].finish()")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", CURRENT)
            await page.evaluate("galleryLoads[0].finish()")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", CURRENT, timeout=1000)
            await page.keyboard.press("Escape")
            await expect(trigger).to_be_focused()
            print(f"{width}px: gallery race regression passed")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
