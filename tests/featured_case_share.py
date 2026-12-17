"""A delayed clipboard rejection must not steal focus from a featured case visitor."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 850},
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.add_init_script("""(() => {
                    window.copyAttempts = [];
                    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
                        writeText(value) {
                            return new Promise((resolve, reject) => window.copyAttempts.push({value, resolve, reject}));
                        }
                    } });
                })()""")
                start = URL + "?ref=sample#case-2wash"
                target = URL + "#case-2wash"
                await page.goto(start)
                card = page.locator("#case-2wash")
                actions = card.locator(".case-actions")
                copy = actions.get_by_role("button", name="Copy case link")
                arabic = actions.get_by_role("link", name="المثال بالعربي")
                feedback = actions.locator(".case-share-feedback")
                field = actions.get_by_role("textbox", name="Copy this case link")
                await copy.focus()
                await page.keyboard.press("Enter")
                await page.wait_for_function("window.copyAttempts.length === 1")
                await page.keyboard.press("Tab")
                await expect(arabic).to_be_focused()
                await page.evaluate("window.copyAttempts[0].reject(new Error('denied'))")
                await expect(field).to_have_value(target)
                await expect(arabic).to_be_focused()
                await expect(feedback).to_have_text("Automatic copy is unavailable. Copy the link from the field.")
                await expect(page).to_have_url(start)
                if engine.name == "chromium":
                    await actions.screenshot(path=output / f"featured-case-copy-fallback-{width}.png", animations="disabled")
                await copy.focus()
                await page.keyboard.press("Enter")
                await page.wait_for_function("window.copyAttempts.length === 2")
                await page.evaluate("window.copyAttempts[1].reject(new Error('denied'))")
                await expect(field).to_be_focused()
                await expect(field).to_have_value(target)
                assert await field.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
                await expect(feedback).to_have_text("Copy the selected link manually.")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px: manual copy respects moved focus and omits the tracking query")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
