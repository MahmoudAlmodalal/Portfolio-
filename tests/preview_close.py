"""Keep the preview's close button reachable after scrolling long captions/actions."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-2wash"
BOTTOM = """panel => {
    panel.scrollTo({top: panel.scrollHeight, behavior: 'instant'});
    return panel.scrollTop;
}"""
HIT = """button => {
    const box = button.getBoundingClientRect();
    const hit = document.elementFromPoint(box.x + box.width/2, box.y + box.height/2);
    return button.contains(hit);
}"""


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for name, engine in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await engine.launch()
            for width, height in ((390, 600), (667, 390)):
                page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                await page.add_style_tag(content="html { font-size: 200% !important; }")
                trigger = page.get_by_role("link", name="View 2Wash previews")
                await trigger.press("Enter")
                dialog = page.get_by_role("dialog", name="2Wash")
                panel = dialog.locator(".lightbox-panel")
                close = dialog.get_by_role("button", name="Close visual preview")
                await expect(close).to_be_focused()
                await expect(dialog.locator("#lightbox-img")).to_be_visible()
                await dialog.locator("#lightbox-img").evaluate("img => img.decode()")
                # Match the old rule only above 530px, where the header previously scrolled away.
                if name == "chromium" and height == 600:
                    old = await page.add_style_tag(content=".lightbox-header { position: static; z-index: auto; }")
                    before = await panel.evaluate(BOTTOM)
                    assert before >= 44, before
                    assert not await close.evaluate(HIT)
                    await page.screenshot(path=output / "preview-close-before-390.png", animations="disabled")
                    await old.evaluate("style => style.remove()")

                offset = await panel.evaluate(BOTTOM)
                assert offset >= 44, (name, width, height, offset)
                assert await close.evaluate(HIT), (name, width, height, await close.bounding_box())
                assert await panel.evaluate("panel => panel.scrollWidth <= panel.clientWidth + 1")
                if name == "chromium" and height == 600:
                    await page.screenshot(path=output / "preview-close-after-390.png", animations="disabled")
                # A click without Playwright auto-scrolling proves the control really remains on screen.
                bounds = await close.bounding_box()
                await page.mouse.click(bounds["x"] + bounds["width"]/2, bounds["y"] + bounds["height"]/2)
                await expect(dialog).to_be_hidden()
                await expect(trigger).to_be_focused()
                print(f"{name} {width}x{height}: after scrolling {offset:.0f}px at 200% text, close is hittable and restores focus")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
