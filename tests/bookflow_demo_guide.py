"""The portfolio separates the Arabic library demo from actual inventory."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-bookflow-lms"
DEMO = "https://mahmoudalmodalal.github.io/bookflow-lms/"


async def check_hold_example(page, case, language, engine, scripts, output):
    panel = case.locator(".bookflow-hold-example")
    summary = panel.locator("summary")
    await expect(panel.locator("dt").first).to_be_hidden()
    await summary.press("Enter")
    await expect(summary).to_be_focused()
    expected = {
        "ar": (["القارئ بشوف", "الموظف بشوف"], "مش متاحة للاستعارة", "إعارة النسخة ١ بتضل زي ما هي", "مش خيار موجود في الديمو"),
        "en": (["Readers see", "Staff see"], "isn’t available to borrow", "Copy 1’s loan stays unchanged", "not a control in the demo"),
    }
    labels, readers, staff, boundary = expected[language]
    await expect(panel.locator("dt")).to_have_text(labels)
    await expect(panel.locator("dd").first).to_contain_text(readers)
    await expect(panel.locator("dd").last).to_contain_text(staff)
    await expect(panel.locator("p")).to_contain_text(boundary)
    await expect(panel.locator("a, button, input")).to_have_count(0)
    bounds = await summary.bounding_box()
    assert bounds and bounds["height"] >= 44
    assert await panel.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    if engine == "chromium" and not scripts:
        for width in (390, 1440):
            await page.set_viewport_size({"width": width, "height": 844})
            assert await panel.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            await panel.screenshot(path=output / f"bookflow-reserved-{language}-{width}.png", animations="disabled")
        await page.set_viewport_size({"width": 390, "height": 844})
    await summary.press("Enter")
    await expect(panel.locator("dt").first).to_be_hidden()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for scripts in (True, False):
                page = await browser.new_page(viewport={"width": 390, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                case = page.get_by_role("article", name="BookFlow LMS", exact=True)
                choose_again = case.get_by_role("link", name="Choose another example", exact=True)
                await expect(choose_again).to_have_attribute("href", "#project-shortcuts")
                await expect(choose_again).not_to_have_attribute("target", "_blank")
                if engine.name == "chromium" and not scripts:
                    await choose_again.screenshot(path=output / "bookflow-choose-another-390.png", animations="disabled")
                await choose_again.press("Enter")
                await expect(page).to_have_url(URL.replace("#case-bookflow-lms", "#project-shortcuts"))
                chooser = page.locator("#project-shortcuts")
                await expect(chooser).to_have_attribute("open", "")
                await expect(chooser.locator(":scope > summary")).to_be_in_viewport()
                await expect(chooser.get_by_role("link", name="See a library loan example", exact=True)).to_be_visible()
                await page.goto(URL)
                await expect(case.get_by_text("Demo page screenshot", exact=True)).to_be_visible()
                await expect(case.get_by_text("search by title or author", exact=False)).to_be_visible()
                await expect(case.get_by_text("aren’t a library’s actual inventory", exact=False)).to_be_visible()
                copy_check = case.locator(".bookflow-copy-check")
                await expect(copy_check).to_contain_text("Planning your own library tool?")
                await expect(copy_check).to_contain_text("one on loan, one on the shelf")
                await expect(copy_check).to_contain_text("without changing the other copy’s loan")
                assert await copy_check.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                sample = case.locator(".bookflow-copy-sample")
                await expect(sample.locator("strong")).to_have_text(["Copy 1", "Copy 2"])
                await expect(sample.locator(":scope > span")).to_have_text(["Copy 1 On loan", "Copy 2 On the shelf"])
                await expect(sample.locator("a, button, input")).to_have_count(0)
                assert await sample.evaluate("""el => [el, ...el.children].every(node =>
                    node.scrollWidth <= node.clientWidth + 1)""")
                next_step = case.locator(".bookflow-copy-next")
                await expect(next_step).to_have_text("Lend copy 2. Keep copy 1’s loan unchanged.")
                await expect(next_step.locator("a, button, input")).to_have_count(0)
                assert await next_step.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await check_hold_example(page, case, "en", engine.name, scripts, output)
                return_en = case.locator(".bookflow-return-check")
                await expect(return_en).to_contain_text("not shelved")
                await expect(return_en.locator("button, a, input")).to_have_count(0)
                stages_en = return_en.locator(".bookflow-return-stages")
                await expect(stages_en.locator("strong")).to_have_text(["Returned", "On the shelf"])
                await expect(stages_en.locator('[aria-hidden="true"]')).to_have_count(1)
                boundary_en = case.locator(".bookflow-design-boundary")
                await expect(boundary_en).to_contain_text("not controls in the demo")
                await expect(boundary_en.locator("a, button")).to_have_count(0)
                if engine.name == "chromium" and not scripts:
                    await boundary_en.locator("..").screenshot(
                        path=output / "bookflow-design-boundary-en-390.png", animations="disabled")
                assert await return_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and not scripts:
                    await return_en.screenshot(path=output / "bookflow-return-before-shelving-en-390.png",
                                                animations="disabled")
                if engine.name == "chromium" and not scripts:
                    await copy_check.screenshot(path=output / "bookflow-two-copies-390.png", animations="disabled")
                key = case.locator(".library-status-key")
                await expect(key.locator("dt")).to_have_text(["متاح", "معار", "مباع"])
                await expect(key.locator("dd strong")).to_have_text(["Available", "On loan", "Sold"])
                await expect(key.locator("dd span")).to_have_text([
                    "Check the shelf for a copy.",
                    "Check with staff before promising a return date.",
                    "Look for another copy to lend.",
                ])
                assert await key.evaluate("el => [...el.children].every(row => row.scrollWidth <= row.clientWidth + 1)")
                if engine.name == "chromium" and not scripts:
                    await key.screenshot(path=output / "bookflow-status-next-steps-390.png", animations="disabled")
                assert await key.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and not scripts:
                    await case.locator(".comparison-example").screenshot(
                        path=output / "bookflow-bilingual-status-key-390.png", animations="disabled")
                demo = case.get_by_role("link", name="Open Arabic demo", exact=True)
                await expect(demo).to_have_attribute("href", DEMO)
                frame = case.locator(".project-card-img")
                await frame.scroll_into_view_if_needed()
                if scripts:
                    await frame.press("Enter")
                    dialog = page.get_by_role("dialog", name="BookFlow LMS")
                    await expect(dialog.locator("#lightbox-view-description")).to_contain_text("six sample books")
                    await expect(dialog.get_by_role("link", name="Open Arabic demo", exact=True)).to_have_attribute("href", DEMO)
                    await page.keyboard.press("Escape")
                    await expect(frame).to_be_focused()
                else:
                    await expect(frame).to_have_accessible_name("Open the BookFlow LMS demo")
                    await expect(frame).to_have_attribute("href", DEMO)
                if engine.name == "chromium" and not scripts:
                    img = frame.locator("img")
                    await page.wait_for_function("el => el.complete && el.naturalWidth > 0", arg=await img.element_handle())
                    await case.screenshot(path=output / "bookflow-client-demo-guide-390.png", animations="disabled")
                bookstore = case.get_by_role("link", name="Designing a bookstore? See BookHaven")
                await bookstore.press("Enter")
                await expect(page).to_have_url(URL.replace("#case-bookflow-lms", "#case-bookhaven"))
                shop = page.get_by_role("article", name="BookHaven", exact=True)
                await expect(shop).to_be_focused()
                await expect(shop.get_by_text("Presentation mockup", exact=True)).to_be_visible()
                reading = shop.locator(".mockup-reading-points")
                await expect(reading.locator("dt")).to_have_text(["Reader view", "Staff view"])
                await expect(reading.locator("dd").first).to_contain_text("phone shows a book")
                await expect(reading.locator("dd").last).to_contain_text("not real sales data")
                assert await reading.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and not scripts:
                    await reading.screenshot(path=output / "bookhaven-reader-staff-390.png", animations="disabled")
                back_to_library = shop.get_by_role("link", name="Managing loans? See BookFlow")
                await back_to_library.focus()
                await expect(back_to_library).to_be_focused()
                if engine.name == "chromium" and not scripts:
                    image = shop.locator("img")
                    await image.scroll_into_view_if_needed()
                    await image.evaluate("el => el.decode()")
                    await shop.screenshot(path=output / "bookhaven-library-alternative-390.png", animations="disabled")
                await back_to_library.press("Enter")
                await expect(page).to_have_url(URL)
                await expect(case).to_be_focused()
                await page.go_back()
                await expect(page).to_have_url(URL.replace("#case-bookflow-lms", "#case-bookhaven"))
                await page.goto(URL)
                to_arabic = case.get_by_role("link", name="المثال بالعربي")
                await expect(to_arabic).to_have_attribute("hreflang", "ar")
                await to_arabic.press("Enter")
                ar_url = (ROOT / "ar.html").as_uri()
                await expect(page).to_have_url(ar_url + "#example-library-ar")
                ar_case = page.locator("#example-library-ar")
                await expect(ar_case.get_by_role("heading", name="نسختين من نفس الكتاب")).to_be_in_viewport()
                sample = ar_case.locator(".bookflow-copy-sample")
                await expect(sample.locator("strong")).to_have_text(["نسخة ١", "نسخة ٢"])
                await expect(sample.locator(":scope > span")).to_have_text(["نسخة ١ مُعارة", "نسخة ٢ على الرف"])
                await expect(sample.locator("a, button, input")).to_have_count(0)
                assert await sample.evaluate("""el => [el, ...el.children].every(node =>
                    node.scrollWidth <= node.clientWidth + 1)""")
                next_step = ar_case.locator(".bookflow-copy-next")
                await expect(next_step).to_have_text("أعِر النسخة ٢. خلّي إعارة النسخة ١ زي ما هي.")
                await expect(next_step.locator("a, button, input")).to_have_count(0)
                assert await next_step.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await check_hold_example(page, ar_case, "ar", engine.name, scripts, output)
                return_ar = ar_case.locator(".bookflow-return-check")
                await expect(return_ar).to_contain_text("لسه مش عالرف")
                await expect(return_ar.locator("button, a, input")).to_have_count(0)
                stages_ar = return_ar.locator(".bookflow-return-stages")
                await expect(stages_ar.locator("strong")).to_have_text(["تم الإرجاع", "على الرف"])
                await expect(stages_ar.locator('[aria-hidden="true"]')).to_have_count(1)
                boundary_ar = ar_case.locator(".bookflow-design-boundary")
                await expect(boundary_ar).to_contain_text("مش أزرار في الديمو")
                await expect(boundary_ar.locator("a, button")).to_have_count(0)
                if engine.name == "chromium" and not scripts:
                    await boundary_ar.locator("..").screenshot(
                        path=output / "bookflow-design-boundary-ar-390.png", animations="disabled")
                assert await return_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and not scripts:
                    await return_ar.screenshot(path=output / "bookflow-return-before-shelving-ar-390.png",
                                                animations="disabled")
                await expect(ar_case).to_contain_text("مش سجلات مكتبة حقيقية")
                assert await ar_case.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and not scripts:
                    await ar_case.screenshot(path=output / "bookflow-ara-copy-check-390.png", animations="disabled")
                await expect(ar_case.get_by_role("link", name="تفاصيل المثال بالإنجليزي")).to_have_attribute(
                    "href", "index.html#case-bookflow-lms")
                await ar_case.get_by_role("link", name="ناقش معي نظام مكتبة").press("Enter")
                await expect(page).to_have_url(ar_url + "#contact")
                if scripts:
                    await expect(page.locator("#brief-example-title")).to_have_text("استعارة الكتب")
                await page.close()
                print(f"{engine.name} scripts={scripts}: sample scope, guide and Arabic demo destination")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
