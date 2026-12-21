"""The support example differentiates a source, a missing answer and an exception."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(
                    viewport={"width": width, "height": 900},
                    java_script_enabled=js, reduced_motion="reduce",
                )
                await page.route("https://**/*", lambda route: route.abort())
                if scale == 200:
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
                for lang, filename, anchor, selector, labels, phrases in (
                    ("ar", "ar.html", "example-clientmore-ar", ".support-example-ar",
                     ["الجواب مكتوب", "الجواب مش موجود", "قرار لموظف"],
                     ["معك ١٤ يوم من الاستلام، حسب البند ٢", "ما لقيت جواب لهالسؤال",
                      "الموظف بيراجع الطلب", "مش محادثة حقيقية"]),
                    ("en", "index.html", "case-clientmore", ".support-example",
                     ["Answer from the policy", "No answer in the policy", "Needs a decision"],
                     ["14 days from delivery, per section 2", "I can’t find that in our policy",
                      "Let a support person handle the exception", "not a customer conversation or a live test"]),
                ):
                    await page.goto((ROOT / filename).as_uri() + ("#skills" if lang == "en" else "#" + anchor))
                    if scale == 200:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    if lang == "en":
                        summary = page.locator(".service-answer-choices")
                        await expect(summary.locator("dt")).to_have_text(
                            ["Written in the policy", "Not covered or an exception"])
                        await expect(summary.locator("dd").nth(1)).to_contain_text("leave the decision to staff")
                        assert await summary.evaluate("""el => {
                            const b = el.getBoundingClientRect();
                            return b.left >= -1 && b.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
                        }""")
                        if engine.name == "chromium" and width == 390:
                            await summary.screenshot(path=output / "service-document-answer-options-390.png",
                                                     animations="disabled")
                        await page.get_by_role("link", name="See the clientMORE example").press("Enter")
                        await expect(page).to_have_url((ROOT / filename).as_uri() + "#" + anchor)
                    card = page.locator("#" + anchor)
                    if lang == "en":
                        await card.get_by_text("About clientMORE", exact=True).press("Enter")
                    example = card.locator(selector)
                    await expect(example).to_be_visible()
                    source = example.locator(".answer-source")
                    await expect(source).to_be_visible()
                    await expect(source).to_contain_text("سياسة افتراضية، بند ٢" if lang == "ar" else "Made-up policy, section 2")
                    await expect(source).to_contain_text("١٤ يوم من الاستلام" if lang == "ar" else "14 days of delivery")
                    paths = example.locator("[data-answer-path]")
                    await expect(paths.locator("strong")).to_have_text(labels)
                    decisions = await paths.evaluate_all(r"""items => {
                        function luminance(color) {
                            return color.match(/[0-9.]+/g).slice(0, 3).map(Number).map(v => {
                                v /= 255;
                                return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
                            }).reduce((total, v, i) => total + v * [.2126, .7152, .0722][i], 0);
                        }
                        return items.map(el => {
                            const css = getComputedStyle(el);
                            const label = getComputedStyle(el.querySelector('strong')).color;
                            const a = luminance(label), b = luminance(css.backgroundColor);
                            return {path: el.dataset.answerPath, edge: css.borderInlineStartWidth,
                                    tint: css.borderInlineStartColor, contrast: (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
                        });
                    }""")
                    assert [d["path"] for d in decisions] == ["policy", "missing", "staff"]
                    assert len({d["tint"] for d in decisions}) == 3
                    assert all(d["edge"] == "3px" and d["contrast"] >= 4.5 for d in decisions), decisions
                    for phrase in phrases:
                        await expect(example).to_contain_text(phrase)
                    await example.scroll_into_view_if_needed()
                    geometry = await example.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return {left: b.left, right: b.right, viewport: innerWidth,
                            widths: [el, ...el.querySelectorAll('li, .answer-source')].map(n => [n.scrollWidth, n.clientWidth])};
                    }""")
                    assert geometry["left"] >= -1 and geometry["right"] <= width + 1 and all(
                        scroll <= client + 1 for scroll, client in geometry["widths"]
                    ), (engine.name, lang, width, scale, geometry)
                    if engine.name == "firefox" and width == 320 and lang == "en":
                        await page.screenshot(path=output / "document-answer-boundaries-en-320-text200-firefox.png",
                                              animations="disabled")
                    if engine.name == "chromium" and width == 390:
                        await example.screenshot(path=output / f"document-answer-boundaries-{lang}-390.png",
                                                 animations="disabled")
                    pilot = example.locator(".support-review-pilot")
                    await expect(pilot).to_be_visible()
                    for phrase in (("مش بردود تلقائية", "بطلبات وهمية", "وبيقرّر شو يرسل") if lang == "ar"
                                   else ("not automatic replies", "made-up orders", "decides what to send")):
                        await expect(pilot).to_contain_text(phrase)
                    stages = pilot.get_by_role("listitem")
                    await expect(stages).to_have_count(3)
                    await expect(stages.locator("strong")).to_have_text(
                        ["جرّب كم سؤال", "راجع المسودّة", "خلّي القرار للموظف"] if lang == "ar"
                        else ["Try a few questions", "Read the draft", "Let staff decide"])
                    rephrase = stages.nth(1).locator(".support-pilot-rephrase")
                    questions = ("قدّيش معي وقت أرجّعه؟", "إمتى آخر يوم للإرجاع؟", "لنفس البند") if lang == "ar" else (
                        "How long do I have to return it?", "What’s the last day I can send it back?", "cite the same rule")
                    for phrase in questions:
                        await expect(rephrase).to_contain_text(phrase)
                    await expect(rephrase.get_by_role("link")).to_have_count(0)
                    if engine.name == "chromium" and width == 390:
                        await stages.nth(1).screenshot(
                            path=output / f"support-same-rule-{lang}-390.png", animations="disabled")
                    assert await pilot.evaluate("""el => {
                        const box = el.getBoundingClientRect();
                        return box.width > 0 && box.left >= -1 && box.right <= innerWidth + 1 &&
                               el.scrollWidth <= el.clientWidth + 1;
                    }"""), (engine.name, lang, width, scale)
                    if engine.name == "chromium" and width == 390:
                        await pilot.screenshot(path=output / f"support-draft-pilot-{lang}-390.png",
                                               animations="disabled")
                    mixed = example.locator(".support-mixed-reply")
                    mixed_summary = mixed.locator("summary")
                    await expect(mixed.locator("p").first).to_be_hidden()
                    assert (await mixed_summary.bounding_box())["height"] >= 44
                    await mixed_summary.press("Enter")
                    await expect(mixed_summary).to_be_focused()
                    await expect(mixed).to_have_attribute("open", "")
                    for part in (("البند ٢", "١٤ يوم من الاستلام", "ما بتوضح مين بدفع الشحن", "ما بتوعد بشحن مجاني") if lang == "ar" else (
                        "Section 2", "14 days from delivery", "doesn’t say who pays for shipping", "promise free shipping")):
                        await expect(mixed).to_contain_text(part)
                    await expect(mixed.get_by_role("link")).to_have_count(0)
                    refund = mixed.locator(".support-order-status")
                    await expect(refund.locator("strong")).to_have_text(
                        "هل رجع مبلغ طلبي؟" if lang == "ar" else "Has my refund been sent?")
                    for part in (("ما بتبيّن إذا مبلغ هالطلب رجع", "بقناة دعم المتجر", "ما تطلب بيانات البطاقة")
                                 if lang == "ar" else ("can’t tell whether the money for this order was sent",
                                                       "through the shop’s support channel", "Don’t ask for card details")):
                        await expect(refund).to_contain_text(part)
                    await expect(refund.locator("a, button, input, form")).to_have_count(0)
                    assert await refund.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), (lang, width)
                    if engine.name == "chromium" and width == 390:
                        await refund.screenshot(path=output / f"support-order-status-{lang}-390.png",
                                                animations="disabled")
                    assert await mixed.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await mixed.screenshot(path=output / f"support-mixed-reply-{lang}-390.png",
                                               animations="disabled")
                    await mixed_summary.press("Enter")
                    await expect(mixed.locator("p").first).to_be_hidden()
                    channel = example.locator(".policy-channel-example")
                    trigger = channel.locator("summary")
                    await expect(channel.locator("dl")).to_be_hidden()
                    assert (await trigger.bounding_box())["height"] >= 44
                    await trigger.press("Enter")
                    await expect(channel).to_have_attribute("open", "")
                    await expect(channel.locator("dt")).to_have_text(
                        ["طلب أونلاين", "شراء من المحل"] if lang == "ar" else ["Online order", "In-store purchase"])
                    await expect(channel.locator("dd")).to_have_text(
                        ["١٤ يوم", "٧ أيام"] if lang == "ar" else ["14 days", "7 days"])
                    await expect(channel.locator(".policy-channel-cue")).to_contain_text(
                        "اشتريت أونلاين ولا من المحل؟" if lang == "ar" else "Did you buy it online or in the shop?")
                    dates = channel.locator(".policy-delivery-date")
                    await expect(dates).to_be_visible()
                    await expect(dates.get_by_role("heading", level=5)).to_contain_text(
                        "من أي يوم بنحسب" if lang == "ar" else "which date starts")
                    if lang == "ar":
                        preview = card.locator(":scope > figure")
                        await expect(preview.locator("figcaption")).to_contain_text("ليست لوحة محادثات العملاء")
                        await expect(card.locator("figcaption")).to_have_count(1)
                    assert await dates.locator("time").evaluate_all(
                        "items => items.map(date => date.getAttribute('datetime'))"
                    ) == ["2026-07-02", "2026-07-05"]
                    await expect(dates.locator("p").nth(1)).to_contain_text(
                        "من ٥ تموز، يوم الاستلام" if lang == "ar" else "count from 5 July, when it arrived")
                    await expect(dates.locator("p").nth(2)).to_contain_text(
                        "اسأل عنه قبل ما تعطي" if lang == "ar" else "ask for the delivery date before")
                    assert await dates.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await dates.screenshot(path=output / f"policy-return-delivery-{lang}-390.png",
                                               animations="disabled")
                    assert await channel.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await channel.screenshot(path=output / f"policy-sales-channel-{lang}-390.png",
                                                 animations="disabled")
                    await trigger.press("Enter")
                    await expect(channel.locator("dl")).to_be_hidden()
                    update = example.locator(".policy-update-example")
                    question = update.locator("summary")
                    await expect(update.locator("p").first).to_be_hidden()
                    assert (await question.bounding_box())["height"] >= 44
                    await question.press("Enter")
                    await expect(update.locator("p").first).to_contain_text("يشير للبند المحدّث" if lang == "ar" else "cite the updated section")
                    await expect(update.locator("p").nth(1)).to_contain_text(
                        "خليه للمراجعة" if lang == "ar" else "hold it for review")
                    await expect(update.locator("p").nth(1)).to_be_visible()
                    conflict = update.locator(".policy-conflict-check")
                    await expect(conflict).to_be_visible()
                    source_labels, durations, hold = (
                        (["الملف أ · البند ٢", "الملف ب · البند ٢"], ["١٠ أيام", "١٤ يومًا"], "وقّف الرد:")
                        if lang == "ar" else
                        (["File A · section 2", "File B · section 2"], ["10 days", "14 days"], "Hold the reply:")
                    )
                    await expect(conflict.locator("dt")).to_have_text(source_labels)
                    await expect(conflict.locator("dd")).to_have_text(durations)
                    await expect(conflict.locator("p").last.get_by_text(hold, exact=True)).to_be_visible()
                    assert await conflict.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                        .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                    for phrase in (
                        ("١٠ أيام", "١٤", "السياسة المعتمدة", "آخر ملف انرفع") if lang == "ar"
                        else ("10 days", "14", "which policy is approved", "uploaded last")
                    ):
                        await expect(conflict).to_contain_text(phrase)
                    assert await conflict.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    assert await update.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and ((lang == "ar" and width == 390)
                                                       or (lang == "en" and width == 1440)):
                        await conflict.screenshot(
                            path=output / f"policy-conflict-check-{lang}-{width}.png", animations="disabled")
                    if engine.name == "chromium" and width == 390 and lang == "ar":
                        await update.screenshot(path=output / "arabic-policy-update-example-390.png", animations="disabled")
                    if lang == "en":
                        link = card.get_by_role("link", name="المثال بالعربي", exact=True)
                        await expect(link.locator(".case-language-code")).to_have_text("AR")
                        await expect(link).to_have_attribute("hreflang", "ar")
                        assert await link.get_attribute("target") is None
                        await link.focus()
                        await expect(link).to_be_focused()
                        assert await link.evaluate("""a => {
                            const b = a.getBoundingClientRect();
                            return b.left >= 0 && b.right <= innerWidth + 1 && b.height >= 44 &&
                                a.scrollWidth <= a.clientWidth + 1;
                        }""")
                        if engine.name == "chromium" and width == 390:
                            await card.locator(".case-secondary-actions").screenshot(
                                path=output / "clientmore-arabic-link-390.png", animations="disabled")
                        await page.keyboard.press("Enter")
                        await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-clientmore-ar")
                        arabic_case = page.get_by_role("article", name="clientMORE", exact=True)
                        await expect(arabic_case).to_be_focused()
                        await expect(arabic_case.get_by_role("heading", name="clientMORE")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={js} text={scale}%: bilingual answer boundaries", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
