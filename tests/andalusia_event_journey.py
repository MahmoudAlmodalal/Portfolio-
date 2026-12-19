"""A bilingual case explains two roles and labels the saved public view."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#case-andalusia"
AR = (ROOT / "ar.html").as_uri() + "#example-andalusia-ar"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((320, False), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "index.html").as_uri() + "#project-shortcuts")
                shortcuts = page.locator("#project-shortcuts")
                await expect(shortcuts).to_have_attribute("open", "")
                bilingual = shortcuts.get_by_role("link", name="See an Arabic and English website")
                await expect(bilingual).to_have_attribute("href", "#case-andalusia")
                await expect(shortcuts.get_by_role("link", name="Try a sample in your browser")).to_be_visible()
                await bilingual.focus()
                await expect(bilingual).to_be_focused()
                await expect(bilingual).to_have_css("border-top-style", "solid")
                await expect(bilingual).to_have_css("outline-offset", "-3px")
                # Read both edges in one frame; focusing the shortcut can scroll
                # asynchronously in WebKit between separate bounding-box calls.
                separation = await bilingual.evaluate("""link => {
                    const grid = link.closest('.case-index-panel').querySelector('.case-index');
                    return link.getBoundingClientRect().top - grid.getBoundingClientRect().bottom;
                }""")
                assert separation >= 3, (engine.name, width, separation)

                bounds = await bilingual.bounding_box()
                assert bounds and bounds["height"] >= 44 and bounds["x"] + bounds["width"] <= width + 1
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width in (390, 1440):
                    await shortcuts.screenshot(path=output / f"andalusia-gallery-shortcut-en-{width}.png",
                                               animations="disabled")
                await bilingual.press("Enter")
                await expect(page).to_have_url(EN)
                card = page.locator("#case-andalusia")
                if scripts:
                    await expect(card).to_be_focused()
                block = card.locator(".event-journey")
                await expect(block.get_by_role("listitem").locator("strong")).to_have_text(["Content team", "Visitor"])
                await expect(block).to_contain_text("not the editing screen")
                en_check = block.locator(".event-language-check")
                await expect(en_check).to_contain_text("Open the event in both languages")
                await expect(en_check).to_contain_text("still says 12 May, fix the date before sharing")
                assert await en_check.evaluate("el => el.scrollWidth <= el.clientWidth")
                await expect(en_check.locator("dt")).to_have_text(["Ready to share", "Hold the link"])
                await expect(en_check.locator("dd").first).to_have_text("Both pages show 19 May.")
                guests_en = en_check.locator(".event-booked-guests")
                await expect(guests_en).to_contain_text("Tell guests with existing bookings")
                full_en = en_check.locator(".event-full-session")
                await expect(full_en).to_contain_text("without their agreement")
                assert await full_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                closed_en = en_check.locator(".event-no-alternative")
                await expect(closed_en).to_contain_text("say registration is closed")
                await expect(closed_en.locator("a, button, form")).to_have_count(0)
                await expect(full_en).to_have_css("border-top-style", "solid")
                await expect(closed_en).to_have_css("border-top-style", "dashed")
                waitlist = closed_en.locator(".event-waitlist-example")
                await expect(waitlist.locator("strong")).to_have_text("If there’s a waitlist:")
                await expect(waitlist).to_contain_text("You don’t have a seat yet")
                await expect(closed_en.locator(".event-seat-offer strong")).to_have_text("If a seat opens:")
                await expect(closed_en.locator(".event-seat-offer")).to_contain_text("Confirm only after the visitor accepts")
                assert await waitlist.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await closed_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await closed_en.screenshot(path=output / "andalusia-registration-closed-en-390.png",
                                                 animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await full_en.screenshot(path=output / "andalusia-full-session-en-390.png", animations="disabled")
                assert await guests_en.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await guests_en.screenshot(path=output / "andalusia-booked-guests-en-390.png", animations="disabled")
                dates = block.locator(".event-date-change")
                await expect(dates).to_have_attribute("aria-label", "Illustrative dates")
                await expect(dates.locator("dt")).to_have_text(["Before the update", "After the update"])
                await expect(dates.locator("dd")).to_have_text(["12 May", "19 May"])
                assert await dates.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await block.screenshot(path=output / "andalusia-event-example-en-390.png", animations="disabled")
                await card.get_by_role("link", name="المثال بالعربي").press("Enter")
                await expect(page).to_have_url(AR)
                ar_card = page.locator("#example-andalusia-ar")
                rtl = ar_card.locator(".event-journey")
                await expect(rtl.get_by_role("listitem").locator("strong")).to_have_text(["فريق المحتوى", "الزائر"])
                await expect(rtl).to_contain_text("مش لشاشة التعديل")
                ar_check = rtl.locator(".event-language-check")
                await expect(ar_check).to_contain_text("افتح صفحة الفعالية باللغتين")
                await expect(ar_check).to_contain_text("لسه بتعرض ١٢ أيار، صحّحها قبل ما تبعث الرابط")
                assert await ar_check.evaluate("el => el.scrollWidth <= el.clientWidth")
                await expect(ar_check.locator("dt")).to_have_text(["الرابط جاهز للمشاركة", "استنّى قبل ما تبعث"])
                await expect(ar_check.locator("dd").first).to_have_text("النسختين بعرضوا ١٩ أيار.")
                if engine.name == "chromium" and width == 390:
                    await ar_check.screenshot(path=output / "andalusia-when-to-share-390.png", animations="disabled")
                guests_ar = ar_check.locator(".event-booked-guests")
                await expect(guests_ar).to_contain_text("بلغهم بالموعد الجديد مباشرة")
                full_ar = ar_check.locator(".event-full-session")
                await expect(full_ar).to_contain_text("بدون موافقته")
                assert await full_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                closed_ar = ar_check.locator(".event-no-alternative")
                await expect(closed_ar).to_contain_text("التسجيل مسكّر")
                await expect(closed_ar.locator("a, button, form")).to_have_count(0)
                await expect(full_ar).to_have_css("border-top-style", "solid")
                await expect(closed_ar).to_have_css("border-top-style", "dashed")
                waitlist = closed_ar.locator(".event-waitlist-example")
                await expect(waitlist.locator("strong")).to_have_text("إذا في قائمة انتظار:")
                await expect(waitlist).to_contain_text("ما إلك مقعد مؤكّد بعد")
                await expect(closed_ar.locator(".event-seat-offer strong")).to_have_text("إذا فضي مقعد:")
                await expect(closed_ar.locator(".event-seat-offer")).to_contain_text("بس لما يوافق")
                assert await waitlist.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await closed_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await closed_ar.screenshot(path=output / "andalusia-registration-closed-ar-390.png",
                                                 animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await full_ar.screenshot(path=output / "andalusia-full-session-ar-390.png", animations="disabled")
                assert await guests_ar.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await guests_ar.screenshot(path=output / "andalusia-booked-guests-ar-390.png", animations="disabled")
                dates = rtl.locator(".event-date-change")
                await expect(dates).to_have_attribute("aria-label", "مواعيد افتراضية للتوضيح")
                await expect(dates.locator("dt")).to_have_text(["قبل التعديل", "بعد التعديل"])
                await expect(dates.locator("dd")).to_have_text(["١٢ أيار", "١٩ أيار"])
                assert await dates.evaluate("el => el.scrollWidth <= el.clientWidth")
                assert await rtl.evaluate("el => getComputedStyle(el).direction === 'rtl'")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and width == 390:
                    await rtl.screenshot(path=output / "andalusia-event-example-ar-390.png", animations="disabled")
                events = ar_card.get_by_role("link", name="افتح فعاليات أندلسيا تبويب جديد")
                await expect(events).to_have_attribute("href", "https://cms-drab-eight.vercel.app/events")
                await expect(events).to_have_attribute("target", "_blank")
                await expect(events).to_have_attribute("rel", "noopener noreferrer")
                await events.focus()
                await expect(events).to_be_focused()
                assert (await events.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await ar_card.locator(".sample-actions").screenshot(
                        path=output / "andalusia-public-events-link-390.png", animations="disabled")
                await page.keyboard.press("Tab")
                english = ar_card.get_by_role("link", name="التفاصيل بالإنجليزي")
                await expect(english).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(EN)
                await expect(block).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: both roles and reciprocal language routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
