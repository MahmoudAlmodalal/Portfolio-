"""Check the sample file mapping and the distinction between preview and local copy."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-doc-sorter"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                case = page.get_by_role("article", name="Doc-sorter")
                example = case.locator(".archive-example")
                await expect(example).to_be_visible()
                for file, folder in (("invoice.pdf", "PDF folder"), ("expenses.xlsx", "XLSX folder")):
                    row = example.locator("dl > div").filter(has_text=file)
                    await expect(row.locator("dd")).to_have_text(folder)
                await expect(example).to_contain_text("without uploading or changing files")
                await expect(example).to_contain_text("leaves the originals in place")
                demo = case.get_by_role("link", name="Open demo page", exact=True)
                setup = case.get_by_role("link", name="Read setup instructions", exact=False)
                await expect(demo).to_have_attribute("href", "https://mahmoudalmodalal.github.io/docu-sort/")
                await expect(setup).to_have_attribute("href", "https://github.com/MahmoudAlmodalal/docu-sort#quick-start")
                await demo.focus()
                await page.keyboard.press("Tab")
                await expect(setup).to_be_focused()
                assert await example.evaluate(
                    "el => el.scrollWidth <= el.clientWidth && document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and not scripts:
                    img = case.locator("img")
                    await img.scroll_into_view_if_needed()
                    await img.evaluate("el => el.decode()")
                    await case.screenshot(path=output / "doc-sorter-example-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: file mapping, preview/copy distinction, and link order")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
