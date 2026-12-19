"""An illustrative example can fill blank fields but cannot overwrite draft work."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#contact"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for scripts in (False, True):
                page = await browser.new_page(viewport={"width": 390, "height": 844},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                summary = page.locator(".contact-example-ar summary")
                await summary.click()
                control = page.get_by_role("button", name="جرّب تعبئة الحقول بالمثال", exact=True)
                safety = page.locator("#brief-demo-safety")
                if not scripts:
                    await expect(control).to_be_hidden()
                    await expect(safety).to_be_hidden()
                    await expect(page.locator("#brief-fallback")).to_be_visible()
                    await page.close()
                    continue
                await expect(control).to_be_visible()
                await expect(safety).to_be_visible()
                await expect(control).to_have_accessible_description(
                    "للتجربة بس: إذا الحقول فاضية وما كتبت مسودة، الزر بعبّيها بالمثال. ما بغيّر نصك وما ببعت رسالة.")
                assert await safety.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium":
                    await page.locator(".contact-example-ar").screenshot(
                        path=output / "arabic-enquiry-demo-safety-390.png", animations="disabled")
                assert (await control.bounding_box())["height"] >= 44
                audience = page.locator("#brief-audience")
                need = page.locator("#brief-need")
                extra = page.locator("#brief-extra")
                draft = page.locator("#brief-draft")
                preview = page.locator("#brief-preview")
                for field in (audience, extra):
                    await expect(field).to_have_css("direction", "rtl")
                await audience.fill("Store staff")
                await extra.fill("https://example.org/catalog?model=A-12")
                for field in (audience, extra):
                    await expect(field).to_have_css("direction", "ltr")
                await expect(extra).to_have_value("https://example.org/catalog?model=A-12")
                if engine.name == "chromium":
                    await page.locator("#brief-form").screenshot(
                        path=output / "arabic-enquiry-mixed-direction-390.png", animations="disabled")
                await extra.fill("قبل ٢٠ يناير")
                await expect(extra).to_have_css("direction", "rtl")
                for field in (audience, extra):
                    await field.fill("")
                    await expect(field).to_have_css("direction", "rtl")
                await control.press("Enter")
                await expect(page).to_have_url(URL)
                await expect(audience).to_have_value("زبائن محل الصيانة والموظفين")
                await expect(need).to_have_value("متابعة حالة الجهاز بدون اتصال، والموظف بحدّثها من مكان واحد")
                await expect(audience).to_be_focused()
                assert await need.evaluate("""el => el.tagName === 'TEXTAREA' &&
                    el.scrollHeight <= el.clientHeight + 1 && el.scrollWidth <= el.clientWidth + 1""")
                await expect(extra).to_have_value("")
                await expect(preview).to_be_hidden()
                await expect(need).to_have_css("direction", "rtl")
                assert len(page.context.pages) == 1
                note = page.locator("#brief-demo-form-status")
                await expect(note).to_contain_text("ما جهّزنا مسودة ولا أرسلنا إشي")
                if engine.name == "chromium":
                    await page.locator("#brief-form").screenshot(
                        path=output / "arabic-enquiry-demo-390.png", animations="disabled")
                await need.fill("Track device repairs")
                await expect(need).to_have_css("direction", "ltr")
                await audience.fill("طاقم المدرسة")
                await need.fill("")
                await expect(need).to_have_css("direction", "rtl")
                await extra.fill("رابط عام لاحقاً")
                await control.press("Enter")
                await expect(audience).to_have_value("طاقم المدرسة")
                await expect(need).to_have_value("")
                await expect(extra).to_have_value("رابط عام لاحقاً")
                await expect(page.locator("#brief-demo-example-status")).to_contain_text("خلّينا محتوى النموذج مثل ما هو")
                await need.fill("متابعة الصفوف")
                await need.evaluate("el => el.setSelectionRange(el.value.length, el.value.length)")
                await need.press("Enter")
                await expect(need).to_have_value("متابعة الصفوف\n")
                await expect(preview).to_be_hidden()
                await need.fill("متابعة الصفوف\nوتحديث الحالة")
                await page.get_by_role("button", name="جهّز مسودة الرسالة", exact=True).press("Enter")
                await expect(preview).to_be_visible()
                assert "متابعة الصفوف\nوتحديث الحالة" in await draft.input_value()
                await draft.fill("هذه مسودة كتبتها بنفسي.")
                await control.press("Enter")
                await expect(draft).to_have_value("هذه مسودة كتبتها بنفسي.")
                await expect(page).to_have_url(URL)
                await page.close()
            print(f"{engine.name}: optional example fills blank fields and preserves user input and draft", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
