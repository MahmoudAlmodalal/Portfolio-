"""Clients can switch languages without hunting for services again."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#skills"
EN_HEADING = (ROOT / "index.html").as_uri() + "#services-title"
AR = (ROOT / "ar.html").as_uri() + "#services-ar"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(EN)
                english = page.locator("#skills")
                switch = english.get_by_role("link", name="الخدمات بالعربي", exact=True)
                await expect(switch).to_have_attribute("hreflang", "ar")
                await switch.focus()
                await expect(switch).to_be_focused()
                assert (await switch.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390 and not scripts:
                    await english.locator(".section-heading").screenshot(
                        path=output / "services-language-en-390.png", animations="disabled"
                    )
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(AR)
                outline = page.get_by_role("complementary", name="نبدأ بمشكلة واضحة")
                await expect(outline.get_by_role("heading")).to_be_in_viewport()
                await expect(outline).to_be_focused()
                back = outline.get_by_role("link", name="Services in English", exact=True)
                await expect(back).to_have_attribute("hreflang", "en")
                assert (await back.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390 and not scripts:
                    await outline.screenshot(path=output / "services-language-ar-390.png", animations="disabled")
                await expect(back).to_have_attribute("href", "index.html#services-title")
                await back.focus()
                await expect(back).to_be_focused()
                await back.press("Enter")
                await expect(page).to_have_url(EN_HEADING)
                heading = english.get_by_role("heading", level=2)
                try:
                    await expect(heading).to_be_in_viewport()
                    await expect(heading).to_be_focused()
                except AssertionError:
                    print(await heading.evaluate("""el => {
                        const r = el.getBoundingClientRect();
                        return {top:r.top,bottom:r.bottom,height:innerHeight,y:scrollY,
                            active:document.activeElement?.id,ready:document.readyState};
                    }"""), engine.name, width, scripts, flush=True)
                    raise
                if engine.name == "firefox" and width == 390 and scripts:
                    await page.screenshot(path=output / "services-language-return-firefox-390.png", animations="disabled")
                await page.go_back()
                await expect(page).to_have_url(AR)
                for url, label, wording, code, heading_id in (
                    (AR, "احكِ لي عن المهمة", "مش مطلوب تختار الأداة من البداية", "ar", "contact-heading"),
                    (EN, "Describe the task", "You don’t need to choose a tool first", "en", "contact-start-en"),
                ):
                    await page.goto(url)
                    fit = page.locator(".service-fit-note")
                    await expect(fit).to_contain_text(wording)
                    scope = fit.locator(".service-website-scope")
                    await expect(scope).to_be_visible()
                    trigger = scope.locator("summary")
                    await expect(scope.locator("ol")).to_be_hidden()
                    assert (await trigger.bounding_box())["height"] >= 44
                    await trigger.press("Enter")
                    await expect(scope.locator("ol")).to_be_visible()
                    await expect(trigger).to_be_focused()
                    await expect(trigger).to_have_css("outline-style", "solid")
                    geometry = await trigger.evaluate("""el => {
                        const r = el.getBoundingClientRect();
                        const before = el.parentElement.previousElementSibling.getBoundingClientRect();
                        const after = el.parentElement.querySelector('ol').getBoundingClientRect();
                        const style = getComputedStyle(el);
                        const ringWidth = parseFloat(style.outlineWidth);
                        const offset = parseFloat(style.outlineOffset);
                        const outward = Math.max(0, ringWidth + offset);
                        return {ringWidth, offset, before: r.top - outward - before.bottom,
                                after: after.top - r.bottom - outward};
                    }""")
                    assert (geometry["ringWidth"] >= 3 and geometry["offset"] < 0 and
                            geometry["before"] >= 3 and geometry["after"] >= 3), (
                                engine.name, width, scripts, code, geometry)
                    steps = scope.locator("li")
                    await expect(steps).to_have_count(3)
                    expected = (("الصفحات المطلوبة", "يطلب عرض سعر", "موقع جاهز للنشر")
                                if code == "ar" else ("List the pages", "request a quote", "website ready to publish"))
                    for step, phrase in zip(await steps.all(), expected):
                        await expect(step).to_contain_text(phrase)
                    options = scope.locator(".website-delivery-options")
                    await expect(options.locator("dt")).to_have_text(
                        ["ملفات التصميم", "موقع مبرمج"] if code == "ar"
                        else ["Design files", "Built website"])
                    await expect(options.locator("dd").first).to_contain_text(
                        "لسه بدها برمجة" if code == "ar" else "A separate build is still needed")
                    await expect(options.locator("dd").last).to_contain_text(
                        "مين بنشر الموقع ومين بتابعه" if code == "ar" else "who puts the site online")
                    assert await options.evaluate("""el => [el, ...el.querySelectorAll('div, dd, dt')].every(
                        node => node.scrollWidth <= node.clientWidth + 1)""")
                    await expect(scope.locator("a,button,input")).to_have_count(0)
                    link = fit.get_by_role("link", name=label, exact=True)
                    box = await link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
                    assert await fit.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390 and not scripts:
                        await fit.screenshot(path=output / f"services-fit-{code}-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(url.split("#")[0] + "#" + heading_id)
                    landing = page.locator(f"#{heading_id}:target")
                    await expect(landing).to_be_in_viewport()
                    await expect(landing).to_be_focused()
                    await expect(landing).to_have_css("outline-style", "solid")
                    await expect(landing).to_have_css("outline-offset", "-2px")
                    contrast, gap, room = await landing.evaluate(r"""el => {
                        const luminance = value => value.match(/[\d.]+/g).slice(0, 3)
                            .map(v => Number(v) / 255)
                            .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
                            .reduce((total, value, i) => total + value * [.2126, .7152, .0722][i], 0);
                        const style = getComputedStyle(el);
                        const a = luminance(style.outlineColor);
                        const b = luminance(getComputedStyle(el.closest("#contact")).backgroundColor);
                        const ringTop = el.getBoundingClientRect().top - parseFloat(style.outlineOffset)
                            - parseFloat(style.outlineWidth);
                        return [(Math.max(a, b) + .05) / (Math.min(a, b) + .05),
                                ringTop - el.previousElementSibling.getBoundingClientRect().bottom,
                                parseFloat(style.paddingTop)];
                    }""")
                    assert contrast >= 3 and gap >= 3 and room >= 4, (
                        engine.name, width, code, contrast, gap, room)
                    assert len(page.context.pages) == 1
                    if engine.name == "chromium" and width == 390 and not scripts:
                        await page.screenshot(path=output / f"services-contact-landing-{code}-390.png",
                                              animations="disabled")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: both service links reach the corresponding section")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
