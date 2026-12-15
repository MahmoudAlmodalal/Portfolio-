"""The Arabic case photos link to the actual saved originals, not external sites."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CASES = (
    ("booking", "2Wash", "2wash.webp"),
    ("edutracker", "EduTracker", "edutracker.webp"),
    ("clientmore", "clientMORE", "clientmore.webp"),
    ("andalusia", "أندلسيا", "andalusia-cms.webp"),
    ("souqi", "سوقي", "souqi-market.webp"),
    ("doc-sorter", "التجربة", "docu-sort.webp"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (390, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 860},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                for key, name, filename in CASES:
                    figure = page.locator(f"#example-{key}-ar figure")
                    link = figure.get_by_role("link", name=f"كبّر لقطة {name}", exact=True)
                    await expect(link).to_have_attribute("href", f"images/live/{filename}")
                    await link.focus()
                    await expect(link).to_be_focused()
                    assert await link.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                    }""")
                    if not scripts and key == "edutracker":
                        if engine.name == "chromium":
                            await figure.locator("img").evaluate("im => im.decode()")
                            await figure.screenshot(path=output / "arabic-enlarge-saved-image-390.png",
                                                    animations="disabled")
                        await page.keyboard.press("Enter")
                        await expect(page).to_have_url((ROOT / "images/live" / filename).as_uri())
                        assert await page.locator("img").evaluate("im => im.naturalWidth === 1200")
                        await page.go_back()
                        await expect(page).to_have_url(URL)
                    if scripts:
                        await expect(link).to_have_attribute("aria-haspopup", "dialog")
                        await link.press("Enter")
                        await expect(page).to_have_url(URL)
                        dialog = page.get_by_role("dialog")
                        await expect(dialog).to_be_visible()
                        close = dialog.get_by_role("button", name="سكّر المعاينة", exact=True)
                        await expect(close).to_be_focused()
                        hit_box = await close.bounding_box()
                        assert hit_box and hit_box["height"] >= 44 and hit_box["width"] >= 44, (
                            engine.name, width, key, hit_box)
                        picture = dialog.get_by_role("img")
                        await expect(picture).to_be_visible()
                        await expect(picture).to_have_attribute("src", (ROOT / "images/live" / filename).as_uri())
                        await expect(dialog.get_by_role("link", name="افتح ملف الصورة الأصلي")).to_have_attribute(
                            "href", (ROOT / "images/live" / filename).as_uri())
                        box = await dialog.bounding_box()
                        assert box and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                        if engine.name == "chromium" and width == 390 and key == "doc-sorter":
                            await page.screenshot(path=output / "arabic-image-in-page-390.png", animations="disabled")
                        if key == "doc-sorter" and width == 390:
                            # A synthetic missing local image is enough to
                            # exercise the recovery UI without touching the real asset.
                            await picture.evaluate("img => img.src = 'images/live/qa-missing-zoom-image.webp'")
                            retry = dialog.get_by_role("button", name="جرّب تحميل الصورة مرة ثانية")
                            await expect(retry).to_be_visible()
                            await expect(dialog.get_by_role("status")).to_contain_text("ما قدرنا نعرض الصورة")
                            await expect(close).to_be_focused()
                            if engine.name == "chromium":
                                await page.screenshot(path=output / "arabic-image-retry-390.png",
                                                      animations="disabled")
                            await retry.press("Enter")
                            await expect(picture).to_be_visible()
                            await expect(picture).to_have_attribute("src", (ROOT / "images/live" / filename).as_uri())
                            await expect(retry).to_have_count(0)
                            await expect(close).to_be_focused()
                        if key == "doc-sorter":
                            await close.press("Enter")
                        else:
                            await page.keyboard.press("Escape")
                        await expect(dialog).to_be_hidden()
                        await expect(link).to_be_focused()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: six saved images, native fallback, dialog and focus")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
