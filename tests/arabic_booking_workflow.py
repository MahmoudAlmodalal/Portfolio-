"""Show both sides of the sample visit and link only to a local illustration."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri() + "#example-booking-ar"
ILLUSTRATION = (ROOT / "images/illustrations/car-care-queue-ar.svg").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                context = await browser.new_context(viewport={"width": width, "height": 900},
                                                    java_script_enabled=scripts, reduced_motion="reduce")
                await context.route("https://**/*", lambda route: route.abort())
                page = await context.new_page()
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                contribution = page.locator("#example-booking-ar .sample-contribution")
                await expect(contribution).to_contain_text("طوّرت خطوات الحجز للعميل")
                await expect(contribution).to_contain_text("يديروا أكثر من فرع")
                assert await contribution.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await contribution.screenshot(path=output / "arabic-2wash-contribution-390.png",
                                                  animations="disabled")
                story = page.locator(".booking-journey-ar")
                items = story.get_by_role("list", name="نفس الموعد من جهتين").get_by_role("listitem")
                await expect(items.locator("strong")).to_have_text(["العميل", "المركز"])
                await expect(items.nth(0)).to_contain_text("بيحجز الوقت المناسب")
                await expect(items.nth(1)).to_contain_text("قيد الخدمة، وبعدين مكتمل")
                link = story.get_by_role("link", name="شوف رسم الرحلة بالعربي")
                await expect(link).to_have_accessible_description("بيفتح بتبويب جديد. رسم توضيحي، مش لقطة من لوحة حجوزات حيّة.")
                await link.focus()
                await expect(link).to_be_focused()
                assert (await link.bounding_box())["height"] >= 44
                assert await story.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await story.screenshot(path=output / "arabic-booking-two-views-390.png", animations="disabled")
                async with context.expect_page() as next_tab:
                    await link.press("Enter")
                opened = await next_tab.value
                await expect(opened).to_have_url(ILLUSTRATION)
                await expect(opened.locator("svg title")).to_have_text("رحلة الموعد في مركز العناية بالسيارات")
                await expect(opened.locator("svg [data-step]")).to_have_text(["موعد قادم", "قيد الخدمة", "مكتمل"])
                # The SVG uses only system fonts. A standalone SVG document can
                # leave FontFaceSet.ready pending in a script-disabled browser.
                await opened.locator("svg").wait_for(state="visible", timeout=8000)
                diagram = opened.locator("svg")
                geometry = await asyncio.wait_for(diagram.evaluate("""svg => {
                    const frame = svg.getBoundingClientRect();
                    const view = svg.viewBox.baseVal;
                    const labels = Array.from(svg.querySelectorAll('text'), el => {
                        const b = el.getBBox();
                        return [b.x, b.y, b.x + b.width, b.y + b.height];
                    });
                    return {frame: [frame.width, frame.height], view: [view.width, view.height], labels};
                }"""), timeout=10)
                assert geometry["frame"][0] <= width + 1, (engine.name, width, geometry)
                view_w, view_h = geometry["view"]
                assert all(27 <= x1 < x2 <= view_w - 27 and 26 <= y1 < y2 <= view_h - 26
                           for x1, y1, x2, y2 in geometry["labels"]), (engine.name, width, geometry)
                if engine.name == "chromium" and width == 390:
                    await opened.screenshot(path=output / "arabic-booking-queue-diagram-390.png",
                                            animations="disabled", timeout=10000)
                await expect(page).to_have_url(URL)
                await opened.close()
                status_link = story.get_by_role("link", name="شوف مثال حالات الحجز")
                assert (await status_link.bounding_box())["height"] >= 44
                await status_link.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#booking-status-ar-question")
                summary = page.locator("#booking-status-ar-question")
                await expect(summary).to_be_in_viewport()
                await summary.press("Enter")
                await expect(page.locator("#booking-status-ar .booking-last-spot")).to_be_visible()
                await context.close()
                print(f"{engine.name} {width}px text={scale}%: Arabic roles and local illustration, no live booking", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
