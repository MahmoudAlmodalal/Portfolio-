"""The lightbox remains distinct when the system overrides website colors."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-2wash"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for scheme, width in (("light", 390), ("dark", 1440)):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.emulate_media(forced_colors="active", color_scheme=scheme)
            await page.goto(URL)
            trigger = page.get_by_role("link", name="View 2Wash previews")
            await trigger.press("Enter")
            dialog = page.get_by_role("dialog", name="2Wash")
            panel = dialog.locator(".lightbox-panel")
            close = dialog.get_by_role("button", name="Close visual preview")
            await expect(close).to_be_focused()
            await expect(close).to_have_css("outline-width", "3px")
            await expect(panel).to_have_css("border-top-width", "2px")
            await expect(panel).to_have_css("border-top-style", "solid")
            links = dialog.get_by_role("button", name="Go to preview links")
            previous = dialog.get_by_role("button", name="Previous preview")
            await page.keyboard.press("Tab")
            await expect(links).to_be_focused()
            await expect(links).to_have_css("outline-width", "3px")
            await expect(links).to_have_css("border-top-style", "solid")
            await page.keyboard.press("Tab")
            await expect(previous).to_be_focused()
            await expect(previous).to_have_css("outline-width", "3px")
            await expect(previous).to_have_css("border-top-style", "solid")
            photo = dialog.locator("#lightbox-img")
            await expect(photo).to_be_visible()
            await asyncio.wait_for(photo.evaluate("img => img.decode()"), timeout=10)
            original = dialog.get_by_role("link", name="Open original image")
            await expect(original).to_have_css("text-decoration-line", "underline")
            await expect(dialog.get_by_role("link", name="Visit project website")).to_have_css(
                "text-decoration-line", "underline"
            )
            await original.focus()
            await expect(original).to_have_css("outline-width", "3px")
            colors = await original.evaluate("""el => {
                const style = getComputedStyle(el);
                return [style.color, style.backgroundColor, style.outlineColor];
            }""")
            assert colors[0] != colors[1], (scheme, colors)
            await page.screenshot(path=output / f"preview-system-contrast-{scheme}-{width}.png", animations="disabled")
            await page.keyboard.press("Escape")
            await expect(trigger).to_be_focused()
            print(f"Chromium emulated {scheme} forced colors: borders, link underlines and keyboard focus visible")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
