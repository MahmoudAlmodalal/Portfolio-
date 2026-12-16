"""A client can scan what they get at each stage of the Arabic project example."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#process-ar"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, False, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900}, java_script_enabled=scripts,
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await page.wait_for_function("parseFloat(getComputedStyle(document.documentElement).fontSize) === 32")
                steps = page.locator(".plan-steps")
                receipts = steps.locator(".plan-deliverable")
                preview = steps.get_by_role("listitem").nth(1)
                await expect(preview).to_contain_text("قبل موافقة الفريق")
                message = preview.locator(".plan-check-sample")
                await expect(message).to_have_attribute("aria-label", "مثال على رسائل الحجز")
                await expect(message.locator("dt")).to_have_text(["قبل موافقة الفريق", "بعد موافقة الفريق"])
                await expect(message.locator("dd")).to_have_text(
                    ["طلبك وصل. بنأكّد الموعد بعد المراجعة.", "تم تأكيد موعدك."])
                assert await message.evaluate("""root => [root, ...root.children].every(el =>
                    el.scrollWidth <= el.clientWidth + 1)""")
                if scale == 200:
                    before, after = await message.locator("div").evaluate_all(
                        "cards => cards.map(c => c.getBoundingClientRect().toJSON())")
                    assert before["bottom"] <= after["top"], (engine.name, before, after)
                if engine.name == "chromium" and width == 390:
                    await preview.screenshot(path=output / "arabic-try-project-before-launch-390.png", animations="disabled")
                await expect(receipts).to_have_text([
                    "بتستلم: قائمة قصيرة بالمتطلبات المتفق عليها.",
                    "بتستلم: رابط تجريبي قبل ما يشوفه الزوّار.",
                    "بتستلم: دليل قصير لإدارة الدورات والمواعيد.",
                ])
                boxes = await steps.evaluate("""list => Array.from(list.children, step => {
                    const a = step.getBoundingClientRect();
                    const receipt = step.querySelector('.plan-deliverable');
                    const b = receipt.getBoundingClientRect();
                    return {left: a.left, right: a.right, top: a.top, bottom: a.bottom,
                            receiptLeft: b.left, receiptRight: b.right, receiptBottom: b.bottom,
                            width: innerWidth, fits: receipt.scrollWidth <= receipt.clientWidth};
                })""")
                for box in boxes:
                    assert 0 <= box["left"] <= box["receiptLeft"] < box["receiptRight"] <= box["right"] <= box["width"]
                    assert box["fits"] and box["receiptBottom"] <= box["bottom"]
                if width >= 1000:
                    assert max(b["receiptBottom"] for b in boxes) - min(b["receiptBottom"] for b in boxes) <= 1, boxes
                    assert boxes[0]["left"] > boxes[1]["left"] > boxes[2]["left"], boxes
                else:
                    assert boxes[0]["top"] < boxes[1]["top"] < boxes[2]["top"], boxes
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scale == 100:
                    await steps.screenshot(path=output / f"arabic-client-deliverables-{width}.png", animations="disabled")
                quick = page.get_by_role("navigation", name="جواب سريع حسب مرحلتك")
                await expect(quick.get_by_role("link")).to_have_count(4)
                if engine.name == "chromium" and width == 390:
                    await quick.screenshot(path=output / "arabic-quick-project-answers-390.png", animations="disabled")
                for target, phrase in (
                    ("estimate-question-ar", "إضافات بنقدّرها لحالها"),
                    ("handover-question-ar", "حدّد مين بفريقك بيدير عنوان الموقع"),
                    ("running-costs-ar-question", "٣ فواتير تراجعها قبل الإطلاق"),
                    ("team-followup-ar-question", "خلّي المهمتين مفتوحتين"),
                ):
                    link = quick.locator(f'a[href="#{target}"]')
                    assert (await link.bounding_box())["height"] >= 44
                    await link.press("Enter")
                    await expect(page).to_have_url(URL.split("#")[0] + f"#{target}")
                    summary = page.locator(f"#{target}")
                    await expect(summary).to_be_in_viewport()
                    answer = summary.locator("..")
                    await summary.press("Enter")
                    await expect(answer).to_have_attribute("open", "")
                    await expect(answer.get_by_text(phrase, exact=False)).to_be_visible()
                    if target == "running-costs-ar-question":
                        bills = answer.get_by_role("list", name=phrase)
                        await expect(bills.locator(".bill-trigger")).to_have_text([
                            "وقت التجديد", "طول ما الموقع شغّال", "إذا فعّلتها",
                        ])
                        if engine.name == "chromium" and width == 390:
                            await bills.screenshot(path=output / "arabic-quick-answer-running-costs-390.png",
                                                   animations="disabled")
                    if target == "team-followup-ar-question":
                        await expect(answer.get_by_role("listitem").last).to_contain_text("مهمة الشرائح بتضلّ مفتوحة")
                        if engine.name == "chromium" and width == 390:
                            await answer.screenshot(path=output / "arabic-quick-answer-team-followup-390.png",
                                                    animations="disabled")
                    await summary.press("Enter")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: all three deliverables stay in reading order")
            tablet = await browser.new_page(viewport={"width": 850, "height": 850},
                                            java_script_enabled=False, reduced_motion="reduce")
            await tablet.route("https://**/*", lambda route: route.abort())
            await tablet.goto(URL)
            quick = tablet.get_by_role("navigation", name="جواب سريع حسب مرحلتك")
            cards = quick.get_by_role("link")
            await expect(cards).to_have_count(4)
            boxes = await cards.evaluate_all("""items => items.map(el => {
                const b = el.getBoundingClientRect();
                return {top: b.top, right: b.right, left: b.left, height: b.height};
            })""")
            assert all(b["height"] >= 44 and 0 <= b["left"] < b["right"] <= 850 for b in boxes), boxes
            assert boxes[0]["top"] == boxes[1]["top"] < boxes[2]["top"] == boxes[3]["top"], boxes
            assert boxes[0]["left"] > boxes[1]["left"] and boxes[2]["left"] > boxes[3]["left"], boxes
            if engine.name == "chromium":
                await quick.screenshot(path=output / "arabic-quick-project-answers-850.png", animations="disabled")
            await cards.last.press("Enter")
            await expect(tablet).to_have_url(URL.split("#")[0] + "#team-followup-ar-question")
            await tablet.locator("#team-followup-ar-question").press("Enter")
            await expect(tablet.locator("#team-followup-ar")).to_have_attribute("open", "")
            await tablet.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
