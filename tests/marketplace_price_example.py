"""Souqi's illustrative old/new price comparison is readable and keyboard-accessible."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("en", "index.html", "case-souqi-marketplace", ["30 ILS", "35 ILS"], "not a checkout test"),
    ("ar", "ar.html", "example-souqi-ar", ["30 ₪", "35 ₪"], "مش تجربة دفع"),
)


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for lang, file, slug, values, qualifier in CASES:
                for width, scripts in ((390, False), (320, True), (1440, True)):
                    page = await browser.new_page(viewport={"width": width, "height": 900},
                                                  java_script_enabled=scripts, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto((ROOT / file).as_uri() + "#" + slug)
                    if width == 320:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    example = page.locator("#" + slug + "-price")
                    summary = example.locator("summary")
                    await expect(example.locator("dd").first).to_be_hidden()
                    await summary.press("Enter")
                    await expect(summary).to_be_focused()
                    await expect(example.locator("dt bdi")).to_have_text(values)
                    await expect(example.locator("p").first).to_contain_text(qualifier)
                    cart = example.locator(".marketplace-cart-price")
                    await expect(cart).to_be_visible()
                    for phrase in (("يوافق على السعر الجديد", "يشيل المنتج", "قبل تأكيد الطلب") if lang == "ar"
                                   else ("accept the new price", "remove the item", "before placing the order")):
                        await expect(cart).to_contain_text(phrase)
                    await expect(cart.get_by_role("button")).to_have_count(0)
                    assert await cart.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    await expect(example.locator("dd").last).to_be_visible()
                    box = await summary.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
                    assert await example.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await example.screenshot(path=out / f"marketplace-price-{lang}-390.png", animations="disabled")
                    await summary.press("Enter")
                    await expect(example.locator("dd").first).to_be_hidden()
                    deliveries = page.locator("#" + slug + "-delivery")
                    next_question = deliveries.locator("summary")
                    await expect(deliveries.locator("dd").first).to_be_hidden()
                    await next_question.press("Enter")
                    await expect(next_question).to_be_focused()
                    sellers, days, before_confirming = (
                        (["البائع أ · زيت زيتون", "البائع ب · صابون"], ["بيوصل الاثنين", "بيوصل الأربعاء"],
                         "قبل التأكيد") if lang == "ar" else
                        (["Seller A · Olive oil", "Seller B · Soap"], ["Arrives Monday", "Arrives Wednesday"],
                         "before the shopper confirms")
                    )
                    await expect(deliveries.locator("dt")).to_have_text(sellers)
                    await expect(deliveries.locator("dd")).to_have_text(days)
                    await expect(deliveries.locator("p").first).to_contain_text(qualifier)
                    await expect(deliveries.locator(".marketplace-delivery-confirmation")).to_contain_text(before_confirming)
                    delay = deliveries.locator(".marketplace-delivery-delay")
                    await expect(delay).to_be_visible()
                    for phrase in (("الصابون تأخّر", "الجمعة", "الاثنين جنب زيت الزيتون") if lang == "ar"
                                   else ("soap is delayed", "Friday", "Monday next to the olive oil")):
                        await expect(delay).to_contain_text(phrase)
                    assert await delay.evaluate("""el => {
                        const box = el.getBoundingClientRect();
                        const before = el.previousElementSibling.getBoundingClientRect();
                        const style = getComputedStyle(el);
                        return box.top - before.bottom >= 7 &&
                            parseFloat(style.borderInlineStartWidth) >= 2 &&
                            style.borderInlineStartStyle === 'solid' &&
                            el.scrollWidth <= el.clientWidth + 1;
                    }"""), (engine.name, lang, width, "delayed shipment callout")
                    assert await deliveries.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')].every(row =>
                        row.scrollWidth <= row.clientWidth + 1)""")
                    bounds = await next_question.bounding_box()
                    assert bounds and bounds["height"] >= 44 and bounds["x"] >= -1
                    assert bounds["x"] + bounds["width"] <= width + 1
                    if engine.name == "chromium" and width in (390, 1440):
                        await deliveries.screenshot(path=out / f"marketplace-delivery-{lang}-{width}.png",
                                                   animations="disabled")
                    await next_question.press("Enter")
                    await expect(deliveries.locator("dd").first).to_be_hidden()
                    await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
