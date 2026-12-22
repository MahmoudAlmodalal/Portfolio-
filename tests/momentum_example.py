"""Describe a real planning scenario without implying public workspace access."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-momentum-productivity-suite"
OVERVIEW = "https://mahmoudalmodalal.github.io/momentum-productivity-suite/"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, False)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                case = page.get_by_role("article", name="Momentum Productivity Suite")
                example = case.locator(".comparison-example")
                await expect(example).to_contain_text("proposal deadline on the calendar")
                steps = example.get_by_role("list", name="Example: get a proposal out this week")
                await expect(steps.get_by_role("listitem").locator("strong")).to_have_text([
                    "1. Pick the deadline", "2. Reserve the work", "3. Review the week"])
                await expect(steps.get_by_role("listitem").nth(1)).to_contain_text("on Thursday")
                await expect(steps.get_by_role("listitem").last).to_contain_text("next week’s plan")
                assert await steps.evaluate("el => [el, ...el.children].every(row => row.scrollWidth <= row.clientWidth + 1)")
                assert await steps.evaluate("""el => {
                    const list = el.getBoundingClientRect();
                    const review = el.lastElementChild.getBoundingClientRect();
                    const preceding = el.children[1].getBoundingClientRect();
                    return Math.abs(review.left - list.left) <= 1 &&
                        Math.abs(review.right - list.right) <= 1 && review.top >= preceding.bottom;
                }""")
                if engine.name == "chromium" and not scripts and width in (390, 1440):
                    await steps.screenshot(path=output / f"momentum-week-plan-{width}.png", animations="disabled")
                moved = example.locator(".momentum-deadline-example")
                await expect(moved.get_by_text("Thursday morning got busy?", exact=True)).to_be_visible()
                await expect(moved.locator("dt")).to_have_text([
                    "Move your drafting time", "Keep the deadline you agreed on"])
                await expect(moved.locator("dd").first).to_contain_text("Thursday morning")
                await expect(moved.locator("dd").first).to_contain_text("Thursday afternoon")
                await expect(moved.locator("dd").last).to_have_text("Proposal due Friday")
                fallback = moved.locator(".momentum-client-deadline")
                await expect(fallback.locator("strong")).to_have_text("Friday no longer looks realistic?")
                await expect(fallback).to_contain_text("Tell the client early and suggest a new date")
                await expect(fallback).to_contain_text("Keep Friday as the agreed date until they confirm the change")
                await expect(fallback.locator("a, button, input")).to_have_count(0)
                assert await fallback.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), (engine.name, width)
                assert await moved.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                if engine.name == "chromium" and not scripts:
                    await moved.screenshot(path=output / f"momentum-draft-deadline-{width}.png",
                                           animations="disabled")
                await expect(example).to_contain_text("not a signed-in workspace")
                if scripts:
                    frame = case.get_by_role("link", name="Enlarge preview of Momentum Productivity Suite")
                    await expect(frame).to_have_attribute("aria-haspopup", "dialog")
                    await frame.press("Enter")
                    preview = page.get_by_role("dialog", name="Momentum Productivity Suite")
                    await expect(preview.get_by_role("link", name="Open public overview")).to_have_attribute("href", OVERVIEW)
                    await expect(preview.get_by_text("This is not a signed-in workspace.", exact=False)).to_be_visible()
                    await page.keyboard.press("Escape")
                else:
                    frame = case.get_by_role("link", name="Open the Momentum public overview")
                    await expect(frame).to_have_attribute("href", OVERVIEW)
                open_link = case.get_by_role("link", name="Open public overview", exact=True)
                await expect(open_link).to_have_attribute("href", OVERVIEW)
                await expect(open_link).to_have_attribute("target", "_blank")
                await open_link.focus()
                await expect(open_link).to_be_focused()
                if engine.name == "chromium" and not scripts and width == 390:
                    img = case.locator("img")
                    await img.scroll_into_view_if_needed()
                    await img.evaluate("node => node.decode()")
                    await case.screenshot(path=output / "momentum-overview-example-390.png", animations="disabled")
                choice = example.locator("#momentum-taskflow-choice")
                task_demo = choice.get_by_role("link", name="See the one-task demo", exact=True)
                await expect(task_demo).to_have_accessible_description(
                    "Want to try one task instead? TaskFlow is a separate demo and saves sample tasks only in this browser.")
                assert await task_demo.evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    return r.height >= 44 && r.left >= -1 && r.right <= innerWidth + 1;
                }""")
                await task_demo.focus()
                await expect(task_demo).to_be_focused()
                if engine.name == "chromium" and not scripts:
                    await choice.screenshot(path=output / f"momentum-draft-deadline-demo-{width}.png",
                                            animations="disabled")
                await task_demo.press("Enter")
                await expect(page).to_have_url(URL.split("#")[0] + "#title-case-taskflow-workspace")
                demo_card = page.get_by_role("article", name="TaskFlow Workspace", exact=True)
                heading = demo_card.get_by_role("heading", name="TaskFlow Workspace")
                await expect(heading).to_be_in_viewport(ratio=1)
                if scripts:
                    await expect(heading).to_be_focused()
                assert await heading.evaluate("""el => {
                    const nav = document.querySelector('#site-nav').getBoundingClientRect();
                    return el.getBoundingClientRect().top >= Math.max(0, nav.bottom) - 1;
                }""")
                await expect(demo_card.get_by_role("link", name="Open demo page", exact=True)).to_have_attribute("target", "_blank")
                await page.go_back()
                await expect(page).to_have_url(URL)
                if scripts:
                    await page.get_by_role("searchbox", name="Find a project").fill("تخطيط أسبوعي")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["Momentum Productivity Suite"])
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: planning example and honest overview label")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
