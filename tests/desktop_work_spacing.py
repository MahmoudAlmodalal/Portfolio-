"""At wide widths, make room for the projects while retaining their discovery controls."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#projects"
# Keep today's six links in both views, but recreate the earlier stacked
# three-column layout. The current container queries must not style the baseline.
OLD_LAYOUT = """#projects .projects-heading { margin-block-end: 1rem !important; }
.case-index { display: block !important; container-type: normal !important;
  margin-block-end: .8rem !important; }
.case-index ul { grid-template-columns: repeat(3, minmax(0, 1fr)) !important; }
.case-index-title { margin-block-end: .55rem !important; }
.project-discovery { margin-block-end: 1.65rem !important; }
.project-share-status:empty:not([hidden]) { display: block; }
"""


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            await page.evaluate("document.fonts.ready")
            heading = page.get_by_role("heading", name="Explore the work.")
            shortcuts = page.get_by_role("navigation", name="Start by project need")
            search = page.get_by_role("searchbox", name="Find a project")
            categories = page.get_by_role("group", name="Project categories")
            await expect(shortcuts.get_by_role("link")).to_have_count(6)
            attendance = shortcuts.get_by_role("link", name="School attendance EduTracker")
            await expect(attendance).to_have_attribute("href", "#case-edutracker")
            await expect(categories.get_by_role("button")).to_have_count(4)
            await expect(search).to_be_visible()
            extras = page.locator(".case-index-extras .case-index-extra-link")
            await expect(extras).to_have_count(4)
            await expect(page.locator(".case-index-extras").get_by_role("link", name="See a library loan example", exact=True)).to_be_visible()
            boxes = await extras.evaluate_all("""links => links.map(link => {
                const rect = link.getBoundingClientRect();
                return [rect.top, rect.height, link.scrollWidth - link.clientWidth];
            })""")
            assert max(box[0] for box in boxes) - min(box[0] for box in boxes) <= 1, (engine.name, boxes)
            assert all(box[1] >= 44 and box[2] <= 1 for box in boxes), (engine.name, boxes)
            if engine.name == "firefox":
                await page.locator(".case-index-extras").screenshot(
                    path=output / "desktop-example-shortcuts-firefox-1440.png", animations="disabled")
            photo = page.locator("#case-2wash img")

            async def snapshot(kind):
                await heading.evaluate("""el => window.scrollTo({
                    top: el.getBoundingClientRect().top + window.scrollY - 106, behavior:'instant'
                })""")
                if engine.name == "chromium":
                    await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                                 arg=await photo.element_handle())
                    await page.screenshot(path=output / f"desktop-work-{kind}-1440.png", animations="disabled")
            # Keep both measurements in one rendering opportunity. Lazy
            # images and viewport-dependent styles may settle between
            # screenshots, but must not affect the comparison of the two CSS layouts.
            before, after, parts = await page.evaluate("""oldCss => {
                const heading = document.querySelector('#projects h2');
                const first = document.querySelector('#case-2wash');
                const size = () => [
                    Math.round(first.getBoundingClientRect().top - heading.getBoundingClientRect().top),
                    ...['.projects-heading', '.case-index-panel', '.project-discovery'].map(selector =>
                        Math.round(document.querySelector(selector).getBoundingClientRect().height)),
                ];
                const old = document.createElement('style');
                old.textContent = oldCss;
                document.head.append(old);
                const before = size();
                old.remove();
                const after = size();
                return [before[0], after[0], {before: before.slice(1), after: after.slice(1)}];
            }""", OLD_LAYOUT)
            assert before - after >= 20, (engine.name, before, after, parts)
            assert after <= 365, (engine.name, "desktop heading-to-first-case budget", after, parts)
            if engine.name == "chromium":
                old = await page.add_style_tag(content=OLD_LAYOUT)
                await snapshot("before")
                await old.evaluate("el => el.remove()")
                await snapshot("after")
            print(f"{engine.name} desktop heading to first case: {before}px -> {after}px")
            for control in (search, categories, shortcuts):
                await expect(control).to_be_in_viewport()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")

            zoom = await page.add_style_tag(content="html { font-size: 200% !important; }")
            for link in await shortcuts.get_by_role("link").all():
                assert await link.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if engine.name == "chromium":
                await shortcuts.screenshot(path=output / "desktop-work-shortcuts-200-percent.png", animations="disabled")
            await zoom.evaluate("style => style.remove()")
            await shortcuts.get_by_role("link", name="Online booking 2Wash").press("Enter")
            await expect(page.locator("#case-2wash")).to_be_focused()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
