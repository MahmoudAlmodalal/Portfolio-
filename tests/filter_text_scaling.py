"""Keep category controls readable on a narrow page with enlarged text."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for name, engine in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto((ROOT / "index.html").as_uri() + "#projects")
            group = page.get_by_role("group", name="Project categories")
            options = group.get_by_role("button")
            await expect(options).to_have_count(4)
            layout = """buttons => buttons.map(b => {
                const box = b.getBoundingClientRect();
                return {x: box.x, y: box.y, width: box.width, height: box.height};
            })"""
            small = await options.evaluate_all(layout)
            assert max(b["y"] for b in small) - min(b["y"] for b in small) <= 1, (name, small)
            if name == "chromium":
                await group.scroll_into_view_if_needed()
                await expect(group).to_be_in_viewport(ratio=1)
                await group.screenshot(path=output / "chromium-filter-default-text-390.png", animations="disabled")
            async def text_layout(percentage, columns):
                style = await page.add_style_tag(
                    content=f"html {{ font-size: {percentage}% !important; }}"
                )
                await page.wait_for_function(
                    r"""([el, columns]) => {
                        const box = getComputedStyle(el);
                        return box.gridTemplateColumns.trim().split(/\s+/).length === columns;
                    }""",
                    arg=[await group.element_handle(), columns],
                )
                return style

            medium = await text_layout(150, 2)
            await medium.evaluate("el => el.remove()")
            await text_layout(200, 1)
            boxes = await options.evaluate_all(layout)
            assert all(abs(b["x"] - boxes[0]["x"]) <= 1 for b in boxes), (name, boxes)
            assert all(b["y"] >= a["y"] + a["height"] for a, b in zip(boxes, boxes[1:])), (name, boxes)
            assert all(b["width"] >= 44 and b["height"] >= 44 for b in boxes), (name, boxes)
            for option in await options.all():
                assert await option.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            ai = options.get_by_text("AI & automation", exact=True)
            await ai.press("Enter")
            await expect(ai).to_have_attribute("aria-pressed", "true")
            assert await ai.evaluate("""button => {
                const text = button.firstChild;
                const end = text.textContent.length;
                const range = document.createRange();
                range.setStart(text, end - 'automation'.length);
                range.setEnd(text, end);
                return range.getClientRects().length === 1;
            }""")
            await expect(page.locator("#case-clientmore")).to_be_visible()
            if name == "chromium":
                await group.scroll_into_view_if_needed()
                await expect(group).to_be_in_viewport(ratio=1)
                await group.screenshot(path=output / "chromium-filter-large-text-390.png", animations="disabled")
            print(f"{name}: 4/2/1 columns at 100/150/200%; no word break in the selected AI filter")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
