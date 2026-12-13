"""An Arabic-language visitor can open the existing LinkedIn profile without a mail app."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
DEST = "https://www.linkedin.com/in/mahmoud-almodalal-7a296a360"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, False), (390, True), (1440, False)):
                context = await browser.new_context(viewport={"width": width, "height": 844},
                                                    java_script_enabled=scripts, reduced_motion="reduce")
                await context.route("https://**/*", lambda route: route.abort())
                # Local response only, to verify the popup URL without signing in or reaching LinkedIn.
                await context.route(DEST, lambda route: route.fulfill(status=200, body="Local destination fixture"))
                page = await context.new_page()
                await page.goto((ROOT / "ar.html").as_uri() + "#contact")
                contact = page.locator("#contact")
                link = contact.get_by_role("link", name="ملفي على LinkedIn")
                await expect(link).to_have_accessible_description(
                    "بيفتح ملفي بتبويب جديد. ما بتنرسل رسالة من هون."
                )
                await expect(link).to_have_attribute("rel", "noopener noreferrer")
                await link.focus()
                await expect(link).to_be_focused()
                assert await link.evaluate("el => el.offsetHeight") >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (320, 1440):
                    await contact.locator(".contact-profile-link").screenshot(
                        path=output / f"arabic-linkedin-option-{width}.png", animations="disabled"
                    )
                async with context.expect_page() as opened:
                    await link.press("Enter")
                popup = await opened.value
                await expect(popup).to_have_url(DEST)
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#contact")
                await expect(contact.locator("#arabic-contact-email")).to_have_attribute(
                    "href", "mailto:ghg17273@gmail.com"
                )
                await context.close()
                print(f"{engine.name} {width}px scripts={scripts}: local profile-link test preserves the original contact page")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
