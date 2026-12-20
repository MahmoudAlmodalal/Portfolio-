"""Visitors can try a bilingual task search without typing."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(HOME + "?work=ai&find=clientMORE#projects")
                starters = page.get_by_role("group", name="Try a search by task")
                default_markup = page.locator(".project-search-starters")
                if not scripts:
                    await expect(default_markup).to_be_hidden()
                    await page.close()
                    continue
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                if width <= 600:
                    await expect(starters).to_be_hidden()
                    await page.locator("#project-shortcuts > summary").press("Enter")
                starter_panel = page.locator(".project-search-starter-panel")
                toggle = starter_panel.locator("summary")
                await expect(starters).to_be_hidden()
                await toggle.press("Enter")
                await expect(starters).to_be_visible()
                field = page.get_by_role("searchbox", name="Find a project")
                assert await starters.evaluate("""el => [...el.querySelectorAll('button')].every(btn => {
                    const r = btn.getBoundingClientRect();
                    return r.height >= 44 && r.left >= 0 && r.right <= innerWidth + 1;
                })""")
                for label, query, slug in (
                    ("تنظيم المواعيد", "تنظيم المواعيد", "case-2wash"),
                    ("School attendance", "attendance", "case-edutracker"),
                    ("فرز الفواتير", "فرز الفواتير", "case-doc-sorter"),
                ):
                    await starters.get_by_role("button", name=label, exact=True).press("Enter")
                    await expect(field).to_have_value(query)
                    await expect(field).to_be_focused()
                    await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
                    card = page.locator("#" + slug)
                    await expect(card).to_be_visible()
                    assert "find=" not in page.url and "work=" not in page.url
                    await field.press("Enter")
                    await expect(card.locator(".project-title")).to_be_focused()
                if engine.name == "chromium" and width in (390, 1440):
                    await starters.get_by_role("button").first.focus()
                    await expect(starters).to_be_in_viewport()
                    await starters.screenshot(path=out / f"search-starters-{width}.png", animations="disabled")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
