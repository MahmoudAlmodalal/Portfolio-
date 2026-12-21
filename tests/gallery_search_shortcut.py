"""The gallery's search shortcut skips the examples without clearing a query."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
START = (ROOT / 'index.html').as_uri() + '?find=clientMORE#projects'


async def main():
    output = ROOT / 'qa-artifacts'
    output.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (320, True), (1440, True)):
                page = await browser.new_page(viewport={'width': width, 'height': 900},
                                              java_script_enabled=scripts, reduced_motion='reduce')
                await page.route('https://**/*', lambda route: route.abort())
                await page.goto(START)
                if width == 320:
                    await page.add_style_tag(content='html { font-size: 200% !important; }')
                shortcut = page.get_by_role('link', name='Go to project search')
                await expect(page.get_by_role('link', name='أمثلة مختارة بالعربي')).to_be_visible()
                if not scripts:
                    await expect(shortcut).to_be_hidden()
                    await page.close()
                    continue
                field = page.get_by_role('searchbox', name='Find a project')
                await expect(field).to_have_value('clientMORE')
                actions = page.locator(".gallery-heading-actions a:visible")
                if width == 320:
                    # Enlarged type gets full-width rows instead of splitting words
                    # into fragments in three fixed-width columns.
                    boxes = await actions.evaluate_all("""links => links.map(a => {
                        const box = a.getBoundingClientRect();
                        return {x: box.x, right: box.right, top: box.top, width: box.width,
                                fit: a.scrollWidth <= a.clientWidth + 1};
                    })""")
                    assert len(boxes) == 3, boxes
                    assert len({round(box["top"]) for box in boxes}) == 3, boxes
                    assert all(box["x"] >= -1 and box["right"] <= width + 1 and box["width"] >= 220
                               and box["fit"] for box in boxes), boxes
                await shortcut.focus()
                assert await shortcut.evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    return r.height >= 44 && r.left >= -1 && r.right <= innerWidth + 1;
                }""")
                assert await shortcut.evaluate("""el => {
                    const words = el.querySelector('.gallery-search-route-label').getBoundingClientRect();
                    const arrow = el.querySelector('[aria-hidden="true"]').getBoundingClientRect();
                    return arrow.left >= words.right - 1 && arrow.top < words.bottom &&
                           arrow.bottom > words.top;
                }"""), (engine.name, width)
                if engine.name == 'chromium' and width == 320:
                    await page.locator('.gallery-heading-actions').screenshot(
                        path=output / 'gallery-search-shortcut-320-200pct.png', animations='disabled')
                if engine.name == 'chromium' and width == 390:
                    await page.locator('.gallery-heading-actions').screenshot(
                        path=output / 'gallery-search-shortcut-390.png', animations='disabled')
                await shortcut.press('Enter')
                await expect(page).to_have_url(START.replace('#projects', '#project-search'))
                await expect(field).to_be_focused()
                await expect(field).to_be_in_viewport()
                await expect(field).to_have_value('clientMORE')
                await page.wait_for_function("""() => {
                    const field = document.getElementById('project-search');
                    const bounds = field.getBoundingClientRect();
                    const header = document.getElementById('site-nav').getBoundingClientRect().bottom;
                    const dock = document.getElementById('mobile-dock').getBoundingClientRect();
                    return bounds.top >= header && bounds.bottom <= (dock.height ? dock.top : innerHeight);
                }""")
                assert await page.evaluate('document.documentElement.scrollWidth === innerWidth')
                if engine.name == 'chromium' and width == 390:
                    await page.locator('#project-search-ui').screenshot(
                        path=output / 'gallery-search-focused-390.png', animations='disabled')
                await page.go_back()
                await expect(page).to_have_url(START)
                await expect(field).to_have_value('clientMORE')
                await shortcut.click()
                await expect(page).to_have_url(START.replace('#projects', '#project-search'))
                await expect(field).to_be_focused()
                await expect(field).to_be_in_viewport()
                await page.close()
            await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
