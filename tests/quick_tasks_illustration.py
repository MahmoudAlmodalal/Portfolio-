"""Quick Tasks links to its concept illustration separately from the code."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-quick-tasks"
IMAGE = (ROOT / "images/illustrations/quick-tasks.svg").as_uri()
REPO = "https://github.com/MahmoudAlmodalal/p2"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                card = page.get_by_role("article", name="Quick Tasks")
                states = card.locator('dl[aria-labelledby="quick-tasks-reading-title"]')
                await expect(states.locator("dt")).to_have_text(["Do first", "Done", "Still to do"])
                await expect(states.locator("dd")).to_have_text([
                    "Review product requirements", "Finalize onboarding screens", "Prepare sprint handoff"])
                assert await states.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                if engine.name == "chromium" and ((width == 390 and not scripts) or width == 1440):
                    await states.screenshot(path=output / f"quick-tasks-reading-{width}.png", animations="disabled")
                await expect(card.locator(".comparison-price-note")).to_contain_text("not live project data")
                await expect(card.get_by_role("link", name="View on GitHub")).to_have_attribute("href", REPO)
                frame = card.locator(".project-card-img")
                await expect(frame).to_have_attribute("href", "images/illustrations/quick-tasks.svg")
                await frame.scroll_into_view_if_needed()
                if scripts:
                    await expect(frame).to_have_attribute("aria-haspopup", "dialog")
                    if engine.name == "chromium" and width == 390:
                        await asyncio.wait_for(frame.locator("img").evaluate("im => im.decode()"), timeout=10)
                        await card.screenshot(path=output / "quick-tasks-illustration-390.png", animations="disabled")
                else:
                    await expect(frame).to_have_accessible_name("Open Quick Tasks concept illustration")
                await frame.focus()
                await expect(frame).to_be_focused()
                await page.keyboard.press("Enter")
                if scripts:
                    dialog = page.get_by_role("dialog", name="Quick Tasks")
                    await expect(dialog).to_be_visible()
                    await expect(dialog.get_by_text("Concept illustration", exact=True)).to_be_visible()
                    await expect(dialog.get_by_text("This is a concept illustration, not a live dashboard.", exact=False)).to_be_visible()
                    await expect(dialog.get_by_role("link", name="Open original image")).to_have_attribute("href", IMAGE)
                    await expect(dialog.get_by_role("link", name="View on GitHub")).to_have_attribute("href", REPO)
                    if engine.name == "chromium" and width == 390:
                        await asyncio.wait_for(dialog.locator("img").evaluate("im => im.decode()"), timeout=10)
                        await dialog.locator(".lightbox-panel").screenshot(
                            path=output / "quick-tasks-concept-preview-390.png", animations="disabled")
                    await page.keyboard.press("Escape")
                    await expect(frame).to_be_focused()
                else:
                    await expect(page).to_have_url(IMAGE)
                    await expect(page.locator("svg title")).to_have_text("Conceptual personal task and priority management dashboard")
                if not scripts:
                    await page.goto(URL)
                route = card.get_by_role("link", name="Find the TaskFlow demo", exact=True)
                await expect(route).to_have_accessible_description(
                    "Quick Tasks is a sketch. TaskFlow is a separate example you can try.")
                assert (await route.bounding_box())["height"] >= 44
                await route.focus()
                await expect(route).to_be_focused()
                if engine.name == "chromium" and width == 390 and scripts:
                    await card.locator(".website-example-choice").screenshot(
                        path=output / "quick-tasks-demo-choice-390.png", animations="disabled")
                tabs_before = len(page.context.pages)
                await page.keyboard.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#case-taskflow-workspace")
                target = page.get_by_role("article", name="TaskFlow Workspace", exact=True)
                await expect(target).to_be_in_viewport()
                await expect(target.get_by_role("link", name="Open demo page", exact=True)).to_be_visible()
                assert len(page.context.pages) == tabs_before
                await page.go_back()
                await expect(page).to_have_url(URL)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: illustration and distinct TaskFlow demo route")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
