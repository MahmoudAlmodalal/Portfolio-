"""Exercise the saved-image link on an HTTP copy of the portfolio."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "/images/live/2wash.webp"


async def check(origin):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    home = origin + "/index.html#projects"
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch(timeout=15000)
            for width, scripts in ((390, False), (320, True), (1440, True)):
                context = await browser.new_context(
                    viewport={"width": width, "height": 900},
                    java_script_enabled=scripts, reduced_motion="reduce",
                )
                context.set_default_timeout(8000)
                await context.route("https://**/*", lambda route: route.abort())
                page = await context.new_page()
                await page.goto(home, wait_until="load")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                guide = page.locator(".preview-guide")
                summary = guide.locator("summary")
                await summary.scroll_into_view_if_needed()
                await summary.focus()
                await expect(summary).to_be_focused()
                await expect(summary).to_be_in_viewport()
                await page.keyboard.press("Enter")
                await expect(guide).to_have_attribute("open", "")
                note = guide.locator(".preview-guide-original")
                link = note.get_by_role("link", name="Open the original 2Wash screenshot")
                await expect(link).to_have_accessible_description(
                    "Need to read the small print? Open the saved image at its original size. "
                    "It opens in a new tab, not on the live website."
                )
                await expect(link).to_have_attribute("href", IMAGE.lstrip("/"))
                await expect(link).to_have_attribute("target", "_blank")
                await expect(link).to_have_css("min-height", "46px")
                box = await link.bounding_box()
                geometry = (engine.name, width, scripts, box)
                assert box and box["height"] >= 44, geometry
                assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, geometry
                print(f"{engine.name} {width}px: opening saved image", flush=True)
                async with page.expect_popup(timeout=8000) as event:
                    await link.press("Enter")
                popup = await event.value
                await popup.wait_for_url(origin + IMAGE, wait_until="load", timeout=8000)
                await popup.wait_for_function(
                    "() => [...document.images].some(img => img.complete && img.naturalWidth === 1200)",
                    timeout=8000,
                )
                await popup.close()
                await expect(page).to_have_url(home)
                await expect(guide).to_have_attribute("open", "")
                if engine.name == "chromium" and width == 390:
                    await note.screenshot(path=output / "preview-guide-original-390.png", animations="disabled")
                await context.close()
                print(f"{engine.name} {width}px: exact 1200px original opens; guide remains open", flush=True)
            await browser.close()


def main():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(check(f"http://127.0.0.1:{server.server_port}"))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
