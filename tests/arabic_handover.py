"""Verify the Arabic handover checklist opens by keyboard with and without scripts."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#process-ar"


async def expect_link_pair(figure, width, arabic):
    pair = figure.locator(".handover-link-pair")
    first, second = await pair.locator("p").evaluate_all("""cards => cards.map(card => {
        const {left, right, top, bottom} = card.getBoundingClientRect();
        return {left, right, top, bottom};
    })""")
    if width == 1440:
        assert abs(first["top"] - second["top"]) < 1, (first, second)
        assert (second["right"] <= first["left"] if arabic else first["right"] <= second["left"])
    else:
        assert first["bottom"] <= second["top"], (width, first, second)
    for path in await pair.locator("code").all():
        await expect(path).to_have_css("direction", "ltr")
        await expect(path).to_have_css("text-align", "right" if arabic else "left")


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
                        const zoom = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!zoom()) {
                            const observer = new MutationObserver(() => { if (zoom()) observer.disconnect(); });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                await page.goto(URL)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                faq = page.locator("#handover-ar")
                title = faq.locator("summary")
                checklist = faq.get_by_role("list")
                await expect(title).to_have_text("كيف بنجرّب الموقع وبنستلمه؟")
                await expect(checklist).to_be_hidden()
                link = page.get_by_role("link", name="شوف قائمة فحص التسليم")
                await expect(link).to_have_attribute("href", "#handover-question-ar")
                await link.focus()
                assert (await link.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await link.screenshot(path=output / "arabic-handover-shortcut-390.png", animations="disabled")
                await link.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#handover-question-ar")
                await expect(title).to_be_focused()
                await title.press("Enter")
                await expect(faq).to_have_attribute("open", "")
                rows = checklist.get_by_role("listitem")
                await expect(rows).to_have_count(3)
                for i, step in enumerate(("طلب حجز تجريبي", "الموعد الجديد", "حسابات الإدارة")):
                    await expect(rows.nth(i)).to_contain_text(step)
                await expect(rows.first).to_contain_text("حجز تجريبي ٠١")
                delivery = rows.first.locator(".handover-booking-check")
                await expect(delivery).to_have_css("display", "block")
                await expect(delivery).to_contain_text("بصندوق الاستلام المتفق عليه")
                await expect(delivery).to_contain_text("مش دليل إنه وصل للفريق")
                if engine.name == "chromium" and width == 390:
                    await rows.first.screenshot(path=output / "handover-matching-booking-ar-390.png",
                                                animations="disabled")
                await expect(rows.nth(1)).to_contain_text("من ٥ لـ٦ المسا")
                visitor = rows.nth(1).locator(".handover-visitor-check")
                await expect(visitor).to_contain_text("بنافذة خاصة، بدون تسجيل دخول")
                await expect(visitor).to_have_css("display", "block")
                recovery = rows.nth(1).locator(".handover-publish-check")
                await expect(recovery).to_contain_text("التعديل منشور، مش محفوظ كمسوّدة")
                await expect(recovery).to_contain_text("صفحة الدورة العامة")
                await expect(recovery).to_have_css("display", "block")
                await expect(recovery.locator("strong")).to_have_text("لسّه الزوّار شايفين ٥ المسا؟")
                await expect(recovery.locator("strong")).to_have_css("display", "block")
                await expect(recovery).to_have_css("border-right-width", "2px")
                assert await recovery.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await rows.nth(1).screenshot(path=output / "handover-publish-check-ar-390.png",
                                                  animations="disabled")
                await expect(checklist).to_have_class("handover-checklist")
                assert await checklist.evaluate("el => el.tagName") == "OL"
                await expect(rows.last).to_contain_text("يدخل بحسابه")
                access = rows.last.locator(".handover-access-check")
                await expect(access.locator("strong")).to_have_text("جرّب بحسابين:")
                await expect(access).to_contain_text("يراجع حجز تجريبي من حسابه")
                await expect(access).to_contain_text("ما بقدر يغيّر إعدادات الفوترة")
                await expect(access).to_contain_text("صاحب الموقع عنده الصلاحيتين")
                await expect(access).to_have_css("border-right-width", "2px")
                assert await access.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await rows.last.screenshot(path=output / "handover-account-roles-ar-390.png", animations="disabled")

                note = faq.locator(".handover-recheck")
                await expect(note).to_be_visible()
                await expect(note).to_contain_text("بنعيد التجربة قبل ما نفتح النموذج للزبائن")
                assert await note.evaluate("el => el.scrollWidth <= el.clientWidth")
                change = faq.locator(".handover-access-change")
                await expect(change).to_have_css("border-right-width", "2px")
                await expect(change).to_contain_text("صاحب الموقع بقدر يدخل بحسابه")
                await expect(change).to_contain_text("رسائل استرجاع الحساب بتوصل إله، مش للشخص اللي خلّص")
                await expect(change).to_contain_text("شيل صلاحية الشخص اللي خلّص")
                size = await change.evaluate("el => ({scroll: el.scrollWidth, client: el.clientWidth})")
                assert 0 < size["client"] and size["scroll"] <= size["client"] + 1, (
                    engine.name, width, page.url, size)
                if engine.name == "chromium" and width == 390:
                    await change.screenshot(path=output / "handover-access-change-ar-390.png",
                                            animations="disabled")
                first_day = faq.locator(".handover-launch-watch")
                await expect(first_day.locator("dt")).to_have_text(['مين بتابع الطلبات؟', 'لو نموذج الحجز تعطّل؟'])
                await expect(first_day.locator("dd").first).to_contain_text('حدا ينوب عنه إذا غاب')
                await expect(first_day.locator("dd").last).to_contain_text('الفريق فعلاً بيتابعها')
                assert await first_day.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await first_day.screenshot(path=output / "handover-first-day-ar-390.png", animations="disabled")
                ar_restore_tip = faq.locator(".handover-restore-tip")
                await expect(ar_restore_tip).to_contain_text("ترجع النسخة الاحتياطية بمكان منفصل")
                ar_restore = ar_restore_tip.get_by_role("link", name="شوف مثال فحص النسخة الاحتياطية")
                await expect(ar_restore).to_have_attribute("href", "#restore-check-ar-question")
                if engine.name == "chromium" and width == 390:
                    await ar_restore_tip.screenshot(path=output / "handover-restore-tip-ar-390.png", animations="disabled")
                old_link = faq.locator(".handover-link-check")
                printed_ar = old_link.locator(".handover-printed-link")
                await expect(printed_ar).to_contain_text("من نفس الورقة بالموبايل، بدون تسجيل دخول")
                await expect(printed_ar).to_contain_text("قبل ما تطبع نسخ زيادة")
                assert await printed_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(printed_ar).to_have_css("border-top-style", "dashed")
                padding_ar = await printed_ar.evaluate("el => parseFloat(getComputedStyle(el).paddingBlockStart)")
                assert padding_ar >= 8, (engine.name, width, scale, padding_ar)
                await expect(old_link).to_contain_text("مش الصفحة الرئيسية")
                await expect(old_link.locator("code")).to_have_text(["/book", "/courses/book"])
                await expect_link_pair(old_link, width, arabic=True)
                await expect(old_link.locator("a, button, input, form")).to_have_count(0)
                assert await old_link.evaluate("""el => [el, ...el.querySelectorAll('p, code')].every(
                    part => part.scrollWidth <= part.clientWidth + 1)"""), (engine.name, width)
                print_fallback = old_link.locator(".handover-print-fallback")
                await expect(print_fallback).to_contain_text('عنوان حجز قصير جنب الرمز')
                await expect(print_fallback).to_contain_text('الطريقتين لازم يفتحوا نفس صفحة الحجز')
                assert await print_fallback.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width in (390, 1440):
                    await old_link.screenshot(path=output / f"handover-link-check-ar-{width}.png", animations="disabled")
                order = await rows.evaluate_all("""items => items.map(li => {
                    const b = li.getBoundingClientRect();
                    return [b.top, b.bottom, b.left, b.right, li.scrollWidth, li.clientWidth];
                })""")
                for pos, (top, bottom, left, right, scroll, client) in enumerate(order):
                    assert left >= -1 and right <= width + 1 and scroll <= client + 1, (engine.name, width, order)
                    if pos:
                        assert top >= order[pos - 1][1] - 1, (engine.name, width, order)
                assert (await title.bounding_box())["height"] >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scale == 100:
                    await faq.screenshot(path=output / f"arabic-handover-checklist-{width}.png", animations="disabled")
                await expect(title).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(checklist).to_be_hidden()
                await title.press("Enter")
                switch = faq.get_by_role("link", name="Handover checklist in English")
                await expect(switch).to_have_attribute("hreflang", "en")
                target = await switch.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, "switch to English", target)
                await switch.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#handover-question")
                english_title = page.locator("#handover-question")
                await expect(english_title).to_be_in_viewport()
                if not scripts:
                    await english_title.press("Enter")
                english = english_title.locator("..")
                await expect(english).to_have_attribute("open", "")
                await expect(english.locator(".handover-checklist")).to_contain_text("Send a test booking request from a phone")
                await expect(english.locator(".handover-checklist")).to_contain_text("from 5 to 6 p.m.")
                en_delivery = english.locator(".handover-booking-check")
                await expect(en_delivery).to_contain_text("find that exact request in the agreed inbox")
                await expect(en_delivery).to_contain_text("isn’t proof the team received it")
                if engine.name == "chromium" and width == 1440:
                    await english.locator(".handover-checklist li").first.screenshot(
                        path=output / "handover-matching-booking-en-1440.png", animations="disabled")
                en_visitor = english.locator(".handover-visitor-check")
                await expect(en_visitor).to_contain_text("in a private window without signing in")
                await expect(en_visitor).to_contain_text("should show 6 p.m.")
                en_recovery = english.locator(".handover-publish-check")
                await expect(en_recovery).to_contain_text("published, not saved as a draft")
                await expect(en_recovery).to_contain_text("Reopen the public course page")
                await expect(en_recovery).to_have_css("display", "block")
                await expect(en_recovery.locator("strong")).to_have_text("Visitors still see 5 p.m.?")
                await expect(en_recovery.locator("strong")).to_have_css("display", "block")
                await expect(en_recovery).to_have_css("border-left-width", "2px")
                assert await en_recovery.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 1440:
                    await en_recovery.locator("..").screenshot(
                        path=output / "handover-publish-check-en-1440.png", animations="disabled")
                en_access = english.locator(".handover-access-check")
                await expect(en_access.locator("strong")).to_have_text("Try two accounts:")
                await expect(en_access).to_contain_text("review a test booking from their own account")
                await expect(en_access).to_contain_text("shouldn’t be able to change billing")
                await expect(en_access).to_contain_text("The owner can manage both")
                await expect(en_access).to_have_css("border-left-width", "2px")
                assert await en_access.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 1440:
                    await en_access.locator("..").screenshot(
                        path=output / "handover-account-roles-en-1440.png", animations="disabled")
                change = english.locator(".handover-access-change")
                await expect(change).to_have_css("border-left-width", "2px")
                await expect(change).to_contain_text("First check that the owner can sign in")
                await expect(change).to_contain_text("account recovery email goes to the owner, not the departing person")
                await expect(change).to_contain_text("remove the departing person’s access")
                size = await change.evaluate("el => ({scroll: el.scrollWidth, client: el.clientWidth})")
                assert 0 < size["client"] and size["scroll"] <= size["client"] + 1, (
                    engine.name, width, page.url, size)
                if engine.name == "chromium" and width == 390:
                    await change.screenshot(path=output / "handover-access-change-en-390.png",
                                            animations="disabled")
                first_day = english.locator(".handover-launch-watch")
                await expect(first_day.locator("dt")).to_have_text(['Who checks requests?', 'What if the form stops working?'])
                await expect(first_day.locator("dd").first).to_contain_text('a backup if they’re away')
                await expect(first_day.locator("dd").last).to_contain_text('your team is actually checking')
                assert await first_day.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await first_day.screenshot(path=output / "handover-first-day-en-390.png", animations="disabled")
                en_restore_tip = english.locator(".handover-restore-tip")
                await expect(en_restore_tip).to_contain_text("a backup restored to a separate test site")
                en_restore = en_restore_tip.get_by_role("link", name="See a backup restore example")
                await expect(en_restore).to_have_attribute("href", "#restore-check-en")
                if engine.name == "chromium" and width == 390:
                    await en_restore_tip.screenshot(path=output / "handover-restore-tip-en-390.png", animations="disabled")
                old_link = english.locator(".handover-link-check")
                printed_en = old_link.locator(".handover-printed-link")
                await expect(printed_en).to_contain_text("Scan the printed copy with a phone, without signing in")
                await expect(printed_en).to_contain_text("before printing more")
                assert await printed_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(printed_en).to_have_css("border-top-style", "dashed")
                padding_en = await printed_en.evaluate("el => parseFloat(getComputedStyle(el).paddingBlockStart)")
                assert padding_en >= 8, (engine.name, width, scale, padding_en)
                await expect(old_link).to_contain_text("not the homepage")
                await expect(old_link.locator("code")).to_have_text(["/book", "/courses/book"])
                await expect_link_pair(old_link, width, arabic=False)
                await expect(old_link.locator("a, button, input, form")).to_have_count(0)
                assert await old_link.evaluate("""el => [el, ...el.querySelectorAll('p, code')].every(
                    part => part.scrollWidth <= part.clientWidth + 1)"""), (engine.name, width)
                print_fallback = old_link.locator(".handover-print-fallback")
                await expect(print_fallback).to_contain_text('Put a short booking address next to the QR code')
                await expect(print_fallback).to_contain_text('Both should open the same booking page')
                assert await print_fallback.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width in (390, 1440):
                    await old_link.screenshot(path=output / f"handover-link-check-en-{width}.png", animations="disabled")
                assert (await en_restore.bounding_box())["height"] >= 44
                await en_restore.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#restore-check-en")
                await expect(page.locator("#restore-check-en")).to_be_in_viewport()
                await page.go_back()
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#handover-question")
                back = english.get_by_role("link", name="قائمة فحص التسليم بالعربي")
                await expect(back).to_have_attribute("hreflang", "ar")
                target = await back.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, "switch to Arabic", target)
                if engine.name == "chromium" and width == 390:
                    await english.screenshot(path=output / "english-handover-language-390.png",
                                             animations="disabled", timeout=10000)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await back.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#handover-question-ar")
                await expect(title).to_be_in_viewport()
                if await faq.get_attribute("open") is None:
                    await title.press("Enter")
                assert (await ar_restore.bounding_box())["height"] >= 44
                await ar_restore.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#restore-check-ar-question")
                await expect(page.locator("#restore-check-ar-question")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: handover checks and both language routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
