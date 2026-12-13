"""Check comfortable labels and native phone navigation with or without JavaScript."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((320, True, 100), (320, True, 200), (390, False, 100), (390, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 750}, java_script_enabled=scripts,
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#hero")
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                dock = page.get_by_role("navigation", name="Mobile bottom navigation")
                links = dock.get_by_role("link")
                await expect(links).to_have_count(6)
                await expect(dock.locator(".dock-label")).to_have_text(
                    ["Work", "Services", "Process", "About", "Contact", "Top"]
                )
                for item in await links.all():
                    assert await item.evaluate("""a => {
                        const link = a.getBoundingClientRect();
                        const label = a.querySelector('.dock-label');
                        const box = label.getBoundingClientRect();
                        const font = getComputedStyle(label);
                        return link.width >= 44 && link.height >= 44 &&
                            box.left >= link.left && box.right <= link.right &&
                            parseFloat(font.fontSize) >= 11 && font.textTransform === 'none';
                    }""")
                process = dock.get_by_role("link", name="How I work")
                await process.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#process")
                await expect(page.locator("#process-title")).to_be_in_viewport()
                if scripts:
                    await expect(process).to_have_attribute("aria-current", "location")
                    await expect(process.locator(".dock-label")).to_have_css("text-decoration-line", "underline")
                if engine.name == "chromium" and scripts and scale == 100:
                    await dock.screenshot(path=output / f"mobile-navigation-labels-{width}.png", animations="disabled")
                await dock.get_by_role("link", name="Back to top").press("Enter")
                await expect(page).to_have_url(URL + "#hero-title")
                await expect(page.locator("#hero-title")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: six labels, route, and return")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
