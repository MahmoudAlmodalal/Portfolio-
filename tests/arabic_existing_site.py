"""Check that an Arabic visitor can describe a repair without using scripts."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for name, engine in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                url = (ROOT / "ar.html").as_uri()
                await page.goto(url)
                start = page.get_by_role("link", name="عندك موقع وبدك تحسّنه؟", exact=True)
                await expect(start).to_have_attribute("href", "#repair-question-ar")
                await start.focus()
                await expect(start).to_be_focused()
                assert (await start.bounding_box())["height"] >= 44
                if name == "chromium" and width == 390:
                    await start.evaluate("el => el.scrollIntoView({block:'center',behavior:'instant'})")
                    await page.screenshot(path=output / "arabic-hero-repair-link-390.png", animations="disabled")
                await start.press("Enter")
                await expect(page).to_have_url(url + "#repair-question-ar")
                card = page.locator("#improve-existing-ar")
                title = card.locator("summary")
                email = card.get_by_role("link", name="جهّز رسالة عن المشكلة")
                await expect(email).to_be_hidden()
                await expect(title).to_be_focused()
                await expect(title).to_be_in_viewport()
                await title.press("Enter")
                await expect(card).to_have_attribute("open", "")
                await expect(card.get_by_text("رسالة تأكيد", exact=False)).to_be_visible()
                compare = card.locator(".repair-scope-compare")
                await expect(compare.locator("dt")).to_have_text(['المشكلة بخطوة وحدة', 'نفس المشكلة بأكثر من خطوة'])
                await expect(compare.locator("dd").first).to_contain_text('الصفحات والخطوات اللي الناس بتستخدمها')
                await expect(compare.locator("dd").last).to_contain_text('نسخة تجريبية قبل ما نقرر')
                assert await compare.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if name == "chromium" and width == 390:
                    await compare.screenshot(path=output / "repair-scope-compare-ar-390.png", animations="disabled")
                record = card.locator(".repair-reproduce")
                await expect(record).to_contain_text("آخر زر انضغط")
                await expect(record).to_contain_text("مش حجز حقيقي")
                await expect(record).to_contain_text("الموظف يقدر يعدّل الحجز بعد ما الزبون يبعثه")
                preserve = record.locator(".repair-preserve-note")
                await expect(preserve.locator("strong")).to_have_text("شو لازم يضل شغّال؟")
                await expect(preserve).to_have_css("display", "block")
                assert await preserve.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await record.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if name == "chromium" and width == 390:
                    await record.screenshot(path=output / "repair-keep-working-ar-390.png", animations="disabled")
                check = card.locator(".repair-verification")
                await expect(check).to_contain_text("على نفس الموبايل")
                if name == "chromium" and width == 390:
                    await card.locator(".repair-scenario").screenshot(
                        path=output / "repair-same-phone-ar-390.png", animations="disabled")
                await expect(check).to_contain_text("إذا فيه نسخة تجريبية")
                await expect(check).to_contain_text("مين يوافق قبل ما ننشر التعديل")
                repeat = card.locator(".repair-repeat-submit")
                await expect(repeat).to_contain_text("بالنسخة التجريبية")
                await expect(repeat).to_contain_text("مرتين على نفس الطلب")
                await expect(repeat).to_contain_text("طلب واحد، مش طلبين")
                await expect(repeat).to_contain_text("رسالة واحدة إن طلبه وصل")
                uncertain = card.locator(".repair-uncertain-receipt")
                await expect(uncertain).to_be_visible()
                await expect(uncertain).to_contain_text("خلّي التفاصيل اللي كتبها الزبون")
                await expect(uncertain).to_contain_text("لسه ما تأكّدنا إن طلبك وصل")
                await expect(uncertain).to_contain_text("تحقّق إذا الطلب وصل قبل ما تبعته من جديد")
                assert await uncertain.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if name == "chromium" and width == 390:
                    await uncertain.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(uncertain).to_be_in_viewport(ratio=1)
                    await uncertain.screenshot(path=output / "repair-uncertain-receipt-ar-390.png", animations="disabled")
                assert await repeat.evaluate("el => el.scrollWidth <= el.clientWidth")
                if name == "chromium" and width == 390:
                    await repeat.screenshot(path=output / "repair-repeat-submit-ar-390.png", animations="disabled")
                saved = card.locator(".repair-saved-link")
                await expect(saved).to_contain_text("افتح عنوان الحجز القديم كزائر")
                await expect(saved).to_contain_text("مش لصفحة خطأ أو للصفحة الرئيسية")
                await expect(saved).to_have_css("overflow-wrap", "anywhere")
                sizes = await saved.evaluate("""el => ({
                    scroll: el.scrollWidth,
                    client: el.clientWidth,
                    gap: el.getBoundingClientRect().top - el.previousElementSibling.getBoundingClientRect().bottom
                })""")
                assert sizes["scroll"] <= sizes["client"] and sizes["gap"] > 0, (name, width, sizes)
                if name == "chromium" and width == 390:
                    await saved.screenshot(path=output / "repair-saved-link-ar-390.png", animations="disabled")
                await title.press("Tab")
                await expect(email).to_be_focused()
                height = (await email.bounding_box())["height"]
                assert height >= 44, (name, width, height)
                await expect(email).to_have_accessible_description(
                    "بتفتح مسودة بالبريد تقدر تعدّلها. ما بتنرسل تلقائيًا."
                )
                destination = urlsplit(await email.get_attribute("href"))
                assert (destination.scheme, destination.path) == ("mailto", "ghg17273@gmail.com")
                fields = parse_qs(destination.query)
                assert fields["subject"] == ["تحسين موقع أو أداة موجودة"]
                assert fields["body"][0].splitlines()[2:] == [
                    "رابط الصفحة إن كان عامًا:", "شو بيصير حاليًا؟", "شو المفروض يصير بدل هيك؟",
                    "نوع الجهاز أو المتصفح (اختياري):"
                ]
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                # Inspect the native link without launching any mail client or sending anything.
                if name == "chromium" and width in (390, 1440):
                    # The expanded FAQ now exceeds one screen on some desktops too.
                    # Frame the booking scenario, not all the scrollable FAQ content.
                    # The repair-scope panel has its own separate evidence above.
                    assert await card.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    capture = card.locator(".repair-scenario")
                    await capture.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(capture).to_be_in_viewport(ratio=1)
                    await capture.screenshot(path=output / f"arabic-existing-site-{width}.png",
                                             animations="disabled")
                english_link = card.get_by_role("link", name="Website improvements in English")
                await expect(english_link).to_have_attribute("hreflang", "en")
                assert (await english_link.bounding_box())["height"] >= 44
                if name == "chromium" and width == 390:
                    await english_link.screenshot(
                        path=output / "arabic-repair-language-route-390.png", animations="disabled")
                await english_link.press("Enter")
                english_url = (ROOT / "index.html").as_uri() + "#existing-site-repair"
                await expect(page).to_have_url(english_url)
                question = page.locator("#existing-site-repair")
                await expect(question).to_be_in_viewport()
                await question.press("Enter")
                return_link = page.get_by_role("link", name="تحسين موقع موجود بالعربي")
                await expect(return_link).to_have_attribute("hreflang", "ar")
                assert (await return_link.bounding_box())["height"] >= 44
                await return_link.press("Enter")
                await expect(page).to_have_url(url + "#repair-question-ar")
                await expect(title).to_be_in_viewport()
                if await card.get_attribute("open") is None:
                    await title.press("Enter")
                states = card.get_by_role("link", name="شوف الفرق بين وصول الطلب وتأكيد الموعد")
                await expect(states).to_have_attribute("href", "#booking-status-ar-question")
                assert (await states.bounding_box())["height"] >= 44
                await expect(card.locator(".repair-verification")).to_contain_text("«طلبك وصل» لحد ما الفريق يأكّد")
                if name == "chromium" and width == 390:
                    await states.screenshot(path=output / "arabic-repair-booking-status-route-390.png", animations="disabled")
                await states.press("Enter")
                await expect(page).to_have_url(url + "#booking-status-ar-question")
                booking_question = page.locator("#booking-status-ar-question")
                await expect(booking_question).to_be_in_viewport()
                await booking_question.press("Enter")
                await expect(page.locator('[data-booking-state="received"]')).to_contain_text("وصول الطلب مش تأكيد")
                await page.close()
            for width, scripts in ((390, True), (320, False)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(url + "#contact")
                panel = page.locator(".contact-repair-ar")
                repair = panel.get_by_role("link", name="كيف توصف مشكلة بموقعك؟")
                await expect(repair).to_have_attribute("href", "#repair-question-ar")
                if scripts:
                    await page.locator("#brief-audience").fill("فريق تجريبي")
                    await page.locator("#brief-need").fill("تأكيد موعد تجريبي")
                    await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
                    edited = "مثال تجريبي: صفحة الموعد لا توضح إن كان الطلب وصل."
                    await page.locator("#brief-draft").fill(edited)
                await repair.focus()
                assert (await repair.bounding_box())["height"] >= 44
                if name == "chromium" and scripts:
                    await panel.screenshot(path=output / "arabic-contact-repair-route-390.png", animations="disabled")
                await repair.press("Enter")
                await expect(page).to_have_url(url + "#repair-question-ar")
                title = page.locator("#repair-question-ar")
                await expect(title).to_be_in_viewport()
                await title.press("Enter")
                await expect(page.locator("#improve-existing-ar")).to_have_attribute("open", "")
                await expect(page.get_by_role("link", name="جهّز رسالة عن المشكلة")).to_be_visible()
                back_to_contact = page.get_by_role("link", name="ارجع لقسم التواصل")
                await expect(back_to_contact).to_have_attribute("href", "#contact")
                if name == "chromium" and scripts:
                    await page.locator("#improve-existing-ar").screenshot(
                        path=output / "arabic-repair-back-to-contact-390.png", animations="disabled")
                await back_to_contact.press("Enter")
                await expect(page).to_have_url(url + "#contact")
                if scripts:
                    await expect(page.locator("#brief-draft")).to_have_value(edited)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
            print(f"{name}: 320/390/1440px, no scripts; intro shortcut, repair example and mail draft href verified")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
