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
                    try:
                        # WebKit can report a stale intersection for content-visibility cards.
                        # Require the real title to be on-screen and hit-testable instead.
                        await page.wait_for_function("""el => {
                            const box = el.getBoundingClientRect();
                            const x = box.left + box.width / 2;
                            const y = box.top + box.height / 2;
                            return box.width > 0 && box.height > 0 &&
                                x > 0 && x < innerWidth && y > 0 && y < innerHeight &&
                                el.contains(document.elementFromPoint(x, y));
                        }""", arg=await heading.element_handle(), timeout=5000)
                    except Exception:
                        await page.screenshot(path=output / f"team-jump-failure-{browser_type.name}-{width}.png")
                        print({"browser": browser_type.name, "width": width, "title": title,
                               "heading": await heading.bounding_box(), "card": await target.bounding_box(),
                               "scroll": await page.evaluate("window.scrollY")})
                        raise
                    if scripts:
                        await expect(target).to_be_focused()
                    if browser_type.name == "chromium" and width == 390 and scripts and slug == "case-doc-sorter":
                        await target.locator("img").evaluate("img => img.decode()")
                        await expect(target.get_by_text("Demo page screenshot")).to_be_visible()
                        await target.screenshot(path=output / "team-tools-archive-destination-390.png", animations="disabled")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
                print(f"{browser_type.name} {width}px scripts={scripts}: all 3 service examples opened from keyboard")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
