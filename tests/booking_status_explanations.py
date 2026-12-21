"""In a booking preview, request, confirmation, availability and cancellation differ."""
import asyncio
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
AR = (ROOT / "ar.html").as_uri()
EN = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                en = EN + "#booking-status-question"
                ar = AR + "#booking-status-ar-question"
                if width == 320:
                    # Apply the preference before fragment layout on both pages.
                    await page.add_init_script("""(() => {
                        const apply = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!apply()) {
                            const observer = new MutationObserver(() => {
                                if (apply()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                await page.goto(en, wait_until="domcontentloaded")
                if engine.name == "webkit" and width == 320:
                    # Schedule after the definite navigation; WebKit init scripts
                    # can run before the fragment has been set on location.
                    await page.evaluate("""() => {
                        const readyAt = performance.getEntriesByType("navigation")[0]?.domContentLoadedEventStart;
                        const now = performance.now();
                        const planned = (readyAt || now) + 1400;
                        setTimeout(() => {
                            const heading = document.getElementById("booking-status-question");
                            document.body.dataset.bookingLateScrollTime = String(Math.round(performance.now()));
                            document.body.dataset.bookingReadyTime = String(Math.round(readyAt || now));
                            const previousTop = heading.getBoundingClientRect().top;
                            window.scrollTo({top: 0, behavior: "instant"});
                            const shiftedTop = heading.getBoundingClientRect().top;
                            document.body.dataset.bookingLateScroll =
                                shiftedTop >= innerHeight && shiftedTop > previousTop ? "displaced" : "not-displaced";
                        }, Math.max(0, planned - now));
                    }""")
                for url, panel_id, states, link_name, other in (
                    (en, "booking-status", ["Request received:", "Booking confirmed:", "Time slot full:", "Booking cancelled:"],
                     "مثال حالة الحجز بالعربي", ar),
                    (ar, "booking-status-ar", ["طلبك وصل:", "حجزك تأكّد:", "الموعد ممتلئ:", "حجزك انلغى:"],
                     "Booking status example in English", en),
                ):
                    if width == 320:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    panel = page.locator("#" + panel_id)
                    summary = panel.locator("summary")
                    await expect(page).to_have_url(url)
                    if engine.name == "webkit" and width == 320 and url == en:
                        await expect(page.locator("body")).to_have_attribute("data-booking-late-scroll", "displaced")
                    try:
                        await expect(summary, f"{engine.name} {width}px direct link: {panel_id}").to_be_in_viewport()
                    except AssertionError:
                        geometry = await summary.evaluate("""el => ({
                            bounds: el.getBoundingClientRect().toJSON(),
                            scroll: scrollY, height: innerHeight, hash: location.hash,
                            state: document.readyState, active: document.activeElement?.id,
                            documentHeight: document.scrollingElement?.scrollHeight,
                            lateScrollAt: document.body.dataset.bookingLateScrollTime,
                            readyAt: document.body.dataset.bookingReadyTime,
                        })""")
                        print(f"{engine.name} {width}px {panel_id} direct-entry geometry: {geometry}", flush=True)
                        raise
                    await expect(panel).not_to_have_attribute("open", "")
                    await expect(summary).to_have_text(
                        "إمتى بيتأكّد حجزي؟" if url == ar else "When is my booking confirmed?")
                    if width == 320:
                        title = await summary.evaluate("""el => {
                            const range = document.createRange();
                            range.selectNodeContents(el);
                            const lines = [...range.getClientRects()].filter(rect => rect.width);
                            return {fits: el.scrollWidth <= el.clientWidth + 1, lines: lines.length};
                        }""")
                        assert title["fits"] and 1 <= title["lines"] <= 4, (engine.name, url, title)
                    if engine.name == "webkit" and width == 320:
                        lang = "ar" if url == ar else "en"
                        await page.screenshot(path=output / f"booking-link-entry-{lang}-webkit-320.png",
                                              animations="disabled")
                    await summary.focus()
                    await expect(summary).to_be_focused()
                    await summary.press("Enter")
                    await expect(panel).to_have_attribute("open", "")
                    answer = panel.locator("summary + .booking-direct-answer")
                    await expect(answer).to_be_visible()
                    await expect(answer).to_have_text(
                        "حجزك بيتأكّد لما الفريق يوافق عليه ويظهر إلك اسم الدورة والموعد. رسالة «طلبك وصل» مش تأكيد للحجز."
                        if url == ar else
                        "Your booking is confirmed when the team approves it and shows you the class and time. "
                        "A message saying “Request received” isn’t a confirmation.")
                    if engine.name == "chromium" and width == 390:
                        await expect(answer).to_be_in_viewport(ratio=1)
                        lang = "ar" if url == ar else "en"
                        await page.screenshot(path=output / f"booking-link-answer-{lang}-chromium-390.png",
                                              animations="disabled")
                    await expect(panel.locator("li strong")).to_have_text(states)
                    cards = panel.get_by_role("list").get_by_role("listitem")
                    await expect(cards).to_have_count(4)
                    full = panel.locator('[data-booking-state="full"]')
                    cancelled = cards.last
                    await expect(cancelled).to_have_attribute("data-booking-state", "cancelled")
                    for phrase in (("المكان ما عاد محجوز إلك", "اختار موعد ثاني متاح") if url == ar
                                   else ("Your place is no longer reserved", "choose another available time")):
                        await expect(cancelled).to_contain_text(phrase)
                    await expect(cancelled.get_by_role("button")).to_have_count(0)
                    await expect(cancelled.get_by_role("link")).to_have_count(0)
                    if engine.name == "chromium" and width == 390:
                        lang = "ar" if url == ar else "en"
                        await cancelled.screenshot(path=output / f"booking-cancelled-{lang}-390.png", animations="disabled")
                    await expect(full).to_have_attribute("data-booking-state", "full")
                    for phrase in (("موعد ٥ المسا ممتلئ", "اعرض ٦ كخيار بديل", "ما بنسجّل حجز على موعد ٥")
                                   if url == ar else ("5 p.m. is full", "offer 6 p.m. as an alternative",
                                                      "Don’t create a booking for 5 p.m.")):
                        await expect(full).to_contain_text(phrase)
                    await expect(full.get_by_role("button")).to_have_count(0)
                    await expect(full.get_by_role("link")).to_have_count(0)
                    if engine.name == "chromium" and width == 390 and url == ar:
                        await full.screenshot(path=output / "arabic-booking-alternative-390.png", animations="disabled")
                    example = panel.locator(".booking-last-spot")
                    await expect(example).to_be_visible()
                    for phrase in (
                        ("حجز واحد بس", "موعد بديل متاح") if url == ar
                        else ("Only one booking should be confirmed", "an available alternative")
                    ):
                        await expect(example).to_contain_text(phrase)
                    assert await example.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    await expect(example.locator("dt")).to_have_text(
                        ["الزبون الأول", "الزبون الثاني"] if url == ar else ["First customer", "Second customer"])
                    await expect(example.locator("dd")).to_have_text(
                        ["حجزه مؤكّد الساعة ٥ المسا.", "موعد ٥ ممتلئ. بنقترح ٦، ولسه ما انحجز."] if url == ar else
                        ["Confirmed for 5 p.m.", "5 p.m. is full. Offer 6 p.m.; not booked yet."])
                    await expect(example.locator("a, button, form")).to_have_count(0)
                    assert await example.locator("dl > div").evaluate_all("""rows => rows.every(
                        el => el.scrollWidth <= el.clientWidth + 1)""")
                    if engine.name == "chromium" and width in (390, 1440):
                        lang = "ar" if url == ar else "en"
                        await example.screenshot(path=output / f"booking-last-spot-{lang}-{width}.png",
                                                 animations="disabled")
                    timezone = panel.locator(".booking-timezone")
                    await expect(timezone).to_be_visible()
                    await expect(timezone.locator("bdi")).to_have_text(["(UTC+3)", "(UTC+2)"])
                    earlier, later = ("الثلاثاء ٦ المسا", "الثلاثاء ٥ المسا") if url == ar else (
                        "Tuesday at 6 p.m.", "Tuesday at 5 p.m.")
                    await expect(timezone).to_contain_text(earlier)
                    await expect(timezone).to_contain_text(later)
                    assert await timezone.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        lang = "ar" if url == ar else "en"
                        await timezone.screenshot(path=output / f"booking-timezone-{lang}-390.png",
                                                  animations="disabled")
                    midnight = panel.locator(".booking-midnight")
                    await expect(midnight).to_contain_text(
                        "نفس الحجز، مش موعد جديد" if url == ar else "Don’t make it look like a second booking")
                    times = midnight.locator("time")
                    await expect(times).to_have_text(
                        ["الجمعة ٣ تموز، ١١:٣٠ بالليل", "السبت ٤ تموز، ١٢:٣٠ بعد نص الليل"] if url == ar
                        else ["Friday, 3 July · 11:30 p.m.", "Saturday, 4 July · 12:30 a.m."])
                    a, b = [datetime.fromisoformat(v) for v in await times.evaluate_all(
                        "nodes => nodes.map(el => el.getAttribute('datetime'))"
                    )]
                    assert a.date() != b.date() and a == b, (a, b)
                    assert await midnight.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        lang = "ar" if url == ar else "en"
                        await midnight.screenshot(path=output / f"booking-midnight-{lang}-390.png",
                                                  animations="disabled")
                    changes = panel.locator(".booking-reschedule")
                    states = ["الموعد الأصلي", "الموعد المقترح"] if url == ar else ["Original time", "Proposed time"]
                    times = ["الثلاثاء، ٥ المسا", "الثلاثاء، ٦ المسا"] if url == ar else ["Tuesday, 5 p.m.", "Tuesday, 6 p.m."]
                    await expect(changes.locator("dt")).to_have_text(states)
                    await expect(changes.locator("dd")).to_have_text(times)
                    await expect(changes.locator("span")).to_contain_text(
                        "مش مؤكّد إلا لما الزبون يوافق" if url == ar else "isn’t confirmed until the customer accepts")
                    assert await changes.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        lang = "ar" if url == ar else "en"
                        await changes.screenshot(path=output / f"booking-reschedule-{lang}-390.png",
                                                 animations="disabled")
                    # WebKit may scroll while offscreen cards settle after a language jump.
                    # Read a single layout snapshot so all positions share the same viewport.
                    boxes = await cards.evaluate_all("""items =>
                        items.map(card => card.getBoundingClientRect().toJSON())""")
                    assert all(b and b["width"] > 0 and b["x"] >= -1 and b["x"]+b["width"] <= width+1
                               for b in boxes), (engine.name, width, url, boxes)
                    if width == 320:
                        assert all(a["y"] + a["height"] <= b["y"] + 1 for a, b in zip(boxes, boxes[1:])), boxes
                        usable = await cards.evaluate_all("""items => items.map(el => {
                            const s = getComputedStyle(el);
                            return el.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
                        })""")
                        assert all(content >= 145 for content in usable), (engine.name, url, usable)
                        if engine.name == "webkit" and url == ar:
                            await cards.first.screenshot(path=output / "arabic-booking-state-webkit-320-text200.png",
                                                         animations="disabled")
                    assert (await summary.bounding_box())["height"] >= 44
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and width == 390:
                        await panel.screenshot(path=output / f"{panel_id}-390.png", animations="disabled")
                    await panel.get_by_role("link", name=link_name, exact=True).press("Enter")
                    await expect(page).to_have_url(other)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: bilingual booking states, toggle and navigation")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
