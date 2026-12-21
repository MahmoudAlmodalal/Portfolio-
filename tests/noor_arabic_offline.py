"""Arabic Noor case keeps losing connection distinct from losing the edit."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#example-noor-ar"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((320, True, 200), (390, False, 100), (1440, False, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.locator("html").evaluate(
                        "el => el.style.setProperty('font-size', '200%', 'important')")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                section = page.locator("#example-noor-ar")
                note = section.locator(".noor-offline-example")
                toggle = note.locator("summary")
                await expect(toggle).to_have_text("لو النت انقطع وأنا بسجّل الحضور؟")
                assert await toggle.evaluate("el => el.getBoundingClientRect().height >= 44")
                await expect(note.get_by_role("list")).to_have_count(0)
                await toggle.focus()
                await expect(toggle).to_be_focused()
                await toggle.press("Enter")
                await expect(note).to_have_attribute("open", "")
                await expect(note.get_by_role("listitem").locator("strong")).to_have_text([
                    "انحفظ على هالجهاز", "ما انحفظ"])
                await expect(note.get_by_role("listitem").first).to_contain_text("لسه ما وصل لسجلّ المركز")
                await expect(note.get_by_role("listitem").last).to_contain_text("ما بيظهر إنه محفوظ")
                assert await note.evaluate("""el => [el, ...el.querySelectorAll('summary, li')].every(row => {
                    const bounds = row.getBoundingClientRect();
                    return row.scrollWidth <= row.clientWidth + 1 && bounds.left >= -1 &&
                        bounds.right <= innerWidth + 1;
                })"""), (engine.name, width, scale)
                await expect(section.get_by_role("link", name="التفاصيل بالإنجليزي")).to_have_attribute(
                    "href", "index.html#case-noor-al-huda")
                if engine.name == "chromium" and width in (390, 1440):
                    await note.screenshot(path=output / f"noor-offline-ar-{width}.png", animations="disabled")
                await toggle.press("Enter")
                await expect(note.get_by_role("list")).to_have_count(0)
                print(f"{engine.name} {width}px {scale}% JS={scripts}: Arabic offline labels", flush=True)
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
