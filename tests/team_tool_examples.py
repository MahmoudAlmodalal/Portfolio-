"""Service shortcuts open the right saved example, including without scripts."""
import asyncio
import re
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
                    try:
                        # Measure the complete title box in the unobscured viewport.
                        # WebKit's child range geometry can stay stale after a filtered
                        # card opens even when its painted header and focus are correct.
                        await page.wait_for_function("""el => {
                            const b = el.getBoundingClientRect();
                            const header = document.getElementById('site-nav')?.getBoundingClientRect();
                            const dock = document.getElementById('mobile-dock')?.getBoundingClientRect();
                            const top = header?.height ? header.bottom : 0;
                            const bottom = dock?.height ? dock.top : innerHeight;
                            const style = getComputedStyle(el);
                            return b.width > 0 && b.height > 0 && style.visibility === 'visible' &&
                                parseFloat(style.opacity) > 0 && b.left >= -1 && b.right <= innerWidth + 1 &&
                                b.top >= top - 1 && b.bottom <= bottom + 1;
                        }""", arg=await heading.element_handle(), timeout=5000)
                    except Exception:
                        await page.screenshot(path=output / f"team-jump-failure-{browser_type.name}-{width}.png")
                        print({"browser": browser_type.name, "width": width, "title": title,
                               "heading": await heading.bounding_box(), "card": await target.bounding_box(),
                               "scroll": await page.evaluate("window.scrollY"),
                               "focus": await page.evaluate("document.activeElement?.id"),
                               "header": await page.locator("#site-nav").bounding_box()})
                        raise
                    if scripts:
                        await expect(target).to_be_focused()
                    if browser_type.name == "webkit" and width == 1440 and slug == "case-bookflow-lms":
                        await page.screenshot(path=output / "team-bookflow-webkit-1440.png", animations="disabled")
                        await page.go_back()
                        await expect(page).to_have_url(ENTRY)
                        await expect(link).to_be_focused()
                        await expect(target).to_have_css("content-visibility", "auto")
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
