"""Keyboard visitors can bypass the header and go straight to work examples."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("en", "index.html", "projects", ["Skip to content", "Skip to contact", "Skip to work examples"]),
    ("ar", "ar.html", "samples", ["انتقل إلى المحتوى", "انتقل إلى التواصل", "انتقل إلى أمثلة الأعمال"]),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for js, width in ((False, 390), (True, 320)):
                for lang, file, target, labels in CASES:
                    # Do not carry focus or history over from the previous locale.
                    page = await browser.new_page(viewport={"width": width, "height": 844},
                                                  java_script_enabled=js, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    url = (ROOT / file).as_uri()
                    await page.goto(url)
                    await page.bring_to_front()
                    print(f"{engine.name} {lang} width={width} scripts={js}", flush=True)
                    if width == 320:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    # Start at the document entry point, independent of the
                    # headless browser's own toolbar/initial tab state.
                    await page.locator("body").evaluate("""body => {
                        body.tabIndex = -1;
                        body.focus({preventScroll: true});
                    }""")
                    await expect(page.locator("body")).to_be_focused()
                    for label in labels:
                        await page.keyboard.press("Tab")
                        skip = page.get_by_role("link", name=label, exact=True)
                        await expect(skip).to_be_focused()
                    b = await skip.bounding_box()
                    assert b and b["height"] >= 44 and b["x"] >= 0 and b["x"] + b["width"] <= width + 1, (
                        engine.name, lang, width, b
                    )
                    await expect(skip).to_be_in_viewport(ratio=1)
                    if engine.name == "chromium" and width == 390:
                        await skip.screenshot(path=output / f"gallery-skip-{lang}-390.png", animations="disabled")
                    await skip.press("Enter")
                    await expect(page).to_have_url(url + "#" + target)
                    selected = page.locator("#" + target)
                    await expect(selected).to_be_focused()
                    heading = selected.get_by_role("heading", level=2).first
                    await expect(heading).to_be_in_viewport()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
