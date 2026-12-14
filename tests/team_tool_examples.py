"""Service shortcuts open the right saved example, including without scripts."""
import asyncio
import re
from time import monotonic
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
ENTRY = (ROOT / "index.html").as_uri() + "?work=ai-automation&find=clientMORE#skills"
CASES = (
    ("School attendance EduTracker", "case-edutracker", "EduTracker"),
    ("Library loans BookFlow LMS", "case-bookflow-lms", "BookFlow LMS"),
    ("File archiving Doc-sorter", "case-doc-sorter", "Doc-sorter"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for browser_type in (p.chromium, p.firefox, p.webkit):
            browser = await browser_type.launch()
            for width, scripts in ((390, True), (390, False), (1440, True)):
                for label, slug, title in CASES:
                    # Isolate each shortcut from the last visit's filter and history.
                    page = await browser.new_page(viewport={"width": width, "height": 844},
                                                  java_script_enabled=scripts, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    card = page.locator(".service-card").filter(has=page.get_by_role(
                        "heading", name="Less admin for busy teams"
                    ))
                    await page.goto(ENTRY)
                    link = card.get_by_role("link", name=label, exact=True)
                    target = page.get_by_role("article", name=title, exact=True)
                    if scripts:
                        await expect(target).to_be_hidden()
                    await link.scroll_into_view_if_needed()
                    assert await link.evaluate("el => el.offsetHeight") >= 44, (browser_type.name, width, scripts, label)
                    if browser_type.name == "chromium" and width == 390 and scripts and slug == "case-edutracker":
                        await card.screenshot(path=output / "team-tools-choices-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(re.compile(r"#" + re.escape(slug) + r"$"))
                    heading = target.get_by_role("heading", name=title, exact=True)
                    if scripts and slug != "case-edutracker":
                        await expect(target).to_have_css("content-visibility", "visible")
                        if width == 1440:
                            # The native fragment and the handled jump are both
                            # valid; the mobile grid already paints every card.
                            rendered = await target.evaluate("""el =>
                                el.matches(':target, .is-team-jump-target')""")
                            assert rendered, (browser_type.name, width, slug)
                            assert await page.locator(".is-team-jump-target").count() <= 1
                    if scripts:
                        await expect(target).to_be_focused()
                    capture_bookflow = (browser_type.name == "webkit" and width == 1440
                                        and slug == "case-bookflow-lms")
                    if capture_bookflow:
                        # Capture the actual visible frame first. WebKit can
                        # retain placeholder coordinates in headless layout
                        # until paint. A viewport screenshot doesn't scroll to
                        # the target, so the frame still proves the real jump.
                        await page.screenshot(animations="disabled")
                        await target.locator("img").evaluate("img => img.decode()")
                        await page.screenshot(path=output / "team-bookflow-webkit-1440.png",
                                              animations="disabled")
                    # Query fresh browser layout each time. WebKit's in-page
                    # rAF polling can return stale boxes after a filtered card
                    # is painted, even though a browser geometry query is current.
                    viewport = page.viewport_size
                    deadline = monotonic() + 5
                    while True:
                        box = await heading.bounding_box(timeout=5000)
                        header = await page.locator("#site-nav").bounding_box()
                        dock = await page.locator("#mobile-dock").bounding_box()
                        top = (header["y"] + header["height"]) if header else 0
                        bottom = dock["y"] if dock else viewport["height"]
                        if (box and box["width"] > 0 and box["height"] > 0
                                and box["x"] >= -1
                                and box["x"] + box["width"] <= viewport["width"] + 1
                                and box["y"] >= top - 1
                                and box["y"] + box["height"] <= bottom + 1):
                            break
                        if monotonic() >= deadline:
                            await page.screenshot(path=output / f"team-jump-failure-{browser_type.name}-{width}.png")
                            raise AssertionError({
                                "browser": browser_type.name, "width": width, "title": title,
                                "heading": box, "header": header, "dock": dock,
                                "scroll": await page.evaluate("window.scrollY"),
                                "focus": await page.evaluate("document.activeElement?.id"),
                            })
                        await asyncio.sleep(0.08)
                    await expect(heading).to_have_css("visibility", "visible")
                    assert float(await heading.evaluate("el => getComputedStyle(el).opacity")) > 0
                    if capture_bookflow:
                        await page.go_back()
                        await expect(page).to_have_url(ENTRY)
                        try:
                            await expect(link).to_be_focused()
                            await expect(link).to_be_in_viewport(ratio=0.9)
                        except AssertionError:
                            print(await page.evaluate("""() => ({
                                active: document.activeElement?.outerHTML.slice(0, 250),
                                returnState: history.state?.portfolioTeamReturn ?? null,
                                fragment: location.hash
                            })"""))
                            await page.screenshot(path=output / "team-return-failure-webkit-1440.png")
                            raise
                        await expect(target).to_have_css("content-visibility", "auto")
                        await page.screenshot(path=output / "team-return-webkit-1440.png", animations="disabled")
                    if browser_type.name == "chromium" and width == 390 and scripts and slug == "case-doc-sorter":
                        await target.locator("img").evaluate("img => img.decode()")
                        await expect(target.get_by_text("Demo page screenshot")).to_be_visible()
                        await target.screenshot(path=output / "team-tools-archive-destination-390.png", animations="disabled")
                    if browser_type.name == "firefox" and width == 1440 and slug == "case-edutracker":
                        await page.screenshot(path=output / "team-edutracker-firefox-1440.png", animations="disabled")
                        await page.go_back()
                        await expect(page).to_have_url(ENTRY)
                        await expect(link).to_be_in_viewport(ratio=0.9)
                        await expect(link).to_be_focused()
                        await page.screenshot(path=output / "team-return-firefox-1440.png", animations="disabled")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
                print(f"{browser_type.name} {width}px scripts={scripts}: all 3 service examples opened from keyboard")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
