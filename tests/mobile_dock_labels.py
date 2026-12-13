"""Check comfortable labels and native phone navigation with or without JavaScript."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            cases = [(320, True, 100), (320, True, 200), (390, False, 100), (390, True, 100)]
            if engine.name == "webkit":
                cases.extend([(320, True, 200)] * 6)
            for attempt, (width, scripts, scale) in enumerate(cases, start=1):
                page = await browser.new_page(viewport={"width": width, "height": 750}, java_script_enabled=scripts,
                                              reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#hero")
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                dock = page.get_by_role("navigation", name="Mobile bottom navigation")
                links = dock.get_by_role("link")
                await expect(links).to_have_count(6)
                await expect(dock.locator(".dock-label")).to_have_text(
                    ["Work", "Services", "Process", "About", "Contact", "Top"]
                )
                for item in await links.all():
                    assert await item.evaluate("""a => {
                        const link = a.getBoundingClientRect();
                        const label = a.querySelector('.dock-label');
                        const box = label.getBoundingClientRect();
                        const font = getComputedStyle(label);
                        return link.width >= 44 && link.height >= 44 &&
                            box.left >= link.left && box.right <= link.right &&
                            parseFloat(font.fontSize) >= 11 && font.textTransform === 'none';
                    }""")
                process = dock.get_by_role("link", name="How I work")
                await process.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#process")
                heading_in_view = """() => {
                    const title = document.querySelector('#process-title');
                    const box = title.getBoundingClientRect();
                    const x = (box.left + box.right) * .5;
                    const y = box.top + Math.min(14, box.height * .5);
                    return box.width > 0 && box.height > 0 &&
                        x >= 0 && x < innerWidth && y >= 0 && y < innerHeight &&
                        title.contains(document.elementFromPoint(x, y));
                }"""
                try:
                    await page.wait_for_function(heading_in_view, timeout=4000)
                    if engine.name == "webkit" and scale == 200:
                        # Wait out the delayed mobile layout checks and verify
                        # that the heading stays in view, not just one frame.
                        await page.wait_for_timeout(2850)
                        assert await page.evaluate(heading_in_view)
                except Exception:
                    print({"heading": await page.locator("#process-title").bounding_box(),
                           "section": await page.locator("#process").bounding_box(),
                           "scrollY": await page.evaluate("scrollY"),
                           "width": width, "scale": scale, "browser": engine.name})
                    await page.screenshot(path=output / f"dock-destination-{engine.name}-{scale}.png")
                    raise
                if scripts:
                    await expect(process).to_have_attribute("aria-current", "location")
                    await expect(process.locator(".dock-label")).to_have_css("text-decoration-line", "underline")
                if engine.name == "webkit" and scale == 200:
                    await page.evaluate("""() => {
                        window.qaTopEvents = [];
                        const record = (kind, element, extra = {}) => qaTopEvents.push({
                            kind, element, y: window.scrollY, hash: location.hash, ...extra
                        });
                        document.addEventListener('click', e => {
                            const link = e.target.closest('#mobile-back-to-top');
                            if (link) queueMicrotask(() => record('click', link.id, {
                                button: e.button, detail: e.detail, prevented: e.defaultPrevented
                            }));
                        }, true);
                        document.addEventListener('focusin', e => record('focus', e.target.id));
                        window.addEventListener('hashchange', () => record('hash', 'window'));
                        const scroll = Element.prototype.scrollIntoView;
                        Element.prototype.scrollIntoView = function(...args) {
                            record('scrollIntoView', this.id, { mode: args[0]?.behavior });
                            return scroll.apply(this, args);
                        };
                    }""")
                top_link = dock.get_by_role("link", name="Back to top")
                point_activation = engine.name == "webkit" and attempt > 8
                if point_activation:
                    await top_link.click()
                else:
                    await top_link.focus()
                    await expect(top_link).to_be_focused()
                    await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#hero-title")
                try:
                    await page.wait_for_function("""() => {
                        const heading = document.querySelector('#hero-title');
                        const box = heading.getBoundingClientRect();
                        const y = Math.max(box.top + 8, document.querySelector('#site-nav').getBoundingClientRect().bottom + 4);
                        return window.scrollY < 300 && y < Math.min(box.bottom, innerHeight) &&
                            heading.contains(document.elementFromPoint((box.left + box.right) / 2, y));
                    }""", timeout=4000)
                except Exception:
                    print({"topHeading": await page.locator("#hero-title").bounding_box(),
                           "scrollY": await page.evaluate("scrollY"),
                           "width": width, "scale": scale, "browser": engine.name,
                           "trace": await page.evaluate("window.qaTopEvents || []")}, flush=True)
                    await page.screenshot(path=output / f"dock-top-failure-{engine.name}-{scale}.png")
                    raise
                if engine.name == "webkit" and scale == 200:
                    trace = await page.evaluate("window.qaTopEvents")
                    clicks = [event for event in trace if event["kind"] == "click"]
                    scrolls = [event for event in trace if event["kind"] == "scrollIntoView"]
                    assert len(clicks) == 1 and clicks[0]["prevented"], trace
                    assert any(event["element"] == "hero" for event in scrolls), trace
                    if attempt == 2:
                        await page.screenshot(path=output / "phone-top-320-webkit-enlarged.png")
                # Collect screenshots after the interaction checks. Capturing a
                # viewport in WebKit can itself alter a subsequent scroll.
                if (engine.name == "webkit" and scale == 200 and attempt == 2) or (
                    engine.name == "chromium" and scripts and scale == 100
                ):
                    await process.focus()
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(URL + "#process")
                    await page.wait_for_function(heading_in_view, timeout=4000)
                    if engine.name == "webkit":
                        await page.wait_for_timeout(2850)
                        assert await page.evaluate(heading_in_view)
                        await page.screenshot(path=output / "phone-process-320-webkit-enlarged.png")
                    else:
                        await dock.screenshot(path=output / f"mobile-navigation-labels-{width}.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}% trial {attempt}: six labels, route, and return", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
