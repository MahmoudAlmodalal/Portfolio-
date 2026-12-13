"""Client contact stays in the contact section when changing language."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#contact"
AR = (ROOT / "ar.html").as_uri() + "#contact"


async def check_focus_spacing(link):
    await expect(link).to_have_css("outline-style", "solid")
    above, below = await link.evaluate("""link => {
        const box = link.getBoundingClientRect();
        const style = getComputedStyle(link);
        const focusEdge = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
        const note = document.getElementById("contact-email-note").getBoundingClientRect();
        const heading = document.getElementById("contact-brief-title").getBoundingClientRect();
        return [box.top - focusEdge - note.bottom, heading.top - box.bottom - focusEdge];
    }""")
    assert min(above, below) >= 4, f"focus ring gap above/below: {above:.1f}px / {below:.1f}px"
    return above, below


async def check_contact(browser, engine):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    for width in ((320, 390, 1440) if engine == "chromium" else (390, 1440)):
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
                if target == AR:
                    gaps = await check_focus_spacing(link)
                    print(f"{engine} {width}px scripts={scripts}: clear space around focus ring (top={gaps[0]:.1f}px, bottom={gaps[1]:.1f}px)")
                    if engine == "chromium" and width == 390 and scripts:
                        await link.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                        await page.screenshot(path=output / "contact-language-focus-spacing-390.png",
                                              animations="disabled")
                        zoom = await page.add_style_tag(content="html {font-size: 200% !important;}")
                        await check_focus_spacing(link)
                        assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                        await zoom.evaluate("style => style.remove()")
                if width == 390 and scripts:
                    filename = f"contact-switch-to-{language}-390.png" if engine == "chromium" else (
                        f"{engine}-contact-switch-to-{language}-390.png"
                    )
                    await page.screenshot(path=output / filename, animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(target)
                await expect(page.locator("html")).to_have_attribute("lang", language)
                await expect(contact.get_by_role("heading", name=heading, exact=True)).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")

            await page.go_back()
            await expect(page).to_have_url(AR)
            assert (await page.locator("#arabic-contact-email").get_attribute("href")).startswith("mailto:")
            print(f"{engine} {width}px scripts={scripts}: both contact-language links and browser Back passed")
            await page.close()


async def main():
    async with async_playwright() as p:
        for engine, browser_type in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await browser_type.launch(**({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
            await check_contact(browser, engine)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
