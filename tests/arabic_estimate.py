"""Check the first-version budgeting example and contact route in Arabic."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if scale == 200:
                    await page.add_init_script("""(() => {
                        const apply = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!apply()) {
                            const observer = new MutationObserver(() => {
                                if (apply()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                await page.goto(URL + "#process-ar")
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.locator("#estimate-ar")
                question = card.locator("summary")
                next_step = card.get_by_role("link", name="احكِ لي شو لازم يكون بالنسخة الأولى")
                await expect(next_step).to_be_hidden()
                await question.focus()
                await page.keyboard.press("Enter")
                await expect(card).to_have_attribute("open", "")
                await expect(card.locator("li").nth(0)).to_contain_text("طلب حجز")
                await expect(card.locator("li").nth(1)).to_contain_text("الدفع من الموقع")
                overflow = await page.evaluate("""() => {
                    if (document.documentElement.scrollWidth === innerWidth) return [];
                    return [...document.querySelectorAll('body *')].flatMap(el => {
                        const box = el.getBoundingClientRect();
                        return box.width && (box.left < -1 || box.right > innerWidth + 1)
                            ? [[el.tagName, el.id, String(el.className), Math.round(box.left), Math.round(box.right)]] : [];
                    }).slice(0, 12);
                }""")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth"), overflow
                async def verify_choices(panel):
                    choice = panel.locator(".estimate-choices")
                    await expect(choice.get_by_role("listitem")).to_have_count(2)
                    blocks = await choice.get_by_role("listitem").evaluate_all("""items => items.map(el => {
                        const {x, y, width, height} = el.getBoundingClientRect();
                        return {x, y, width, height, fits: el.scrollWidth <= el.clientWidth + 1};
                    })""")
                    assert all(0 <= b["x"] and b["x"] + b["width"] <= width + 1 and b["fits"] for b in blocks)
                    if width <= 390:
                        assert blocks[0]["y"] + blocks[0]["height"] <= blocks[1]["y"] + 1, blocks
                    else:
                        assert abs(blocks[0]["y"] - blocks[1]["y"]) <= 1, blocks

                await verify_choices(card)
                content_ar = card.locator(".estimate-content-note")
                await expect(content_ar).to_contain_text("مش لازم تجهّز كل إشي قبل أول رسالة")
                assert await content_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                caption_ar = content_ar.locator(".estimate-content-caption")
                await expect(caption_ar).to_have_text('مثال: شو تكتب برسالتك؟')
                await expect(content_ar.locator("dl")).to_have_accessible_name('مثال: شو تكتب برسالتك؟')
                rows_ar = content_ar.locator(".estimate-content-example > div")
                await expect(rows_ar.locator("dt")).to_have_text(['شو جاهز عندي؟', 'بشو بحتاج مساعدة؟'])
                rows = await rows_ar.evaluate_all("""els => els.map(el => {
                    const {x, y, width, height} = el.getBoundingClientRect();
                    return {x, y, width, height, fits: el.scrollWidth <= el.clientWidth + 1};
                })""")
                assert len(rows) == 2 and all(row["fits"] for row in rows)
                if width <= 390:
                    assert rows[0]["y"] + rows[0]["height"] <= rows[1]["y"] + 1, rows
                elif width == 1440:
                    assert abs(rows[0]["y"] - rows[1]["y"]) <= 1, rows
                if engine.name == "chromium" and width in (390, 1440):
                    await content_ar.screenshot(path=output / f"estimate-content-ready-ar-{width}.png", animations="disabled")
                budget_ar = card.locator(".estimate-budget-note")
                await expect(budget_ar.locator("p")).to_have_count(2)
                await expect(budget_ar.locator("p").first).to_contain_text("إذا بتحب تذكره")
                await expect(budget_ar.locator("p").last).to_contain_text("مهمة أساسية واحدة")
                await expect(budget_ar.locator("a, button, input, form")).to_have_count(0)
                assert await budget_ar.evaluate("""el => [el, ...el.children].every(
                    node => node.scrollWidth <= node.clientWidth + 1)"""), (engine.name, width, "ar")
                if engine.name == "chromium" and width == 390:
                    await budget_ar.screenshot(path=output / "estimate-budget-ar-390.png",
                                              animations="disabled")
                decision = card.locator(".estimate-deadline")
                await expect(decision).to_contain_text("موعد الإعلان ثابت")
                await expect(decision).to_contain_text("يراجعها يدويًا")
                await expect(decision).to_contain_text("وصل طلبك. مقعدك لسه مش مؤكّد")
                assert await decision.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                gate = card.locator(".estimate-payment-gate")
                await expect(gate).to_contain_text("ضمن تكلفة النسخة الأولى")
                await expect(gate).to_contain_text("وإذا فشل ما يوصل تأكيد")
                assert await gate.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                pending_ar = card.get_by_role("figure", name="مثال: تأكيد الدفع لسه ما وصل", exact=True)
                await expect(pending_ar.locator("strong")).to_have_text("عم نتحقّق من الدفع")
                await expect(pending_ar).to_contain_text("راجع حالة نفس الطلب قبل ما تحاول تدفع مرة ثانية.")
                await expect(pending_ar.locator("a, button, input, form")).to_have_count(0)
                assert await pending_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                refund_ar = card.get_by_role("figure", name="مثال: حجز مدفوع وانلغى", exact=True)
                await expect(refund_ar).to_contain_text("ما بيعني إن المبلغ رجع")
                await expect(refund_ar.locator("a, button, input, form")).to_have_count(0)
                assert await refund_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await pending_ar.screenshot(path=output / "estimate-pending-payment-ar-390.png", animations="disabled")
                    await refund_ar.screenshot(path=output / "estimate-refund-ar-390.png", animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await card.locator(".estimate-launch-scenarios").screenshot(
                        path=output / "estimate-payment-decision-ar-390.png", animations="disabled")
                    await decision.screenshot(path=output / "fixed-date-estimate-ar-390.png", animations="disabled")
                if engine.name == "chromium" and width in (390, 1440):
                    await card.screenshot(path=output / f"arabic-estimate-{width}.png", animations="disabled")
                await page.keyboard.press("Tab")
                await expect(next_step).to_be_focused()
                assert (await next_step.bounding_box())["height"] >= 44
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                await expect(page.get_by_role("heading", name="شو بدك يصير أسهل في مشروعك؟")).to_be_in_viewport()
                if scripts:
                    await expect(page.locator("#brief-form")).to_be_visible()
                else:
                    await expect(page.locator("#arabic-contact-email")).to_be_visible()
                await page.goto(URL + "#estimate-question-ar")
                if await card.get_attribute("open") is None:
                    await question.press("Enter")
                switch = card.get_by_role("link", name="Project estimate in English")
                await expect(switch).to_have_attribute("hreflang", "en")
                assert (await switch.bounding_box())["height"] >= 44
                await switch.press("Enter")
                english_url = (ROOT / "index.html").as_uri() + "#estimate-question"
                await expect(page).to_have_url(english_url)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                estimate = page.locator("#estimate-en")
                heading = estimate.locator("summary")
                await expect(heading).to_be_in_viewport()
                await heading.press("Enter")
                await expect(estimate).to_have_attribute("open", "")
                await expect(estimate.locator("li").first).to_contain_text("request a time")
                await expect(estimate.locator("li").nth(1)).to_contain_text("Estimate separately")
                await verify_choices(estimate)
                content_en = estimate.locator(".estimate-content-note")
                await expect(content_en).to_contain_text("You don’t need it all before the first message.")
                assert await content_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                caption_en = content_en.locator(".estimate-content-caption")
                await expect(caption_en).to_have_text('Example: what to write in your message')
                await expect(content_en.locator("dl")).to_have_accessible_name('Example: what to write in your message')
                rows_en = content_en.locator(".estimate-content-example > div")
                await expect(rows_en.locator("dt")).to_have_text(['Already have', 'Need help with'])
                rows = await rows_en.evaluate_all("""els => els.map(el => {
                    const {x, y, width, height} = el.getBoundingClientRect();
                    return {x, y, width, height, fits: el.scrollWidth <= el.clientWidth + 1};
                })""")
                assert len(rows) == 2 and all(row["fits"] for row in rows)
                if width <= 390:
                    assert rows[0]["y"] + rows[0]["height"] <= rows[1]["y"] + 1, rows
                elif width == 1440:
                    assert abs(rows[0]["y"] - rows[1]["y"]) <= 1, rows
                if engine.name == "chromium" and width in (390, 1440):
                    await content_en.screenshot(path=output / f"estimate-content-ready-en-{width}.png", animations="disabled")
                budget_en = estimate.locator(".estimate-budget-note")
                await expect(budget_en.locator("p")).to_have_count(2)
                await expect(budget_en.locator("p").first).to_contain_text("If you’re comfortable sharing a limit")
                await expect(budget_en.locator("p").last).to_contain_text("one essential task")
                await expect(budget_en.locator("a, button, input, form")).to_have_count(0)
                assert await budget_en.evaluate("""el => [el, ...el.children].every(
                    node => node.scrollWidth <= node.clientWidth + 1)"""), (engine.name, width, "en")
                if engine.name == "chromium" and width == 390:
                    await budget_en.screenshot(path=output / "estimate-budget-en-390.png",
                                              animations="disabled")
                decision_en = estimate.locator(".estimate-deadline")
                await expect(decision_en).to_contain_text("if your team can review them manually")
                await expect(decision_en).to_contain_text("Estimate online payments separately")
                await expect(decision_en).to_contain_text("Request received. Your place isn’t booked yet.")
                assert await decision_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                gate_en = estimate.locator(".estimate-payment-gate")
                await expect(gate_en).to_contain_text("Include checkout in the first estimate")
                await expect(gate_en).to_contain_text("a failed payment does not")
                assert await gate_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                pending_en = estimate.get_by_role("figure", name="Example: payment hasn’t been confirmed yet", exact=True)
                await expect(pending_en.locator("strong")).to_have_text("Checking your payment")
                await expect(pending_en).to_contain_text("Check the status of this request before trying to pay again.")
                await expect(pending_en.locator("a, button, input, form")).to_have_count(0)
                assert await pending_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                refund_en = estimate.get_by_role("figure", name="Example: a paid booking was cancelled", exact=True)
                await expect(refund_en).to_contain_text("doesn’t mean the money has been returned")
                await expect(refund_en.locator("a, button, input, form")).to_have_count(0)
                assert await refund_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await pending_en.screenshot(path=output / "estimate-pending-payment-en-390.png", animations="disabled")
                    await refund_en.screenshot(path=output / "estimate-refund-en-390.png", animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await estimate.locator(".estimate-launch-scenarios").screenshot(
                        path=output / "estimate-payment-decision-en-390.png", animations="disabled")
                if engine.name == "chromium" and width == 1440:
                    await decision_en.screenshot(path=output / "fixed-date-estimate-en-1440.png", animations="disabled")
                back = estimate.get_by_role("link", name="شو يلزم لتقدير التكلفة؟ بالعربي")
                await expect(back).to_have_attribute("hreflang", "ar")
                assert (await back.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await estimate.screenshot(path=output / "estimate-language-route-en-390.png", animations="disabled")
                await back.press("Enter")
                await expect(page).to_have_url(URL + "#estimate-question-ar")
                await expect(question).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: example and contact route work")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
