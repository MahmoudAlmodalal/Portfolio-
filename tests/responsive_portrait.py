"""Keep the same portrait with only one correctly-sized request per page."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SMALL = "mahmoud-headshot-240.webp"
DENSE = "mahmoud-headshot-mobile.webp"
DESKTOP_1X = "mahmoud-headshot-desktop-360.webp"
FULL = "mahmoud-headshot.jpg"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    assert (ROOT / "images" / SMALL).stat().st_size < (ROOT / "images" / DENSE).stat().st_size / 2
    assert (ROOT / "images" / DESKTOP_1X).stat().st_size < (ROOT / "images" / FULL).stat().st_size / 2
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for doc, selector, width, ratio, expected in (
            ("index.html", ".hero-art img", 390, 1, SMALL),
            ("index.html", ".hero-art img", 390, 3, DENSE),
            ("index.html", ".hero-art img", 1440, 1, DESKTOP_1X),
            ("index.html", ".hero-art img", 1440, 2, FULL),
            ("index.html", ".hero-art img", 1920, 1, DESKTOP_1X),
            ("ar.html", ".about-ar-card img", 390, 1, SMALL),
        ):
            page = await browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=ratio,
                                          java_script_enabled=False, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            requests = []
            page.on("request", lambda request: requests.append(Path(urlsplit(request.url).path).name)
                    if "mahmoud-headshot" in request.url else None)
            url = (ROOT / doc).as_uri() + ("#about-ar" if doc == "ar.html" else "")
            await page.goto(url)
            image = page.locator(selector)
            await image.scroll_into_view_if_needed()
            await expect(image).to_be_visible()
            await image.evaluate("img => img.decode()")
            selected = Path(urlsplit(await image.evaluate("img => img.currentSrc")).path).name
            assert selected == expected and requests == [expected], (doc, width, ratio, requests, selected)
            assert await image.evaluate("""async img => {
                const file = new Image();
                file.src = img.currentSrc;
                await file.decode();
                return file.naturalWidth >= img.getBoundingClientRect().width * devicePixelRatio;
            }""")
            if width == 390 and ratio == 1:
                card = page.locator(".hero-art" if doc == "index.html" else ".about-ar-card")
                await card.screenshot(path=output / f"responsive-portrait-{doc[:2]}-390.png", animations="disabled")
            if doc == "index.html" and width == 1440:
                await page.locator(".hero-art").screenshot(
                    path=output / f"responsive-portrait-desktop-{ratio}x.png", animations="disabled", scale="css")
            print(f"{doc} {width}px at {ratio}x: one portrait request, {selected}, {(ROOT / 'images' / selected).stat().st_size} bytes")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
