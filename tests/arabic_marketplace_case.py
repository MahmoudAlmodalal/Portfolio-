"""Souqi's saved browsing example is available in Arabic without live commerce."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
AR = (ROOT / "ar.html").as_uri()
EN = (ROOT / "index.html").as_uri()
SOUQI_EN = (ROOT / "souqi-en.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                page.set_default_timeout(10_000)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR + "#sample-chooser")
                shortcut = page.locator("#sample-chooser").get_by_role(
                    "link", name="سوق لعدّة بائعين", exact=True)
                await shortcut.press("Enter")
                await expect(page).to_have_url(AR + "#example-souqi-ar")
                card = page.get_by_role("article", name="سوقي", exact=True)
                await expect(card).to_be_focused()
                await expect(card.locator(".event-journey")).to_contain_text("مش طلب مكتمل ولا عملية دفع")
                decision = card.locator(".marketplace-owner-note")
                await expect(decision).to_be_visible()
                await expect(decision).to_contain_text("البائع نفسه أو حدا من فريقك")
                assert await decision.evaluate("el => el.scrollWidth <= el.clientWidth")
                image = card.locator("img")
                await image.scroll_into_view_if_needed()
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                             arg=await image.element_handle(), timeout=10_000)
                await expect(image).to_have_css("object-fit", "contain")
                await expect(card.get_by_role("link", name="كبّر لقطة سوقي")).to_have_attribute(
                    "href", "images/live/souqi-market.webp")
                if width == 1440:
                    columns = await card.evaluate("""el => {
                        const a = el.querySelector('figure').getBoundingClientRect();
                        const b = el.querySelector('.sample-copy').getBoundingClientRect();
                        return [a.top, b.top, a.left, b.right];
                    }""")
                    assert abs(columns[0] - columns[1]) < 1 and columns[2] >= columns[3] - 1, columns
                if engine.name == "chromium" and not scripts:
                    target = card.locator("figure") if width == 390 else card
                    await target.screenshot(path=output / f"arabic-souqi-case-{width}.png", animations="disabled")
                    if width == 390:
                        await card.locator(".sample-copy").screenshot(path=output / "arabic-souqi-story-390.png",
                                                                    animations="disabled")
                catalogue = card.get_by_role("link", name="شوف مثال كتالوج بالإنجليزي")
                await expect(catalogue).to_have_accessible_description(
                    "إذا بدّك تعرض المنتجات بدون ما تدير حسابات لبائعين، ممكن تبدأ بكتالوج أبسط.")
                await expect(catalogue).to_have_attribute("hreflang", "en")
                for shortcut in (catalogue, card.locator(".event-journey > .commerce-check-jump")):
                    await expect(shortcut).to_have_css("min-height", "46px")
                    bounds = await shortcut.bounding_box()
                    assert bounds and bounds["height"] >= 44, (engine.name, width, bounds)
                    assert bounds["x"] >= -1 and bounds["x"] + bounds["width"] <= width + 1, bounds
                if engine.name == "chromium" and width == 390 and not scripts:
                    await catalogue.screenshot(path=output / "arabic-souqi-catalogue-shortcut-390.png",
                                              animations="disabled")
                await catalogue.press("Enter")
                await expect(page).to_have_url(EN + "#case-phone-sales")
                await expect(page.locator("#case-phone-sales").get_by_role("heading", name="Phone Sales")).to_be_in_viewport()
                await page.go_back()
                await expect(page).to_have_url(AR + "#example-souqi-ar")
                english = card.get_by_role("link", name="التفاصيل بالإنجليزي", exact=True)
                await expect(english).to_have_attribute("hreflang", "en")
                await expect(english).to_have_accessible_description("سوقي")
                await expect(english.locator(".sample-language-code")).to_be_visible()
                if engine.name == "chromium" and width == 390 and not scripts:
                    await card.locator(".sample-actions").screenshot(
                        path=output / "arabic-case-english-destination-390.png", animations="disabled")
                await english.press("Enter")
                await expect(page).to_have_url(SOUQI_EN)
                await expect(page.get_by_role("heading", name="Souqi — Marketplace", level=1)).to_be_in_viewport()
                await expect(page.locator("figcaption")).to_contain_text("not a completed order or payment")
                await expect(page.locator("main")).to_contain_text("that seller or someone on your team")
                await expect(page.get_by_role("link", name="See the full portfolio case")).to_have_attribute(
                    "href", "index.html#case-souqi-marketplace")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                arabic_link = page.get_by_role("link", name="المثال بالعربي")
                await expect(arabic_link).to_have_attribute("href", "ar.html#example-souqi-ar")
                await page.keyboard.press("Tab")
                await expect(arabic_link).to_be_focused()
                await expect(arabic_link).to_be_in_viewport(ratio=0.9)
                if engine.name == "webkit" and width == 390 and not scripts:
                    await page.screenshot(path=output / "souqi-english-reading-webkit-390.png",
                                          animations="disabled", timeout=8000)
                await arabic_link.press("Enter")
                await expect(page).to_have_url(AR + "#example-souqi-ar")
                enquiry = card.get_by_role("link", name="بدي مشروع مشابه")
                await expect(enquiry).to_have_attribute("href", "#contact")
                await expect(enquiry).to_have_accessible_description(
                    "بينقلك على قسم التواصل. ما بتنرسل رسالة لحالها.")
                await expect(enquiry).to_have_css("background-color", "rgb(38, 27, 22)")
                await expect(enquiry).to_have_css("color", "rgb(251, 248, 241)")
                await enquiry.focus()
                await expect(enquiry).to_be_focused()
                box = await enquiry.bounding_box()
                await expect(enquiry).to_have_css("min-height", "44px")
                # Layout coordinates can differ by a tiny fraction of a CSS pixel.
                assert box and box["height"] >= 44 - 0.01, box
                assert 0 <= box["x"] <= width - box["width"] + 1, box
                if engine.name == "chromium" and width == 390:
                    await card.locator(".sample-actions").screenshot(
                        path=output / "arabic-souqi-enquiry-button-390.png", animations="disabled")
                await enquiry.press("Enter")
                await expect(page).to_have_url(AR + "#contact")
                if scripts:
                    await expect(page.locator("#brief-example-title")).to_have_text("سوقي")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: Arabic marketplace, no checkout claim, language and enquiry")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
