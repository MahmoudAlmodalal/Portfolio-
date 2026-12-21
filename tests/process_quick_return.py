"""After reading an answer, the same-page return brings the next question into reach."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PAGES = (
    ("index.html", "process-quick-answers-title", "Back to quick answers"),
    ("ar.html", "plan-quick-answers-title", "ارجع لقائمة الأسئلة السريعة"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
            browser = await engine.launch()
            for filename, title, label in PAGES:
                url = (ROOT / filename).as_uri()
                lang = "ar" if filename == "ar.html" else "en"
                for width, scripts, scale in ((320, True, 200), (390, False, 100),
                                              (1440, True, 100)):
                    page = await browser.new_page(
                        viewport={"width": width, "height": 900},
                        java_script_enabled=scripts, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto(url + "#" + title)
                    if scale == 200:
                        await page.locator("html").evaluate(
                            "el => el.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    heading = page.locator("#" + title)
                    shortcuts = heading.locator("..").get_by_role("link")
                    await expect(shortcuts).to_have_count(4)
                    for i in range(4):
                        source = shortcuts.nth(i)
                        fragment = await source.get_attribute("href")
                        print(engine.name, lang, width, scale, scripts, fragment, flush=True)
                        await source.focus()
                        await source.press("Enter")
                        await expect(page).to_have_url(url + fragment)
                        summary = page.locator(fragment)
                        await expect(summary).to_be_focused()
                        details = summary.locator("..")
                        if await details.get_attribute("open") is None:
                            await summary.press("Enter")
                        await expect(details).to_have_attribute("open", "")
                        back = details.get_by_role("link", name=label, exact=True)
                        await expect(back).to_have_attribute("href", "#" + title)
                        await expect(back).not_to_have_attribute("target", "_blank")
                        await back.focus()
                        box = await back.bounding_box()
                        assert box and box["height"] >= 44 and box["x"] >= -1
                        assert box["x"] + box["width"] <= width + 1, box
                        if i == 0 and engine.name == "chromium" and width == 390:
                            await page.screenshot(path=output / f"process-quick-return-{lang}-answer-390.png",
                                                  animations="disabled")
                        await back.press("Enter")
                        await expect(page).to_have_url(url + "#" + title)
                        await expect(heading).to_be_focused()
                        try:
                            await expect(heading).to_be_in_viewport()
                        except AssertionError:
                            print("Return geometry:", await heading.evaluate("""el => ({
                                rect: el.getBoundingClientRect().toJSON(), scrollY, innerHeight,
                                parent: el.parentElement.getBoundingClientRect().toJSON(),
                                counts: document.querySelectorAll('#' + el.id).length,
                                focused: document.activeElement === el
                            })"""), flush=True)
                            raise
                        await expect(heading).to_have_css("outline-style", "solid")
                        await expect(heading).to_have_css("outline-width", "2px")
                        await expect(details).to_have_attribute("open", "")
                        if i == 0 and engine.name == "chromium" and width in (390, 1440):
                            await page.screenshot(path=output / f"process-quick-return-{lang}-list-{width}.png",
                                                  animations="disabled")
                        await page.keyboard.press("Tab")
                        await expect(shortcuts.first).to_be_focused()
                    await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
