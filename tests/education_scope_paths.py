"""Compare a class registration design with a broader school tool."""
import asyncio
import re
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
            for width, scripts in ((390, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "?work=business&find=EduTracker#case-edutracker")
                school = page.get_by_role("article", name="EduTracker", exact=True)
                registration = page.get_by_role("article", name="Registration System", exact=True)
                narrower = school.get_by_role("link", name="See the class registration example")
                broader = registration.get_by_role("link", name="See the school management example")
                if scripts:
                    await expect(registration).to_be_hidden()
                await narrower.press("Enter")
                await expect(page).to_have_url(re.compile(r"#case-registration-system$"))
                await expect(registration.get_by_role("heading", name="Registration System")).to_be_in_viewport()
                await expect(registration.locator(".case-access-note")).to_contain_text("not a live student portal")
                await expect(broader).to_have_accessible_description(
                    "If school staff also handle tuition and family messages, compare a broader tool.")
                assert (await broader.bounding_box())["height"] >= 44
                actions = registration.locator(".project-actions")
                panel = actions.locator(".case-enquiry-choice")
                await panel.scroll_into_view_if_needed()
                # Read all rectangles in one layout pass. Lazy cards above this one
                # can move the viewport between independent WebKit calls.
                panel_top, bottoms = await actions.evaluate("""el => [
                    el.querySelector('.case-enquiry-choice').getBoundingClientRect().top,
                    [...el.querySelectorAll(':scope > a')].map(a => a.getBoundingClientRect().bottom),
                ]""")
                assert bottoms and all(edge <= panel_top + 1 for edge in bottoms), (engine.name, width, panel_top, bottoms)
                if engine.name == "chromium" and scripts:
                    await actions.screenshot(
                        path=output / f"class-registration-scope-{width}.png", animations="disabled")
                await broader.press("Enter")
                await expect(page).to_have_url(re.compile(r"#case-edutracker$"))
                await expect(school.get_by_role("heading", name="EduTracker")).to_be_in_viewport()
                await expect(narrower).to_have_accessible_description(
                    "If you just need to sign students up and mark attendance, start with a narrower example.")
                await page.go_back()
                await expect(page).to_have_url(re.compile(r"#case-registration-system$"))
                await expect(registration.get_by_role("heading", name="Registration System")).to_be_visible()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
