"""Contact fallback reveals text without interrupting a visitor who has moved on."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#contact"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 950},
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.add_init_script("""(() => {
                    window.pendingCopies = [];
                    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
                        writeText(value) {
                            return new Promise((_, reject) => window.pendingCopies.push({value, reject}));
                        }
                    } });
                })()""")
                await page.goto(URL)
                contact = page.locator("#contact")
                for index, (button, field, next_control, status_id) in enumerate((
                    (contact.get_by_role("button", name="Copy message draft"),
                     contact.get_by_role("textbox", name="Message draft"),
                     contact.get_by_role("link", name="ghg17273@gmail.com", exact=True), "contact-draft-status"),
                    (contact.get_by_role("button", name="Copy email"),
                     contact.get_by_role("textbox", name="Email address"),
                     contact.get_by_role("link", name="See what to share about the issue"), "contact-copy-status"),
                )):
                    await button.focus()
                    await page.keyboard.press("Enter")
                    await page.wait_for_function("n => window.pendingCopies.length === n", arg=2*index+1)
                    await page.keyboard.press("Tab")
                    await expect(next_control).to_be_focused()
                    value = await page.evaluate("i => window.pendingCopies[i].value", 2*index)
                    assert ("Who will use it?" in value) if index == 0 else ("@" in value and "\n" not in value)
                    await page.evaluate("i => window.pendingCopies[i].reject(new Error('denied'))", 2*index)
                    await expect(field).to_have_value(value.replace("\r\n", "\n"))
                    await expect(next_control).to_be_focused()
                    await expect(contact.locator("#" + status_id)).to_contain_text("Automatic copy")
                    await expect(page).to_have_url(URL)
                    # Manual copy follows the controls, before separate help links.
                    assert await field.evaluate("""el => {
                        const repair = el.closest('#contact').querySelector('.contact-repair-route');
                        return Boolean(el.compareDocumentPosition(repair) & Node.DOCUMENT_POSITION_FOLLOWING);
                    }""")
                    if engine.name == "chromium" and index == (0 if width == 390 else 1):
                        # Frame both the active control and the newly revealed field.
                        # This is capture-only scrolling, not site behavior.
                        await page.locator(".contact-card-header").evaluate(
                            "el => window.scrollBy(0, el.getBoundingClientRect().top - 115)"
                        )
                        await expect(next_control).to_be_focused()
                        await expect(field).to_be_in_viewport(ratio=0.8)
                        await page.screenshot(path=output / f"contact-copy-focus-{width}.png", animations="disabled")
                    await button.focus()
                    await page.keyboard.press("Enter")
                    await page.wait_for_function("n => window.pendingCopies.length === n", arg=2*index+2)
                    await page.evaluate("i => window.pendingCopies[i].reject(new Error('denied'))", 2*index+1)
                    await expect(field).to_be_focused()
                    assert await field.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
                    await expect(page).to_have_url(URL)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px: draft and email fallbacks preserve focus and never open email")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
