"""Client contact stays in the contact section when changing language."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#contact"
AR = (ROOT / "ar.html").as_uri() + "#contact"


async def check_contact(browser):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    for width in (320, 390, 1440):
        for scripts in (False, True):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(EN)

            for target, label, language, heading in (
                (AR, "تواصل بالعربي", "ar", "شو بدك يصير أسهل في مشروعك؟"),
                (EN, "Contact in English", "en", "What would make work easier?"),
            ):
                contact = page.locator("section#contact")
                link = contact.get_by_role("link", name=label, exact=True)
                await expect(link).to_have_attribute("lang", language)
                await expect(link).to_have_attribute("hreflang", language)
                assert (await link.bounding_box())["height"] >= 44
                await link.scroll_into_view_if_needed()
                await link.focus()
                await expect(link).to_be_in_viewport(ratio=1)
                if width == 390 and scripts:
                    await page.screenshot(path=output / f"contact-switch-to-{language}-390.png",
                                          animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(target)
                await expect(page.locator("html")).to_have_attribute("lang", language)
                await expect(contact.get_by_role("heading", name=heading, exact=True)).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")

            await page.go_back()
            await expect(page).to_have_url(AR)
            assert (await page.locator("#arabic-contact-email").get_attribute("href")).startswith("mailto:")
            print(f"{width}px scripts={scripts}: both contact-language links and browser Back passed")
            await page.close()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        await check_contact(browser)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
