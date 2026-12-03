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
        metadata = await browser.new_page()
        await metadata.goto(URL)
        canonical = "https://mahmoud-almoudalal.me/"
        await expect(metadata.locator('link[rel="canonical"]')).to_have_attribute("href", canonical)
        await expect(metadata.locator('meta[property="og:url"]')).to_have_attribute("content", canonical)
        await expect(metadata.locator('meta[property="og:image"]')).to_have_attribute("content", canonical + "images/portfolio-share.jpg")
        await expect(metadata.locator('meta[property="og:image:alt"]')).to_have_attribute("content", "Portrait of Mahmoud Almodalal beside the words Products built for production.")
        await expect(metadata.locator('meta[name="twitter:card"]')).to_have_attribute("content", "summary_large_image")
        dimensions = await metadata.evaluate("""async () => {
            const imagePath = new URL(document.querySelector('meta[property="og:image"]').content).pathname;
            const img = new Image();
            img.src = new URL(imagePath.slice(1), location.href);
            await img.decode();
            return [img.naturalWidth, img.naturalHeight];
        }""")
        assert dimensions == [1200, 630], dimensions
        await metadata.close()
        print("Share metadata and 1200×630 preview image passed")
        for width in (320, 390, 768, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(URL)
            hero_heading = page.get_by_role("heading", level=1)
            await expect(hero_heading).to_be_visible()
            await expect(hero_heading).to_have_accessible_name("Products built to work in production.")
            await expect(page.locator(".hero-art img")).to_be_visible()
            await expect(page.locator(".hero-art img")).to_have_attribute("fetchpriority", "high")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
            await expect(page.locator(".service-card")).to_have_count(3)
            await expect(page.locator(".process-steps li")).to_have_count(3)
            await expect(page.locator("#prototype-switcher, #architecture-canvas, [data-arch-trigger]")).to_have_count(0)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            products_cta = page.get_by_role("link", name="Explore the products")
            project_cta = page.get_by_role("link", name="Discuss a project")
            for cta in (products_cta, project_cta):
                await expect(cta).to_be_in_viewport(ratio=1)
                assert (await cta.bounding_box())["height"] >= 44
            await project_cta.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#contact")
            email_link = page.locator(".contact-primary-email")
            await expect(email_link).to_be_in_viewport(ratio=1)
            assert await email_link.evaluate("""link => {
                const rect = link.getBoundingClientRect();
                return link.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2));
            }""")
            await expect(email_link).to_have_attribute("href", "mailto:ghg17273@gmail.com?subject=Product%20enquiry")
            if width <= 800:
                await expect(page.locator("#mobile-dock").get_by_role("link", name="Contact")).to_have_attribute(
                    "aria-current", "location"
                )
            await page.go_back()
            await expect(page).to_have_url(URL)
            await products_cta.click()
            await expect(page).to_have_url(URL + "#projects")
            if width <= 800:
                contact = page.locator("#mobile-dock").get_by_role("link", name="Contact")
                await contact.click()
            else:
                contact = page.locator("#site-nav").get_by_role("link", name="Let’s talk")
                await contact.click()
                await expect(page).to_have_url(URL + "#contact")
            await expect(email_link).to_be_in_viewport()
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
            thumbnail = preview.locator("img")
            await expect(thumbnail).to_have_attribute("loading", "lazy")
            await preview.focus()
            await thumbnail.evaluate("img => img.decode()")
            await page.keyboard.press("Enter")
            await expect(page.get_by_role("dialog", name="2Wash")).to_be_visible()
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "images/live/2wash.webp")
            await expect(page.get_by_role("button", name="Close visual preview")).to_be_focused()
            await page.keyboard.press("Shift+Tab")
            await expect(page.get_by_role("link", name="Visit project website")).to_be_focused()
            await page.keyboard.press("ArrowRight")
            await expect(page.locator("#lightbox-counter")).to_have_text("2 / 2")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "images/live/2wash-partner-dashboard.webp")
            await page.keyboard.press("Escape")
            await expect(preview).to_be_focused()
            await expect(page.get_by_role("dialog")).to_have_count(0)
            edu_card = page.locator(".featured-project").filter(has=page.get_by_role("heading", name="EduTracker", exact=True))
            await expect(edu_card.get_by_text("Co-founder and backend developer")).to_be_visible()
            await expect(edu_card.get_by_text("Keep taking attendance when the connection drops")).to_be_visible()
            noor_card = page.locator(".featured-project").filter(has=page.get_by_role("heading", name="Noor Al-Huda", exact=True))
            await expect(noor_card.locator(".project-facts dt")).to_have_text(["1. Record", "2. Sync", "3. Review"])
            await expect(noor_card.get_by_role("link", name="Open sign-in page")).to_have_attribute(
                "href", "https://nooralhodaa.vercel.app/login"
            )
            await noor_card.get_by_role("link", name="View Noor Al-Huda sign-in screenshot").click()
            noor_dialog = page.get_by_role("dialog", name="Noor Al-Huda")
            await expect(noor_dialog.locator("#lightbox-view-label")).to_have_text("Sign-in screen")
            await expect(noor_dialog.get_by_role("img", name="Noor Al-Huda login page, captured from the live website")).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.keyboard.press("Escape")
            assert not errors, errors
            print(f"{width}px: contact, categories, case studies, gallery, keyboard, and layout passed")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
