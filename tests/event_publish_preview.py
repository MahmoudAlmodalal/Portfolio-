"""The bilingual draft/published example has a native keyboard disclosure."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("en", "index.html", "case-andalusia", ["Draft for review", "Published event"], "not a claim"),
    ("ar", "ar.html", "example-andalusia-ar", ["مسودة للعميل يراجعها", "فعالية منشورة"], "مش وصف"),
)


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for lang, file, slug, states, qualifier in CASES:
                for width, scripts in ((390, False), (320, True), (1440, True)):
                    page = await browser.new_page(viewport={"width": width, "height": 900},
                                                  java_script_enabled=scripts, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto((ROOT / file).as_uri() + "#" + slug)
                    if width == 320:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    box = page.locator("#" + slug + " .event-publish-check")
                    summary = box.locator("summary")
                    await expect(box.locator("dd").first).to_be_hidden()
                    await summary.press("Enter")
                    await expect(summary).to_be_focused()
                    await expect(box.locator("dt")).to_have_text(states)
                    await expect(box.locator("p").first).to_contain_text(qualifier)
                    draft_link_check = box.locator(".event-draft-link-check")
                    await expect(draft_link_check).to_be_visible()
                    for phrase in (("مش مسجّل دخول", "المسودة مش متاحة", "من غير ما يعرض تفاصيل الفعالية")
                                   if lang == "ar" else ("while signed out", "draft is unavailable", "not the event details")):
                        await expect(draft_link_check).to_contain_text(phrase)
                    await expect(draft_link_check.get_by_role("link")).to_have_count(0)
                    assert await draft_link_check.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    cancelled_link = box.locator(".event-cancelled-link-check")
                    await expect(cancelled_link).to_be_visible()
                    for phrase in (("خلّي الرابط نفسه", "تم إلغاء الفعالية", "باللغتين", "شيل خيار الحجز")
                                   if lang == "ar" else ("Keep the original link", "This event was cancelled",
                                                         "both languages", "Remove the booking option")):
                        await expect(cancelled_link).to_contain_text(phrase)
                    await expect(cancelled_link.locator("a,button,input")).to_have_count(0)
                    assert await cancelled_link.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    await expect(box.locator("dd").last).to_be_visible()
                    dims = await summary.bounding_box()
                    assert dims and dims["height"] >= 44 and dims["x"] >= 0 and dims["x"] + dims["width"] <= width + 1
                    assert await box.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    layout = await box.locator("dl > div").evaluate_all("""nodes => nodes.map(node => {
                        const {left, right, top, bottom} = node.getBoundingClientRect();
                        return {left, right, top, bottom};
                    })""")
                    draft, published = layout
                    assert all(row["left"] >= 0 and row["right"] <= width + 1 for row in layout), layout
                    if width == 1440:
                        assert abs(draft["top"] - published["top"]) < 1, (engine.name, lang, layout)
                        if lang == "ar":
                            assert published["right"] <= draft["left"], layout
                        else:
                            assert draft["right"] <= published["left"], layout
                    else:
                        assert draft["bottom"] <= published["top"], layout
                    if engine.name == "chromium" and width in (390, 1440):
                        await box.screenshot(path=out / f"event-publish-{lang}-{width}.png", animations="disabled")
                    await summary.press("Enter")
                    await expect(box.locator("dd").first).to_be_hidden()
                    await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
