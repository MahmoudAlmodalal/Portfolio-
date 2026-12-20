"""The gallery shortcuts offer two distinct paths for people selling products."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
CASES = (
    ("Product catalogue Phone Sales", "case-phone-sales", r"^Phone Sales"),
    ("Multi-seller marketplace Souqi", "case-souqi-marketplace", r"^Souqi"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                start = HOME + ("?work=ai&find=clientMORE" if scripts else "") + "#projects"
                for name, slug, heading in CASES:
                    await page.goto(start)
                    if scale == 200:
                        await page.add_style_tag(content="html { font-size: 200% !important; }")
                    panel = page.get_by_text("Jump to an example", exact=True)
                    shortcuts = page.get_by_role("navigation", name="Start by project need")
                    if width < 600 and name == CASES[0][0]:
                        await panel.focus()
                        if await shortcuts.is_visible():
                            await panel.press("Enter")
                        await expect(panel).to_be_focused()
                        await expect(shortcuts).to_be_hidden()
                        closed_arrow = panel.locator(".case-index-chevron-closed")
                        open_arrow = panel.locator(".case-index-chevron-open")
                        await expect(closed_arrow).to_be_visible()
                        await expect(open_arrow).to_be_hidden()
                        height = await panel.evaluate("el => el.getBoundingClientRect().height")
                        assert height >= 44, (engine.name, width, height)
                        if engine.name == "chromium":
                            await panel.screenshot(path=output / f"gallery-chooser-closed-{width}.png",
                                                   animations="disabled")
                        await panel.press("Enter")
                        await expect(shortcuts).to_be_visible()
                        await expect(panel).to_be_focused()
                        await expect(open_arrow).to_be_visible()
                        await expect(closed_arrow).to_be_hidden()
                        assert await panel.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                        if engine.name == "chromium":
                            await panel.locator("xpath=..").screenshot(
                                path=output / f"gallery-chooser-open-{width}.png", animations="disabled")
                    if not await shortcuts.is_visible():
                        await panel.press("Enter")
                    links = shortcuts.get_by_role("link")
                    await expect(links).to_have_count(6)
                    icons = shortcuts.locator("svg.case-index-icon[aria-hidden='true']")
                    await expect(icons).to_have_count(6)
                    assert await icons.evaluate_all("""icons => icons.every(icon => {
                        const a = icon.closest('a');
                        const symbol = icon.getBoundingClientRect();
                        const label = a.querySelector('.case-index-copy').getBoundingClientRect();
                        const arrow = a.querySelector('span[aria-hidden]').getBoundingClientRect();
                        return symbol.width >= 16 && symbol.height >= 16 &&
                            symbol.right <= label.left + 1 &&
                            (innerWidth <= 340 ? arrow.width === 0 : label.right <= arrow.left + 1);
                    })"""), (engine.name, width, scale)
                    await expect(shortcuts.get_by_role("link", name=name)).to_have_attribute("href", f"#{slug}")
                    for link in await links.all():
                        metrics = await link.evaluate("""el => {
                            const b = el.getBoundingClientRect();
                            return {text: el.innerText, height: b.height, left: b.left, right: b.right,
                                    overflow: el.scrollWidth - el.clientWidth, viewport: innerWidth,
                                    menu: el.closest('details').getBoundingClientRect().width,
                                    rootText: getComputedStyle(document.documentElement).fontSize};
                        }""")
                        assert (metrics["height"] >= 44 and metrics["left"] >= 0
                                and metrics["right"] <= metrics["viewport"] + 1
                                and metrics["overflow"] <= 1), (engine.name, width, scale, metrics)
                    if scale == 200:
                        positions = await shortcuts.locator("ul").evaluate(
                            "el => [...el.children].map(li => li.getBoundingClientRect().top)")
                        assert all(b > a for a, b in zip(positions, positions[1:])), (engine.name, positions)
                    if scale == 200 or width >= 1180:
                        for label, word in ((CASES[1][0], "marketplace"), ("School attendance EduTracker", "attendance")):
                            title = shortcuts.get_by_role("link", name=label).locator("strong")
                            word_layout = await title.evaluate("""(el, word) => {
                                const text = el.firstChild;
                                const offset = text.textContent.indexOf(word);
                                if (offset < 0) return {fragments: 0};
                                const range = new Range();
                                range.setStart(text, offset);
                                range.setEnd(text, offset + word.length);
                                return {fragments: range.getClientRects().length,
                                        labelWidth: el.clientWidth,
                                        panelWidth: el.closest('details').clientWidth};
                            }""", word)
                            assert word_layout["fragments"] == 1, (engine.name, width, scale, label, word_layout)
                            if engine.name == "chromium" and width == 1440 and name == CASES[0][0]:
                                await title.locator("xpath=../..").screenshot(
                                    path=output / f"commerce-case-index-{word}-label-1440.png", animations="disabled")
                    if engine.name == "chromium" and name == CASES[0][0]:
                        await shortcuts.screenshot(path=output / f"commerce-case-index-{width}.png",
                                                   animations="disabled")
                    if engine.name == "webkit" and scale == 200 and name == CASES[0][0]:
                        await shortcuts.screenshot(path=output / "commerce-case-index-webkit-320.png",
                                                   animations="disabled")
                    if scale == 200 and name == CASES[1][0]:
                        # Keep the last link partially below the dock before
                        # reaching it with Tab from the preceding shortcut.
                        previous = shortcuts.get_by_role("link", name=CASES[0][0])
                        last = shortcuts.get_by_role("link", name=name)
                        await previous.focus()
                        await expect(previous).to_be_focused()
                        await last.evaluate("""a => {
                            const dock = document.querySelector('#mobile-dock').getBoundingClientRect();
                            window.scrollBy({top: a.getBoundingClientRect().bottom - dock.top - 12,
                                             behavior: 'instant'});
                        }""")
                        await page.keyboard.press("Tab")
                        await expect(last).to_be_focused()
                        await page.wait_for_function("""() => {
                            const active = document.activeElement;
                            const link = active.getBoundingClientRect();
                            const dock = document.querySelector('#mobile-dock').getBoundingClientRect();
                            const x = link.left + link.width / 2, y = link.bottom - 5;
                            return link.top >= 0 && link.bottom <= dock.top - 5 &&
                                active.contains(document.elementFromPoint(x, y));
                        }""", timeout=4500)
                        if engine.name == "chromium":
                            await page.screenshot(path=output / "commerce-case-index-keyboard-320.png",
                                                  animations="disabled")
                    await shortcuts.get_by_role("link", name=name).press("Enter")
                    await expect(page).to_have_url(re.compile(f"#{slug}$"))
                    destination = page.locator(f"#{slug}")
                    context = f"{engine.name}, {width}px, scripts={scripts}, {slug}"
                    target_heading = destination.get_by_role("heading", name=re.compile(heading))
                    try:
                        await expect(target_heading, context).to_be_in_viewport()
                    except AssertionError:
                        print(await target_heading.evaluate("""el => ({
                            hash: location.hash, scrollY, viewport: innerHeight,
                            titleTop: el.getBoundingClientRect().top,
                            titleHeight: el.getBoundingClientRect().height,
                            active: document.activeElement?.id || document.activeElement?.tagName,
                            cardDisplay: getComputedStyle(el.closest('.project-card')).display
                        })"""), flush=True)
                        raise
                    if scripts:
                        await expect(destination, context).to_be_focused()
                    if scripts:
                        await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
                        await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.go_back()
                    await expect(page).to_have_url(start)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: catalogue and marketplace routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
