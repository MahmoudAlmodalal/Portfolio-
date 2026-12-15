"""Souqi's saved browsing example is available in Arabic without live commerce."""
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
            for width, scripts in ((390, False), (390, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                page.set_default_timeout(10_000)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(AR + "#sample-chooser")
                await page.get_by_role("link", name="سوق لعدّة بائعين").press("Enter")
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
                target = await catalogue.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, target)
                await catalogue.press("Enter")
                await expect(page).to_have_url(EN + "#case-phone-sales")
                await expect(page.locator("#case-phone-sales").get_by_role("heading", name="Phone Sales")).to_be_in_viewport()
                await page.go_back()
                await expect(page).to_have_url(AR + "#example-souqi-ar")
                await card.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
                await expect(page).to_have_url(EN + "#title-case-souqi-marketplace")
                english_case = page.locator("#case-souqi-marketplace")
                await expect(english_case).to_have_css("content-visibility", "visible")
                heading = english_case.get_by_role("heading", name="Souqi — Marketplace")
                try:
                    await expect(heading).to_be_in_viewport()
                except AssertionError:
                    print(engine.name, width, scripts, await heading.evaluate("""el => ({
                        headingTop: el.getBoundingClientRect().top,
                        scrollY, innerHeight, hash: location.hash,
                        focusedId: document.activeElement?.id
                    })"""), flush=True)
                    await page.screenshot(path=output / "souqi-heading-failure.png", animations="disabled", timeout=8000)
                    raise
                if engine.name == "webkit" and width == 390 and not scripts:
                    await page.screenshot(path=output / "souqi-english-heading-webkit-390.png",
                                          animations="disabled", timeout=8000)
                arabic_link = english_case.get_by_role("link", name="المثال بالعربي")
                await expect(arabic_link).to_have_attribute("href", "ar.html#example-souqi-ar")
                # Use the same tab sequence as a reader. A scripted scroll
                # before focus can fight WebKit's native fragment placement.
                tabbed = []
                for _ in range(7):
                    await page.keyboard.press("Tab")
                    active = page.locator(":focus")
                    assert await active.evaluate("el => el.closest('#case-souqi-marketplace') !== null"), tabbed
                    tabbed.append(await active.inner_text())
                    if await arabic_link.evaluate("el => el === document.activeElement"):
                        break
                await expect(arabic_link).to_be_focused()
                await expect(arabic_link).to_be_in_viewport(ratio=0.9)
                if engine.name == "webkit" and width == 390 and scripts:
                    await page.screenshot(path=output / "souqi-arabic-keyboard-return-webkit-390.png",
                                          animations="disabled")
                # Target the link for the keypress so capturing evidence
                # does not make page-level focus timing part of activation.
                await arabic_link.press("Enter")
                await expect(page).to_have_url(AR + "#example-souqi-ar")
                await card.get_by_role("link", name="بدي مشروع مشابه").press("Enter")
                await expect(page).to_have_url(AR + "#contact")
                if scripts:
                    await expect(page.locator("#brief-example-title")).to_have_text("سوقي")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: Arabic marketplace, no checkout claim, language and enquiry")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
