"""A single desktop search result can display the preview and note side by side."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
BOXES = """card => [
    '.project-card-img', '.project-title', '.case-access-note', '.project-actions'
].map(selector => card.querySelector(selector).getBoundingClientRect().toJSON())"""


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale, case in (
                (390, 100, "Doc-sorter"), (800, 100, "Doc-sorter"),
                (1440, 100, "Doc-sorter"), (1440, 200, "BookHaven"),
            ):
                page = await browser.new_page(viewport={"width": width, "height": 950}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(HOME + "#projects")
                await page.get_by_role("searchbox", name="Find a project").fill(case)
                await expect(page.locator(".project-card:visible .project-title")).to_have_text([case])
                card = page.get_by_role("article", name=case, exact=True)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await page.wait_for_function("parseFloat(getComputedStyle(document.documentElement).fontSize) === 32")
                if engine.name == "chromium" and scale == 100 and width in (390, 1440):
                    image = card.locator("img")
                    await image.scroll_into_view_if_needed()
                    await image.evaluate("el => el.decode()")
                    await card.screenshot(path=output / f"single-result-note-{width}.png", animations="disabled")
                img, title, note, actions = await card.evaluate(BOXES)
                assert note["bottom"] <= actions["top"] + 1, (engine.name, width, note, actions)
                if width >= 900:
                    assert img["right"] <= min(title["left"], note["left"], actions["left"]) + 1, (
                        engine.name, width, img, title, note, actions)
                    assert title["top"] - img["top"] < 125, (engine.name, width, title, img)
                    # With enlarged type the text column may legitimately
                    # extend below its image; don't force the image to grow.
                    if scale == 100:
                        assert note["top"] < img["bottom"] + 40, (engine.name, width, note, img)
                    assert title["bottom"] < note["top"] and note["right"] <= width, (
                        engine.name, width, title, note)
                else:
                    assert img["bottom"] <= title["top"] + 1 and abs(img["width"] - (width - img["left"] * 2)) <= 4, (
                        engine.name, width, img, title)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 1440 and scale == 100:
                    # Render the previous grid declaration in the same browser
                    # for comparison, with all content and settings unchanged.
                    old = await page.add_style_tag(content="""
                      #case-doc-sorter {
                        grid-template-areas: "image" "meta" "title" "desc" "note" "actions";
                        grid-template-rows: auto auto auto 1fr;
                      }
                    """)
                    _, old_title, _, _ = await card.evaluate(BOXES)
                    assert old_title["left"] < title["left"] - 100
                    await card.screenshot(path=output / "single-result-note-previous-layout-1440.png",
                                          animations="disabled")
                    await old.evaluate("el => el.remove()")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: {case} preview, note and actions fit and stay in order")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
