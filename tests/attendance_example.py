"""EduTracker's example explains offline attendance without exposing any records."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#case-edutracker"
AR = (ROOT / "ar.html").as_uri() + "#example-edutracker-ar"


async def check_class_report(story, lang, engine, width, output):
    report = story.locator(".attendance-class-report")
    summary = report.locator("summary")
    label = report.locator(".attendance-class-label")
    await expect(label).to_be_hidden()
    await summary.press("Enter")
    await expect(summary).to_be_focused()
    await expect(label).to_be_visible()
    heading, body = {
        "ar": ("الحضور · الشعبة أ · ١٩ أيار", "للشعبة ب تقرير لحاله"),
        "en": ("Attendance · Class A · 19 May", "Class B keeps a separate report"),
    }[lang]
    await expect(label.locator("strong")).to_have_text(heading)
    await expect(label.locator("span")).to_contain_text(body)
    await expect(report.locator("a, input, button")).to_have_count(0)
    assert (await summary.bounding_box())["height"] >= 44
    assert await report.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    if engine == "chromium" and width in (390, 1440):
        await report.screenshot(path=output / f"attendance-class-report-{lang}-{width}.png",
                                animations="disabled")
    await summary.press("Enter")
    await expect(label).to_be_hidden()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(EN)
                card = page.locator("#case-edutracker")
                block = card.locator(".attendance-journey")
                await expect(block).to_be_hidden()
                await card.locator(".project-details > summary").press("Enter")
                await expect(block.get_by_role("listitem").locator("strong")).to_have_text(
                    ["Start attendance", "Keep taking attendance offline", "Check the school register"])
                steps_en = block.get_by_role("list")
                await expect(steps_en).to_contain_text("before marking attendance complete")
                if engine.name == "chromium" and width == 390:
                    await steps_en.screenshot(path=output / "attendance-register-step-en-390.png", animations="disabled")
                await expect(block).to_contain_text("not offline payments or messaging")
                english_check = block.locator(".attendance-sync-check")
                await expect(english_check.locator("p")).to_be_hidden()
                await english_check.locator("summary").press("Enter")
                await expect(english_check.locator("p")).to_contain_text("the school register still shows 17")
                await expect(english_check.locator("p")).to_contain_text("the last entry hasn’t reached it yet")
                matching_en = english_check.locator(".attendance-matching-total")
                await expect(matching_en).to_contain_text("17 students match")
                await expect(matching_en.locator(".attendance-matching-count")).to_have_text(['18 present', '18 present'])
                await expect(matching_en.locator(".attendance-matching-record")).to_have_text(['Student A marked present', 'Student B marked present'])
                await expect(matching_en.locator("dt").first).to_have_text("Teacher’s device")
                assert await matching_en.locator("dl > div").evaluate_all(
                    "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)")
                await expect(matching_en).to_contain_text("Compare the individual attendance records")
                assert await matching_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await matching_en.screenshot(path=output / "attendance-matching-total-en-390.png",
                                                    animations="disabled")
                conflict_en = english_check.locator(".attendance-conflict-example")
                await expect(conflict_en).to_contain_text("rather than counting the student twice")
                assert await conflict_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await conflict_en.screenshot(path=output / "attendance-conflict-en-390.png",
                                                  animations="disabled")
                counts_en = english_check.locator(":scope > .attendance-counts")
                await expect(counts_en.locator("dt")).to_have_text(["Teacher’s device", "School register"])
                await expect(counts_en.locator("dd")).to_have_text(["18", "17"])
                assert await counts_en.evaluate("el => [el, ...el.children].every(n => n.scrollWidth <= n.clientWidth + 1)")
                if engine.name == "chromium" and width == 1440:
                    await counts_en.screenshot(path=output / "attendance-counts-en-1440.png", animations="disabled")
                assert await block.evaluate("(node) => node.scrollWidth === node.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await block.screenshot(path=output / "attendance-en-390.png", animations="disabled")
                unmarked_en = block.locator(".attendance-unmarked-check")
                await expect(unmarked_en.locator("p:not(.attendance-correction-example):not(.attendance-report-phase)")).to_be_hidden()
                await expect(unmarked_en.locator(".attendance-correction-example")).to_be_hidden()
                await unmarked_en.locator("summary").press("Enter")
                await expect(unmarked_en.locator(".attendance-report-phase")).to_have_text(["Before correction", "After correction"])
                await expect(unmarked_en.locator("p:not(.attendance-correction-example):not(.attendance-report-phase)")).to_contain_text("Don’t count it as an absence")
                rows_en = unmarked_en.locator(".attendance-report-sample")
                correction_en = unmarked_en.locator(".attendance-correction-example")
                refresh = correction_en.locator(".attendance-report-refresh")
                await expect(refresh.locator(":scope > strong")).to_have_text("Before sharing:")
                await expect(refresh).to_contain_text("A file already downloaded won’t update by itself.")
                await expect(refresh.locator(".attendance-version-tip strong")).to_have_text("Attendance · 19 May · Corrected")
                assert await refresh.locator(".attendance-version-tip").evaluate(
                    "el => el.scrollWidth <= el.clientWidth + 1")
                await expect(refresh.locator("a, button, input")).to_have_count(0)
                assert await refresh.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(correction_en).to_contain_text("19 present, 0 absent and 1 not marked")
                assert await correction_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                corrected_en = unmarked_en.locator(".attendance-correction-result")
                await expect(corrected_en.locator("dd")).to_have_text(["19", "0", "1"])
                values_en = await corrected_en.locator("dd").all_text_contents()
                assert sum(map(int, values_en)) == 20
                assert await corrected_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                columns_en = await corrected_en.evaluate("""el => {
                    const before = el.parentElement.querySelector(".attendance-report-sample");
                    const tracks = node => getComputedStyle(node).gridTemplateColumns.trim().split(/ +/).length;
                    return [tracks(before), tracks(el)];
                }""")
                assert columns_en[0] == columns_en[1], (engine.name, width, columns_en)
                if width == 390:
                    assert columns_en == [3, 3], (engine.name, width, columns_en)
                if engine.name == "chromium" and width == 390:
                    await corrected_en.screenshot(path=output / "attendance-mark-correction-result-en-390.png",
                                                  animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await correction_en.screenshot(path=output / "attendance-mark-correction-en-390.png",
                                                   animations="disabled")
                await expect(rows_en.locator("dt")).to_have_text(["Present", "Absent", "Not marked"])
                await expect(rows_en.locator("dd")).to_have_text(["18", "1", "1"])
                assert await rows_en.evaluate("el => [el, ...el.children].every(n => n.scrollWidth <= n.clientWidth + 1)")
                if engine.name == "chromium" and width == 390:
                    await unmarked_en.screenshot(path=output / "english-attendance-not-marked-390.png",
                                                animations="disabled")
                await check_class_report(block, "en", engine.name, width, output)
                await card.get_by_role("link", name="المثال بالعربي").press("Enter")
                await expect(page).to_have_url(AR)
                ar_card = page.locator("#example-edutracker-ar")
                contribution = ar_card.locator(".sample-contribution")
                await expect(contribution).to_contain_text("شاركت بتأسيسه")
                await expect(contribution).to_contain_text("وصول الموظفين حسب مهامهم")
                assert await contribution.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await contribution.screenshot(path=output / "arabic-edutracker-contribution-390.png",
                                                  animations="disabled")
                rtl = ar_card.locator(".attendance-journey")
                await expect(rtl.get_by_role("listitem").locator("strong")).to_have_text(
                    ["يبدأ تسجيل الحضور", "يكمّل بدون إنترنت", "يتأكد من سجل المدرسة"])
                steps_ar = rtl.get_by_role("list")
                await expect(steps_ar).to_contain_text("قبل ما يعتبر الحضور مكتمل")
                if engine.name == "chromium" and width == 390:
                    await steps_ar.screenshot(path=output / "attendance-register-step-ar-390.png", animations="disabled")
                await expect(rtl).to_contain_text("مش عن الدفع أو الرسائل بدون إنترنت")
                arabic_check = rtl.locator(".attendance-sync-check")
                check = arabic_check.locator("summary")
                await expect(arabic_check.locator("p")).to_be_hidden()
                await check.focus()
                await expect(check).to_be_focused()
                assert (await check.bounding_box())["height"] >= 43.99
                await page.keyboard.press("Enter")
                await expect(arabic_check.locator("p")).to_contain_text("سجّل حضور ١٨ طالب")
                await expect(arabic_check.locator("p")).to_contain_text("سجل المدرسة لسه بيعرض ١٧")
                await expect(arabic_check.locator("p")).to_contain_text("مثال افتراضي")
                matching_ar = arabic_check.locator(".attendance-matching-total")
                await expect(matching_ar).to_contain_text("سجلات ١٧ طالب")
                await expect(matching_ar.locator(".attendance-matching-count")).to_have_text(['١٨ حاضر', '١٨ حاضر'])
                await expect(matching_ar.locator(".attendance-matching-record")).to_have_text(['الطالب أ تسجّل حاضر', 'الطالب ب تسجّل حاضر'])
                await expect(matching_ar.locator("dt").first).to_have_text("عند المعلّم")
                assert await matching_ar.locator("dl > div").evaluate_all(
                    "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)")
                await expect(matching_ar).to_contain_text("قارن حالة كل طالب")
                assert await matching_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await matching_ar.screenshot(path=output / "attendance-matching-total-ar-390.png",
                                                    animations="disabled")
                conflict_ar = arabic_check.locator(".attendance-conflict-example")
                await expect(conflict_ar).to_contain_text("بدل ما ينحسب الطالب مرتين")
                assert await conflict_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await conflict_ar.screenshot(path=output / "attendance-conflict-ar-390.png",
                                                  animations="disabled")
                counts_ar = arabic_check.locator(":scope > .attendance-counts")
                await expect(counts_ar.locator("dt")).to_have_text(["عند المعلم", "بسجل المدرسة"])
                await expect(counts_ar.locator("dd")).to_have_text(["١٨", "١٧"])
                assert await counts_ar.evaluate("el => [el, ...el.children].every(n => n.scrollWidth <= n.clientWidth + 1)")
                if engine.name == "chromium" and width == 390:
                    await counts_ar.screenshot(path=output / "attendance-counts-ar-390.png", animations="disabled")
                await expect(ar_card.locator("figcaption")).to_contain_text("مش من سجلّ الطلاب")
                assert await rtl.evaluate("(node) => node.scrollWidth === node.clientWidth")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await rtl.screenshot(path=output / "attendance-ar-390.png", animations="disabled")
                unmarked = rtl.locator(".attendance-unmarked-check")
                await expect(unmarked.locator("p:not(.attendance-correction-example):not(.attendance-report-phase)")).to_be_hidden()
                await expect(unmarked.locator(".attendance-correction-example")).to_be_hidden()
                await unmarked.locator("summary").press("Enter")
                await expect(unmarked.locator(".attendance-report-phase")).to_have_text(["قبل التصحيح", "بعد التصحيح"])
                await expect(unmarked.locator("p:not(.attendance-correction-example):not(.attendance-report-phase)")).to_be_visible()
                await expect(unmarked.locator("p:not(.attendance-correction-example):not(.attendance-report-phase)")).to_contain_text("«لسه ما تسجّل» بدل «غايب»")
                rows = unmarked.locator(".attendance-report-sample")
                correction_ar = unmarked.locator(".attendance-correction-example")
                refresh = correction_ar.locator(".attendance-report-refresh")
                await expect(refresh.locator(":scope > strong")).to_have_text("قبل ما تشارك التقرير:")
                await expect(refresh).to_contain_text("الملف اللي نزّلته قبل ما بيتحدّث لحاله.")
                await expect(refresh.locator(".attendance-version-tip strong")).to_have_text("الحضور · ١٩ أيار · نسخة مصحّحة")
                assert await refresh.locator(".attendance-version-tip").evaluate(
                    "el => el.scrollWidth <= el.clientWidth + 1")
                await expect(refresh.locator("a, button, input")).to_have_count(0)
                assert await refresh.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(correction_ar).to_contain_text("١٩ حاضر، ٠ غايب، و١ لسه ما تسجّل")
                assert await correction_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                corrected_ar = unmarked.locator(".attendance-correction-result")
                await expect(corrected_ar.locator("dd")).to_have_text(["١٩", "٠", "١"])
                values_ar = await corrected_ar.locator("dd").all_text_contents()
                assert sum(map(int, values_ar)) == 20
                assert await corrected_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                columns_ar = await corrected_ar.evaluate("""el => {
                    const before = el.parentElement.querySelector(".attendance-report-sample");
                    const tracks = node => getComputedStyle(node).gridTemplateColumns.trim().split(/ +/).length;
                    return [tracks(before), tracks(el)];
                }""")
                assert columns_ar[0] == columns_ar[1], (engine.name, width, columns_ar)
                if width == 390:
                    assert columns_ar == [3, 3], (engine.name, width, columns_ar)
                if engine.name == "chromium" and width == 390:
                    await corrected_ar.screenshot(path=output / "attendance-mark-correction-result-ar-390.png",
                                                  animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await correction_ar.screenshot(path=output / "attendance-mark-correction-ar-390.png",
                                                   animations="disabled")
                await expect(rows.locator("dt")).to_have_text(["حاضر", "غايب", "لسه ما تسجّل"])
                await expect(rows.locator("dd")).to_have_text(["١٨", "١", "١"])
                values = await rows.locator("dd").all_text_contents()
                assert sum(int(value) for value in values) == 20
                assert await rows.evaluate("el => [el, ...el.children].every(n => n.scrollWidth <= n.clientWidth + 1)")
                if width == 390:
                    bottoms = await rows.locator("dd").evaluate_all(
                        "labels => labels.map(label => label.getBoundingClientRect().bottom)")
                    assert max(bottoms) - min(bottoms) <= 1, (engine.name, bottoms)
                assert await unmarked.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await unmarked.screenshot(path=output / "arabic-attendance-not-marked-390.png", animations="disabled")
                await check_class_report(rtl, "ar", engine.name, width, output)
                await ar_card.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN)
                await page.go_back()
                await expect(page).to_have_url(AR)
                related = ar_card.locator(".attendance-related-example")
                await expect(related).to_contain_text("الحضور بيجاوب مين حضر")
                noor_link = related.get_by_role("link", name="شوف مثال نور الهدى بالعربي")
                await expect(noor_link).to_have_attribute("href", "#example-noor-ar")
                target = await noor_link.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, target)
                assert await related.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await related.screenshot(path=output / "arabic-attendance-or-memorization-390.png",
                                             animations="disabled")
                await noor_link.press("Enter")
                await expect(page).to_have_url(AR.replace("#example-edutracker-ar", "#example-noor-ar"))
                noor_ar = page.get_by_role("article", name="نور الهدى", exact=True)
                await expect(noor_ar.get_by_role("heading", name="نور الهدى")).to_be_in_viewport()
                await expect(noor_ar).to_be_focused()
                return_to_attendance = noor_ar.get_by_role("link", name="شوف مثال حضور الطلاب")
                await expect(return_to_attendance).to_have_attribute("href", "#example-edutracker-ar")
                return_bounds = await return_to_attendance.bounding_box()
                assert return_bounds and return_bounds["height"] >= 44, (engine.name, width, return_bounds)
                await return_to_attendance.press("Enter")
                await expect(page).to_have_url(AR)
                await expect(ar_card).to_be_focused()
                await noor_link.press("Enter")
                await noor_ar.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN.replace("#case-edutracker", "#case-noor-al-huda"))
                noor = page.get_by_role("article", name="Noor Al-Huda", exact=True)
                await noor.get_by_text("About Noor Al-Huda", exact=True).press("Enter")
                note = noor.get_by_role("figure", name="A sample lesson note, not a student record")
                await expect(note.locator("dt")).to_have_text(["At the end of the lesson", "At the next lesson"])
                await expect(note.locator("dd").first).to_contain_text("Needs one more review")
                await expect(note.locator("dd").last).to_contain_text("before choosing a new passage")
                assert await note.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await note.screenshot(path=output / "noor-sample-lesson-note-390.png", animations="disabled")
                route = noor.get_by_role("link", name="See the attendance example")
                await expect(route).to_have_accessible_description(
                    "Saving on the device and reaching the school register are different checks. "
                    "EduTracker is a separate example of what to check after reconnecting.")
                assert (await route.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await noor.locator(".website-example-choice").screenshot(
                        path=output / "noor-to-attendance-390.png", animations="disabled")
                await route.press("Enter")
                await expect(page).to_have_url(EN)
                await expect(page.get_by_role("heading", name="EduTracker", exact=True)).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px: both attendance examples, language links and narrow layout")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
