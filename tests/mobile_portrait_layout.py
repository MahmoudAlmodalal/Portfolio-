"""Keep the portrait unobstructed on phones and the desktop art intact."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 850},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "index.html").as_uri())
                hero = page.locator("#hero")
                art = hero.locator(".hero-art")
                photo = art.get_by_role("img", name="Mahmoud Almodalal")
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=await photo.element_handle())
                if width <= 390:
                    stamp = art.locator(".hero-art-mobile-stamp")
                    await expect(stamp).to_be_visible()
                    await expect(art.locator(".hero-art-stamp")).to_be_hidden()
                    await expect(art.locator(".hero-art-folio")).to_be_hidden()
                    assert await art.evaluate("""figure => {
                        const badge = figure.querySelector('.hero-art-mobile-stamp').getBoundingClientRect();
                        const img = figure.querySelector('img');
                        const box = img.getBoundingClientRect();
                        const dock = document.querySelector('#mobile-dock').getBoundingClientRect();
                        return badge.bottom < box.top && box.bottom < dock.top &&
                            [0.35, 0.5, 0.65].every(x => [0.3, 0.45, 0.6].every(y =>
                                document.elementFromPoint(box.left + x * box.width, box.top + y * box.height) === img
                            ));
                    }""")
                    for label in ("Tell me about your project", "See selected work"):
                        assert await hero.get_by_role("link", name=label).evaluate("""el =>
                            el.getBoundingClientRect().bottom < document.querySelector('#mobile-dock').getBoundingClientRect().top
                        """)
                    if engine.name == "webkit":
                        await page.screenshot(path=output / f"mobile-portrait-clear-{width}.png")
                else:
                    await expect(art.locator(".hero-art-stamp")).to_be_visible()
                    await expect(art.locator(".hero-art-mobile-stamp")).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px without scripts: portrait and page actions")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
