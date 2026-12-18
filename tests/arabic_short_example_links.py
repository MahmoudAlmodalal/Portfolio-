"""Copy only the selected mini-case URL, with an exact manual fallback."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CASES = ("example-noor-ar", "example-property-ar", "example-library-ar")


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "?unrelated=example#short-examples-ar")
            for case_id in CASES:
                case = page.locator("#" + case_id)
                await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                    {configurable: true, value: {writeText: async value => { window.copiedShortExample = value; }}})""")
                button = case.get_by_role("button", name="انسخ رابط المثال")
                await button.scroll_into_view_if_needed()
                assert await button.evaluate("el => el.getBoundingClientRect().height >= 44")
                await button.press("Enter")
                await expect(case.get_by_role("status")).to_have_text("تم نسخ رابط المثال.")
                exact = URL + "#" + case_id
                assert await page.evaluate("window.copiedShortExample") == exact
                if engine.name == "chromium" and case_id == "example-library-ar":
                    await button.locator("..").screenshot(path=output / "arabic-short-library-share-390.png",
                                                          animations="disabled")
                await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                    {configurable: true, value: {writeText: async () => { throw Error('clipboard unavailable'); }}})""")
                await button.press("Enter")
                field = case.get_by_role("textbox", name="رابط المثال للنسخ")
                await expect(field).to_have_value(exact)
                await expect(field).to_be_focused()
                assert await field.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                assert len(page.context.pages) == 1
            await page.close()
            fallback = await browser.new_page(viewport={"width": 390, "height": 844}, java_script_enabled=False)
            await fallback.route("https://**/*", lambda route: route.abort())
            await fallback.goto(URL + "#example-library-ar")
            story = fallback.locator("#example-library-ar")
            await expect(story.get_by_role("heading")).to_be_in_viewport()
            await expect(story.get_by_role("button", name="انسخ رابط المثال")).to_have_count(0)
            await expect(story.get_by_role("link", name="ارجع للأمثلة القصيرة")).to_be_visible()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
