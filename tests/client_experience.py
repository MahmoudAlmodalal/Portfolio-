"""Browser checks for the public portfolio. Requires Python Playwright and Chromium."""
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = os.getenv("PORTFOLIO_URL", (ROOT / "index.html").as_uri())


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"),
            args=["--no-sandbox"],
        )
        for width in (320, 390, 768, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(URL)
            hero_heading = page.get_by_role("heading", level=1)
            await expect(hero_heading).to_be_visible()
            await expect(hero_heading).to_have_accessible_name("Products built to work in production.")
            await expect(page.locator(".hero-art img")).to_be_visible()
            await expect(page.locator(".service-card")).to_have_count(3)
            await expect(page.locator(".process-steps li")).to_have_count(3)
            await expect(page.locator("#prototype-switcher, #architecture-canvas, [data-arch-trigger]")).to_have_count(0)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            cta = page.get_by_role("link", name="See how I build")
            assert (await cta.bounding_box())["y"] < 700
            await cta.click()
            await expect(page).to_have_url(URL + "#projects")
            if width <= 800:
                contact = page.locator("#mobile-dock").get_by_role("link", name="Contact")
                await contact.click()
            else:
                contact = page.locator("#site-nav").get_by_role("link", name="Let’s talk")
                await contact.click()
                await expect(page).to_have_url(URL + "#contact")
            email_link = page.locator(".contact-primary-email")
            await expect(email_link).to_be_in_viewport()
            await expect(email_link).to_have_attribute("href", "mailto:ghg17273@gmail.com?subject=Product%20enquiry")
            await page.get_by_role("button", name="AI & automation").click()
            await expect(page.get_by_role("button", name="AI & automation")).to_have_attribute("aria-pressed", "true")
            await expect(page.locator(".featured-project:visible .project-title")).to_have_text("clientMORE")
            await page.get_by_role("button", name="All", exact=True).click()
            expanded = page.locator("#projects-toggle-btn")
            before = await page.locator(".additional-projects-grid .project-card:visible").count()
            await expanded.click()
            await expect(expanded).to_have_attribute("aria-expanded", "true")
            assert await page.locator(".additional-projects-grid .project-card:visible").count() > before
            await expanded.click()
            await expect(expanded).to_have_attribute("aria-expanded", "false")
            preview = page.get_by_role("link", name="View 2Wash screenshots")
            await preview.focus()
            await page.keyboard.press("Enter")
            await expect(page.get_by_role("dialog", name="2Wash")).to_be_visible()
            await expect(page.get_by_role("button", name="Close visual preview")).to_be_focused()
            await page.keyboard.press("Shift+Tab")
            await expect(page.get_by_role("link", name="Visit project website")).to_be_focused()
            await page.keyboard.press("ArrowRight")
            await expect(page.locator("#lightbox-counter")).to_have_text("2 / 2")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "images/live/2wash-partner-dashboard.webp")
            await page.keyboard.press("Escape")
            await expect(preview).to_be_focused()
            await expect(page.get_by_role("dialog")).to_have_count(0)
            assert not errors, errors
            print(f"{width}px: contact, categories, gallery, keyboard, and layout passed")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
