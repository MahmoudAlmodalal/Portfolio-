"""Reach the project destinations even when they start below a tall preview."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-2wash"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, height, zoom in ((390, 600, 200), (667, 390, 100), (1440, 900, 100)):
                page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if zoom == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                frame = page.locator("#case-2wash .project-card-img")
                await frame.press("Enter")
                dialog = page.get_by_role("dialog", name="2Wash")
                close = dialog.get_by_role("button", name="Close visual preview")
                jump = dialog.get_by_role("button", name="Go to preview links")
                original = dialog.get_by_role("link", name="Open original image", exact=True)
                await expect(close).to_be_focused()
                await expect(original).to_be_visible()
                assert (await jump.bounding_box())["height"] >= 44
                await page.keyboard.press("Tab")
                await expect(jump).to_be_focused()
                await jump.press("Enter")
                await expect(original).to_be_focused()
                await expect(original).to_be_in_viewport()
                assert await original.evaluate("""link => {
                    const box = link.getBoundingClientRect();
                    return link.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
                }"""), (engine.name, width, height)
                await expect(close).to_be_in_viewport()
                if zoom == 200:
                    title = dialog.get_by_role("heading", name="2Wash", exact=True)
                    fragments = await title.evaluate("""el => {
                        const range = document.createRange();
                        range.selectNodeContents(el);
                        return Array.from(range.getClientRects(), box => box.top);
                    }""")
                    assert len(set(fragments)) == 1, (engine.name, width, fragments)
                assert await dialog.locator(".lightbox-panel").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await dialog.screenshot(path=output / "preview-links-jump-390.png", animations="disabled")
                await page.keyboard.press("Escape")
                await expect(dialog).to_be_hidden()
                await expect(frame).to_be_focused()
                await page.close()
                print(f"{engine.name} {width}x{height} {zoom}%: preview link focus and close restored")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
