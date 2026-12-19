"""An edited Arabic enquiry remains local and can only be replaced by choice."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#contact"
MANUAL_DRAFT = "مرحبًا محمود، بدي أجرّب أول نسخة مع فريق صغير."


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale in ((390, 100), (320, 200), (1440, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                audience = page.get_by_label("مين رح يستخدمه؟")
                await audience.fill("فريق المواعيد")
                await page.get_by_label("شو المهمة اللي بدك تسهّلها؟").fill("تنظيم طلبات الحجز")
                submit = page.get_by_role("button", name="جهّز مسودة الرسالة")
                await submit.click()
                draft = page.locator("#brief-draft")
                await expect(draft).to_be_focused()
                assert "موعد أو رابط مثال:" not in await draft.input_value()
                if engine.name == "chromium" and width == 390:
                    await page.locator("#brief-preview").screenshot(
                        path=output / "arabic-brief-without-optional-line-390.png", animations="disabled")
                actions = page.locator(".brief-draft-actions")
                email = actions.get_by_role("link", name="افتح المسودة في بريدك")
                copy = actions.get_by_role("button", name="انسخ نص المسودة")
                reminder = page.locator("#brief-copy-before-close")
                await expect(copy).to_have_accessible_description(
                    "بدّك ترجع للنص بعدين؟ انسخه قبل ما تسكّر الصفحة.")
                assert await reminder.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await reminder.screenshot(path=output / "arabic-draft-copy-before-close-390.png", animations="disabled")
                await page.keyboard.press("Tab")
                await expect(email).to_be_focused()
                await page.keyboard.press("Tab")
                await expect(copy).to_be_focused()
                if width <= 440:
                    panel, first, second = await actions.evaluate("""el => [
                        el, el.querySelector('a'), el.querySelector('button')
                    ].map(node => node.getBoundingClientRect().toJSON())""")
                    assert second["top"] >= first["bottom"], (engine.name, width, first, second)
                    assert all(abs(item["left"] - panel["left"]) < 1 and
                               abs(item["right"] - panel["right"]) < 1 and item["height"] >= 43.99
                               for item in (first, second)), (engine.name, width, panel, first, second)
                    if engine.name == "chromium" and width == 390:
                        await actions.screenshot(path=output / "arabic-draft-actions-390.png", animations="disabled")
                space = page.locator("#brief-draft-space")
                await expect(space).to_be_visible()
                assert await draft.evaluate("el => el.maxLength") == 750
                await draft.fill("أ" * 749)
                await expect(space).to_have_text("المساحة المتبقية: ١")
                await draft.press("End")
                await draft.press("x")
                await expect(space).to_have_text("وصلت للحد الأقصى. احذف من النص إذا بدك تضيف.")
                assert len(await draft.input_value()) == 750
                await draft.press("x")
                assert len(await draft.input_value()) == 750
                assert await space.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width in (390, 320):
                    await space.screenshot(path=output / f"arabic-draft-character-limit-{width}.png", animations="disabled")
                await draft.press("Backspace")
                await expect(space).to_have_text("المساحة المتبقية: ١")
                await draft.fill(MANUAL_DRAFT)
                await audience.fill("فريق التدريب")
                await submit.click()
                confirm = page.get_by_role("group", name="بدّك تستبدل النص المعدّل؟")
                keep = confirm.get_by_role("button", name="خلّي النص الحالي")
                replace = confirm.get_by_role("button", name="استبدل النص", exact=True)
                await expect(keep).to_be_focused()
                await expect(draft).to_have_value(MANUAL_DRAFT)
                assert parse_qs(urlsplit(await email.get_attribute("href")).query)["body"] == [MANUAL_DRAFT]
                for button in (keep, replace):
                    b = await button.bounding_box()
                    assert b and b["height"] >= 44 and b["x"] >= 0 and b["x"] + b["width"] <= width + 1
                if engine.name == "chromium" and width == 390:
                    await page.locator("#brief-preview").screenshot(
                        path=output / "arabic-draft-replace-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(confirm).to_be_hidden()
                await expect(draft).to_be_focused()
                await expect(draft).to_have_value(MANUAL_DRAFT)
                await submit.click()
                await expect(keep).to_be_focused()
                await page.keyboard.press("Tab")
                await expect(replace).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(confirm).to_be_hidden()
                await expect(draft).to_be_focused()
                assert "فريق التدريب" in await draft.input_value()
                assert parse_qs(urlsplit(await email.get_attribute("href")).query)["body"] == [
                    (await draft.input_value()).replace("\n", "\r\n")]
                await expect(page).to_have_url(URL)
                await draft.fill(MANUAL_DRAFT)
                case = page.locator("#example-edutracker-ar")
                similar = case.get_by_role("link", name="بدي مشروع مشابه")
                await similar.press("Enter")
                review = page.get_by_role("link", name="راجع المثال")
                await expect(review).to_have_attribute("href", "#example-edutracker-ar")
                await expect(page.locator("#brief-example-title")).to_have_text("EduTracker")
                await expect(draft).to_have_value(MANUAL_DRAFT)
                assert (await review.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await page.locator("#brief-example").screenshot(
                        path=output / "arabic-draft-review-example-390.png", animations="disabled")
                await review.press("Enter")
                await expect(page).to_have_url(URL.split("#")[0] + "#example-edutracker-ar")
                await expect(case).to_be_in_viewport()
                await similar.press("Enter")
                await expect(page).to_have_url(URL)
                await expect(draft).to_have_value(MANUAL_DRAFT)
                assert parse_qs(urlsplit(await email.get_attribute("href")).query)["body"] == [MANUAL_DRAFT]
                await page.get_by_role("button", name="شيل المثال").press("Enter")
                await expect(review).to_have_count(0)
                await expect(draft).to_have_value(MANUAL_DRAFT)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px, text {scale}%: keep or replace, no email sent")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
