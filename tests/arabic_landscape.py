"""The Arabic introduction keeps both primary actions in a short landscape view."""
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
            for width, height in ((667, 300), (844, 390)):
                for scripts in (False, True):
                    page = await browser.new_page(viewport={"width": width, "height": height},
                                                  reduced_motion="reduce", java_script_enabled=scripts)
                    page.set_default_timeout(8000)
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto((ROOT / "ar.html").as_uri())
                    hero = page.locator(".hero")
                    buttons = hero.locator(".actions a")
                    await expect(buttons).to_have_count(2)
                    for link in await buttons.all():
                        await expect(link).to_be_in_viewport(ratio=1)
                        assert (await link.bounding_box())["height"] >= 44
                    assert await page.evaluate("window.scrollY") == 0
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and scripts:
                        await page.screenshot(path=output / f"arabic-landscape-{width}.png", animations="disabled")

                    if scripts:
                        # At large text sizes both actions remain available after ordinary vertical scrolling.
                        zoom = await page.add_style_tag(content="html {font-size: 200% !important;}")
                        assert await hero.evaluate("el => getComputedStyle(el).gridTemplateColumns.trim().split(/\\s+/).length") == 1
                        assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                        for link in await buttons.all():
                            await link.scroll_into_view_if_needed()
                            await expect(link).to_be_in_viewport(ratio=1)
                        await zoom.evaluate("style => style.remove()")
                    await hero.get_by_role("link", name="شوف أمثلة", exact=True).press("Enter")
                    await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#samples")
                    await page.goto((ROOT / "ar.html").as_uri())
                    await page.reload()
                    if scripts:
                        await page.add_style_tag(content="html {font-size: 200% !important;}")
                    skip = page.get_by_role("link", name="انتقل إلى المحتوى", exact=True)
                    await expect(skip).to_have_css("clip-path", "inset(50%)")
                    await page.keyboard.press("Tab")
                    await expect(skip).to_be_focused()
                    await expect(skip).to_have_css("clip-path", "none")
                    await expect(skip).to_be_in_viewport(ratio=1)
                    assert (await skip.bounding_box())["height"] >= 44
                    if engine.name == "chromium" and width == 667 and scripts:
                        await page.screenshot(path=output / "arabic-skip-to-content-200.png", animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#intro")
                    await expect(page.locator("main#intro")).to_be_focused()
                    await expect(skip).to_have_css("clip-path", "inset(50%)")
                    await page.keyboard.press("Tab")
                    await expect(hero.get_by_role("link", name="احكِ لي عن مشروعك", exact=True)).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
                    print(f"{engine.name} {width}x{height} scripts={scripts}: both Arabic actions visible at entry")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=115))
