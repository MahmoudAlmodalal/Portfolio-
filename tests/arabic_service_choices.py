"""The Arabic introduction connects each practical problem to a real example."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CHOICES = (
    ("بدي موقع تعريفي لشركتي", "بحدّث مواعيد الفعاليات بالعربي والإنجليزي", "#example-andalusia-ar", "أندلسيا"),
    ("الحجز كله بالمكالمات", "بختار الخدمة والموعد", "#example-booking-ar", "2Wash"),
    ("الحضور موزّع على دفاتر", "حتى لو النت فصل", "#example-edutracker-ar", "EduTracker"),
    ("نفس أسئلة الزبائن كل يوم", "سياسة المحل", "#example-clientmore-ar", "clientMORE"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=js, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for title, desc, fragment, name in CHOICES:
                    await page.goto(URL + "#services-ar")
                    if scale == 200:
                        await page.add_style_tag(content="html {font-size: 200% !important}")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    outline = page.get_by_role("complementary", name="نبدأ بمشكلة واضحة")
                    await expect(outline.locator(".outline-links li").first.get_by_role("link")).to_have_accessible_name(CHOICES[0][0])
                    icons = outline.locator(".outline-choice-icon")
                    await expect(icons).to_have_count(6)
                    assert await icons.evaluate_all("""nodes =>
                        new Set(nodes.map(n => n.querySelector('path').getAttribute('d'))).size === 6
                        && nodes.every(n => n.getAttribute('aria-hidden') === 'true'
                            && n.getAttribute('focusable') === 'false' &&
                            n.getBoundingClientRect().width >= 27
                            && getComputedStyle(n).borderTopStyle === 'solid')""")
                    link = outline.get_by_role("link", name=title, exact=True)
                    await expect(link).to_have_accessible_description(re.compile(desc))
                    assert await link.evaluate("""el => {
                        const icon = el.querySelector('svg').getBoundingClientRect();
                        const label = el.querySelector('strong').getBoundingClientRect();
                        const arrow = el.querySelector('.outline-arrow').getBoundingClientRect();
                        return arrow.right <= label.left && label.right <= icon.left;
                    }""")
                    await expect(link).to_have_attribute("href", fragment)
                    await link.focus()
                    await expect(link).to_be_focused()
                    assert await link.evaluate("""el => {
                        const r = el.getBoundingClientRect();
                        return r.left >= 0 && r.right <= innerWidth + 1 && r.height >= 60 &&
                            el.scrollWidth <= el.clientWidth + 1;
                    }"""), (engine.name, width, scale)
                    if engine.name == "chromium" and width == 390 and name == "أندلسيا":
                        await page.emulate_media(forced_colors="active")
                        await expect(link.locator(".outline-choice-icon")).to_have_css("border-top-style", "solid")
                        await outline.screenshot(path=output / "arabic-service-icons-forced-390.png", animations="disabled")
                        await page.emulate_media(forced_colors="none")
                        await outline.screenshot(path=output / "arabic-service-choices-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + fragment)
                    await expect(page.get_by_role("article", name=name, exact=True)).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.goto(URL + "#services-ar")
                if scale == 200:
                    await page.add_style_tag(content="html {font-size: 200% !important}")
                footer = page.locator(".services-followup")
                cta = footer.get_by_role("link", name="شوف باقي أمثلة الشغل", exact=True)
                await expect(cta).to_have_attribute("href", "#samples")
                for route in (cta, footer.get_by_role("link", name="Services in English", exact=True)):
                    box = await route.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1
                    assert box["x"] + box["width"] <= width + 1
                await cta.press("Enter")
                await expect(page).to_have_url(URL + "#samples")
                await expect(page.locator("#samples-heading")).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={js} text={scale}%: all Arabic service choices", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
