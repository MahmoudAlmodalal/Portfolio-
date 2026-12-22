"""Launch-cost guidance is readable and keyboard-operable without JavaScript."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = (
    ("en", "index.html", "#running-costs", "What might I pay for after launch?", "Optional services:"),
    ("ar", "ar.html", "#running-costs-ar", "شو ممكن أدفع بعد إطلاق الموقع؟", "خدمات اختيارية:"),
)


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
                for lang, file, selector, question, optional in SCENARIOS:
                    await page.goto((ROOT / file).as_uri())
                    panel = page.locator(selector)
                    summary = panel.locator("summary")
                    await expect(summary).to_have_text(question)
                    await expect(panel.locator("li").first).to_be_hidden()
                    estimate_hash = "#estimate-question-ar" if lang == "ar" else "#estimate-question"
                    estimate = page.locator(estimate_hash)
                    await estimate.press("Enter")
                    estimate_link = estimate.locator("..").locator(".estimate-running-route")
                    await expect(estimate_link).to_have_text(
                        "شوف التكاليف اللي بتستمر بعد الإطلاق ↓" if lang == "ar"
                        else "See costs that continue after launch ↓")
                    await expect(estimate_link).to_have_attribute("href", selector + "-question")
                    box = await estimate_link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1, box
                    if engine.name == "chromium" and width == 390:
                        await estimate_link.screenshot(path=output / f"estimate-to-running-costs-{lang}-390.png",
                                                       animations="disabled")
                    await estimate_link.press("Enter")
                    await expect(page).to_have_url((ROOT / file).as_uri() + selector + "-question")
                    await expect(summary).to_be_in_viewport()
                    await expect(summary).to_be_focused()
                    await expect(panel.locator("li").first).to_be_hidden()
                    await page.keyboard.press("Enter")
                    assert await panel.evaluate("(node) => node.open")
                    await expect(panel.get_by_role("listitem")).to_have_count(3)
                    await expect(panel.get_by_text(optional, exact=True)).to_be_visible()
                    bills = panel.get_by_role("list", name=("٣ فواتير تراجعها قبل الإطلاق" if lang == "ar"
                                                             else "Three bills to check before launch"))
                    await expect(bills.locator(".bill-trigger")).to_have_text(
                        ["وقت التجديد", "طول ما الموقع شغّال", "إذا فعّلتها"] if lang == "ar"
                        else ["At renewal", "While the site is online", "If you enable them"])
                    await expect(bills.get_by_role("listitem").first).to_contain_text(
                        "مين بيوصله التنبيه" if lang == "ar" else "receives the notice")
                    await expect(bills.get_by_role("listitem").last).to_contain_text(
                        "أو الاثنين" if lang == "ar" else "or both")
                    geometry = await bills.locator("li").evaluate_all("""items => items.map(item => {
                        const box = item.getBoundingClientRect();
                        return {y: box.top, left: box.left, right: box.right, fits: item.scrollWidth <= item.clientWidth + 1};
                    })""")
                    assert all(r["fits"] and r["left"] >= -1 and r["right"] <= width + 1 for r in geometry), geometry
                    assert len({round(r["y"]) for r in geometry}) == (1 if width == 1440 else 3), geometry
                    if engine.name == "chromium" and width in (390, 1440):
                        await bills.screenshot(path=output / f"running-bill-triggers-{lang}-{width}.png",
                                               animations="disabled")
                    renewal = panel.locator(".running-renewal-example")
                    await expect(renewal).to_be_visible()
                    for phrase in (("أول سنة مشمولة", "سعره بعد أول سنة", "للشخص اللي بيدفع") if lang == "ar"
                                   else ("the first year is included", "price after year one", "the person who pays")):
                        await expect(renewal).to_contain_text(phrase)
                    await expect(renewal.locator("dt")).to_have_text(
                        ["موعد التجديد", "سعر التجديد", "صاحب الحساب والدافع"] if lang == "ar"
                        else ["Renewal date", "Renewal price", "Owner and payer"])
                    await expect(renewal.locator("dd")).to_have_count(3)
                    await expect(renewal).to_have_css("border-inline-start-width", "3px")
                    assert await renewal.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await renewal.screenshot(path=output / f"running-renewal-example-{lang}-390.png",
                                                 animations="disabled")
                    messages = panel.locator(".running-message-example")
                    await expect(messages.locator("dt")).to_have_text(
                        ["٤٠ حجز بالشهر", "٨٠ رسالة مرسلة"] if lang == "ar"
                        else ["40 bookings a month", "80 outgoing messages"])
                    await expect(messages.locator("dd").first).to_contain_text(
                        "رسالة تأكيد ورسالة تذكير" if lang == "ar" else "One confirmation and one reminder")
                    await expect(messages.locator("dd").last).to_contain_text(
                        "تغيير الموعد أو إلغائه" if lang == "ar" else "changes or cancellations")
                    limit = messages.locator(".running-message-limit")
                    await expect(limit).to_be_visible()
                    for phrase in (("حدّ الرسائل", "بتتوقّف التذكيرات", "بتدفع على الرسائل الزيادة") if lang == "ar"
                                   else ("message limit", "reminders pause", "pay for extra messages")):
                        await expect(limit).to_contain_text(phrase)
                    await expect(messages.locator(".running-message-note")).to_contain_text(
                        "مش عرض سعر" if lang == "ar" else "not a price quote")
                    assert await messages.evaluate("""el => [el, ...el.querySelectorAll('p, dd, dt')].every(
                        node => node.scrollWidth <= node.clientWidth + 1)"""), (engine.name, width, lang)
                    if engine.name == "chromium" and width == 390:
                        await messages.screenshot(path=output / f"running-message-volume-{lang}-390.png",
                                                  animations="disabled")
                    address = panel.locator(".running-keep-address")
                    await expect(address).to_contain_text(
                        "عنوان موقعك نفسه" if lang == "ar" else "same website address")
                    switch_check = address.locator(".running-switch-check")
                    await expect(switch_check).to_be_visible()
                    for phrase in (
                        ("قبل ما تلغي الاستضافة القديمة", "بيفتح الموقع الجديد", "من بريد تاني",
                         "ردّ عليها من بريد الشغل", "الرسالتين وصلوا")
                        if lang == "ar" else
                        ("Before closing the old hosting", "opens the new site", "a different mailbox",
                         "reply from your business inbox", "both messages arrived")
                    ):
                        await expect(switch_check).to_contain_text(phrase)
                    assert await address.evaluate("""el => [el, ...el.querySelectorAll('p')].every(
                        node => node.scrollWidth <= node.clientWidth + 1)"""), (engine.name, width, lang)
                    if engine.name == "chromium" and width == 390:
                        await address.screenshot(path=output / f"running-keep-address-{lang}-390.png", animations="disabled")
                    support = panel.locator(".running-support-note")
                    await expect(support).to_be_visible()
                    for phrase in (("إذا تعطّل الحجز", "إلها تكلفة منفصلة") if lang == "ar"
                                   else ("if booking stops working", "quoted separately")):
                        await expect(support).to_contain_text(phrase)
                    assert await support.evaluate("(note) => note.scrollWidth <= note.clientWidth")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    assert await panel.evaluate("(node) => node.scrollWidth === node.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await panel.screenshot(path=output / f"launch-costs-{lang}-390.png", animations="disabled")
                    await page.keyboard.press("Space")
                    await expect(panel.locator("li").first).to_be_hidden()
                    await summary.press("Enter")
                    other = SCENARIOS[1] if lang == "en" else SCENARIOS[0]
                    other_lang, other_file, other_panel, other_question, other_optional = other
                    transfer = panel.get_by_role("link", name=(
                        "تكاليف التشغيل بالعربي" if lang == "en" else "Running costs in English"))
                    await expect(transfer).to_have_attribute("hreflang", other_lang)
                    expected_hash = other_panel + "-question"
                    await expect(transfer).to_have_attribute("href", other_file + expected_hash)
                    touched = await transfer.bounding_box()
                    assert touched and touched["height"] >= 44, (engine.name, width, lang, touched)
                    await transfer.press("Enter")
                    await expect(page).to_have_url((ROOT / other_file).as_uri() + expected_hash)
                    other_summary = page.locator(expected_hash)
                    await expect(other_summary).to_have_text(other_question)
                    await expect(other_summary).to_be_focused()
                    await other_summary.press("Enter")
                    other_costs = page.locator(other_panel)
                    await expect(other_costs.get_by_text(other_optional, exact=True)).to_be_visible()
                    support = other_costs.locator(".running-support-route")
                    repair_link = support.get_by_role("link", name=(
                        "شوف كيف توصف مشكلة بالحجز" if other_lang == "ar" else "See how to report a booking issue"))
                    repair_hash = "#repair-question-ar" if other_lang == "ar" else "#existing-site-repair"
                    await expect(repair_link).to_have_attribute("href", repair_hash)
                    assert (await repair_link.bounding_box())["height"] >= 44
                    await repair_link.focus()
                    await expect(repair_link).to_be_focused()
                    if engine.name == "chromium" and width == 390:
                        await support.screenshot(path=output / f"running-costs-support-{other_lang}-390.png",
                                                 animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url((ROOT / other_file).as_uri() + repair_hash)
                    repair = page.locator(repair_hash)
                    await expect(repair).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(repair.locator("..").locator(".repair-reproduce")).to_be_visible()
                    simple_id = "#start-simple-question-ar" if other_lang == "ar" else "#start-simple-question"
                    simple = page.locator(simple_id)
                    simple_panel = simple.locator("..")
                    await expect(simple_panel.locator("dl")).to_be_hidden()
                    await simple.press("Enter")
                    await expect(simple_panel.locator("dt")).to_have_count(2)
                    await expect(simple_panel.locator("dd").first).to_contain_text(
                        "نموذج جاهز" if other_lang == "ar" else "ready-made form")
                    await expect(simple_panel.locator("dd").nth(1)).to_contain_text(
                        "مين براجع كل طلب" if other_lang == "ar" else "who handles each request")
                    next_step = simple_panel.locator(".start-simple-next")
                    await expect(next_step).to_be_visible()
                    await expect(next_step).to_contain_text(
                        "قائمة وحدة" if other_lang == "ar" else "one shared list")
                    await expect(next_step).to_contain_text(
                        "أكّدوا نفس الطلب" if other_lang == "ar" else "confirm the same request")
                    await expect(next_step).to_have_css(
                        "border-right-width" if other_lang == "ar" else "border-left-width", "3px")
                    await expect(next_step).to_have_css(
                        "border-left-width" if other_lang == "ar" else "border-right-width", "0px")
                    assert await next_step.evaluate("el => el.scrollWidth <= el.clientWidth")
                    assert await simple_panel.evaluate("el => el.scrollWidth <= el.clientWidth")
                    phone_note = simple_panel.locator(".start-simple-phone")
                    await expect(phone_note).to_be_visible()
                    await expect(phone_note).to_contain_text(
                        "بدون ما ينزّل إشي" if other_lang == "ar" else "without installing anything")
                    await expect(phone_note).to_contain_text(
                        "قدّر التطبيق لحاله" if other_lang == "ar" else "Estimate an app separately")
                    assert await phone_note.evaluate("el => el.scrollWidth <= el.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await phone_note.screenshot(
                            path=output / f"phone-link-before-app-{other_lang}-390.png", animations="disabled")
                    if engine.name == "chromium" and width == 390:
                        await next_step.screenshot(
                            path=output / f"start-simple-switch-{other_lang}-390.png", animations="disabled")
                        if other_lang == "ar":
                            await simple_panel.screenshot(
                                path=output / "arabic-start-simple-booking-390.png", animations="disabled")
                    offline = simple_panel.locator(".start-simple-offline")
                    await expect(offline).to_contain_text("ببيانات افتراضية" if other_lang == "ar" else "with sample data")
                    await expect(offline).to_contain_text("باقي الفريق بيشوف النتيجة" if other_lang == "ar" else "the rest of the team can see it")
                    route = offline.get_by_role("link")
                    offline_hash = "#example-edutracker-ar" if other_lang == "ar" else "#case-edutracker"
                    await expect(route).to_have_attribute("href", offline_hash)
                    assert (await route.bounding_box())["height"] >= 44
                    assert await offline.evaluate("el => el.scrollWidth <= el.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await offline.screenshot(path=output / f"start-simple-offline-{other_lang}-390.png",
                                                 animations="disabled")
                    if width == 390:
                        source_url = page.url
                        await route.press("Enter")
                        await expect(page).to_have_url((ROOT / other_file).as_uri() + offline_hash)
                        await expect(page.locator(offline_hash)).to_be_in_viewport()
                        await page.go_back()
                        await expect(page).to_have_url(source_url)
                    same_topic = simple_panel.get_by_role("link", name=(
                        "Starting simple in English" if other_lang == "ar" else "كيف نبدأ بأبسط حل؟ بالعربي"))
                    assert (await same_topic.bounding_box())["height"] >= 44
                    await same_topic.press("Enter")
                    await expect(page).to_have_url((ROOT / file).as_uri() + (
                        "#start-simple-question-ar" if lang == "ar" else "#start-simple-question"))
                await page.close()
                print(f"{engine.name} {width}px: keyboard opens and closes operating costs in both languages")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
