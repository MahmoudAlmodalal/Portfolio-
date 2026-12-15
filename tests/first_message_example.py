"""A visitor can read a sample without starting or replacing their email."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "index.html").as_uri() + "#contact")
                contact = page.locator("#contact")
                example = contact.locator(".contact-message-example")
                summary = example.locator("summary")
                draft = contact.get_by_role("link", name="Start a project email")
                note = contact.locator("#contact-first-message-note")
                await expect(note).to_be_visible()
                await expect(draft).to_have_accessible_description(re.compile("Hide customer names and numbers"))
                assert await note.evaluate("(note, draft) => Boolean(note.compareDocumentPosition(draft) & Node.DOCUMENT_POSITION_FOLLOWING)", await draft.element_handle())
                if engine.name == "chromium" and width == 390:
                    await contact.locator(".contact-email-start").screenshot(
                        path=output / "english-contact-safe-sharing-390.png", animations="disabled")
                original = await draft.get_attribute("href")
                assert original.startswith("mailto:")
                await expect(example.locator("blockquote")).to_be_hidden()
                await summary.scroll_into_view_if_needed()
                assert await summary.evaluate("el => el.offsetHeight") >= 44
                await summary.press("Enter")
                await expect(summary).to_be_focused()
                await expect(example).to_have_attribute("open", "")
                await expect(example.get_by_text("Example only. Write it in your own words.")).to_be_visible()
                await expect(example.locator("blockquote")).to_contain_text("pick a class and request a time online")
                await expect(draft).to_have_attribute("href", original)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (320, 1440):
                    await example.screenshot(path=output / f"first-client-message-{width}.png", animations="disabled")
                await summary.press("Enter")
                await expect(example.locator("blockquote")).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: example opens by keyboard; customer draft untouched")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
