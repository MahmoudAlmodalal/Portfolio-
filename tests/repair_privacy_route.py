"""People reporting a site issue can find the data-sharing advice directly."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("ar", "ar.html", "repair-question-ar", "share-safely-ar", "لا تبعث كلمة مرور حسابك"),
    ("en", "index.html", "existing-site-repair", "share-safely-en", "Don’t share your password"),
)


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
                for lang, name, repair_id, privacy_id, advice in CASES:
                    source = (ROOT / name).as_uri()
                    await page.goto(source + "#" + repair_id)
                    summary = page.locator("#" + repair_id)
                    panel = summary.locator("..")
                    if await panel.get_attribute("open") is None:
                        await summary.focus()
                        await summary.press("Enter")
                    await expect(panel).to_have_attribute("open", "")
                    slow = panel.locator(".repair-slow-page")
                    await expect(slow).to_contain_text("على نفس الجهاز والاتصال" if lang == "ar"
                                                      else "on the same phone and connection")
                    await expect(slow).to_contain_text("تقدّر تستخدمه" if lang == "ar" else "is usable")
                    bounds = await slow.evaluate("el => ({scroll: el.scrollWidth, client: el.clientWidth})")
                    assert 0 < bounds["client"] and bounds["scroll"] <= bounds["client"] + 1
                    if engine.name == "chromium" and width == 390:
                        await slow.screenshot(path=output / f"repair-slow-page-{lang}-390.png",
                                              animations="disabled")
                    example = panel.locator(".repair-speed-example")
                    await expect(example.locator("dt")).to_have_text(
                        ["قبل التعديل", "بعد التعديل"] if lang == "ar" else ["Before", "After"])
                    await expect(example.locator("dd").last).to_contain_text(
                        "الصور الثانية لسه عم تتحمّل" if lang == "ar" else "other images are still loading")
                    assert await example.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await page.emulate_media(forced_colors="active")
                        assert await page.evaluate("matchMedia('(forced-colors: active)').matches")
                        assert await example.evaluate("""el => {
                            const style = getComputedStyle(el.querySelector('dt'));
                            return style.borderTopStyle === 'solid' && style.borderTopColor === style.color &&
                                el.scrollWidth <= el.clientWidth + 1;
                        }""")
                        await panel.locator(".repair-speed-figure").screenshot(
                            path=output / f"repair-speed-high-contrast-{lang}-390.png", animations="disabled")
                        await page.emulate_media(forced_colors="none")
                    if engine.name == "chromium" and width == 390:
                        await panel.locator(".repair-speed-figure").screenshot(
                            path=output / f"repair-mobile-speed-comparison-{lang}-390.png",
                                                 animations="disabled")
                    route = panel.locator(".repair-privacy-route")
                    await expect(route).to_have_attribute("href", "#" + privacy_id)
                    await route.focus()
                    box = await route.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (
                        engine.name, width, lang, box)
                    await route.press("Enter")
                    await expect(page).to_have_url(source + "#" + privacy_id)
                    privacy = page.locator("#" + privacy_id)
                    context = f"{engine.name}, {width}px, {lang}, scripts={scripts}"
                    await expect(privacy, context).to_be_in_viewport()
                    if lang == "en" and scripts:
                        await expect(privacy, context).to_be_focused()
                    destination = privacy.locator("..")
                    if await destination.get_attribute("open") is None:
                        await privacy.focus()
                        await privacy.press("Enter")
                    await expect(destination).to_have_attribute("open", "")
                    await expect(destination).to_contain_text(advice)
                    link_example = destination.locator(".share-public-link")
                    await expect(link_example).to_be_visible()
                    for phrase in (("رابط الصفحة العامة", "رابط دعوة خاص", "رابط بدخّلك مباشرة على حسابك",
                                    "رابط إعادة تعيين كلمة المرور", "اوصف الصفحة والخطوة بدل الرابط")
                                   if lang == "ar" else ("public page address", "private invite", "link that signs you in",
                                                         "password reset link", "describe the page and the step")):
                        await expect(link_example).to_contain_text(phrase)
                    await expect(link_example.get_by_role("link")).to_have_count(0)
                    assert await link_example.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await link_example.screenshot(path=output / f"share-public-link-{lang}-390.png",
                                                      animations="disabled")
                    screenshot = destination.locator(".share-screenshot-example")
                    await expect(screenshot).to_be_visible()
                    await expect(screenshot.locator("figcaption")).to_have_text(
                        "مثال: صورة بتقدر تشاركها" if lang == "ar" else "Example: a screenshot you can share")
                    await expect(screenshot.locator(".share-screenshot-masked")).to_contain_text(
                        "مغطّيين" if lang == "ar" else "covered")
                    await expect(screenshot.locator("strong")).to_contain_text(
                        "تعذّر الإرسال" if lang == "ar" else "Couldn’t send")
                    assert await screenshot.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await screenshot.screenshot(path=output / f"share-redacted-example-{lang}-390.png",
                                                    animations="disabled")
                    text_example = destination.locator(".share-text-example")
                    await expect(text_example).to_be_visible()
                    assert await text_example.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    expected_example = ("اخترت الثلاثاء الساعة ١٠، بس التأكيد طلع الساعة ١١" if lang == "ar"
                                        else "I picked Tuesday at 10:00, but the confirmation showed 11:00.")
                    await expect(text_example).to_contain_text(expected_example)
                    if engine.name == "chromium" and width == 390:
                        await text_example.screenshot(path=output / f"share-without-screenshot-{lang}-390.png",
                                                      animations="disabled")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and width == 390:
                        await destination.screenshot(path=output / f"repair-share-safely-{lang}-390.png",
                                                     animations="disabled")
                    await page.goto(source + "#contact")
                    contact = page.locator("#contact")
                    if lang == "ar" and scripts:
                        await contact.locator("#brief-extra").fill("مثال بدون أسماء")
                    contact_route = contact.locator(".contact-privacy-route")
                    start = contact.locator(".contact-safe-start")
                    await expect(start.locator(".contact-privacy-route")).to_have_count(1)
                    first_action = contact.locator(".contact-email-shortcut" if lang == "ar" else ".contact-primary-email")
                    assert await contact_route.evaluate(
                        "(link, action) => Boolean(link.compareDocumentPosition(action) & Node.DOCUMENT_POSITION_FOLLOWING)",
                        await first_action.element_handle(),
                    ), context
                    if engine.name == "chromium" and width == 390:
                        await start.screenshot(path=output / f"contact-safe-start-{lang}-390.png",
                                               animations="disabled")
                    route_label = ("شو بقدر أشارك بأمان؟" if lang == "ar"
                                   else "What can I share safely?")
                    await expect(contact_route).to_have_accessible_name(route_label)
                    repair_label = ("كيف توصف مشكلة بموقعك؟" if lang == "ar"
                                    else "How to describe a site problem")
                    repair_route = contact.get_by_role("link", name=repair_label, exact=True)
                    await expect(repair_route).to_have_attribute("href", "#" + repair_id)
                    await expect(contact_route).to_have_attribute("href", "#" + privacy_id)
                    bounds = await contact_route.bounding_box()
                    assert bounds and bounds["height"] >= 46 and bounds["x"] >= -1, (context, bounds)
                    assert bounds["x"] + bounds["width"] <= width + 1, (context, bounds)
                    await expect(contact_route).to_have_css("border-top-style", "solid")
                    if engine.name == "chromium" and width == 390:
                        await contact_route.screenshot(path=output / f"contact-privacy-link-{lang}-390.png",
                                                       animations="disabled")
                    await contact_route.press("Enter")
                    await expect(page).to_have_url(source + "#" + privacy_id)
                    context = f"{engine.name}, {width}px, {lang}, scripts={scripts}"
                    await expect(privacy, context).to_be_in_viewport()
                    if lang == "en" and scripts:
                        await expect(privacy, context).to_be_focused()
                        if width == 320:
                            await page.screenshot(path=output / f"privacy-contact-focus-{engine.name}-320.png",
                                                  animations="disabled")
                    if await destination.get_attribute("open") is None:
                        await privacy.focus()
                        await privacy.press("Enter")
                    await destination.locator(".share-return").press("Enter")
                    await expect(page).to_have_url(source + "#contact")
                    if lang == "ar" and scripts:
                        await expect(contact.locator("#brief-extra")).to_have_value("مثال بدون أسماء")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
