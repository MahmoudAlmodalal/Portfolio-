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
                await draft.fill(MANUAL_DRAFT)
                await audience.fill("فريق التدريب")
                await submit.click()
                confirm = page.get_by_role("group", name="بدّك تستبدل النص المعدّل؟")
                keep = confirm.get_by_role("button", name="خلّي النص الحالي")
                replace = confirm.get_by_role("button", name="استبدل النص", exact=True)
                await expect(keep).to_be_focused()
                await expect(draft).to_have_value(MANUAL_DRAFT)
                email = page.locator("#brief-email")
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
                await page.close()
                print(f"{engine.name} {width}px, text {scale}%: keep or replace, no email sent")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
