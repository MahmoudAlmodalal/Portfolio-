"""The CV offers explicit printing, with a browser-menu fallback."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for filename in ("professional-cv.html", "resume.html"):
                for width, scripts in ((320, False), (390, True), (1440, True)):
                    page = await browser.new_page(viewport={"width": width, "height": 844},
                                                  reduced_motion="reduce", java_script_enabled=scripts)
                    await page.route("https://**/*", lambda route: route.abort())
                    if scripts:
                        await page.add_init_script("window.printCalls = 0; window.print = () => window.printCalls++;")
                    await page.goto((ROOT / filename).as_uri())
                    toolbar = page.get_by_role("navigation", name="CV navigation")
                    button = toolbar.get_by_role("button", name="Print or save as PDF")
                    versions = toolbar.get_by_role("group", name="CV versions")
                    label, alternate = (("CV with portrait", "Text-only CV") if filename == "professional-cv.html"
                                        else ("Text-only CV", "CV with portrait"))
                    current = versions.locator("[aria-current=page]")
                    await expect(current).to_have_text(f"{label} Current view")
                    await expect(versions.get_by_role("link", name=alternate, exact=True)).to_be_visible()
                    assert await versions.evaluate("""el => [...el.children].every(child => {
                        const b = child.getBoundingClientRect();
                        return b.left >= 0 && b.right <= innerWidth + 1;
                    })""")
                    if scripts:
                        assert await page.evaluate("window.printCalls") == 0
                        await expect(button).to_have_accessible_description(
                            "Choose Save as PDF in the print window to keep a copy."
                        )
                        assert await button.evaluate("b => b.offsetHeight") >= 44
                        await button.press("Enter")
                        await expect(button).to_be_focused()
                        assert await page.evaluate("window.printCalls") == 1
                    else:
                        await expect(button).to_have_count(0)
                        await expect(toolbar.get_by_text("Use your browser’s Print menu", exact=False)).to_be_visible()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and filename == "professional-cv.html" and width != 1440:
                        await toolbar.screenshot(path=output / f"cv-print-controls-{width}.png", animations="disabled")
                    if engine.name == "chromium" and filename == "resume.html" and width == 390:
                        await versions.screenshot(path=output / "cv-current-text-view-390.png", animations="disabled")
                    await page.emulate_media(media="print")
                    await expect(toolbar).to_be_hidden()
                    await page.close()
            print(f"{engine.name}: both CV types print on explicit activation and have a no-script fallback")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
