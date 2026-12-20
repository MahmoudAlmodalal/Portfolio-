"""Real simulated touch gestures browse a preview without removing other controls."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()


async def touch_line(cdp, x0, y0, x1, y1):
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, 7):
        x, y = x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True,
                                        is_mobile=True, reduced_motion="reduce")
        await ctx.route("https://**/*", lambda route: route.abort())
        page = await ctx.new_page()
        cdp = await ctx.new_cdp_session(page)
        await page.goto(HOME + "#case-2wash")
        trigger = page.get_by_role("link", name="View 2Wash previews")
        await trigger.press("Enter")
        dialog = page.get_by_role("dialog", name="2Wash")
        await expect(dialog.get_by_text("Swipe the image to browse")).to_be_visible()
        counter = dialog.locator("#lightbox-counter")
        frame = dialog.locator(".lightbox-media-container")
        image = dialog.locator("#lightbox-img")
        await expect(counter).to_have_text("1 / 2")
        await expect(image).to_be_visible()
        await expect(frame).to_have_css("touch-action", "pan-y pinch-zoom")
        await expect(frame).to_be_in_viewport()
        box = await frame.bounding_box()
        x = round(box["x"] + box["width"] / 2)
        y = round(box["y"] + box["height"] / 2)
        await touch_line(cdp, x, y - 35, x + 12, y + 45)
        await expect(counter).to_have_text("1 / 2")
        box = await frame.bounding_box()
        y = round(max(box["y"], 80) + min(box["height"], 120) / 2)
        await touch_line(cdp, x + 75, y, x - 75, y)
        await expect(counter).to_have_text("2 / 2")
        await expect(image).to_be_visible()
        await expect(dialog.locator("#lightbox-view-label")).to_contain_text("Partner workflow illustration")
        await dialog.screenshot(path=out / "touch-preview-390.png", animations="disabled")
        box = await frame.bounding_box()
        y = round(max(box["y"], 80) + min(box["height"], 120) / 2)
        await touch_line(cdp, x - 75, y, x + 75, y)
        await expect(counter).to_have_text("1 / 2")
        await dialog.get_by_role("button", name="Next preview").press("Enter")
        await expect(counter).to_have_text("2 / 2")
        await page.keyboard.press("Escape")
        await expect(trigger).to_be_focused()
        await ctx.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
