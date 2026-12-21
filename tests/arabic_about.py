"""Arabic visitors can meet the developer and find the English CV without scripts."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 870},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#contact")
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                footer = page.get_by_role("contentinfo")
                await footer.get_by_role("link", name="نبذة عن محمود").press("Enter")
                await expect(page).to_have_url(URL + "#about-ar")
                card = page.get_by_role("region", name="محمود المدلل", exact=True)
                await expect(card).to_be_focused()
                image = card.locator("img")
                await image.scroll_into_view_if_needed()
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=await image.element_handle())
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                picture, identity, story = await card.locator(".about-ar-card").evaluate("""el => [
                    el.querySelector('img'), el.querySelector('.about-ar-identity-copy'),
                    el.querySelector('.about-ar-body')
                ].map(node => node.getBoundingClientRect().toJSON())""")
                if scale == 100:
                    assert picture["left"] >= identity["right"] - 1 and picture["top"] < identity["bottom"], (picture, identity)
                else:
                    assert identity["top"] >= picture["bottom"] - 1, (picture, identity)
                if width < 760:
                    assert story["top"] >= max(identity["bottom"], picture["bottom"]) - 1, (identity, story)
                else:
                    assert story["right"] <= identity["left"] + 1, (identity, story)
                teaching = card.locator(".about-ar-teaching")
                await expect(teaching).to_contain_text("مهمة واحدة من مشروعه")
                outline = teaching.get_by_role("link", name="شوف خطة الورشة بالعربي")
                await expect(outline).to_have_attribute(
                    "href", "https://github.com/MahmoudAlmodalal/Ai_agents/blob/main/README.md")
                await expect(outline).to_have_attribute("target", "_blank")
                await expect(outline).to_have_attribute("rel", "noopener noreferrer")
                await expect(outline).to_have_attribute("hreflang", "ar")
                await outline.scroll_into_view_if_needed()
                await outline.focus()
                await expect(outline).to_be_focused()
                height = (await outline.bounding_box())["height"]
                assert height >= 44, (engine.name, width, scripts, scale, height)
                assert await teaching.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and scale == 100:
                    await card.screenshot(path=output / f"arabic-meet-mahmoud-{width}.png", animations="disabled")
                sample = card.locator(".about-ar-followup")
                outcome = sample.locator(".about-ar-followup-outcomes")
                await expect(outcome).to_be_hidden()
                action = sample.locator("summary")
                assert (await action.bounding_box())["height"] >= 44
                await action.press("Enter")
                await expect(outcome.locator("dt")).to_have_text(["تقرير الحضور", "شرائح التدريب"])
                await expect(outcome.locator("dd")).to_have_text(["مكتمل", "لسه مطلوبة"])
                await expect(sample.locator(".about-ar-followup-note")).to_contain_text("مش محادثة حقيقية")
                assert await sample.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await sample.screenshot(path=output / "arabic-trainer-followup-390.png", animations="disabled")
                await action.press("Enter")
                await expect(outcome).to_be_hidden()
                contact = card.get_by_role("link", name="احكِ لي عن شغلك")
                versions = card.get_by_role("group", name="السيرة الذاتية بالإنجليزي")
                portrait = versions.get_by_role("link", name="نسخة مع صورة", exact=True)
                text_cv = versions.get_by_role("link", name="نسخة نصية بدون صورة", exact=True)
                assert (await contact.bounding_box())["height"] >= 44
                await expect(versions.locator("#about-ar-cv-note")).to_have_text(
                    "كل رابط بيفتح صفحة ويب. من الصفحة بتقدر تطبع أو تحفظ نسخة PDF.")
                for link, context in ((portrait, "بتعرض صورتي مع التعريف."),
                                      (text_cv, "للّي بيفضّل يقرأ السيرة كنص.")):
                    await expect(link).to_have_accessible_description(
                        context + " كل رابط بيفتح صفحة ويب. من الصفحة بتقدر تطبع أو تحفظ نسخة PDF.")
                    assert await link.get_attribute("download") is None
                    assert await link.get_attribute("target") is None
                assert await versions.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width in (390, 1440):
                    await portrait.focus()
                    await versions.screenshot(path=output / f"arabic-about-cv-options-{width}.png", animations="disabled")
                for link, filename, layout in (
                    (portrait, "professional-cv.html", "CV with portrait"),
                    (text_cv, "resume.html", "Text-only CV"),
                ):
                    await expect(link).to_have_attribute("hreflang", "en")
                    assert await link.evaluate("""a => {
                        const b = a.getBoundingClientRect();
                        return b.left >= 0 && b.right <= innerWidth + 1 && b.height >= 44 &&
                            a.scrollWidth <= a.clientWidth + 1;
                    }""")
                    await link.focus()
                    await expect(link).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url((ROOT / filename).as_uri())
                    await page.wait_for_load_state("domcontentloaded")
                    await expect(page.locator("html")).to_have_attribute("lang", "en")
                    await expect(page.locator(".cv-current-view")).to_contain_text(layout)
                    note = page.locator("#cv-print-note")
                    await expect(note).to_be_visible()
                    if scripts:
                        await expect(page.get_by_role("button", name="Print or save as PDF")).to_be_visible()
                        await expect(note).to_have_text("Choose Save as PDF in the print window to keep a copy.")
                    else:
                        await expect(note).to_have_text("Use your browser’s Print menu to print or save a PDF.")
                    await page.go_back()
                    await expect(page).to_have_url(URL + "#about-ar")
                await contact.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                await expect(page.locator("#contact-heading")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: Arabic about, workshop outline, English CV, contact")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
