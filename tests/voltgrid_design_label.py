"""The public design page is distinct from a real energy dashboard."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-electricalpower-voltgrid"
DESIGN = "https://mahmoudalmodalal.github.io/ElectricalPower/"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if width == 320:
                    await page.locator("html").evaluate(
                        "el => el.style.setProperty('font-size', '200%', 'important')")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.get_by_role("article", name="ElectricalPower / VoltGrid")
                await expect(card.locator(".project-media-type")).to_have_text("Presentation mockup")
                example = card.locator(".comparison-example")
                points = example.locator('dl[aria-labelledby="voltgrid-reading-title"]')
                await expect(points.locator("dt")).to_have_text(["Needed now", "Available now", "Stored for later"])
                await expect(points.locator("dd")).to_have_text([
                    "Power people are using.", "Power the system can supply now.",
                    "Reserve energy, separate from current supply."])
                assert await points.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                layout = await points.evaluate("""el => {
                    const box = el.getBoundingClientRect();
                    const [needed, available, stored] = [...el.children].map(d => d.getBoundingClientRect());
                    return {stacked: available.top >= needed.bottom - 1,
                            storedBelow: stored.top >= Math.max(needed.bottom, available.bottom) - 1,
                            storedFull: Math.abs(stored.width - box.width) <= 1,
                            currentFull: [needed, available].every(row => Math.abs(row.width - box.width) <= 1)};
                }""")
                assert layout == {"stacked": width == 320, "storedBelow": True, "storedFull": True,
                                  "currentFull": width == 320}, (engine.name, width, layout)
                if width == 320:
                    # Content alone must fit above the fixed bottom bar
                    # once the visitor scrolls this part into view.
                    sizes = await points.evaluate("""el => ({
                        height: el.getBoundingClientRect().height,
                        available: document.querySelector('#mobile-dock').getBoundingClientRect().top - 80
                    })""")
                    assert sizes["height"] <= sizes["available"], (engine.name, sizes)
                if engine.name == "webkit" and width == 320:
                    # Align explicitly so the rendered proof is not clipped
                    # by the fixed dock when the block would otherwise fit.
                    await points.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                    await points.screenshot(path=output / "voltgrid-reading-points-webkit-320.png",
                                            animations="disabled")
                if engine.name == "chromium":
                    await points.screenshot(path=output / f"voltgrid-reading-points-{width}.png", animations="disabled")
                await expect(example).to_contain_text("does not display live electricity readings")
                link = card.get_by_role("link", name="Open design page", exact=True)
                await expect(link).to_have_attribute("href", DESIGN)
                await expect(link).to_have_attribute("target", "_blank")
                await link.focus()
                await expect(link).to_be_focused()
                if scripts:
                    await card.get_by_role("link", name="Enlarge preview of ElectricalPower / VoltGrid").press("Enter")
                    dialog = page.get_by_role("dialog", name="ElectricalPower / VoltGrid")
                    await expect(dialog.locator("#lightbox-view-description")).to_contain_text("does not show live")
                    await expect(dialog.get_by_role("link", name="Open design page")).to_have_attribute("href", DESIGN)
                    await page.keyboard.press("Escape")
                    await expect(dialog).to_be_hidden()
                else:
                    await expect(card.get_by_role("link", name="Open VoltGrid’s public design page")).to_have_attribute("href", DESIGN)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and not scripts:
                    image = card.locator("img")
                    await image.scroll_into_view_if_needed()
                    await image.evaluate("el => el.decode()")
                    await card.screenshot(path=output / "voltgrid-public-design-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: design destination and no-live-data description")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
