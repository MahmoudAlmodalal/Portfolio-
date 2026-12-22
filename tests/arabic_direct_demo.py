"""Choose a demo case from the Arabic gallery without launching the demo."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
AR = (ROOT / "ar.html").as_uri() + "#samples"
EN = (ROOT / "index.html").as_uri()
CHOICES = (
    ("دوّر على كتاب تجريبي", "case-bookflow-lms", "BookFlow LMS", "Open Arabic demo", "bookflow-lms"),
    ("شوف وين بتروح الملفات", "case-doc-sorter", "Doc-sorter", "Open demo page", "docu-sort"),
    ("خطّط لمهمة تجريبية", "case-taskflow-workspace", "TaskFlow Workspace", "Open demo page", "taskflow-workspace"),
)
HOST = "https://mahmoudalmodalal.github.io/"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((320, True, 200), (390, False, 100), (1440, True, 100)):
                for i, (label, target, case_title, action, demo_path) in enumerate(CHOICES):
                    # Each choice starts from a new visit. Changing only the fragment after
                    # a round trip keeps the previously opened disclosure in the same document.
                    page = await browser.new_page(java_script_enabled=scripts, reduced_motion="reduce",
                                                  viewport={"width": width, "height": 900})
                    external_demonstrations = []
                    async def block_external(route):
                        if any(route.request.url.startswith(HOST + row[4] + "/") for row in CHOICES):
                            external_demonstrations.append(route.request.url)
                        await route.abort()
                    await page.route("https://**/*", block_external)
                    await page.goto(AR)
                    if scale == 200:
                        await page.locator("html").evaluate(
                            "el => el.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    details = page.locator(".arabic-demo-shortcuts")
                    await expect(details.get_by_role("link")).to_have_count(0)
                    summary = details.locator("summary")
                    await summary.press("Enter")
                    await expect(summary).to_have_css("outline-offset", "-3px")
                    assert await details.evaluate("""el => {
                        const heading = el.querySelector('summary').getBoundingClientRect();
                        const note = el.querySelector('p').getBoundingClientRect();
                        return note.top - heading.bottom >= 5;
                    }""")
                    links = details.get_by_role("link")
                    await expect(links).to_have_count(3)
                    link = details.get_by_role("link", name=label, exact=True)
                    await expect(link).to_have_attribute("href", "index.html#" + target)
                    await expect(link).to_have_attribute("hreflang", "en")
                    assert await link.get_attribute("target") is None
                    description = await link.locator("span").text_content()
                    await expect(link).to_have_accessible_description(description)
                    await link.locator("span").scroll_into_view_if_needed()
                    assert await link.evaluate("""el => {
                        const link = el.getBoundingClientRect();
                        const card = el.parentElement.getBoundingClientRect();
                        const note = el.querySelector('span').getBoundingClientRect();
                        const hit = document.elementFromPoint(note.left + note.width / 2,
                                                              note.top + note.height / 2);
                        return card.height - link.height <= 2.1 && card.width - link.width <= 2.1 &&
                               hit?.closest('a') === el;
                    }"""), (engine.name, width, label)
                    if i == 0:
                        await page.keyboard.press("Tab")
                        await expect(link).to_be_focused()
                        await expect(link).to_have_css("outline-offset", "-3px")
                    assert await link.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return b.height >= 44 && b.left >= -1 && b.right <= innerWidth + 1;
                    }"""), (engine.name, width, label)
                    if i == 0 and engine.name == "chromium" and width in (390, 1440):
                        await details.screenshot(path=output / f"arabic-direct-demo-{width}.png",
                                                 animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(EN + "#" + target)
                    article = page.get_by_role("article", name=case_title, exact=True)
                    await expect(article).to_be_visible()
                    demo = article.get_by_role("link", name=action, exact=True)
                    await expect(demo).to_have_attribute("href", HOST + demo_path + "/")
                    await expect(demo).to_have_attribute("target", "_blank")
                    return_route = article.get_by_role("link", name="ارجع لاختيارات التجارب بالعربي", exact=True)
                    fragment = "arabic-demo-shortcuts-title"
                    await expect(return_route).to_have_attribute("href", "ar.html#" + fragment)
                    await expect(return_route).to_have_attribute("hreflang", "ar")
                    assert await return_route.get_attribute("target") is None
                    assert (await return_route.bounding_box())["height"] >= 44
                    assert await return_route.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if i == 2 and engine.name == "chromium" and width == 390:
                        await return_route.screenshot(path=output / "arabic-demo-return-link-390.png",
                                                      animations="disabled")
                    await return_route.press("Enter")
                    await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#" + fragment)
                    returned_summary = page.locator("#" + fragment)
                    await expect(returned_summary).to_be_in_viewport()
                    await expect(returned_summary).to_be_focused()
                    if await returned_summary.locator("..").get_attribute("open") is None:
                        await page.keyboard.press("Enter")
                    await expect(returned_summary.locator("..").get_by_role("link")).to_have_count(3)
                    if i == 2 and engine.name == "chromium" and width == 390:
                        await returned_summary.locator("..").screenshot(
                            path=output / "arabic-demo-return-choices-390.png", animations="disabled")
                    assert len(page.context.pages) == 1 and not external_demonstrations
                    print(engine.name, width, scale, scripts, target, flush=True)
                    await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
