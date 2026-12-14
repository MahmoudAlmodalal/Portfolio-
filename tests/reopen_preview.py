"""A fresh preview opens at the image, regardless of a previous scroll."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()


async def open_preview(trigger, dialog):
    await trigger.press("Enter")
    close = dialog.get_by_role("button", name="Close visual preview")
    await expect(close).to_be_focused()
    image = dialog.locator("#lightbox-img")
    await expect(image).to_be_visible()
    await image.evaluate("el => el.decode()")
    await expect(image).to_be_in_viewport()
    panel = dialog.locator(".lightbox-panel")
    assert await panel.evaluate("el => el.scrollTop") <= 1
    return panel


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, height in ((390, 600), (667, 390)):
                page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(HOME + "#case-2wash")
                await page.add_style_tag(content="html { font-size: 200% !important; }")
                trigger = page.get_by_role("link", name="View 2Wash previews")
                first = page.get_by_role("dialog", name="2Wash")
                panel = await open_preview(trigger, first)
                # Move to another image, then to the action footer.
                await page.keyboard.press("ArrowRight")
                await expect(first.locator("#lightbox-counter")).to_contain_text("2 /")
                await expect(first.locator("#lightbox-img")).to_be_visible()
                offset = await panel.evaluate("""el => {
                    el.scrollTo({top: el.scrollHeight, behavior: 'instant'});
                    return el.scrollTop;
                }""")
                assert offset >= 44, (engine.name, width, offset)
                await page.keyboard.press("Escape")
                await expect(trigger).to_be_focused()
                await open_preview(trigger, first)
                await expect(first.locator("#lightbox-counter")).to_contain_text("1 /")
                await page.keyboard.press("Escape")
                await expect(trigger).to_be_focused()
                other = page.get_by_role("link", name="View EduTracker screenshot")
                second = page.get_by_role("dialog", name="EduTracker")
                await open_preview(other, second)
                await expect(second.locator("#lightbox-view-label")).to_have_text("Public home page")
                if engine.name == "chromium" and width == 390:
                    await page.screenshot(path=output / "preview-reopen-at-image-390.png", animations="disabled")
                await page.keyboard.press("Escape")
                await expect(other).to_be_focused()
                await page.close()
                print(f"{engine.name} {width}x{height}: scroll {offset:.0f}px, reopen at image, focus returns")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
