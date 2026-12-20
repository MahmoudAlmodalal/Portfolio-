"""Contact links distinguish phone, profile tabs, and the on-site CV."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#contact"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                direct = page.get_by_role("link", name="ghg17273@gmail.com", exact=True)
                await expect(direct).to_have_attribute("href", "mailto:ghg17273@gmail.com")
                await expect(direct).to_have_accessible_description(
                    "Choose the email address to write your own message without a template.")
                assert await direct.evaluate("""el => {
                    const box = el.getBoundingClientRect();
                    return box.left >= 0 && box.right <= innerWidth + 1 && box.height >= 44;
                }""")
                draft = page.get_by_role("link", name="Start a project email")
                assert urlsplit(await draft.get_attribute("href")).query, "The guided draft remains separate."
                guided_card = page.get_by_role("group", name="Start with a few questions")
                direct_card = page.get_by_role("group", name="Write your own email")
                await expect(guided_card.get_by_role("link", name="Start a project email")).to_be_visible()
                await expect(direct_card.get_by_role("link", name="ghg17273@gmail.com", exact=True)).to_be_visible()
                # Resolve both positions in one frame, so a native fragment
                # scroll between Playwright calls cannot skew their comparison.
                one, two = await page.locator(".contact-email-choice").evaluate_all(
                    """cards => cards.map(card => card.getBoundingClientRect().toJSON())""")
                if width == 1440:
                    assert one["right"] <= two["left"], (engine.name, one, two)
                    assert abs(one["top"] - two["top"]) < 1, (engine.name, one, two)
                else:
                    assert one["bottom"] <= two["top"], (engine.name, width, one, two)
                await direct.focus()
                await expect(direct).to_be_focused()
                if engine.name == "chromium" and scale == 100:
                    await page.locator(".contact-email-start").screenshot(
                        path=output / f"contact-blank-email-{width}.png", animations="disabled")
                options = page.locator(".contact-links")
                phone = options.get_by_role("link", name="Call +972 59-774-7084")
                await expect(phone).to_have_attribute("href", "tel:+972597747084")
                for label, host in (("LinkedIn profile New tab", "www.linkedin.com"),
                                    ("GitHub profile New tab", "github.com")):
                    link = options.get_by_role("link", name=label, exact=True)
                    await expect(link).to_have_attribute("target", "_blank")
                    await expect(link).to_have_attribute("rel", "noopener noreferrer")
                    assert urlsplit(await link.get_attribute("href")).hostname == host
                cv = options.get_by_role("link", name="Read my CV Web page", exact=True)
                assert await cv.get_attribute("download") is None
                assert await cv.get_attribute("target") is None
                for link in await options.get_by_role("link").all():
                    assert await link.evaluate("""el => {
                        const box = el.getBoundingClientRect();
                        return box.left >= 0 && box.right <= innerWidth + 1 && box.height >= 44;
                    }""")
                if engine.name == "chromium" and scale == 100:
                    await options.screenshot(path=output / f"contact-destinations-{width}.png", animations="disabled")
                await cv.focus()
                await expect(cv).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url((ROOT / "professional-cv.html").as_uri())
                await expect(page.locator("h1")).to_contain_text("Mahmoud")
                await page.go_back()
                await expect(page).to_have_url(URL)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: correct labels and same-tab CV")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
