"""The Arabic gallery reuses smaller images without changing its content."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CASES = (("booking", "2wash"), ("edutracker", "edutracker"), ("clientmore", "clientmore"),
         ("andalusia", "andalusia-cms"), ("souqi", "souqi-market"), ("doc-sorter", "docu-sort"))


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for width, scale, small in ((390, 1, True), (390, 2, False), (1440, 1, False)):
            page = await browser.new_page(viewport={"width": width, "height": 900},
                                          device_scale_factor=scale, java_script_enabled=False,
                                          reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            total = 0
            original = 0
            for anchor, file in CASES:
                await page.goto(URL + f"#example-{anchor}-ar")
                figure = page.locator(f"#example-{anchor}-ar figure")
                img = figure.locator("img")
                await img.scroll_into_view_if_needed()
                await expect(img).to_be_visible()
                await img.evaluate("img => img.decode()")
                source = Path(urlsplit(await img.evaluate("img => img.currentSrc")).path).name
                assert source == f"{file}{'-480' if small else ''}.webp", (anchor, width, scale, source)
                assert await img.evaluate("img => img.naturalWidth > 0")
                await expect(figure.locator("figcaption")).to_be_visible()
                total += (ROOT / "images/live" / source).stat().st_size
                original += (ROOT / "images/live" / f"{file}.webp").stat().st_size
                if anchor == "andalusia":
                    full = page.locator("#example-andalusia-ar [data-sample-original]")
                    await expect(full).to_have_attribute("href", "images/live/andalusia-cms.webp")
                    selected_bytes = (ROOT / "images/live" / source).stat().st_size
                    original_bytes = (ROOT / "images/live/andalusia-cms.webp").stat().st_size
                    if small:
                        assert selected_bytes * 2 < original_bytes
                    print(f"{width}px @{scale}x Andalusia: {selected_bytes}/{original_bytes} selected file bytes")
                    if width == 390:
                        await figure.screenshot(path=output / f"arabic-andalusia-image-390-{scale}x.png",
                                                animations="disabled", scale="css")
                if anchor == "doc-sorter":
                    await expect(figure.locator("[data-sample-original]")).to_have_attribute("href", "images/live/docu-sort.webp")
                    if small:
                        await figure.screenshot(path=output / "arabic-doc-sorter-lightweight-390.png", animations="disabled")
                if anchor == "booking" and width == 390:
                    await figure.screenshot(path=output / f"arabic-booking-image-390-{scale}x.png",
                                            animations="disabled", scale="css")
            if small:
                assert total < original * .6
            else:
                assert total == original
            print(f"{width}px @{scale}x: {total} selected file bytes / {original} original file bytes for six images")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
