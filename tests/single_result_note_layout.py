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
                search = page.get_by_role("searchbox", name="Find a project")
                jump = page.get_by_role("button", name="Jump to result")
                count = page.locator("#project-count")
                await expect(count).to_have_attribute("role", "status")
                await expect(count).not_to_have_attribute("data-single-match", "")
                await expect(jump).to_be_hidden()
                await search.fill(case)
                await expect(page.locator(".project-card:visible .project-title")).to_have_text([case])
                section_head = page.locator(".additional-projects-head")
                await expect(section_head.get_by_role("heading", name="Matching examples.", exact=True)).to_be_visible()
                await expect(section_head.locator("p[data-gallery-query-copy]")).to_be_visible()
                await expect(section_head.locator("p[data-gallery-browse-copy]")).to_be_hidden()
                if engine.name == "chromium" and scale == 100 and width in (390, 1440):
                    await section_head.get_by_role("heading", name="Matching examples.", exact=True).screenshot(
                        path=output / f"gallery-matching-examples-{width}.png", animations="disabled")
                card = page.get_by_role("article", name=case, exact=True)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await page.wait_for_function("parseFloat(getComputedStyle(document.documentElement).fontSize) === 32")
                await expect(count).to_have_text("1 matching project")
                await expect(count).to_have_attribute("data-single-match", "")
                await expect(count).to_have_css("border-top-style", "solid")
                await expect(jump).to_be_visible()
                await expect(jump).to_have_accessible_name(f"Jump to result: {case}")
                await expect(jump.locator("bdi")).to_have_text(case)
                assert await jump.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert (await jump.bounding_box())["height"] >= 44, (engine.name, width, scale)
                if engine.name == "chromium" and scale == 100 and width in (390, 1440):
                    await page.locator(".project-filter-summary").screenshot(
                        path=output / f"gallery-jump-to-result-{width}.png", animations="disabled")
                title = card.get_by_role("heading", name=case, exact=True)
                if width == 800:
                    await search.press("Enter")
                    await expect(title).to_be_focused()
                    await expect(title).to_be_in_viewport(ratio=1)
                    await expect(search).to_have_value(case)
                    await expect(page).to_have_url(HOME + "#projects")
                    # Validate again after the 850ms scroll-correction window.
                    # A pass at the first frame does not rule out a late jump.
                    await page.wait_for_timeout(925)
                    await expect(title).to_be_focused()
                    aligned = await title.evaluate("""title => {
                        const box = title.getBoundingClientRect();
                        const dock = document.getElementById('mobile-dock')?.getBoundingClientRect();
                        const masthead = document.getElementById('site-nav')?.getBoundingClientRect();
                        return box.top >= Math.max(0, masthead?.bottom ?? 0)
                            && box.bottom <= (dock?.height ? Math.min(innerHeight, dock.top) : innerHeight);
                    }""")
                    assert aligned, (engine.name, width, 'Enter result is clipped after scroll has settled')
                    print(f"{engine.name}: Enter result stays focused and unobstructed after scrolling",
                          flush=True)
                    # WebKit's screenshot call can change focus and scroll.
                    # Keep all browser assertions above on the unmodified page.
                    if engine.name == "chromium":
                        await page.screenshot(path=output / "gallery-search-enter-settled-chromium-800.png")
                await jump.press("Enter")
                await expect(title).to_be_focused()
                await expect(title).to_be_in_viewport()
                await expect(search).to_have_value(case)
                await expect(page).to_have_url(HOME + "#projects")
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
                await search.press("Escape")
                await expect(search).to_have_value("")
                await expect(count).not_to_have_attribute("data-single-match", "")
                await expect(jump).to_be_hidden()
                # A role locator excludes the button after it is hidden.
                await expect(page.locator("#project-result-name")).to_have_text("")
                await expect(section_head.get_by_role("heading", name="More work to explore.", exact=True)).to_be_visible()
                await expect(section_head.locator("p[data-gallery-query-copy]")).to_be_hidden()
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: {case} preview, note and actions fit and stay in order")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
