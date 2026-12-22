"""Tell clients a saved image apart from a sketch or a live site."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = (ROOT / "ar.html").as_uri()
CASES = (
    ("شوف مثال EduTracker", "example-edutracker-ar", "EduTracker", "مش من سجلّ الطلاب"),
    ("روح لشرح رحلة الحجز", "booking-journey-ar-title", "2Wash", "لقطة محفوظة"),
    ("روح لرابط تجربة ترتيب الملفات", "doc-sorter-ar-demo-link", "Doc-sorter", "لقطة"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for label, fragment, name, caption in CASES:
                    await page.goto(BASE)
                    if scale == 200:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    guide = page.locator(".sample-preview-guide")
                    summary = guide.get_by_text("شو بتورجي الصور؟", exact=True)
                    await expect(guide).not_to_have_attribute("open", "")
                    await summary.focus()
                    await expect(summary).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(guide).to_have_attribute("open", "")
                    await expect(guide.locator("dt")).to_have_text([
                        "لقطة محفوظة", "رسم توضيحي", "صورة شاشة دخول", "لقطة من تجربة بالمتصفح"
                    ])
                    await expect(guide).to_contain_text("مش شاشة شغّالة أو سجلّ عملاء")
                    zoom_note = guide.locator(".preview-zoom-note")
                    await expect(zoom_note).to_contain_text("معاينة داخل الصفحة")
                    await expect(zoom_note).to_contain_text("الرابط بيفتح الصورة مباشرة")
                    assert await zoom_note.evaluate("el => el.scrollWidth <= el.clientWidth")
                    boxes = await guide.get_by_role("link").evaluate_all("""links => links.map(link => {
                        const rect = link.getBoundingClientRect();
                        return {label: link.innerText, height: rect.height, left: rect.left, right: rect.right};
                    })""")
                    assert len(boxes) == 5 and all(
                        box["height"] >= 44 and box["left"] >= 0 and box["right"] <= width + 1
                        for box in boxes
                    ), (engine.name, width, scale, name, boxes)
                    if engine.name == "chromium" and width == 390 and name == "EduTracker":
                        await guide.screenshot(path=output / "arabic-gallery-preview-guide-390.png", animations="disabled")
                    if name == "EduTracker":
                        picture = guide.get_by_role("link", name="افتح صورة شاشة الدخول")
                        await expect(picture).to_have_accessible_description(
                            "صورة محفوظة بتبويب جديد، مش صفحة تسجيل دخول شغّالة.")
                        async with page.context.expect_page(timeout=10000) as next_tab:
                            await picture.press("Enter")
                        saved = await next_tab.value
                        await expect(saved).to_have_url((ROOT / "images/live/noor-al-huda.webp").as_uri())
                        await expect(saved.locator("img")).to_be_visible(timeout=8000)
                        await expect(saved.locator("form, input")).to_have_count(0)
                        await saved.close()
                        await expect(page).to_have_url(BASE)
                        await expect(guide).to_have_attribute("open", "")
                    link = guide.get_by_role("link", name=label, exact=True)
                    await link.focus()
                    await expect(link).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(BASE + "#" + fragment)
                    card = page.get_by_role("article", name=name, exact=True)
                    if name == "2Wash":
                        title = card.get_by_role("heading", name="نفس الموعد من جهتين")
                        await expect(title).to_have_attribute("id", fragment)
                        await expect(title).to_be_in_viewport()
                        await expect(title).to_be_focused()
                        await expect(title).to_have_css("outline-style", "solid")
                        illustration = card.get_by_role("link", name="شوف رسم الرحلة بالعربي", exact=True)
                        await page.keyboard.press("Tab")
                        await expect(illustration).to_be_focused()
                        await expect(illustration).to_have_accessible_description(
                            "بيفتح بتبويب جديد. رسم توضيحي، مش لقطة من لوحة حجوزات حيّة.")
                        if engine.name == "chromium" and width == 390:
                            await card.locator(".booking-journey-ar").screenshot(
                                path=output / "arabic-guide-booking-destination-390.png", animations="disabled")
                        await page.go_back()
                        await expect(page).to_have_url(BASE)
                        await expect(guide).to_have_attribute("open", "")
                    elif name != "Doc-sorter":
                        await expect(card).to_have_attribute("id", fragment)
                        await expect(card).to_be_in_viewport()
                    await expect(card.locator("figcaption")).to_contain_text(caption)
                    if name == "Doc-sorter":
                        demo = card.get_by_role("link", name="افتح صفحة التجربة", exact=True)
                        await expect(demo).to_have_attribute("id", fragment)
                        await expect(demo).to_be_in_viewport(ratio=1)
                        await expect(demo).to_be_focused()
                        await expect(demo).to_have_css("outline-style", "solid")
                        assert len(page.context.pages) == 1, "Shortcut must not open the external demo"
                        await expect(demo).to_have_accessible_description("بتبويب جديد")
                        await expect(demo).to_have_attribute("href", "https://mahmoudalmodalal.github.io/docu-sort/")
                        await expect(demo).to_have_attribute("target", "_blank")
                        await expect(card.locator(".event-journey")).to_contain_text("بدون ما ترفع ملفاتك أو تغيّرها")
                        if engine.name == "chromium" and width == 390:
                            await card.locator(".sample-actions").screenshot(
                                path=output / "arabic-doc-sorter-demo-route-390.png", animations="disabled")
                        await page.go_back()
                        await expect(page).to_have_url(BASE)
                        await expect(guide).to_have_attribute("open", "")
                    if name == "EduTracker":
                        actions = card.locator(".sample-actions")
                        current_gap, matched_gap, former_gap, font_size = await actions.evaluate("""el => {
                            const example = el.previousElementSibling;
                            const firstLink = el.querySelector('a');
                            const gap = () => firstLink.getBoundingClientRect().top -
                                example.getBoundingClientRect().bottom;
                            const current = gap();
                            // Re-create the same old card for both historical measurements.
                            // The newer related example can fill the spare flex space.
                            const related = el.nextElementSibling;
                            // The register check was not part of the old two-step card either.
                            const registerCheck = example.querySelector('.attendance-register-check');
                            if (!registerCheck) throw new Error('The current attendance example needs its register step');
                            // The new class report was not in that historical card either.
                            const classReport = example.querySelector('.attendance-class-report');
                            if (!classReport) throw new Error('The current example needs its class report');
                            const additions = [registerCheck, classReport,
                                related?.matches('.attendance-related-example') ? related : null].filter(Boolean);
                            const styles = additions.map(node => node.getAttribute('style'));
                            const actionStyle = el.getAttribute('style');
                            const restore = (node, style) => style === null ? node.removeAttribute('style') : node.setAttribute('style', style);
                            try {
                                // An explicit display override also works on authored grid items.
                                additions.forEach(node => node.style.setProperty('display', 'none', 'important'));
                                const compact = gap();
                                el.style.marginBlockStart = 'auto';
                                const former = gap();
                                return [current, compact, former, parseFloat(getComputedStyle(document.documentElement).fontSize)];
                            } finally {
                                restore(el, actionStyle);
                                additions.forEach((node, index) => restore(node, styles[index]));
                            }
                        }""")
                        assert 0 <= current_gap <= font_size * 2, (engine.name, width, current_gap, font_size)
                        if width == 1440:
                            assert former_gap - matched_gap >= 2 * font_size, (engine.name, width, matched_gap, former_gap)
                        if engine.name == "chromium" and width == 1440:
                            await card.locator(".sample-copy").screenshot(
                                path=output / "arabic-edutracker-actions-near-example.png", animations="disabled")
                        public_site = actions.get_by_role("link", name="افتح موقع EduTracker", exact=True)
                        await expect(public_site).to_have_attribute("href", "https://edutracker.site/")
                        await expect(public_site).to_have_accessible_description(
                            "بيفتح الصفحة العامة خارج البورتفوليو بنفس التبويب.")
                        assert await public_site.get_attribute("target") is None
                        await expect(public_site.locator(".sample-site-arrow")).to_be_visible()
                        arrow_layout = await public_site.evaluate("""el => {
                            const [label, arrow] = el.children;
                            const [button, text, icon] = [el, label, arrow].map(node => node.getBoundingClientRect());
                            return text.left >= icon.right - 1 && icon.left >= button.left &&
                                text.right <= button.right &&
                                (text.top + text.height / 2 >= icon.top - 1) &&
                                (text.top + text.height / 2 <= icon.bottom + 1) &&
                                label.scrollWidth <= label.clientWidth + 1;
                        }""")
                        assert arrow_layout, (engine.name, width, scale)
                        if engine.name == "chromium" and width == 390:
                            await actions.screenshot(
                                path=output / "arabic-edutracker-external-route-390.png", animations="disabled")
                        zoom = card.get_by_role("link", name="كبّر لقطة EduTracker", exact=True)
                        original = (ROOT / "images/live/edutracker.webp").as_uri()
                        if scripts:
                            await expect(zoom).to_have_attribute("aria-haspopup", "dialog")
                            await zoom.press("Enter")
                            dialog = page.get_by_role("dialog")
                            await expect(dialog.get_by_role("link", name="افتح ملف الصورة الأصلي")).to_have_attribute("href", original)
                            await page.keyboard.press("Escape")
                            await expect(zoom).to_be_focused()
                            await expect(page).to_have_url(BASE + "#" + fragment)
                        else:
                            await zoom.press("Enter")
                            await expect(page).to_have_url(original)
                            await page.go_back()
                            await expect(page).to_have_url(BASE + "#" + fragment)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px text {scale}% scripts={scripts}: guide examples and direct illustration route")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
