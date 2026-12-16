"""Check small thumbnails on narrow screens without replacing full gallery previews."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("case-2wash", "2wash"),
    ("case-edutracker", "edutracker"),
    ("case-clientmore", "clientmore"),
    ("case-phone-sales", "phone-sales"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for width, scale, use_small in ((390, 1, True), (390, 2, False), (1440, 1, False)):
            page = await browser.new_page(viewport={"width": width, "height": 850},
                                          device_scale_factor=scale, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#projects")
            used_bytes = 0
            original_bytes = 0
            for case, name in CASES:
                card = page.locator("#" + case)
                img = card.locator(".project-card-img img")
                await img.scroll_into_view_if_needed()
                await img.evaluate("img => img.decode()")
                source = Path(urlsplit(await img.evaluate("img => img.currentSrc")).path).name
                assert source == f"{name}{'-480' if use_small else ''}.webp", (case, width, scale, source)
                used_bytes += (ROOT / "images" / "live" / source).stat().st_size
                original_bytes += (ROOT / "images" / "live" / f"{name}.webp").stat().st_size
                if use_small and name == "2wash":
                    await card.locator(".project-card-img").screenshot(
                        path=output / "responsive-booking-thumbnail-390.png", animations="disabled"
                    )
                if use_small and name == "phone-sales":
                    assert (ROOT / "images" / "live" / source).stat().st_size * 2 < (
                        ROOT / "images" / "live" / "phone-sales.webp").stat().st_size
                    await card.locator(".project-card-img").screenshot(
                        path=output / "responsive-phone-sales-390.png", animations="disabled"
                    )
            if use_small:
                assert used_bytes < original_bytes * .6
                await page.locator("#case-phone-sales .project-card-img").press("Enter")
                phone_preview = page.get_by_role("dialog", name="Phone Sales")
                phone_full = phone_preview.locator("#lightbox-img")
                await phone_full.evaluate("img => img.decode()")
                assert await phone_full.evaluate("img => img.naturalWidth") == 1200
                assert (await phone_preview.get_by_role("link", name="Open original image").get_attribute(
                    "href")).endswith("/images/live/phone-sales.webp")
                await page.keyboard.press("Escape")
                await page.locator("#case-2wash .project-card-img").press("Enter")
                viewer = page.get_by_role("dialog", name="2Wash")
                full = viewer.locator("#lightbox-img")
                await expect(full).to_have_attribute("src", "images/live/2wash.webp")
                await full.evaluate("img => img.decode()")
                assert await full.evaluate("img => img.naturalWidth") == 1200
                await expect(viewer.get_by_role("link", name="Open original image")).to_have_attribute(
                    "href", "images/live/2wash.webp"
                )
                await page.screenshot(path=output / "responsive-booking-original-390.png", animations="disabled")
            print(f"{width}px @{scale}x: {used_bytes} image bytes selected vs {original_bytes} original bytes", flush=True)
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
