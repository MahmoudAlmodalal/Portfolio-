"""The Arabic case photos link to the actual saved originals, not external sites."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CASES = (
    ("booking", "2Wash", "2wash.webp"),
    ("edutracker", "EduTracker", "edutracker.webp"),
    ("clientmore", "clientMORE", "clientmore.webp"),
    ("andalusia", "أندلسيا", "andalusia-cms.webp"),
    ("souqi", "سوقي", "souqi-market.webp"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200)):
                page = await browser.new_page(viewport={"width": width, "height": 860},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                for key, name, filename in CASES:
                    figure = page.locator(f"#example-{key}-ar figure")
                    link = figure.get_by_role("link", name=f"كبّر لقطة {name}", exact=True)
                    await expect(link).to_have_attribute("href", f"images/live/{filename}")
                    await link.focus()
                    await expect(link).to_be_focused()
                    assert await link.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                    }""")
                    if key == "edutracker" and width == 390:
                        if engine.name == "chromium":
                            await figure.locator("img").evaluate("im => im.decode()")
                            await figure.screenshot(path=output / "arabic-enlarge-saved-image-390.png",
                                                    animations="disabled")
                        await page.keyboard.press("Enter")
                        await expect(page).to_have_url((ROOT / "images/live" / filename).as_uri())
                        assert await page.locator("img").evaluate("im => im.naturalWidth === 1200")
                        await page.go_back()
                        await expect(page).to_have_url(URL)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: five saved image links, keyboard and bounds")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
