"""Printing offers a plain-language summary, independent of gallery filters."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
FEATURED = ["2Wash", "EduTracker", "Noor Al-Huda", "clientMORE"]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (844, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if scripts:
                    await page.add_init_script("window.printCalls = 0; window.print = () => window.printCalls++;")
                await page.goto(URL + ("?find=Doc-sorter" if scripts else "") + "#projects")
                action = page.locator("#gallery-print-summary")
                button = page.locator("#projects").get_by_role("button", name="Print selected work")
                header = page.locator(".portfolio-print-header")
                await expect(header).to_be_hidden()
                fallback = page.locator(".gallery-print-noscript")
                route = page.get_by_role("link", name="One-page work summary", exact=True)
                await expect(route).to_have_count(1)
                dest_hash = "#gallery-print-summary" if scripts else "#gallery-print-fallback"
                await expect(route).to_have_attribute("href", dest_hash)
                box = await route.bounding_box()
                assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                if width == 390:
                    heading_actions = page.locator(".gallery-heading-actions")
                    await expect(heading_actions).not_to_contain_text('<a class="gallery-print-entry"', use_inner_text=True)
                    xs = await page.locator(".gallery-heading-actions a:visible").evaluate_all("""links =>
                        links.map(a => {
                            const b = a.getBoundingClientRect();
                            return {y: b.top, x: b.left, right: b.right, fits: a.scrollWidth <= a.clientWidth + 1};
                        })""")
                    assert len(xs) == (3 if scripts else 2), xs
                    assert max(a["y"] for a in xs) - min(a["y"] for a in xs) <= 1, xs
                    assert all(a["x"] >= -1 and a["right"] <= width + 1 and a["fits"] for a in xs), xs
                await route.focus()
                await expect(route).to_be_focused()
                if engine.name == "chromium" and width in (390, 1440) and not scripts:
                    await route.locator("xpath=ancestor::div[contains(@class, 'gallery-heading-actions')]").screenshot(
                        path=output / f"english-gallery-print-entry-nojs-{width}.png", animations="disabled")
                await route.press("Enter")
                await expect(page).to_have_url(URL + ("?find=Doc-sorter" if scripts else "") + dest_hash)
                destination = page.locator(dest_hash)
                await expect(destination).to_be_focused()
                await expect(destination).to_be_in_viewport()
                if scripts:
                    assert await page.evaluate("printCalls") == 0
                    await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("Doc-sorter")
                    if engine.name == "chromium" and width == 390:
                        await destination.screenshot(path=output / "english-gallery-print-entry-destination-390.png",
                                                     animations="disabled")
                if scripts:
                    await expect(fallback).to_have_count(0)
                    await expect(page.locator(".featured-projects")).to_be_hidden()
                    assert await page.evaluate("printCalls") == 0
                    await expect(button).to_have_accessible_description("Print or save a one-page summary of the four featured examples.")
                    assert (await button.bounding_box())["height"] >= 44
                    await expect(action).to_contain_text("The summary stays the same when you search.")
                    assert await action.evaluate("""panel => Boolean(document.querySelector('#case-doc-sorter')
                        .compareDocumentPosition(panel) & Node.DOCUMENT_POSITION_FOLLOWING)""")
                    assert await action.evaluate("el => el.scrollWidth <= el.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await action.screenshot(path=output / "english-gallery-print-action-390.png", animations="disabled")
                    await button.press("Enter")
                    await expect(button).to_be_focused()
                    assert await page.evaluate("printCalls") == 1
                    search = page.get_by_role("searchbox", name="Find a project")
                    await search.press("Escape")
                    await expect(search).to_have_value("")
                    assert await action.evaluate("panel => panel.previousElementSibling.matches('.featured-projects')")
                    await search.fill("Doc-sorter")
                    await expect(page.locator(".featured-projects")).to_be_hidden()
                    assert await page.evaluate("printCalls") == 1
                else:
                    await expect(action).to_be_hidden()
                    await expect(button).to_have_count(0)
                    await expect(fallback).to_be_visible()
                    await expect(fallback).to_contain_text("choose Save as PDF")
                    await expect(fallback).to_contain_text("four featured projects and my contact details")
                    assert await fallback.evaluate("el => el.scrollWidth <= el.clientWidth")
                    if engine.name == "chromium":
                        await fallback.screenshot(path=output / f"english-gallery-print-fallback-{width}.png",
                                                  animations="disabled")
                qr = page.locator(".portfolio-print-contact .print-site-qr img")
                await expect(qr).to_be_hidden()
                await page.emulate_media(media="print")
                await expect(action).to_be_hidden()
                await expect(fallback).to_be_hidden()
                await expect(qr).to_be_visible()
                await expect(qr).to_have_attribute("src", "images/portfolio-site-qr.svg")
                await expect(qr).to_have_attribute("loading", "eager")
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                             arg=await qr.element_handle(), timeout=5000)
                size = await qr.bounding_box()
                assert size and size["width"] >= 108 and size["height"] >= 108
                await expect(header).to_be_visible()
                titles = page.locator(".featured-project:visible h3")
                await expect(titles).to_have_text(FEATURED)
                await expect(page.locator(".featured-project:visible img:visible")).to_have_count(0)
                await expect(page.locator(".additional-projects-grid")).to_be_hidden()
                await expect(page.locator(".site-footer")).to_be_hidden()
                mail = page.locator(".portfolio-print-contact a").first
                await expect(mail).to_be_visible()
                assert await mail.inner_text() == await page.locator("#contact-email-address").text_content()
                if engine.name == "chromium" and scripts and width == 844:
                    pdf = await page.pdf(path=output / "selected-portfolio-print.pdf", prefer_css_page_size=True,
                                         display_header_footer=False)
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
                if engine.name == "chromium" and not scripts and width == 1440:
                    pdf = await page.pdf(path=output / "selected-portfolio-no-script.pdf", prefer_css_page_size=True,
                                         display_header_footer=False)
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
                await page.close()
                print(f"{engine.name} scripts={scripts}: four featured titles, public contact, no gallery chrome")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
