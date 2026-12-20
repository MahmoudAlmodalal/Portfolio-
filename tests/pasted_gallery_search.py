"""Pasted punctuation and directional marks do not discard genuine matches."""
import asyncio
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("حجز مواعيد", "«حَجْز، مواعيد؟»", "case-2wash"),
    ("تنظيم المواعيد", "«تَنْظيم، المَواعيد؟»", "case-2wash"),
    ("schedule an appointment", "“Schedule—an appointment?”", "case-2wash"),
    ("EduTracker", "\u2066“EduTracker?”\u2069", "case-edutracker"),
    ("Phone Sales", "“Phone—Sales”", "case-phone-sales"),
    ("ترتيب الملفات", "«تَرْتِيبُ المَلَفَّات؟»", "case-doc-sorter"),
    ("فرز الفواتير", "«فَرْز، الفَواتير؟»", "case-doc-sorter"),
    ("مهام مكتملة", "«مَهامٌ مُكْتَمِلَة؟»", "case-taskflow-workspace"),
    ("موقع بلغتين", "«مَوْقِع، بِلُغَتَيْن؟»", "case-andalusia"),
    ("bilingual website", "“Bilingual—website?”", "case-andalusia"),
    ("متابعة الحفظ", "«مُتابَعَةُ الحِفْظ؟»", "case-noor-al-huda"),
    ("حضور الطلاب", "«حُضورُ الطُلّاب؟»", "case-edutracker"),
    ("استعارة كتاب", "«اسْتِعارَةُ كِتاب؟»", "case-bookflow-lms"),
    ("borrow a book", "“Borrow—a book?”", "case-bookflow-lms"),
    ("أسئلة الزباين المتكررة", "«أَسْئِلَةُ الزَّبايِن، المُتَكَرِّرَة؟»", "case-clientmore"),
    ("أسئلة الزبائن المتكررة", "«أسئلةُ الزَّبائِن المتكرّرة؟»", "case-clientmore"),
    ("repeated support questions", "“Repeated—support questions?”", "case-clientmore"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#projects")
            search = page.get_by_role("searchbox", name="Find a project")
            cards = page.locator(".project-card:visible")
            for normal, pasted, expected in CASES:
                await search.fill(normal)
                baseline = await cards.evaluate_all("items => items.map(item => item.id)")
                assert expected in baseline, (normal, baseline)
                await search.fill(pasted)
                await expect(search).to_have_value(pasted)
                assert await cards.evaluate_all("items => items.map(item => item.id)") == baseline
                await expect(page.locator("#project-no-results")).to_be_hidden()
                if normal in ("متابعة الحفظ", "حضور الطلاب"):
                    assert baseline == [expected], (normal, baseline)
                    if engine.name == "chromium":
                        await page.locator(".project-discovery").screenshot(
                            path=output / f"arabic-education-search-{expected}-390.png", animations="disabled"
                        )
                    await search.press("Enter")
                    heading = page.locator(f"#{expected} .project-title")
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                    await expect(search).to_have_value(pasted)
                if expected == "case-clientmore":
                    assert baseline == [expected], (normal, baseline)
                    if normal == "أسئلة الزباين المتكررة":
                        result = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
                        await expect(result).to_have_attribute("href", "ar.html#example-clientmore-ar")
                        await expect(result).to_have_attribute("referrerpolicy", "no-referrer")
                        if engine.name == "chromium":
                            await page.locator(".project-discovery").screenshot(
                                path=output / "client-support-search-ar-390.png", animations="disabled")
                    await search.press("Enter")
                    heading = page.locator("#title-case-clientmore")
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                    await expect(search).to_have_value(pasted)
                if expected == "case-bookflow-lms":
                    assert baseline == [expected], (normal, baseline)
                    if normal == "استعارة كتاب":
                        arabic_result = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
                        await expect(arabic_result).to_have_attribute("href", "ar.html#example-library-ar")
                        await expect(arabic_result).to_have_attribute("referrerpolicy", "no-referrer")
                        if engine.name == "chromium":
                            await page.locator(".project-discovery").screenshot(
                                path=output / "arabic-library-search-shortcut-390.png", animations="disabled")
                    await search.press("Enter")
                    heading = page.locator("#title-case-bookflow-lms")
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                    await expect(search).to_have_value(pasted)
                    if engine.name == "chromium" and normal == "استعارة كتاب":
                        await page.locator("#case-bookflow-lms").screenshot(
                            path=output / "arabic-library-search-result-390.png", animations="disabled")
                if expected == "case-andalusia":
                    assert baseline == ["case-andalusia"], (normal, baseline)
                    if engine.name == "chromium" and normal == "موقع بلغتين":
                        await page.locator(".project-discovery").screenshot(
                            path=output / "arabic-bilingual-website-search-390.png", animations="disabled")
                    await search.press("Enter")
                    await expect(page.locator("#title-case-andalusia")).to_be_focused()
                    await expect(page.locator("#title-case-andalusia")).to_be_in_viewport()
                if expected == "case-phone-sales":
                    assert baseline == ["case-phone-sales"], (normal, baseline)
                    if engine.name == "chromium":
                        await page.locator(".project-discovery").screenshot(
                            path=output / "portfolio-exact-phone-sales-390.png", animations="disabled")
                if expected == "case-doc-sorter":
                    assert baseline == ["case-doc-sorter"], (normal, baseline)
                    if engine.name == "chromium" and normal == "فرز الفواتير":
                        await page.locator(".project-discovery").screenshot(
                            path=output / "arabic-invoice-search-390.png", animations="disabled")
                if expected == "case-taskflow-workspace":
                    assert baseline == ["case-taskflow-workspace"], (normal, baseline)
                    if engine.name == "chromium":
                        await page.locator(".project-discovery").screenshot(
                            path=output / "arabic-completed-tasks-search-390.png", animations="disabled")
                    await search.press("Enter")
                    heading = page.locator("#title-case-taskflow-workspace")
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                if normal in ("تنظيم المواعيد", "schedule an appointment"):
                    assert baseline == ["case-2wash"], (normal, baseline)
                    if normal == "تنظيم المواعيد":
                        link = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
                        await expect(link).to_have_attribute("href", "ar.html#example-booking-ar")
                        await expect(link).to_have_attribute("referrerpolicy", "no-referrer")
                    if engine.name == "chromium":
                        language = "ar" if normal == "تنظيم المواعيد" else "en"
                        await page.locator(".project-discovery").screenshot(
                            path=output / f"booking-intent-search-{language}-390.png", animations="disabled")
                    await search.press("Enter")
                    await expect(page.locator("#title-case-2wash")).to_be_focused()
                    await expect(page.locator("#title-case-2wash")).to_be_in_viewport()
                if engine.name == "chromium" and normal == "حجز مواعيد":
                    await page.locator(".project-discovery").screenshot(
                        path=output / "arabic-pasted-search-390.png", animations="disabled")
                    await search.press("Enter")
                    heading = page.locator("#case-2wash .project-title")
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                    await page.screenshot(path=output / "arabic-pasted-search-result-390.png", animations="disabled")
                await page.goto(URL + "?" + urlencode({"find": pasted}) + "#projects")
                await expect(search).to_have_value(pasted)
                assert await cards.evaluate_all("items => items.map(item => item.id)") == baseline
            noor_raw = "«مُتابَعَةُ الحِفْظ؟»"
            await page.goto(URL + "?" + urlencode({"find": noor_raw}) + "#projects")
            noor_ar = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
            await expect(noor_ar).to_have_attribute("href", "ar.html#example-noor-ar")
            await expect(noor_ar).to_have_attribute("referrerpolicy", "no-referrer")
            await noor_ar.press("Enter")
            await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-noor-ar")
            story = page.get_by_role("article", name="نور الهدى", exact=True)
            await expect(story.get_by_role("heading", name="نور الهدى")).to_be_in_viewport()
            await expect(story).to_contain_text("مش من سجلّ طالب")
            await expect(story.get_by_role("link", name="التفاصيل بالإنجليزي")).to_have_attribute(
                "href", "index.html#case-noor-al-huda"
            )
            assert await story.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            if engine.name == "chromium":
                await story.screenshot(path=output / "arabic-education-search-story-390.png", animations="disabled")
            await page.go_back()
            await expect(search).to_have_value(noor_raw)
            await expect(noor_ar).to_be_visible()
            raw = "«مَوْقِع، بِلُغَتَيْن؟»"
            shared_ar = URL + "?" + urlencode({"find": raw}) + "#projects"
            await page.goto(shared_ar)
            shortcut = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
            await expect(shortcut).to_have_attribute("href", "ar.html#example-andalusia-ar")
            await expect(shortcut).to_have_attribute("referrerpolicy", "no-referrer")
            await shortcut.focus()
            await expect(shortcut).to_be_focused()
            bounds = await shortcut.bounding_box()
            assert bounds and bounds["height"] >= 44 and bounds["x"] + bounds["width"] <= 391
            if engine.name == "chromium":
                await page.locator(".project-discovery").screenshot(
                    path=output / "bilingual-arabic-result-390.png", animations="disabled")
            await shortcut.press("Enter")
            await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-andalusia-ar")
            await expect(page.locator("#example-andalusia-ar")).to_be_in_viewport()
            await page.go_back()
            await expect(search).to_have_value(raw)
            await expect(shortcut).to_be_visible()
            for width in (390, 1440):
                await page.set_viewport_size({"width": width, "height": 900})
                await page.goto(URL + "?" + urlencode({"find": "Andalusia CMS"}) + "#projects")
                await expect(search).to_have_value("Andalusia CMS")
                await expect(cards.locator(".project-title")).to_have_text(["Andalusia CMS"])
                await expect(shortcut).to_have_attribute("href", "ar.html#example-andalusia-ar")
                await expect(shortcut).to_have_attribute("referrerpolicy", "no-referrer")
                await shortcut.focus()
                await expect(shortcut).to_be_focused()
                target_box = await shortcut.bounding_box()
                assert target_box and target_box["height"] >= 44
                assert target_box["x"] >= 0 and target_box["x"] + target_box["width"] <= width + 1
                if engine.name == "chromium":
                    await page.locator(".project-discovery").screenshot(
                        path=output / f"arabic-result-from-english-name-{width}.png", animations="disabled")
                await shortcut.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-andalusia-ar")
                await expect(page.locator("#example-andalusia-ar h3")).to_be_in_viewport()
                await page.go_back()
                await expect(search).to_have_value("Andalusia CMS")
            await page.set_viewport_size({"width": 390, "height": 844})
            await search.fill("bilingual website")
            await expect(shortcut).to_have_attribute("href", "ar.html#example-andalusia-ar")
            await search.fill("هاتف")
            await expect(shortcut).to_be_hidden()
            await expect(page.locator("#project-result-arabic")).not_to_have_attribute("href", "ar.html#example-andalusia-ar")
            await search.fill("BookHaven")
            await expect(cards.locator(".project-title")).to_have_text(["BookHaven"])
            await expect(shortcut).to_be_hidden()
            await search.fill("sales summary")
            await expect(cards.locator(".project-title")).to_have_text(["BookHaven"])
            await search.fill("«حجز، 7x9z؟»")
            empty = page.locator("#project-no-results")
            await expect(empty).to_be_visible()
            ask = empty.get_by_role("link", name="Tell me about your project")
            await expect(ask).to_have_attribute("href", "#contact")
            assert (await ask.bounding_box())["height"] >= 44
            await ask.focus()
            if engine.name == "chromium":
                await empty.screenshot(path=output / "no-portfolio-match-enquiry-390.png", animations="disabled")
            await ask.press("Enter")
            await expect(page.locator("#contact .contact-title")).to_be_in_viewport()
            await expect(page.locator("#contact-example")).to_be_hidden()
            email = page.get_by_role("link", name="Start a project email")
            assert "7x9z" not in await email.get_attribute("href")
            await page.go_back()
            await expect(search).to_have_value("«حجز، 7x9z؟»")
            await expect(empty).to_be_visible()
            recovery = empty.get_by_role("button", name="File sorting example", exact=True)
            await recovery.focus()
            assert (await recovery.bounding_box())["height"] >= 44
            if engine.name == "chromium":
                await empty.screenshot(path=output / "file-sorting-recovery-390.png", animations="disabled")
            await recovery.press("Enter")
            await expect(search).to_have_value("Doc-sorter")
            await expect(cards.locator(".project-title")).to_have_text(["Doc-sorter"])
            await expect(page.locator("#title-case-doc-sorter")).to_be_focused()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await search.fill("« ، ؟ »")
            await expect(page.locator("#project-no-results")).to_be_hidden()
            await expect(cards).to_have_count(10)
            # A shareable no-match URL stays intact when taking a local Arabic
            # route. The search phrase is not included in the Arabic link.
            query = "«حجز، 7x9z؟»"
            shared = URL + "?" + urlencode({"find": query}) + "#projects"
            await page.goto(shared)
            repair = empty.get_by_role("link", name="Describe a problem with your site")
            await expect(repair).to_have_attribute("href", "#existing-site-repair")
            assert (await repair.bounding_box())["height"] >= 44
            await repair.press("Enter")
            await expect(page).to_have_url(shared.replace("#projects", "#existing-site-repair"))
            prompt = page.locator("#existing-site-repair")
            await expect(prompt).to_be_in_viewport()
            await expect(prompt).to_be_focused()
            await expect(page.locator(".repair-reproduce")).to_be_visible()
            await page.go_back()
            await expect(page).to_have_url(shared)
            await expect(search).to_have_value(query)
            await expect(empty).to_be_visible()
            arabic = empty.get_by_role("link", name="جرّب دليل الأمثلة بالعربي")
            await expect(arabic).to_have_attribute("href", "ar.html#sample-chooser")
            await expect(arabic).to_have_attribute("hreflang", "ar")
            await expect(arabic).to_have_attribute("referrerpolicy", "no-referrer")
            await arabic.focus()
            target = await arabic.bounding_box()
            assert target and target["height"] >= 44, (engine.name, target)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if engine.name == "chromium":
                await empty.screenshot(path=output / "no-match-arabic-guide-390.png", animations="disabled")
            await arabic.press("Enter")
            await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#sample-chooser")
            await expect(page.get_by_role("navigation", name="أمثلة حسب احتياجك")).to_be_in_viewport()
            await page.go_back()
            await expect(page).to_have_url(shared)
            await expect(search).to_have_value(query)
            await expect(empty).to_be_visible()
            print(f"{engine.name}: {len(CASES)} pasted phrases and keyboard recovery paths")
            if engine.name == "chromium":
                desktop = await browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
                await desktop.route("https://**/*", lambda route: route.abort())
                await desktop.goto(URL + "#projects")
                query = desktop.get_by_role("searchbox", name="Find a project")
                await query.fill("Bilingual website")
                await expect(desktop.locator(".project-card:visible .project-title")).to_have_text(["Andalusia CMS"])
                await desktop.locator(".project-discovery").screenshot(
                    path=output / "english-bilingual-website-search-1440.png", animations="disabled")
                await desktop.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
