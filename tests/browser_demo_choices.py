"""Visitors can find a safe sample from the gallery without opening it automatically."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("Look up a sample book", "case-bookflow-lms", "BookFlow LMS", "Open Arabic demo",
     "https://mahmoudalmodalal.github.io/bookflow-lms/"),
    ("See where files would go", "case-doc-sorter", "Doc-sorter", "Open demo page",
     "https://mahmoudalmodalal.github.io/docu-sort/"),
    ("Plan a sample task", "case-taskflow-workspace", "TaskFlow Workspace", "Open demo page",
     "https://mahmoudalmodalal.github.io/taskflow-workspace/"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if width == 320:
                    await page.add_init_script("""(() => {
                        const apply = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!apply()) {
                            const observer = new MutationObserver(() => {
                                if (apply()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                await page.goto(URL + "#projects")
                if width == 320:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                navigation = page.get_by_role("navigation", name="Examples you can try in a browser")
                shortcut = page.get_by_role("link", name="Try a sample in your browser")
                if not await shortcut.is_visible():
                    await page.get_by_text("Jump to an example", exact=True).press("Enter")
                await expect(shortcut).to_have_attribute("href", "#browser-demo-title")
                await shortcut.focus()
                box = await shortcut.bounding_box()
                assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1, (
                    engine.name, width, scripts, box)
                if engine.name == "chromium" and width == 390:
                    await shortcut.screenshot(path=output / "demo-index-shortcut-390.png", animations="disabled")
                if width == 1440:
                    await page.set_viewport_size({"width": 390, "height": 900})
                    await expect(shortcut).to_be_focused()
                    await expect(shortcut).to_be_visible()
                    await page.set_viewport_size({"width": width, "height": 900})
                    await expect(shortcut).to_be_focused()
                await shortcut.press("Enter")
                await expect(page).to_have_url(URL + "#browser-demo-title")
                heading = navigation.get_by_role("heading")
                await expect(heading).to_be_focused()
                await expect(heading).to_be_in_viewport()
                await expect(navigation.get_by_role("link")).to_have_count(3)
                markers = navigation.locator(".browser-demo-scope")
                await expect(markers).to_have_text(["Sample records", "No file uploads", "This browser only"])
                assert await markers.evaluate_all("""items => items.every(el => {
                    const r = el.getBoundingClientRect();
                    const link = el.previousElementSibling.getBoundingClientRect();
                    return r.left >= 0 && r.right <= innerWidth + 1 &&
                        r.top - link.bottom >= 5 && el.scrollWidth <= el.clientWidth + 1;
                })"""), (engine.name, width)
                if engine.name == "chromium" and width == 320:
                    await navigation.screenshot(path=output / "browser-demo-scope-320-text200.png",
                                                animations="disabled")
                for name, slug, title, action, href in CASES:
                    link = navigation.get_by_role("link", name=name, exact=True)
                    if slug == "case-taskflow-workspace":
                        await expect(link).to_have_accessible_description(
                            "TaskFlow keeps sample tasks in this browser. They don’t sync to other devices.")
                    tabs_before = len(page.context.pages)
                    await link.focus()
                    await expect(link).to_be_focused()
                    box = await link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    if engine.name == "chromium" and width == 390 and slug == CASES[0][1]:
                        await navigation.screenshot(path=output / "browser-demo-choices-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + "#" + slug)
                    assert len(page.context.pages) == tabs_before
                    case = page.get_by_role("article", name=title, exact=True)
                    await expect(case).to_be_in_viewport()
                    demo = case.get_by_role("link", name=action, exact=True)
                    await expect(demo).to_have_attribute("href", href)
                    await expect(demo).to_have_attribute("target", "_blank")
                    await expect(demo).to_have_accessible_description("Opens in a new tab.")
                    badge = demo.locator(".project-demo-tab")
                    await expect(badge).to_have_text("New tab")
                    dimensions = await demo.evaluate("""link => {
                        const l = link.getBoundingClientRect();
                        const b = link.querySelector('.project-demo-tab').getBoundingClientRect();
                        return [l.height, l.left, l.right, b.width, b.left, b.right, innerWidth];
                    }""")
                    height, left, right, badge_width, badge_left, badge_right, viewport = dimensions
                    assert (height >= 44 and badge_width > 0 and left >= -1 and right <= viewport + 1
                            and badge_left >= left - 1 and badge_right <= right + 1), (engine.name, width, dimensions)
                    if engine.name == "chromium" and width == 390 and slug == "case-doc-sorter":
                        await case.locator(".project-actions").screenshot(
                            path=output / "demo-new-tab-label-390.png", animations="disabled")
                    if engine.name == "chromium" and width == 390 and slug == "case-taskflow-workspace":
                        await demo.screenshot(path=output / "taskflow-demo-new-tab-390.png", animations="disabled")
                    await page.go_back()
                    await expect(page).to_have_url(URL + "#browser-demo-title")
                if scripts:
                    await page.goto(URL + "#projects")
                    search = page.get_by_role("searchbox", name="Find a project")
                    await search.fill("Summit Creative Studio")
                    result = page.get_by_role("article", name="Summit Creative Studio", exact=True)
                    await expect(result).to_be_visible()
                    assert await result.evaluate("""card => Boolean(card.compareDocumentPosition(
                        document.querySelector('.browser-demo-choices')) & Node.DOCUMENT_POSITION_FOLLOWING)""")
                    await expect(navigation).to_contain_text("These demos are separate from search results.")
                    if not await shortcut.is_visible():
                        await page.get_by_text("Jump to an example", exact=True).press("Enter")
                    await shortcut.press("Enter")
                    await expect(page).to_have_url(URL + "#browser-demo-title")
                    await expect(search).to_have_value("Summit Creative Studio")
                    await expect(navigation.get_by_role("heading")).to_be_focused()
                    if engine.name == "chromium" and width == 1440:
                        await navigation.screenshot(path=output / "separate-demo-gallery-1440.png",
                                                    animations="disabled")
                await page.goto((ROOT / "ar.html").as_uri() + "#samples")
                finder = page.locator(".arabic-demo-finder")
                arabic = finder.get_by_role("link", name="بدّك تجرّب مثال بنفسك؟")
                await expect(arabic).to_have_attribute("href", "index.html#browser-demo-title")
                await expect(arabic).to_have_attribute("hreflang", "en")
                await expect(arabic).to_have_accessible_description(
                    "بتروح لقائمة التجارب بالإنجليزي. اختَر تجربة كتب أو ترتيب ملفات أو تخطيط مهمة. ما بتنفتح أي تجربة تلقائيًا.")
                assert await arabic.get_attribute("target") is None
                await arabic.focus()
                await expect(arabic).to_be_focused()
                assert await finder.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await arabic.evaluate("el => el.offsetHeight") >= 44
                if engine.name == "chromium" and width == 390:
                    await finder.screenshot(path=output / "arabic-browser-demo-finder-390.png",
                                            animations="disabled")
                tabs_before = len(page.context.pages)
                await arabic.press("Enter")
                await expect(page).to_have_url(URL + "#browser-demo-title")
                assert len(page.context.pages) == tabs_before
                await expect(navigation.get_by_role("heading")).to_be_in_viewport()
                await expect(navigation.get_by_role("link")).to_have_count(3)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: three demo cards and no external launch")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
