"""Give the field its full width when the phone uses enlarged text."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#projects"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, zoom in ((320, 100), (320, 200), (390, 100), (390, 200), (1440, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                await page.evaluate("zoom => document.documentElement.style.setProperty('font-size', zoom + '%', 'important')", zoom)
                await page.wait_for_function("pixels => parseFloat(getComputedStyle(document.documentElement).fontSize) === pixels",
                                             arg=zoom * .16)
                search = page.get_by_role("searchbox", name="Find a project")
                clear = page.locator("#project-search-clear")
                row = page.locator(".project-search-row")
                await expect(search).to_have_accessible_description(
                    "Try appointments or تنظيم المواعيد. Press Enter to go to the first match. "
                    "Search by task, not by customer name or order number. A shared link can include what you type.")
                guide = page.locator("#project-search-keyboard")
                await expect(guide).to_have_text("Press Enter to go to the first match.")
                await expect(guide).to_be_visible()
                guide_fits = await guide.evaluate("""guide => {
                    const field = document.querySelector('#project-search');
                    const rect = guide.getBoundingClientRect();
                    const range = document.createRange();
                    range.selectNodeContents(guide);
                    const lines = Array.from(range.getClientRects());
                    return lines.length > 0 && rect.bottom <= field.getBoundingClientRect().top + 1
                        && lines.every(line => line.left >= rect.left - 1 && line.right <= rect.right + 1);
                }""")
                assert guide_fits, (engine.name, width, zoom)
                privacy = page.locator("#project-search-privacy")
                await expect(privacy).to_be_hidden()
                await search.focus()
                await expect(search).to_be_focused()
                await expect(privacy).to_be_visible()
                assert await privacy.evaluate("""el => {
                    const row = document.querySelector('.project-search-row').getBoundingClientRect();
                    return el.getBoundingClientRect().top >= row.bottom - 1 && el.scrollWidth <= el.clientWidth + 1;
                }"""), (engine.name, width, zoom)
                await search.fill("EduTracker")
                await expect(page.locator("#case-edutracker")).to_be_visible()
                web = page.get_by_role("button", name="Web & design")
                # A pointer press blurs the search field before the click;
                # the category must remain in place and receive that click.
                await web.click()
                await expect(privacy).to_be_visible()
                await expect(page.get_by_role("button", name="Search all categories")).to_be_visible()
                await page.get_by_role("button", name="Search all categories").click()
                await expect(page.locator("#case-edutracker")).to_be_visible()
                example = page.locator("#project-search-hint bdi")
                await expect(example).to_have_attribute("lang", "ar")
                await expect(example).to_have_text("تنظيم المواعيد")
                english_example = page.locator('#project-search-hint [lang="en"]')
                await expect(english_example).to_have_text("appointments")
                await expect(english_example).to_have_css("font-weight", "700")
                await search.fill(await english_example.inner_text())
                await expect(page.locator(".project-card:visible .project-title")).to_have_text(["2Wash"])
                await search.fill(await example.inner_text())
                await expect(page.locator("#case-2wash")).to_be_visible()
                # A non-replaced inline span has no client width. Compare
                # the actual line boxes against the block that wraps them.
                hint_layout = await example.evaluate("""example => {
                    const hint = example.closest('#project-search-hint');
                    const note = hint.closest('.projects-heading-note');
                    const {left, right} = note.getBoundingClientRect();
                    const english = hint.querySelector('[lang="en"]');
                    const lines = [...hint.getClientRects(), ...english.getClientRects(), ...example.getClientRects()]
                        .filter(rect => rect.width > 0)
                        .map(({left, right}) => ({left, right}));
                    return {left, right, lines};
                }""")
                assert hint_layout["lines"] and all(
                    line["left"] >= hint_layout["left"] - 1 and line["right"] <= hint_layout["right"] + 1
                    for line in hint_layout["lines"]
                ), (engine.name, width, zoom, hint_layout)
                await expect(clear).to_be_enabled()
                # Read the three boxes in one frame: filling the field can
                # scroll while fonts and images earlier in the page settle.
                field, control, group = await row.evaluate("""row => [
                    row.querySelector('input'), row.querySelector('button'), row
                ].map(node => node.getBoundingClientRect().toJSON())""")
                assert control["height"] >= 44, (engine.name, width, zoom, control)
                if width <= 320 or (width == 390 and zoom == 200):
                    assert control["y"] >= field["y"] + field["height"], (engine.name, width, group)
                    assert abs(field["width"] - group["width"]) < 1, (engine.name, width, zoom, field, group)
                else:
                    assert field["x"] + field["width"] <= control["x"] + 1, (engine.name, width, field, control)
                    assert abs(control["y"] + control["height"] / 2 - field["y"] - field["height"] / 2) <= 3, (
                        engine.name, width, field, control)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (320, 390):
                    await page.locator("#project-search-ui").screenshot(
                        path=output / f"gallery-search-{width}-{zoom}pct.png", animations="disabled")
                if engine.name == "chromium" and width == 320:
                    await page.locator(".projects-heading").screenshot(
                        path=output / f"gallery-search-language-hint-320-{zoom}pct.png", animations="disabled")
                await clear.press("Enter")
                await expect(search).to_be_focused()
                await expect(search).to_have_value("")
                await expect(clear).to_be_disabled()
                if width <= 400:
                    await expect(clear).to_be_hidden()
                await expect(page.get_by_role("status").filter(has_text="Showing 10 of 24 projects")).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px {zoom}%: clear works by keyboard and layout is readable")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
