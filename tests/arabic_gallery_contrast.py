"""The current Arabic case and the focused link retain separate indicators."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for scheme in ("light", "dark"):
            page = await browser.new_page(viewport={"width": 390, "height": 900},
                                          java_script_enabled=False, forced_colors="active",
                                          color_scheme=scheme, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#sample-chooser")
            assert await page.evaluate("matchMedia('(forced-colors: active)').matches")
            highlight = await page.evaluate("""() => {
                const probe = document.createElement('span');
                probe.style.color = 'Highlight';
                document.body.append(probe);
                const color = getComputedStyle(probe).color;
                probe.remove();
                return color;
            }""")
            chooser = page.locator("#sample-chooser")
            await expect(chooser).to_have_css("outline-style", "solid")
            await expect(chooser).to_have_css("outline-color", highlight)
            link = chooser.get_by_role("link", name="دعم العملاء")
            await link.focus()
            await expect(link).to_be_focused()
            await expect(link).to_have_css("outline-style", "double")
            await page.screenshot(path=output / f"arabic-gallery-contrast-{scheme}-390.png", animations="disabled")
            await page.keyboard.press("Enter")
            card = page.locator("#example-clientmore-ar")
            await expect(page).to_have_url(URL + "#example-clientmore-ar")
            await expect(card).to_have_css("outline-style", "solid")
            await expect(card).to_have_css("outline-color", highlight)
            another = card.get_by_role("link", name="اختَر مثال ثاني")
            await another.focus()
            await expect(another).to_have_css("outline-style", "double")
            await page.keyboard.press("Enter")
            await expect(chooser).to_be_focused()
            await expect(page).to_have_url(URL + "#sample-chooser")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.close()
            print(f"{scheme}: system focus color distinguishes chosen card and active link without scripts")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
