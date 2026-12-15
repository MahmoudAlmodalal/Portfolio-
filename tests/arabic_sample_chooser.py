"""Every Arabic example can go straight back to the example chooser."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CARDS = ("example-booking-ar", "example-edutracker-ar", "example-clientmore-ar", "example-andalusia-ar", "example-souqi-ar", "example-doc-sorter-ar")


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                chooser = page.get_by_role("navigation", name="أمثلة حسب احتياجك")
                for name in CARDS:
                    start = URL + "#" + name
                    await page.goto(start)
                    card = page.locator("#" + name)
                    switch = card.get_by_role("link", name="اختَر مثال ثاني", exact=True)
                    await switch.focus()
                    await expect(switch).to_be_focused()
                    assert (await switch.bounding_box())["height"] >= 44
                    capture = width == 390 and engine.name == "chromium" and name == "example-andalusia-ar"
                    if capture:
                        await card.locator(".sample-copy").screenshot(
                            path=output / "arabic-choose-another-390.png", animations="disabled")
                    await switch.press("Enter")
                    await expect(page).to_have_url(URL + "#sample-chooser")
                    await expect(chooser).to_be_focused()
                    await expect(chooser).to_be_in_viewport()
                    if capture:
                        await page.screenshot(path=output / "arabic-chooser-destination-390.png", animations="disabled")
                    await page.keyboard.press("Tab")
                    await expect(chooser.get_by_role("link", name="حجز خدمات")).to_be_focused()
                    await page.go_back()
                    await expect(page).to_have_url(start)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px: 6 return links, chooser focus, next key, and browser Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
