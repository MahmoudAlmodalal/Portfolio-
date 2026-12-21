"""Visitors can find the housing concept and discuss it without confusing it for inventory."""
import asyncio
from pathlib import Path
from xml.etree import ElementTree

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASE = "#case-real-estate-landing-page"
AR = (ROOT / "ar.html").as_uri() + "#example-property-ar"
ART = ROOT / "images/illustrations/real-estate.svg"
SVG = "{http://www.w3.org/2000/svg}"


def check_art_labels():
    root = ElementTree.parse(ART).getroot()
    labels = {node.text for node in root.iter(SVG + "text")}
    assert {"DESIGN CONCEPT", "Sample listings", "Sample districts", "Example saves"} <= labels
    assert "not a working property search" in root.findtext(SVG + "desc", "")



async def main():
    check_art_labels()
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + ("#projects" if scripts else CASE))
                card = page.locator(CASE)
                if scripts:
                    await page.get_by_role("searchbox", name="Find a project").fill("عقارات")
                    await expect(page.locator(".project-card:visible")).to_have_count(1)
                    await expect(card).to_have_css("content-visibility", "visible")
                await expect(card.get_by_text("Concept illustration", exact=True)).to_be_visible()
                await expect(card.locator(".case-access-note")).to_contain_text("not a live search or current inventory")
                check = card.get_by_role("figure", name="What if no homes match?")
                await expect(check).to_contain_text("let them change the area")
                await expect(check).to_contain_text("not a working filter")
                await expect(check.get_by_role("button")).to_have_count(0)
                empty_en = check.locator("p:not(.property-budget-check) > .property-empty-message")
                await expect(empty_en).to_contain_text("No homes are listed in Pine Quarter right now")
                assert await empty_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                empty_next = check.locator("p:not(.property-budget-check) > .property-empty-next")
                await expect(empty_next).to_have_text("Next step: “Change neighborhood.”")
                await expect(empty_next.locator("a, button, input")).to_have_count(0)
                assert await empty_next.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                unavailable_en = check.locator(".property-unavailable-example")
                await expect(unavailable_en).to_contain_text("same area and price range")
                await expect(unavailable_en.locator(".property-saved-status")).to_have_text("This listing is no longer available.")
                await expect(unavailable_en.locator(".property-return-label")).to_have_text("Suggested link: Return to my search")
                await expect(unavailable_en.locator("a, button, input")).to_have_count(0)
                await expect(unavailable_en).to_have_css("border-top-style", "solid")
                kept = unavailable_en.locator('dl[aria-labelledby="property-saved-search-en"]')
                await expect(kept.locator("dt")).to_have_text(['Neighborhood', 'Monthly rent'])
                await expect(kept.locator("dd")).to_have_text(['Pine Quarter', '$700–$900'])
                assert await kept.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                assert await unavailable_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await unavailable_en.screenshot(
                        path=output / f"property-unavailable-en-{width}.png", animations="disabled")
                budget = check.locator(".property-budget-check")
                await expect(budget.locator(".property-empty-message")).to_have_text("No homes in Pine Quarter match $700–$900 a month.")
                await expect(budget.locator(".property-empty-next")).to_have_text("Next step: Change the budget and keep Pine Quarter selected.")
                await expect(budget.locator("a, button, input")).to_have_count(0)
                assert await budget.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await budget.screenshot(path=output / f"property-budget-en-{width}.png", animations="disabled")
                assert await check.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390 and not scripts:
                    await check.screenshot(path=output / "property-no-listings-example-390.png", animations="disabled")
                design_url = await card.get_by_role("link", name="View on Mostaql").get_attribute("href")
                assert design_url and design_url.startswith("https://mostaql.com/portfolio/3416259-")
                action = card.get_by_role("link", name="Plan a similar property page")
                await action.scroll_into_view_if_needed()
                assert await action.evaluate("el => el.offsetHeight") >= 44
                photo = card.locator("img")
                await photo.scroll_into_view_if_needed()
                await page.wait_for_function("(sel) => {const img = document.querySelector(sel); return img.complete && img.naturalWidth > 0;}", arg=CASE + " img")
                if engine.name == "chromium" and width == 390 and scripts:
                    await card.screenshot(path=output / "property-design-concept-390.png", animations="disabled")
                await action.focus()
                await page.keyboard.press("Enter")
                if scripts:
                    await expect(page.get_by_role("heading", name="What would make work easier?")).to_be_in_viewport()
                    await expect(page.locator("#contact-example-name")).to_have_text("Real Estate Landing Page")
                else:
                    await expect(page).to_have_url(URL + "#contact")
                    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                await page.goto(URL + "#skills")
                service = page.locator("#skills").get_by_role("link", name="Property website Design concept")
                await expect(service).to_have_accessible_description(
                    "Review how visitors choose an area before building the search.")
                await expect(service).to_have_attribute("href", CASE)
                await service.focus()
                await expect(service).to_be_focused()
                bounds = await service.bounding_box()
                assert bounds and bounds["height"] >= 44 and 0 <= bounds["x"], (engine.name, width, bounds)
                assert bounds["x"] + bounds["width"] <= width + 1, (engine.name, width, bounds)
                if engine.name == "chromium" and width == 390 and not scripts:
                    await service.screenshot(path=output / "property-service-shortcut-390.png",
                                             animations="disabled")
                await service.press("Enter")
                await expect(page).to_have_url(URL + CASE)
                await expect(card.get_by_role("heading", name="Real Estate Landing Page")).to_be_in_viewport()
                await page.goto(URL + "#process")
                question = page.get_by_text("I have an idea, not a full brief.", exact=True)
                concept = page.get_by_role("link", name="See a property page concept")
                await expect(concept).to_be_hidden()
                await question.press("Enter")
                await expect(question.locator("..")).to_contain_text("before building search or connecting listings")
                await expect(concept).to_have_attribute("href", CASE)
                await concept.focus()
                await expect(concept).to_be_focused()
                if engine.name == "chromium" and width == 390 and not scripts:
                    await question.locator("..").screenshot(
                        path=output / "project-design-first-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + CASE)
                await expect(card.get_by_text("Concept illustration", exact=True)).to_be_in_viewport()
                await page.go_back()
                await expect(page).to_have_url(URL + "#process")
                await page.goto(URL + CASE)
                ar_link = card.get_by_role("link", name="المثال بالعربي")
                await expect(ar_link).to_have_attribute("hreflang", "ar")
                await ar_link.press("Enter")
                await expect(page).to_have_url(AR)
                story = page.locator("#example-property-ar")
                await expect(story.get_by_role("heading", name="البحث عن بيت حسب المنطقة")).to_be_visible()
                await expect(story).to_contain_text("مش بحث شغّال ولا عروض عقارية حقيقية")
                empty_ar = story.locator("p:not(.property-budget-check) > .property-empty-message")
                await expect(empty_ar).to_contain_text("ما في عقارات معروضة بحي النخيل حالياً")
                assert await empty_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                empty_next = story.locator("p:not(.property-budget-check) > .property-empty-next")
                await expect(empty_next).to_have_text("الخطوة التالية: «غيّر الحي».")
                await expect(empty_next.locator("a, button, input")).to_have_count(0)
                assert await empty_next.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                unavailable_ar = story.locator(".property-unavailable-example")
                await expect(unavailable_ar).to_contain_text("نفس الحي ونطاق السعر")
                await expect(unavailable_ar.locator(".property-saved-status")).to_have_text("هاد العرض ما عاد متاح.")
                await expect(unavailable_ar.locator(".property-return-label")).to_have_text("نصّ الرابط المقترح: ارجع لبحثي")
                await expect(unavailable_ar.locator("a, button, input")).to_have_count(0)
                await expect(unavailable_ar).to_have_css("border-top-style", "solid")
                kept = unavailable_ar.locator('dl[aria-labelledby="property-saved-search-ar"]')
                await expect(kept.locator("dt")).to_have_text(['الحي', 'الإيجار الشهري'])
                await expect(kept.locator("dd")).to_have_text(['حي النخيل', 'من ٧٠٠ إلى ٩٠٠ دولار'])
                assert await kept.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                assert await unavailable_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await unavailable_ar.screenshot(
                        path=output / f"property-unavailable-ar-{width}.png", animations="disabled")
                budget = story.locator(".property-budget-check")
                await expect(budget.locator(".property-empty-message")).to_have_text("ما في عروض بحي النخيل ضمن ٧٠٠ إلى ٩٠٠ دولار بالشهر.")
                await expect(budget.locator(".property-empty-next")).to_have_text("الخطوة التالية: عدّل الميزانية وخلي حي النخيل محدد.")
                await expect(budget.locator("a, button, input")).to_have_count(0)
                assert await budget.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await budget.screenshot(path=output / f"property-budget-ar-{width}.png", animations="disabled")
                assert await story.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390 and not scripts:
                    await story.screenshot(path=output / "property-arabic-story-390.png", animations="disabled")
                design = story.get_by_role("link", name="شوف التصميم على مستقل تبويب جديد")
                await expect(design).to_have_attribute("href", design_url)
                await expect(design).to_have_attribute("target", "_blank")
                await expect(design).to_have_attribute("rel", "noopener noreferrer")
                await design.focus()
                await expect(design).to_be_focused()
                bounds = await design.bounding_box()
                assert bounds and bounds["height"] >= 44
                assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= width + 1
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await design.screenshot(path=output / f"property-design-direct-ar-{width}.png",
                                            animations="disabled")
                await expect(story.get_by_role("link", name="اقرأ تفاصيل المثال بالإنجليزي")).to_have_attribute(
                    "href", "index.html" + CASE)
                await story.get_by_role("link", name="ناقش معي موقع عقارات").press("Enter")
                await expect(page).to_have_url(AR.split("#")[0] + "#contact")
                if scripts:
                    await expect(page.locator("#brief-example-title")).to_have_text("موقع عقارات")
                    await expect(page.locator("#brief-example-review")).to_have_attribute("href", "#example-property-ar")
                base_ar = AR.split("#")[0]
                await page.goto(base_ar + "#services-ar")
                property_ar = page.locator("#services-ar").get_by_role("link", name="بدي موقع عقارات", exact=True)
                await expect(property_ar).to_have_accessible_description("شوف تصوّر البحث حسب الحي قبل برمجة الموقع.")
                await expect(property_ar).to_have_attribute("href", "#example-property-ar")
                await property_ar.focus()
                await expect(property_ar).to_be_focused()
                ar_bounds = await property_ar.bounding_box()
                assert ar_bounds and ar_bounds["height"] >= 44 and ar_bounds["x"] >= -1, (engine.name, width, ar_bounds)
                assert ar_bounds["x"] + ar_bounds["width"] <= width + 1, (engine.name, width, ar_bounds)
                if engine.name == "chromium" and width == 390 and not scripts:
                    await property_ar.screenshot(path=output / "property-service-shortcut-ar-390.png",
                                                 animations="disabled")
                await property_ar.press("Enter")
                await expect(page).to_have_url(AR)
                await expect(story.get_by_role("heading", name="البحث عن بيت حسب المنطقة")).to_be_in_viewport()
                await page.goto(base_ar + "#process-ar")
                idea = page.locator("#start-with-an-idea-ar")
                jump = idea.get_by_role("link", name="شوف مثال موقع عقارات بالعربي")
                await expect(jump).to_be_hidden()
                await idea.locator("summary").press("Enter")
                await expect(idea).to_contain_text("قبل ما نبني البحث أو نربط العقارات الحقيقية")
                await expect(jump).to_have_attribute("href", "#example-property-ar")
                await jump.focus()
                await expect(jump).to_be_focused()
                if engine.name == "chromium" and width == 390 and not scripts:
                    await idea.screenshot(path=output / "property-idea-first-arabic-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(AR)
                await expect(story.get_by_role("heading", name="البحث عن بيت حسب المنطقة")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: honest labels, contact, and design-first route")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
