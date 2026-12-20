"""Language choices are available with the work, not only in the footer."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#projects"
AR = (ROOT / "ar.html").as_uri() + "#samples"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR)
                for section, heading, lang, label, url, dest_section in (
                    ("#samples", "#samples-heading", "en", "شوف أعمال أكثر بالإنجليزي", EN, "#projects"),
                    ("#projects", "#projects h2", "ar", "أمثلة مختارة بالعربي", AR, "#samples"),
                ):
                    await expect(page.locator(heading)).to_be_in_viewport()
                    switch = page.locator(section).get_by_role("link", name=label, exact=True)
                    await expect(switch).to_have_attribute("hreflang", lang)
                    await switch.focus()
                    await expect(switch).to_be_focused()
                    assert await switch.evaluate("""a => {
                        const b = a.getBoundingClientRect();
                        return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                    }""")
                    if engine.name == "chromium" and width == 390:
                        if lang == "en":
                            await page.locator(heading).scroll_into_view_if_needed()
                            await page.screenshot(path=output / "gallery-language-ar-390.png", animations="disabled")
                        else:
                            await page.locator(".projects-heading").screenshot(
                                path=output / "gallery-language-en-390.png", animations="disabled")
                    await switch.press("Enter")
                    await expect(page).to_have_url(url)
                    await expect(page.locator(dest_section)).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.go_back()
                await expect(page).to_have_url(EN)
                await expect(page.locator("#projects h2")).to_be_in_viewport()
                await page.close()
                if width != 320:
                    for scripts in (False, True):
                        case_page = await browser.new_page(viewport={"width": width, "height": 900},
                                                          reduced_motion="reduce", java_script_enabled=scripts)
                        await case_page.route("https://**/*", lambda route: route.abort())
                        home = EN.split("#")[0]
                        for slug in ("2wash", "edutracker", "noor-al-huda", "clientmore"):
                            await case_page.goto(home + "#case-" + slug)
                            await case_page.wait_for_load_state("domcontentloaded")
                            card = case_page.locator("#case-" + slug)
                            link = card.get_by_role("link", name="Choose another example", exact=True)
                            panel = case_page.locator("#project-shortcuts")
                            if scripts and width == 390:
                                # A same-page visit can retain the open chooser from the
                                # preceding case. Close it the way a visitor can, then
                                # check that each return link reopens a closed chooser.
                                if await panel.get_attribute("open") is not None:
                                    await panel.locator(":scope > summary").press("Enter")
                                await expect(panel).not_to_have_attribute("open", "")
                            assert await link.evaluate("a => a.getBoundingClientRect().height >= 44")
                            await link.focus()
                            await expect(link).to_be_focused()
                            await case_page.keyboard.press("Enter")
                            await expect(case_page).to_have_url(home + "#project-shortcuts")
                            await expect(panel).to_have_attribute("open", "")
                            await expect(panel).to_be_focused()
                            await expect(panel).to_be_in_viewport()
                            await expect(panel.get_by_role("link", name="Online booking 2Wash")).to_be_visible()
                            if engine.name == "chromium" and scripts and width == 390 and slug == "2wash":
                                await panel.screenshot(
                                    path=output / "english-example-chooser-return-390.png", animations="disabled")
                            await case_page.go_back()
                            await expect(case_page).to_have_url(home + "#case-" + slug)
                        await case_page.close()
                print(f"{engine.name} {width}px: gallery languages, return to example chooser and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
