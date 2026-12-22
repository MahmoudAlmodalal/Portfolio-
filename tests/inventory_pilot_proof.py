"""Show a verified inventory pilot without implying a deployment or customer data."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#skills"
RUN = "https://github.com/MahmoudAlmodalal/SmartStock-ERP-/actions/runs/49114270343"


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
                await page.goto(URL)
                proof = page.get_by_role("article", name="SmartStock: check a stock tool before real use")
                await expect(proof).to_contain_text("a separate test site")
                await expect(proof).to_contain_text("sample data, not customer records")
                await expect(proof).to_contain_text("not a live rollout")
                check = proof.locator(".pilot-restore-check")
                await expect(check).to_contain_text("12 units before the backup")
                await expect(check).to_contain_text("12 units in the separate test site after restoring")
                assert await check.evaluate("el => el.scrollWidth <= el.clientWidth")
                link = proof.get_by_role("link", name="See the pilot test results")
                await expect(link).to_have_attribute("href", RUN)
                await expect(link).to_have_attribute("rel", "noopener noreferrer")
                await expect(link).to_have_attribute("target", "_blank")
                await link.focus()
                await expect(link).to_be_focused()
                box = await link.bounding_box()
                assert box and box["height"] >= 44, (engine.name, width, box)
                assert await proof.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await proof.screenshot(path=output / "inventory-pilot-proof-390.png", animations="disabled")
                arabic = proof.get_by_role("link", name="شرح فحص الاستعادة بالعربي")
                await expect(arabic).to_have_attribute("hreflang", "ar")
                await page.keyboard.press("Tab")
                await expect(arabic).to_be_focused()
                target = await arabic.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, target)
                await arabic.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#restore-check-ar")
                restore = page.locator("#restore-check-ar")
                summary = restore.locator("#restore-check-ar-question")
                await expect(summary).to_be_in_viewport()
                example = restore.locator(".handover-scope")
                await expect(example).to_be_hidden()
                await summary.press("Enter")
                await expect(example).to_be_visible()
                for phrase in ("١٢ قطعة من منتج تجريبي", "فتح صورة المنتج", "ما بنحوّل للنظام الجديد"):
                    await expect(example).to_contain_text(phrase)
                steps = example.get_by_role("list", name="مثال افتراضي: استعادة مخزون منتج")
                await expect(steps.get_by_role("listitem").locator("strong")).to_have_text(
                    ["قبل النسخ:", "بعد الاستعادة:", "قرار النقل:"])
                await expect(steps.get_by_role("listitem").last).to_contain_text("العدد صحيح بس الصورة ما فتحت")
                await expect(example.locator(".handover-recheck")).to_contain_text("مش دليل إن كل المنتجات رجعت")
                assert await steps.evaluate("el => [el, ...el.children].every(row => row.scrollWidth <= row.clientWidth + 1)")
                layout = await steps.get_by_role("listitem").evaluate_all("""rows => rows.map(row => {
                    const box = row.getBoundingClientRect();
                    return {x: box.x, top: box.top, bottom: box.bottom, right: box.right};
                })""")
                assert all(x["x"] >= -1 and x["right"] <= width + 1 for x in layout), layout
                if width == 1440:
                    assert len({round(x["top"]) for x in layout}) == 1, layout
                    assert layout[0]["x"] > layout[1]["x"] > layout[2]["x"], layout
                else:
                    assert layout[0]["bottom"] <= layout[1]["top"]
                    assert layout[1]["bottom"] <= layout[2]["top"]
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (390, 1440):
                    await restore.screenshot(path=output / f"arabic-restore-check-{width}.png", animations="disabled")
                updates = restore.locator(".restore-after-copy")
                await expect(updates.locator("p")).to_be_hidden()
                await updates.locator("summary").press("Enter")
                await expect(updates.locator("p")).to_be_visible()
                await expect(updates.locator("p")).to_contain_text("البيعة مسجّلة مرة واحدة")
                await expect(updates.locator("p")).to_contain_text("١١ قطعة مش ١٢")
                assert await updates.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await updates.screenshot(path=output / "restore-post-backup-ar-390.png", animations="disabled")
                language_link = restore.get_by_role("link", name="Restore check in English")
                await expect(language_link).to_have_attribute("hreflang", "en")
                assert (await language_link.bounding_box())["height"] >= 44
                await language_link.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#restore-check-en")
                question = page.locator("#restore-check-en")
                details = question.locator("..")
                await expect(details.locator("p").last).to_be_hidden()
                await question.press("Enter")
                await expect(details.locator("p").last).to_contain_text("repeat the check before moving over")
                await expect(details.locator("p").last).to_be_visible()
                assert await details.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width in (390, 1440):
                    await details.screenshot(path=output / f"restore-photo-check-en-{width}.png", animations="disabled")
                late_sale = page.locator(".restore-after-copy")
                await expect(late_sale.locator("p")).to_be_hidden()
                await late_sale.locator("summary").press("Enter")
                await expect(late_sale.locator("p")).to_be_visible()
                await expect(late_sale.locator("p")).to_contain_text("that sale once")
                await expect(late_sale.locator("p")).to_contain_text("11 units, not 12")
                assert await late_sale.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 1440:
                    await late_sale.screenshot(path=output / "restore-post-backup-en-1440.png", animations="disabled")
                await page.go_back()
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#restore-check-ar")
                if not await restore.evaluate("el => el.open"):
                    await summary.press("Enter")
                bridge = restore.locator(".restore-pilot-route")
                pilot = bridge.get_by_role("link", name="شوف فحص SmartStock (بالإنجليزي)", exact=True)
                await expect(pilot).to_have_attribute("hreflang", "en")
                await expect(pilot).to_have_accessible_description(
                    "دليل الفحص التجريبي: المثال فوق للتوضيح. الرابط بيعرض فحص نسخة ببيانات وهمية، مش تشغيل فعلي.")
                assert await pilot.evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    return r.height >= 44 && r.left >= -1 && r.right <= innerWidth + 1;
                }""")
                await pilot.focus()
                await expect(pilot).to_be_focused()
                await expect(pilot.locator("bdi")).to_have_attribute("lang", "en")
                room = await pilot.evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    const frame = el.parentElement.getBoundingClientRect();
                    const note = el.previousElementSibling.getBoundingClientRect();
                    const {outlineWidth, outlineStyle, outlineOffset} = getComputedStyle(el);
                    const outset = Math.max(0, parseFloat(outlineWidth) + parseFloat(outlineOffset));
                    return {
                        room: Math.min(r.left - frame.left, frame.right - r.right, r.top - frame.top,
                                       frame.bottom - r.bottom) - outset,
                        clearOfNote: r.top - outset - note.bottom >= 2,
                        labelFits: el.scrollWidth <= el.clientWidth + 1,
                        visible: outlineStyle !== 'none' && parseFloat(outlineWidth) >= 2
                    };
                }""")
                assert room["visible"] and room["room"] >= 2 and room["clearOfNote"] and room["labelFits"], (
                    engine.name, width, room)
                if engine.name == "chromium" and width in (390, 1440):
                    await bridge.screenshot(path=output / f"restore-post-backup-pilot-ar-{width}.png",
                                            animations="disabled")
                await pilot.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#inventory-pilot-title")
                heading = page.locator("#inventory-pilot-title")
                await expect(heading).to_be_in_viewport(ratio=1)
                await expect(heading).to_be_focused()
                await expect(proof).to_contain_text("not a live rollout")
                await expect(link).to_have_attribute("href", RUN)
                await page.close()
                print(f"{engine.name} {width}px: both versions and pilot evidence usable without JavaScript")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
