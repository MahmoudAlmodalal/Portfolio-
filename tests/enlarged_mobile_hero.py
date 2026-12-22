"""Verify full names, whole headline words, and reachable actions at enlarged text."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale in ((320, 100), (320, 200), (390, 200)):
                page = await browser.new_page(viewport={"width": width, "height": 850},
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                bar = page.get_by_role("navigation", name="Primary navigation")
                name = bar.get_by_role("link", name="Mahmoud Almodalal home")
                language = bar.get_by_role("link", name="نبذة بالعربي")
                await expect(name).to_be_in_viewport(ratio=1)
                await expect(language).to_be_in_viewport(ratio=1)
                if width == 320:
                    assert (await language.inner_text()).strip() == "بالعربي"
                    if scale == 100:
                        logo_box = await name.bounding_box()
                        lang_box = await language.bounding_box()
                        assert abs(logo_box["y"] - lang_box["y"]) <= 2, (engine.name, logo_box, lang_box)
                        assert (await bar.bounding_box())["height"] <= 58
                assert await name.evaluate("""el => {
                    const name = el.querySelector('span').getBoundingClientRect();
                    const logo = el.getBoundingClientRect();
                    const link = document.querySelector('.nav-language-link').getBoundingClientRect();
                    return name.left >= 0 && name.right <= innerWidth && logo.height >= 44 &&
                        link.height >= 44 && (logo.right <= link.left || logo.bottom <= link.top);
                }""")
                hero = page.locator("#hero")
                words = hero.locator("#hero-title .hero-word")
                await expect(words).to_have_text(["Software", "for", "busy", "teams."])
                for word in await words.all():
                    geometry = await word.evaluate("""el => {
                        const range = document.createRange();
                        range.selectNodeContents(el);
                        const lines = Array.from(range.getClientRects());
                        return {word: el.textContent, lines: lines.map(r => [r.left, r.right]),
                                font: getComputedStyle(el).fontSize, width: innerWidth};
                    }""")
                    assert len(geometry["lines"]) == 1 and 0 <= geometry["lines"][0][0] and (
                        geometry["lines"][0][1] <= width
                    ), (engine.name, scale, geometry)
                intro = hero.locator(".hero-desc")
                await expect(intro).to_contain_text("Show what your company offers")
                assert await intro.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                main = hero.get_by_role("link", name="Tell me about your project")
                samples = hero.get_by_role("link", name="See selected work")
                for link in (main, samples):
                    await expect(link).to_be_visible()
                    assert (await link.bounding_box())["height"] >= 44
                if scale == 200:
                    assert (await samples.bounding_box())["y"] >= (await main.bounding_box())["y"] + (await main.bounding_box())["height"]
                    assert await hero.locator("h1").evaluate("el => parseFloat(getComputedStyle(el).fontSize) >= 42")
                if engine.name == "webkit" and width == 320:
                    await page.screenshot(path=output / f"mobile-hero-readable-320-{scale}.png")
                await samples.press("Enter")
                await expect(page).to_have_url(URL + "#projects")
                await expect(page.locator("#projects h2")).to_be_in_viewport()
                await language.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri())
                await expect(page.locator("html")).to_have_attribute("lang", "ar")
                intro_ar = page.locator(".hero .lead")
                await expect(intro_ar).to_contain_text("مواقع تعريفية بتوضّح خدمات شركتك")
                assert await intro_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: full name and language link, whole words and work route")
            desktop = await browser.new_page(viewport={"width": 1440, "height": 900},
                                             reduced_motion="reduce")
            await desktop.route("https://**/*", lambda route: route.abort())
            await desktop.goto((ROOT / "ar.html").as_uri())
            ar_hero = desktop.locator('.hero[aria-labelledby="hero-title"]')
            caption = ar_hero.locator(":scope > div > .kicker")
            heading = ar_hero.get_by_role("heading", level=1)
            await expect(caption).to_be_visible()
            await expect(heading).to_be_visible()
            gap = await heading.evaluate("""node => {
                const title = node.getBoundingClientRect();
                const caption = node.previousElementSibling.getBoundingClientRect();
                return title.top - caption.bottom;
            }""")
            assert gap >= 23, (engine.name, gap)
            assert await desktop.evaluate("document.documentElement.scrollWidth === innerWidth")
            for label in ("احكِ لي عن مشروعك", "شوف أمثلة"):
                link = ar_hero.get_by_role("link", name=label, exact=True)
                await expect(link).to_be_in_viewport(ratio=1)
                assert (await link.bounding_box())["height"] >= 44
            if engine.name == "chromium":
                await ar_hero.locator(":scope > div").screenshot(
                    path=output / "arabic-desktop-headline-spacing-1440.png", animations="disabled")
            await desktop.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
