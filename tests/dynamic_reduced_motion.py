"""Pause decorative card movement as the visitor changes their motion preference."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-2wash"
FRAME = "#case-2wash .project-card-img"


async def inline_tilt(page, enabled):
    await page.wait_for_function(
        """([selector, enabled]) => {
            const frame = document.querySelector(selector);
            return frame && (enabled ? frame.style.transform.includes('rotateX') : frame.style.transform === '');
        }""",
        arg=[FRAME, enabled],
    )


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="no-preference")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            frame = page.locator(FRAME)
            await frame.hover(position={"x": 45, "y": 60})
            fine = await page.evaluate("matchMedia('(pointer: fine)').matches")
            await inline_tilt(page, fine)
            await page.emulate_media(reduced_motion="reduce")
            await page.wait_for_function("matchMedia('(prefers-reduced-motion: reduce)').matches")
            await inline_tilt(page, False)
            await frame.hover(position={"x": 65, "y": 70})
            await inline_tilt(page, False)
            await expect(frame).to_have_css("transform", "none")
            await frame.press("Enter")
            dialog = page.get_by_role("dialog", name="2Wash")
            close = dialog.get_by_role("button", name="Close visual preview")
            await expect(close).to_be_focused()
            photo = dialog.locator("#lightbox-img")
            await expect(photo).to_be_visible()
            await photo.evaluate("img => img.decode()")
            if engine.name == "chromium":
                await dialog.screenshot(path=output / "reduced-motion-keyboard-preview.png", animations="disabled")
            await page.keyboard.press("Escape")
            await expect(frame).to_be_focused()
            await page.emulate_media(reduced_motion="no-preference")
            await page.wait_for_function("matchMedia('(prefers-reduced-motion: no-preference)').matches")
            await frame.hover(position={"x": 85, "y": 80})
            await inline_tilt(page, fine)
            await page.set_viewport_size({"width": 390, "height": 844})
            await frame.hover(position={"x": 35, "y": 45})
            await inline_tilt(page, False)
            print(f"{engine.name}: live preference stops tilt, keyboard preview still opens; mobile remains still")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
