"""Check core browsing on Firefox desktop and a narrow desktop-emulated viewport."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
ARTIFACTS = ROOT / "qa-artifacts"


async def main():
    ARTIFACTS.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.firefox.launch()
        for label, width, height in (("desktop", 1440, 900), ("narrow", 390, 844)):
            page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(URL)
            await expect(page.get_by_role("heading", level=1)).to_have_accessible_name("Software for busy teams.")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.get_by_role("link", name="See selected work").click()
            await expect(page).to_have_url(URL + "#projects")
            search = page.get_by_role("searchbox", name="Find a project")
            await search.fill("2Wash")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["2Wash"])
            trigger = page.get_by_role("link", name="View 2Wash screenshots")
            await trigger.focus()
            await page.keyboard.press("Enter")
            gallery = page.get_by_role("dialog", name="2Wash")
            await expect(gallery).to_be_visible()
            assert await page.locator("#main-content").evaluate("(el) => el.inert")
            await page.keyboard.press("ArrowRight")
            image = gallery.locator("#lightbox-img")
            await expect(image).to_have_attribute("src", "images/live/2wash-partner-dashboard.webp")
            assert await image.evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
            if label == "desktop":
                await page.screenshot(path=ARTIFACTS / "firefox-desktop-gallery.png", animations="disabled")
            await page.keyboard.press("Escape")
            await expect(trigger).to_be_focused()
            assert not await page.locator("#main-content").evaluate("(el) => el.inert")
            await page.get_by_role("link", name="نبذة بالعربي").click()
            await expect(page.locator("html")).to_have_attribute("dir", "rtl")
            await expect(page.get_by_role("heading", level=1)).to_contain_text("أسهل")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if label == "narrow":
                await page.screenshot(path=ARTIFACTS / "firefox-narrow-arabic.png", animations="disabled")
            await page.get_by_role("link", name="احكِ لي عن مشروعك").click()
            await expect(page.get_by_role("link", name="ghg17273@gmail.com")).to_be_visible()
            assert not errors, errors
            print(f"Firefox {width}x{height}: project search, keyboard gallery, Arabic overview and contact passed")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
