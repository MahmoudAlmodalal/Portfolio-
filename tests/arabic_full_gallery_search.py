"""Start a portfolio search in Arabic without rebuilding the gallery."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "ar.html").as_uri() + "#samples"
QUERY = "«اسْتِعارَةُ كِتاب؟»"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, zoom in ((390, True, 100), (320, True, 100), (320, True, 200),
                                         (390, False, 100), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(SOURCE)
                if zoom == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                search = page.get_by_role("search", name="ابحث في كل الأعمال")
                query = search.get_by_role("searchbox", name="ابحث في كل الأعمال")
                await expect(query).to_have_accessible_description(
                    "ابحث باللغتين. النتائج بتظهر في المعرض الإنجليزي. إذا ظهر «النتيجة بالعربي»، افتحه لنفس المثال. "
                    "بحثك بيظهر برابط النتائج. اكتب اسم مهمة، مش اسم زبون أو رقم طلب.")
                fallback = page.get_by_role("link", name="تصفّح كل الأعمال بالإنجليزي", exact=True)
                if scripts:
                    await expect(fallback).to_have_count(0)
                else:
                    await expect(fallback).to_be_visible()
                    await expect(fallback).to_have_attribute("href", "index.html#projects")
                    if engine.name == "chromium" and width == 390:
                        await page.locator(".gallery-search-fallback-ar").screenshot(
                            path=output / "arabic-gallery-browse-fallback-390.png", animations="disabled")
                await query.fill(QUERY)
                await expect(query).to_have_css("direction", "rtl")
                assert await search.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                hints = search.locator("#full-gallery-search-note-ar > span")
                await expect(hints).to_have_count(3)
                await expect(hints.nth(1).locator("strong")).to_have_text("«النتيجة بالعربي»،")
                privacy = hints.last
                await expect(privacy).to_have_attribute("id", "full-gallery-search-privacy-ar")
                await expect(privacy).to_be_visible()
                assert await privacy.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), (engine.name, width, zoom)
                blocks = await hints.evaluate_all("els => els.map(el => el.getBoundingClientRect().toJSON())")
                assert blocks[1]["top"] >= blocks[0]["bottom"] - 1
                assert blocks[2]["top"] >= blocks[1]["bottom"] - 1
                if zoom == 200:
                    form_box = await search.bounding_box()
                    query_box = await query.bounding_box()
                    assert query_box["width"] >= form_box["width"] * .90, (engine.name, query_box, form_box)
                if engine.name == "chromium" and zoom == 200:
                    await search.screenshot(path=output / "arabic-gallery-search-start-320-200pct.png",
                                            animations="disabled")
                button = search.get_by_role("button", name="اعرض النتائج")
                assert await button.evaluate("el => el.getBoundingClientRect().height >= 44")
                if engine.name == "chromium" and width == 390 and scripts:
                    await search.screenshot(path=output / "arabic-gallery-search-start-390.png",
                                            animations="disabled")
                await query.press("Enter")
                await page.wait_for_url("**/index.html?*#projects")
                destination = urlsplit(page.url)
                assert parse_qs(destination.query) == {"find": [QUERY]}
                assert destination.fragment == "projects"
                if scripts:
                    await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value(QUERY)
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["BookFlow LMS"])
                    result_link = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
                    await expect(result_link).to_have_attribute("href", "ar.html#example-library-ar")
                    if engine.name == "chromium" and width == 390:
                        await page.locator(".project-discovery").screenshot(
                            path=output / "arabic-gallery-search-result-390.png", animations="disabled")
                    await result_link.press("Enter")
                    await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-library-ar")
                    await expect(page.locator("#example-library-ar")).to_be_in_viewport()
                    await page.go_back()
                    await page.wait_for_url("**/index.html?*#projects")
                    await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value(QUERY)
                    await expect(result_link).to_be_visible()
                else:
                    await expect(page.get_by_role("article", name="BookFlow LMS", exact=True)).to_be_visible()
                if scripts and zoom == 100:
                    field = page.get_by_role("searchbox", name="Find a project")
                    recovery = page.locator("#project-recovery-ar")
                    await expect(recovery).to_be_hidden()
                    await field.fill("تلسكوب فضائي تجريبي")
                    await expect(recovery).to_be_visible()
                    await expect(recovery).to_contain_text("جرّب مثال قريب من شغلك")
                    await expect(page.get_by_role("link", name="جرّب دليل الأمثلة بالعربي")).to_have_attribute(
                        "href", "ar.html#sample-chooser")
                    if engine.name == "chromium" and width == 390:
                        await recovery.screenshot(path=output / "arabic-no-search-match-390.png",
                                                  animations="disabled")
                    actions = page.get_by_role("group", name="اقتراحات بحث بالعربي")
                    booking = actions.get_by_role("button", name="مثال تنظيم المواعيد")
                    attendance = actions.get_by_role("button", name="مثال حضور الطلاب")
                    file_sorting = actions.get_by_role("button", name="مثال فرز الفواتير")
                    for suggestion in (booking, attendance, file_sorting):
                        assert await suggestion.evaluate("""el => {
                            const box = el.getBoundingClientRect();
                            return box.height >= 44 && box.left >= -1 && box.right <= innerWidth + 1;
                        }""")
                    boxes = await actions.evaluate("""el => {
                        const group = el.getBoundingClientRect();
                        const buttons = [...el.querySelectorAll('button')].map(b => b.getBoundingClientRect().toJSON());
                        return {width: group.width, buttons};
                    }""")
                    first, second, third = boxes["buttons"]
                    assert abs(first["y"] - second["y"]) < 1
                    if width < 480:
                        assert third["y"] > first["y"] and abs(third["width"] - boxes["width"]) < 2, boxes
                    elif width >= 760:
                        assert abs(first["y"] - third["y"]) < 1 and abs(first["width"] - third["width"]) < 2, boxes
                    await expect(attendance).to_be_visible()
                    assert await attendance.evaluate("el => el.getBoundingClientRect().height >= 44")
                    if engine.name == "chromium" and width == 390:
                        await actions.screenshot(path=output / "arabic-search-suggestions-390.png",
                                                 animations="disabled")
                    await booking.press("Enter")
                    await expect(field).to_have_value("تنظيم المواعيد")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["2Wash"])
                    await expect(page.locator("#title-case-2wash")).to_be_focused()
                    await expect(page.get_by_role("link", name="النتيجة بالعربي", exact=True)).to_have_attribute(
                        "href", "ar.html#example-booking-ar")
                    await field.fill("تلسكوب فضائي تجريبي")
                    await attendance.press("Enter")
                    await expect(field).to_have_value("حضور الطلاب")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["EduTracker"])
                    await expect(page.locator("#title-case-edutracker")).to_be_focused()
                    await field.fill("تلسكوب فضائي تجريبي")
                    await file_sorting.press("Enter")
                    await expect(field).to_have_value("فرز الفواتير")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["Doc-sorter"])
                    await expect(page.locator("#title-case-doc-sorter")).to_be_focused()
                    await expect(page.get_by_role("link", name="النتيجة بالعربي", exact=True)).to_have_attribute(
                        "href", "ar.html#example-doc-sorter-ar")
                    await expect(recovery).to_be_hidden()
                    await field.fill("xyz no matches")
                    await expect(page.locator("#project-no-results")).to_be_visible()
                    await expect(actions).to_be_hidden()
                    await expect(recovery).to_be_hidden()
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
