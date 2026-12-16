"""Explain a desktop attendance workflow without implying a web or mobile demo."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri()
CASE = "#case-java-student-attendance"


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
                if scale == 200:
                    await page.add_init_script("""(() => {
                        const setScale = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!setScale()) {
                            const observer = new MutationObserver(() => {
                                if (setScale()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                await page.goto(EN + CASE)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.get_by_role("article", name="Java Student Attendance", exact=True)
                await expect(card.locator(".project-media-type")).to_have_text("Presentation mockup")
                steps = card.get_by_role("list", name="Example: attendance for Monday’s lecture")
                await expect(steps.locator("strong")).to_have_text(
                    ["Pick the lecture:", "Record attendance:", "Export the sheet:"])
                await expect(steps).to_contain_text("spreadsheet for course staff")
                await expect(card.locator(".case-access-note")).to_contain_text("doesn’t run it in the browser")
                await expect(card.get_by_role("link", name="Read project overview")).to_have_attribute(
                    "href", "https://raw.githack.com/MahmoudAlmodalal/student-attendance-management-system/main/docs/index.html")
                await expect(card.get_by_role("link", name="View source code")).to_have_attribute(
                    "href", "https://github.com/MahmoudAlmodalal/student-attendance-management-system")
                await steps.scroll_into_view_if_needed()
                assert await card.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return b.left >= -1 && b.right <= innerWidth + 1 &&
                        el.scrollWidth <= el.clientWidth + 1;
                }"""), (engine.name, width, scale)
                if engine.name == "chromium" and width == 390:
                    img = card.locator("img")
                    await img.scroll_into_view_if_needed()
                    await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                                 arg=await img.element_handle())
                    await card.screenshot(path=output / "lecture-attendance-card-390.png", animations="disabled")
                choice = card.get_by_role("link", name="See the offline attendance example")
                await expect(choice).to_have_accessible_description(
                    "One lecture or ongoing roll call? This tool exports a sheet for one lecture. "
                    "If teachers need to keep taking attendance when the internet drops, compare the school example.")
                assert await choice.evaluate("""a => {
                    const b = a.getBoundingClientRect();
                    return b.height >= 44 && b.left >= -1 && b.right <= innerWidth + 1;
                }"""), (engine.name, width, scale)
                if engine.name == "chromium" and width in (390, 1440):
                    await card.locator(".lecture-attendance-choice").screenshot(
                        path=output / f"lecture-attendance-choice-{width}.png", animations="disabled")
                await choice.press("Enter")
                await expect(page).to_have_url(EN + "#case-edutracker")
                school = page.get_by_role("article", name="EduTracker", exact=True)
                await expect(school.get_by_role("heading", name="EduTracker")).to_be_in_viewport()
                await expect(school.locator(".project-outcome")).to_have_text(
                    "Take attendance even when the internet drops.")
                await page.go_back()
                await expect(page).to_have_url(EN + CASE)
                action = card.get_by_role("link", name="Plan a similar attendance tool")
                assert (await action.bounding_box())["height"] >= 44
                await action.press("Enter")
                await expect(page).to_have_url(EN + "#contact")
                if scripts:
                    await expect(page.locator("#contact-example-name")).to_have_text("Java Student Attendance")
                if width == 1440:
                    await page.goto(EN + "#projects")
                    await page.get_by_role("searchbox", name="Find a project").fill("lecture attendance spreadsheet")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(
                        ["Java Student Attendance"])
                await page.close()
                print(f"{engine.name} {width}px text={scale}% scripts={scripts}: lecture, spreadsheet and contact route",
                      flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
