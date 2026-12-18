"""Every Arabic example can go straight back to the example chooser."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()
CARDS = ("example-booking-ar", "example-edutracker-ar", "example-clientmore-ar", "example-andalusia-ar", "example-souqi-ar", "example-doc-sorter-ar")


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale, columns in ((320, 100, 2), (390, 100, 2), (1440, 100, 6), (320, 200, 1)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                chooser = page.get_by_role("navigation", name="أمثلة حسب احتياجك")
                for name in CARDS:
                    start = URL + "#" + name
                    await page.goto(start)
                    if scale == 200:
                        await page.locator("html").evaluate(
                            "el => el.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    card = page.locator("#" + name)
                    if width <= 420:
                        actions = card.locator(".sample-actions")
                        buttons = await actions.get_by_role("link").evaluate_all("""links => links.map(link => {
                            const {x, y, width, height} = link.getBoundingClientRect();
                            return {x, y, width, height, fits: link.scrollWidth <= link.clientWidth + 1};
                        })""")
                        assert len(buttons) in (2, 3), (name, buttons)
                        same_row = [box for box in buttons if abs(box["y"] - buttons[0]["y"]) < 1]
                        assert len(same_row) == (2 if width == 390 else 1), (engine.name, name, width, scale, buttons)
                        assert max(box["width"] for box in buttons) - min(box["width"] for box in buttons) < 1
                        assert all(box["height"] >= 43.99 and box["x"] >= 0 and
                                   box["x"] + box["width"] <= width + 1 and box["fits"]
                                   for box in buttons), (engine.name, name, width, scale, buttons)
                        if engine.name == "chromium" and name == "example-booking-ar" and (width, scale) in ((390, 100), (320, 200)):
                            await actions.screenshot(
                                path=output / f"arabic-case-actions-grid-{width}-text{scale}.png", animations="disabled")
                    switch = card.get_by_role("link", name="اختَر مثال ثاني", exact=True)
                    await switch.focus()
                    await expect(switch).to_be_focused()
                    target = await switch.evaluate("""link => {
                        const {height, left, right} = link.getBoundingClientRect();
                        return {height, left, right};
                    }""")
                    assert target["height"] >= 44 and target["left"] >= 0 and target["right"] <= width + 1, (
                        engine.name, name, width, scale, target)
                    capture = width == 390 and engine.name == "chromium" and name == "example-andalusia-ar"
                    if capture:
                        await card.locator(".sample-copy").screenshot(
                            path=output / "arabic-choose-another-390.png", animations="disabled")
                    await switch.press("Enter")
                    await expect(page).to_have_url(URL + "#sample-chooser")
                    await expect(chooser).to_be_focused()
                    await expect(chooser).to_be_in_viewport()
                    controls = await chooser.get_by_role("link").evaluate_all("""links => links.map(link => {
                        const {x, y, width, height} = link.getBoundingClientRect();
                        return {x, y, width, height, fits: link.scrollWidth <= link.clientWidth};
                    })""")
                    assert len(controls) == 6, controls
                    icons = chooser.locator("svg.sample-choice-icon[aria-hidden='true']")
                    await expect(icons).to_have_count(6)
                    assert await icons.evaluate_all("""icons => icons.every(icon => {
                        const a = icon.closest('a');
                        const symbol = icon.getBoundingClientRect();
                        const label = a.querySelector('.sample-choice-copy').getBoundingClientRect();
                        const arrow = a.querySelector('.sample-choice-arrow').getBoundingClientRect();
                        return symbol.width >= 16 && symbol.height >= 16 &&
                            symbol.left >= label.right - 1 && label.left >= arrow.right - 1;
                    })"""), (engine.name, width, scale)
                    attendance = chooser.get_by_role("link", name="حضور الطلاب", exact=True)
                    await expect(attendance).to_have_attribute("href", "#example-edutracker-ar")
                    descriptions = ("2Wash", "EduTracker", "clientMORE", "أندلسيا", "سوقي", "Doc-sorter")
                    for option, description in zip(await chooser.get_by_role("link").all(), descriptions):
                        await expect(option).to_have_accessible_description(description)
                    first_row = [box for box in controls if abs(box["y"] - controls[0]["y"]) < 1]
                    assert len(first_row) == columns, (engine.name, width, scale, controls)
                    assert all(a["x"] > b["x"] for a, b in zip(first_row, first_row[1:])), first_row
                    assert all(box["height"] >= 44 and box["x"] >= 0 and
                               box["x"] + box["width"] <= width + 1 and box["fits"]
                               for box in controls), controls
                    assert max(box["width"] for box in controls) - min(box["width"] for box in controls) <= 1
                    if capture:
                        await page.screenshot(path=output / "arabic-chooser-destination-390.png", animations="disabled")
                        await chooser.screenshot(path=output / "arabic-example-choices-grid-390.png", animations="disabled")
                    if engine.name == "chromium" and width == 320 and scale == 200 and name == "example-booking-ar":
                        await chooser.screenshot(path=output / "arabic-example-choices-grid-320-text200.png",
                                                 animations="disabled")
                    await page.keyboard.press("Tab")
                    await expect(chooser.get_by_role("link", name="حجز خدمات")).to_be_focused()
                    await page.go_back()
                    await expect(page).to_have_url(start)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.goto(URL + "#samples")
                if scale == 200:
                    await page.locator("html").evaluate(
                        "el => el.style.setProperty('font-size', '200%', 'important')")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                extras = page.get_by_role("navigation", name="أمثلة قصيرة بالعربي")
                await expect(extras.get_by_role("link")).to_have_count(3)
                for name, phrase in (
                    ("متابعة حفظ الطلاب", "ملاحظة قصيرة للحصّة الجاية"),
                    ("البحث عن بيت", "شو يظهر لو ما في عروض بالحي؟"),
                    ("استعارة الكتب", "نسخة على الرف ونسخة مُعارة"),
                ):
                    await expect(extras.get_by_role("link", name=name, exact=True)).to_have_accessible_description(phrase)
                boxes = await extras.get_by_role("link").evaluate_all(
                    "els => els.map(el => el.getBoundingClientRect().toJSON())")
                if width == 390:
                    assert abs(boxes[0]["top"] - boxes[1]["top"]) < 1
                    assert boxes[2]["width"] > boxes[0]["width"] + boxes[1]["width"], boxes
                elif width == 1440:
                    assert max(box["top"] for box in boxes) - min(box["top"] for box in boxes) < 1
                elif scale == 200:
                    assert all(a["bottom"] <= b["top"] for a, b in zip(boxes, boxes[1:])), boxes
                if engine.name == "chromium" and width == 390:
                    await extras.screenshot(path=output / "arabic-short-examples-390.png", animations="disabled")
                for name, target in (
                    ("متابعة حفظ الطلاب", "#example-noor-ar"),
                    ("البحث عن بيت", "#example-property-ar"),
                    ("استعارة الكتب", "#example-library-ar"),
                ):
                    link = extras.get_by_role("link", name=name, exact=True)
                    await expect(link).to_have_attribute("href", target)
                    await link.scroll_into_view_if_needed()
                    box = await link.evaluate("el => el.getBoundingClientRect().toJSON()")
                    assert box["height"] >= 44 and box["left"] >= 0 and box["right"] <= width + 1, box
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + target)
                    card = page.locator(target)
                    await expect(card.get_by_role("heading")).to_be_in_viewport()
                    back = card.get_by_role("link", name="ارجع للأمثلة القصيرة", exact=True)
                    await expect(back).to_have_attribute("href", "#short-examples-ar")
                    await back.scroll_into_view_if_needed()
                    assert await back.evaluate("el => el.getBoundingClientRect().height >= 44")
                    if engine.name == "chromium" and width == 390 and target == "#example-library-ar":
                        await back.screenshot(path=output / "arabic-short-examples-return-390.png", animations="disabled")
                    await back.press("Enter")
                    await expect(page).to_have_url(URL + "#short-examples-ar")
                    await expect(extras).to_be_focused()
                    await expect(extras.get_by_role("heading")).to_be_in_viewport()
                    await page.go_back()
                    await expect(page).to_have_url(URL + target)
                    await page.go_back()
                    await expect(page).to_have_url(URL + "#samples")
                await page.close()
                print(f"{engine.name} {width}px at {scale}%: {columns} columns, 6 return links, focus and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
