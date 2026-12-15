"""Arabic clients can print the same five highlights on one page."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CASES = ["2Wash", "EduTracker", "clientMORE", "أندلسيا", "سوقي"]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if scripts:
                    await page.add_init_script("window.printCalls = 0; window.print = () => window.printCalls++;")
                await page.goto(URL + "#example-souqi-ar")
                header = page.locator(".arabic-print-header")
                await expect(header).to_be_hidden()
                action = page.locator("#gallery-print-action")
                fallback = page.locator(".gallery-print-fallback")
                button = page.locator("#samples").get_by_role("button", name="اطبع مختارات الأعمال")
                if scripts:
                    await expect(action).to_be_visible()
                    await expect(action.locator("#print-arabic-note")).to_be_visible()
                    await expect(action.locator(".gallery-print-help")).to_contain_text("الحفظ كملف PDF")
                    await expect(fallback).to_have_count(0)
                    assert (await button.bounding_box())["height"] >= 44
                    if engine.name == "chromium" and width == 390:
                        await action.screenshot(path=output / "arabic-gallery-print-action-390.png", animations="disabled")
                    await expect(button).to_have_accessible_description("ملخّص بصفحة واحدة لخمسة أمثلة مع معلومات التواصل.")
                    assert await page.evaluate("printCalls") == 0
                    await button.press("Enter")
                    await expect(button).to_be_focused()
                    assert await page.evaluate("printCalls") == 1
                else:
                    await expect(action).to_be_hidden()
                    await expect(button).to_have_count(0)
                    await expect(fallback).to_contain_text("من قائمة المتصفح")
                    await expect(fallback).to_be_visible()
                    assert await fallback.evaluate("el => el.scrollWidth <= el.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await fallback.screenshot(path=output / "arabic-gallery-print-fallback-390.png", animations="disabled")
                qr = page.locator(".arabic-print-contact .print-site-qr img")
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
                await expect(page.locator("html")).to_have_attribute("dir", "rtl")
                await expect(page.locator(".sample-grid article:visible h3")).to_have_text(CASES)
                await expect(page.locator(".sample-grid img:visible")).to_have_count(0)
                await expect(page.locator(".site-footer-ar")).to_be_hidden()
                contact = page.locator(".arabic-print-contact")
                mail = contact.locator('a[href^="mailto:"]')
                await expect(mail).to_be_visible()
                public_site = contact.get_by_role("link", name="الموقع المنشور بالإنجليزي")
                await expect(public_site).to_have_attribute("href", "https://mahmoud-almoudalal.me/")
                await expect(contact.get_by_role("link")).to_have_count(2)
                assert await mail.inner_text() == await page.locator("#arabic-contact-email").text_content()
                if engine.name == "chromium" and scripts and width == 1440:
                    pdf = await page.pdf(path=output / "selected-portfolio-ar.pdf", prefer_css_page_size=True,
                                         display_header_footer=False)
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
                    assert b"https://mahmoud-almoudalal.me/" in pdf
                    assert b"https://mahmoud-almoudalal.me/ar.html" not in pdf
                await page.close()
                print(f"{engine.name} scripts={scripts}: 5 Arabic print cases and public contact")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
