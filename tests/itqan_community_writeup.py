"""Keep the author's public Arabic explanation separate from the merged work links."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=js, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(EN + "#case-itqan-quranic-cms")
                if width == 320:
                    await page.add_style_tag(content="html {font-size: 200% !important}")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.get_by_role("article", name="Itqan Quranic CMS", exact=True)
                use_case = card.locator(".itqan-library-example")
                await expect(use_case).to_contain_text("One app displays a verse; another plays its recitation")
                await expect(use_case).to_contain_text("same library")
                assert await use_case.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                proof = card.get_by_role("complementary", name="In my own words")
                link = proof.get_by_role("link", name="اقرأ شرحي في مجتمع إتقان", exact=True)
                await expect(proof).to_contain_text("leaves for future work")
                await expect(link).to_have_attribute("href", "https://community.itqan.dev/d/711")
                await expect(link).to_have_attribute("lang", "ar")
                await expect(link).to_have_attribute("hreflang", "ar")
                await expect(link).to_have_attribute("target", "_blank")
                await expect(link).to_have_css("direction", "rtl")
                for number in (453, 455):
                    await expect(card.locator(f'a[href$="/pull/{number}"]')).to_have_count(1)
                await expect(card.locator(".project-contribution")).to_contain_text("not an installer")
                await link.focus()
                await expect(link).to_be_focused()
                assert await link.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return b.height >= 44 && b.left >= -1 && b.right <= innerWidth + 1 &&
                        el.scrollWidth <= el.clientWidth + 1;
                }"""), (engine.name, width)
                if engine.name == "chromium" and width == 390:
                    await card.locator(".project-contribution").screenshot(
                        path=output / "itqan-community-writeup-390.png", animations="disabled")
                if js:
                    await page.goto(EN + "#projects")
                    search = page.get_by_role("searchbox", name="Find a project")
                    for query in ("مكتبة إتقان", "shared Quran library"):
                        await search.fill(query)
                        await expect(page.locator(".project-card:visible .project-title")).to_have_text(
                            ["Itqan Quranic CMS"])
                await page.close()
                print(f"{engine.name} {width}px scripts={js}: community article and two distinct merged links", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
