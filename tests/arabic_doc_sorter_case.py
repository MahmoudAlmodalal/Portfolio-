"""Show an Arabic file-sorting example without opening the demo or using files."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
AR = (ROOT / "ar.html").as_uri()
EN = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR + "#sample-chooser")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                await page.get_by_role("link", name="ترتيب الملفات", exact=True).press("Enter")
                await expect(page).to_have_url(AR + "#example-doc-sorter-ar")
                card = page.get_by_role("article", name="Doc-sorter", exact=True)
                await expect(card).to_be_focused()
                steps = card.locator(".event-journey")
                await expect(steps.locator("code")).to_have_text(["invoice.pdf", "expenses.xlsx"])
                await expect(steps).to_contain_text("بدون ما ترفع ملفاتك أو تغيّرها")
                await expect(card.get_by_role("link", name="افتح صفحة التجربة")).to_have_attribute(
                    "href", "https://mahmoudalmodalal.github.io/docu-sort/")
                await expect(card.get_by_role("link", name="كبّر لقطة التجربة")).to_have_attribute(
                    "href", "images/live/docu-sort.webp")
                if engine.name == "chromium" and not scripts:
                    await card.locator("img").evaluate("image => image.decode()")
                    await card.screenshot(path=output / "arabic-doc-sorter-390.png", animations="disabled")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await card.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN + "#case-doc-sorter")
                english = page.locator("#case-doc-sorter")
                link = english.get_by_role("link", name="المثال بالعربي")
                await expect(link).to_have_attribute("href", "ar.html#example-doc-sorter-ar")
                await link.press("Enter")
                await expect(page).to_have_url(AR + "#example-doc-sorter-ar")
                if scripts:
                    await card.get_by_role("link", name="بدي مشروع مشابه").press("Enter")
                    await expect(page).to_have_url(AR + "#contact")
                    await expect(page.locator("#brief-example-title")).to_have_text("Doc-sorter")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: file examples and reciprocal language route")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
