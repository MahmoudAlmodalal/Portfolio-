"""Recover a failed lightweight Arabic thumbnail without losing project links."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def check(origin):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for block_original in (False, True):
            page = await browser.new_page(viewport={"width": 390, "height": 900},
                                          device_scale_factor=1, reduced_motion="reduce")
            requests = []
            page.on("request", lambda r: requests.append(r.url) if r.url.endswith(("/edutracker.webp", "/edutracker-480.webp")) else None)
            await page.route("https://**/*", lambda route: route.abort())
            await page.route("**/edutracker-480.webp", lambda route: route.fulfill(status=404, body="missing"))
            if block_original:
                await page.route("**/edutracker.webp", lambda route: route.fulfill(status=404, body="missing"))
            # Guarantee the lightweight candidate for this failure simulation,
            # independently of which density Chromium selects for other tests.
            async def force_thumbnail(route):
                html = (ROOT / "ar.html").read_text()
                html = html.replace(
                    'srcset="images/live/edutracker-480.webp 480w, images/live/edutracker.webp 1200w"',
                    'srcset="images/live/edutracker-480.webp 1x"')
                await route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            await page.route("**/ar.html", force_thumbnail)
            await page.goto(origin + "/ar.html#example-edutracker-ar")
            case = page.locator("#example-edutracker-ar")
            caption = case.locator("figcaption")
            img = case.locator("img")
            await case.locator("figure").scroll_into_view_if_needed()
            if block_original:
                await expect(caption).to_contain_text("الصورة مش متاحة الآن")
                await expect(img).to_be_hidden()
            else:
                await expect(img).not_to_have_attribute("srcset", "images/live/edutracker-480.webp 1x")
                await page.wait_for_function("""img => img.complete && img.naturalWidth > 0 &&
                                              img.currentSrc.endsWith('/edutracker.webp')""", arg=await img.element_handle(), timeout=8000)
                await expect(img).to_be_visible()
                await expect(caption).to_contain_text("مش من سجلّ الطلاب")
            assert requests == [origin + "/images/live/edutracker-480.webp", origin + "/images/live/edutracker.webp"], requests
            await expect(case.get_by_role("link", name="التفاصيل بالإنجليزي")).to_be_visible()
            await expect(case.get_by_role("link", name="بدي مشروع مشابه")).to_be_visible()
            mode = "missing" if block_original else "recovered"
            await case.screenshot(path=output / f"arabic-thumbnail-{mode}-390.png", animations="disabled")
            await page.close()
            print(f"{mode}: exactly one original-image fallback, card still readable")
        page = await browser.new_page(viewport={"width": 390, "height": 900}, reduced_motion="reduce")
        await page.route("https://**/*", lambda route: route.abort())
        await page.goto(origin + "/ar.html#example-edutracker-ar")
        case = page.locator("#example-edutracker-ar")
        image = case.locator("img")
        await image.evaluate("img => img.decode()")
        original = case.get_by_role("link", name="كبّر لقطة EduTracker")
        await original.focus()
        await expect(original).to_be_focused()
        await image.evaluate("""img => {
            img.removeAttribute('srcset');
            img.removeAttribute('sizes');
            img.src = 'images/qa-missing-arabic-thumbnail.webp';
        }""")
        await expect(original).to_be_hidden()
        caption = case.locator(".sample-image-unavailable")
        await expect(caption).to_contain_text("بتقدر تقرأ المثال من نفس البطاقة")
        await expect(caption.locator("[data-sample-caption] strong")).to_have_text("افتح موقع EduTracker")
        next_link = case.get_by_role("link", name="افتح موقع EduTracker")
        await expect(next_link).to_be_focused()
        await expect(next_link).to_have_attribute("href", "https://edutracker.site/")
        await expect(page).to_have_url(origin + "/ar.html#example-edutracker-ar")
        await case.screenshot(path=output / "arabic-missing-image-keyboard-390.png", animations="disabled")
        await page.close()
        await browser.close()


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(check(f"http://127.0.0.1:{server.server_port}"))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
