"""Only low-density phones use the smaller saved Andalusia and Souqi images."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("case-andalusia", "andalusia-cms"),
    ("case-souqi-marketplace", "souqi-market"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, density, small in ((390, 1, True), (390, 2, False), (1440, 1, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              device_scale_factor=density, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#projects")
                actual, originals = 0, 0
                for slug, name in CASES:
                    card = page.locator("#" + slug)
                    img = card.locator(".project-card-img img")
                    await img.scroll_into_view_if_needed()
                    await asyncio.wait_for(img.evaluate("im => im.decode()"), 12)
                    source = Path(urlsplit(await img.evaluate("im => im.currentSrc")).path).name
                    assert source == f"{name}{'-480' if small else ''}.webp", (engine.name, width, density, source)
                    actual += (ROOT / "images" / "live" / source).stat().st_size
                    originals += (ROOT / "images" / "live" / f"{name}.webp").stat().st_size
                    if small and engine.name == "chromium" and slug == "case-souqi-marketplace":
                        await card.screenshot(path=output / "souqi-lightweight-thumbnail-390.png",
                                              animations="disabled")
                    if small:
                        await img.dispatch_event("error")
                        assert await img.get_attribute("srcset") is None
                        await page.wait_for_function("im => im.currentSrc === im.src && im.complete && im.naturalWidth === 1200",
                                                     arg=await img.element_handle(), timeout=7000)
                if small:
                    assert actual < originals * .4
                    await page.locator("#case-souqi-marketplace .project-card-img").press("Enter")
                    dialog = page.get_by_role("dialog")
                    await expect(dialog.locator("#lightbox-img")).to_have_attribute(
                        "src", (ROOT / "images/live/souqi-market.webp").as_uri())
                    assert await dialog.locator("#lightbox-img").evaluate("async im => { await im.decode(); return im.naturalWidth; }") == 1200
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                print(f"{engine.name} {width}px @{density}x: {actual} selected / {originals} original bytes")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
