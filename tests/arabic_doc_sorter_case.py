"""Show an Arabic file-sorting example without opening the demo or using files."""
import asyncio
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
                if width == 320:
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
                await page.goto(AR + "#sample-chooser")
                if width == 320:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                await page.get_by_role("link", name="ترتيب الملفات", exact=True).press("Enter")
                await expect(page).to_have_url(AR + "#example-doc-sorter-ar")
                card = page.get_by_role("article", name="Doc-sorter", exact=True)
                await expect(card).to_be_focused()
                steps = card.locator(".event-journey")
                await expect(steps.locator(".sample-file-name code")).to_have_text(["invoice.pdf", "expenses.xlsx"])
                folders = steps.locator(".file-route-folder")
                await expect(folders.locator("bdi")).to_have_text(["PDF", "XLSX"])
                pairs = await steps.locator("li").evaluate_all("""rows => rows.map(row => [
                    row.querySelector('strong').getBoundingClientRect().toJSON(),
                    row.querySelector('.file-route-folder').getBoundingClientRect().toJSON(),
                ])""")
                for source_box, folder_box in pairs:
                    if width == 320:
                        assert source_box["bottom"] <= folder_box["top"] + 1, (engine.name, pairs)
                    else:
                        assert folder_box["right"] <= source_box["left"] + 1, (engine.name, pairs)
                if engine.name == "chromium" and width == 390:
                    await steps.screenshot(path=output / "arabic-doc-sorter-folder-paths-390.png",
                                           animations="disabled")
                for name in await steps.locator(".sample-file-name code").all():
                    geometry = await name.evaluate("""el => {
                        const range = document.createRange();
                        range.selectNodeContents(el);
                        const boxes = [...range.getClientRects()].filter(b => b.width > 0);
                        return {lines: boxes.length, visible: boxes.every(b => b.left >= -1
                                && b.right <= innerWidth + 1)};
                    }""")
                    assert geometry == {"lines": 1, "visible": True}, (engine.name, width, geometry)
                if engine.name == "chromium" and width == 320:
                    await steps.screenshot(path=output / "arabic-doc-sorter-filenames-320.png",
                                           animations="disabled")
                await expect(steps).to_contain_text("بدون ما ترفع ملفاتك أو تغيّرها")
                preflight = steps.locator(".archive-preflight")
                await expect(preflight).to_contain_text("٣ أسماء ملفات وهمية")
                await expect(preflight).to_contain_text("ملف لازم يضل بمكانه")
                await expect(preflight).to_contain_text("قبل ما تنسخ الملفات")
                await expect(preflight.locator("dt code")).to_have_text(["invoice.pdf", "expenses.xlsx", "template.pdf"])
                await expect(preflight.locator("dd")).to_have_text(['عاين: مجلد PDF', 'عاين: مجلد XLSX', 'خليه برا المجموعة'])
                await expect(preflight.locator("a, button, input")).to_have_count(0)
                assert await preflight.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await preflight.screenshot(path=output / "doc-sorter-preflight-ar-390.png", animations="disabled")
                review = steps.locator(".archive-review-note")
                names = review.locator(".archive-name-example")
                await expect(names).to_have_attribute("dir", "ltr")
                await expect(names.locator("bdi")).to_have_text(["north-may.pdf", "south-may.pdf"])
                assert await names.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(review).to_contain_text("الفرع والشهر")
                await expect(review).to_contain_text("مش كيف نكتشف التكرار")
                assert await review.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await review.screenshot(path=output / "doc-sorter-review-ar-390.png", animations="disabled")
                await expect(card.get_by_role("link", name="افتح صفحة التجربة")).to_have_attribute(
                    "href", "https://mahmoudalmodalal.github.io/docu-sort/")
                await expect(card.get_by_role("link", name="كبّر لقطة التجربة")).to_have_attribute(
                    "href", "images/live/docu-sort.webp")
                if engine.name == "chromium" and not scripts:
                    await card.locator("img").evaluate("image => image.decode()")
                    await card.screenshot(path=output / "arabic-doc-sorter-390.png", animations="disabled")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                panel = card.locator(".sample-scope-choice")
                compare = panel.get_by_role("link", name="شوف مثال الرد من المستندات")
                assert (await compare.bounding_box())["height"] >= 44
                await expect(compare).to_have_accessible_description(
                    "إذا الملفات مرتّبة بس الفريق بضيع وقت وهو بدوّر على إجابات للأسئلة المتكرّرة، شوف خيار الرد من المستندات.")
                if engine.name == "chromium" and width == 390:
                    await panel.screenshot(path=output / "arabic-files-or-document-answers-390.png",
                                           animations="disabled")
                await compare.press("Enter")
                await expect(page).to_have_url(AR + "#example-clientmore-ar")
                support = page.get_by_role("article", name="clientMORE", exact=True)
                await expect(support).to_be_focused()
                reverse = support.get_by_role("link", name="شوف مثال ترتيب الملفات")
                assert (await reverse.bounding_box())["height"] >= 44
                await reverse.press("Enter")
                await expect(page).to_have_url(AR + "#example-doc-sorter-ar")
                await expect(card).to_be_focused()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await card.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN + "#case-doc-sorter")
                # The URL can change before the new page finishes processing
                # its initial fragment. Don't type into the departing document.
                await page.wait_for_load_state("domcontentloaded")
                await expect(page.locator("html")).to_have_attribute("lang", "en")
                english = page.locator("#case-doc-sorter")
                await expect(english.get_by_role("heading", name="Doc-sorter", exact=True)).to_be_in_viewport()
                link = english.get_by_role("link", name="المثال بالعربي")
                await expect(link).to_have_attribute("href", "ar.html#example-doc-sorter-ar")
                await expect(link).to_have_accessible_name("المثال بالعربي")
                await expect(link.locator(".case-language-code")).to_have_text("AR")
                assert await link.evaluate("""a => {
                    const b = a.getBoundingClientRect();
                    return b.left >= 0 && b.right <= innerWidth + 1 && b.height >= 44 &&
                        a.scrollWidth <= a.clientWidth + 1;
                }""")
                if engine.name == "chromium" and width == 390:
                    await english.locator(".project-actions").screenshot(
                        path=output / "doc-sorter-arabic-language-link-390.png", animations="disabled")
                await link.focus()
                await expect(link).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(AR + "#example-doc-sorter-ar")
                await expect(card).to_be_focused()
                if scripts:
                    # The plain link works before the deferred draft script loads.
                    # This path checks the enhanced handoff, so wait for the form.
                    await expect(page.locator("#brief-form")).to_be_visible()
                    await card.get_by_role("link", name="بدي مشروع مشابه").press("Enter")
                    await expect(page).to_have_url(AR + "#contact")
                    await expect(page.locator("#brief-example-title")).to_have_text("Doc-sorter")
                if scripts:
                    await page.goto(AR + "?preview=notes#example-doc-sorter-ar")
                    await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                        {configurable: true, value: {writeText: async (url) => { window.copiedDocCase = url; }}})""")
                    share = card.get_by_role("button", name="انسخ رابط المثال")
                    assert (await share.bounding_box())["height"] >= 44
                    await share.press("Enter")
                    assert await page.evaluate("window.copiedDocCase") == AR + "#example-doc-sorter-ar"
                    await expect(card.get_by_role("status")).to_have_text("تم نسخ رابط المثال.")
                    await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                        {configurable: true, value: {writeText: async () => { throw new Error('denied'); }}})""")
                    await share.press("Enter")
                    field = card.get_by_role("textbox", name="رابط المثال للنسخ")
                    await expect(field).to_be_focused()
                    await expect(field).to_have_value(AR + "#example-doc-sorter-ar")
                    assert await field.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
                    if engine.name == "chromium" and width == 320:
                        await card.locator(".sample-copy").screenshot(
                            path=output / "arabic-doc-sorter-share-320.png", animations="disabled")
                else:
                    await expect(card.get_by_role("button", name="انسخ رابط المثال")).to_have_count(0)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: bilingual file example and share fallback")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
