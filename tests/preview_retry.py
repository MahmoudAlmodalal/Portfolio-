"""A real transient HTTP failure in a gallery, followed by one deliberate retry."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import sleep
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "qa-artifacts"


class TemporaryImageHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        asset = urlsplit(self.path)
        if asset.path.startswith("/retry-repeated-"):
            if "preview_retry=" not in asset.query:
                self.send_error(503, "Initial preview unavailable")
                return
            attempts = getattr(self.server, "preview_attempts", {})
            self.server.preview_attempts = attempts
            attempts[asset.path] = attempts.get(asset.path, 0) + 1
            sleep(.35)
            if attempts[asset.path] == 1:
                self.send_error(503, "Still unavailable")
                return
            self.path = "/images/live/edutracker.webp"
        if asset.path == "/test-preview.webp":
            if "preview_retry=" not in asset.query:
                self.send_error(503, "Temporary preview failure")
                return
            self.path = "/images/live/edutracker.webp"
        return super().do_GET()


async def main():
    OUTPUT.mkdir(exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(TemporaryImageHandler, directory=str(ROOT))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(args=["--no-sandbox"])
                for width in (390, 1440):
                    page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto(f"http://127.0.0.1:{server.server_port}/")
                    trigger = page.get_by_role("link", name="View EduTracker screenshot")
                    await trigger.evaluate("(el, image) => el.dataset.images = image", f"retry-repeated-{width}.webp")
                    await trigger.press("Enter")
                    dialog = page.get_by_role("dialog", name="EduTracker")
                    retry = dialog.get_by_role("button", name="Try loading the preview again")
                    await expect(dialog.get_by_text("Preview unavailable")).to_be_visible()
                    assert (await retry.bounding_box())["height"] >= 44
                    await expect(dialog.get_by_role("link", name="Open original image")).to_have_count(0)
                    if width == 390:
                        await page.screenshot(path=OUTPUT / "preview-retry-error-390.png", animations="disabled")
                    await retry.press("Enter")
                    waiting = dialog.get_by_role("button", name="Retrying preview…")
                    await expect(waiting).to_be_focused()
                    await expect(waiting).to_have_attribute("aria-disabled", "true")
                    await expect(retry).to_be_visible()
                    await expect(retry).to_be_focused()
                    await expect(dialog.get_by_text("Preview unavailable")).to_be_visible()
                    if width == 390:
                        await page.screenshot(path=OUTPUT / "preview-retry-keeps-focus-390.png", animations="disabled")
                    await retry.press("Enter")
                    await expect(dialog.get_by_text("Preview unavailable")).to_have_count(0)
                    await expect(retry).to_have_count(0)
                    photo = dialog.locator("#lightbox-img")
                    await expect(photo).to_be_visible()
                    assert await photo.evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
                    await expect(dialog.get_by_role("link", name="Open original image")).to_be_focused()
                    if width == 390:
                        await page.screenshot(path=OUTPUT / "preview-retry-recovered-390.png", animations="disabled")
                    await page.keyboard.press("Escape")
                    await expect(trigger).to_be_focused()
                    for slug, name, action in (
                        ("mysellproject-shell", "MySellProject (Shell)", "Read project guide"),
                        ("noor-al-huda", "Noor Al-Huda", "Open sign-in page"),
                        ("quick-tasks", "Quick Tasks", "View on GitHub"),
                    ):
                        await page.goto(f"http://127.0.0.1:{server.server_port}/?qa_preview={slug}#case-{slug}")
                        trigger = page.locator("#case-" + slug).locator(".project-card-img")
                        await expect(trigger).to_have_attribute("aria-haspopup", "dialog")
                        await expect(trigger).to_be_visible()
                        await trigger.evaluate("el => el.dataset.images = 'test-preview.webp'")
                        await trigger.click()
                        fallback = page.get_by_role("dialog", name=name, exact=True)
                        await expect(fallback.locator("#lightbox-image-state-title")).to_have_text("Preview unavailable")
                        await expect(fallback.locator("#lightbox-image-state-note")).to_have_text(
                            f"You can still choose “{action}” below."
                        )
                        await expect(fallback.get_by_role("link", name=action, exact=True)).to_be_visible()
                        await expect(fallback.get_by_role("link", name="Open original image")).to_have_count(0)
                        if width == 390 and slug == "mysellproject-shell":
                            await page.screenshot(path=OUTPUT / "guide-preview-fallback-390.png", animations="disabled")
                        await page.keyboard.press("Escape")
                        await expect(trigger).to_be_focused()
                    print(f"{width}px: actual HTTP 503 retry keeps focus until the preview recovers; three fallback types name the exact action")
                    await page.close()
                await browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    asyncio.run(main())
