"""The portfolio explains the TaskFlow demo boundary, with or without previews."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
DEMO = "https://mahmoudalmodalal.github.io/taskflow-workspace/"
URL = (ROOT / "index.html").as_uri() + "#case-taskflow-workspace"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for scripts in (False, True):
                page = await browser.new_page(viewport={"width": 390, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                page.set_default_timeout(8000)
                print(f"{engine.name} scripts={scripts}: loading the TaskFlow case", flush=True)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL, wait_until="domcontentloaded")
                case = page.get_by_role("article", name="TaskFlow Workspace", exact=True)
                await expect(case.get_by_text("Tasks stay in this browser.", exact=False)).to_be_visible()
                flow = case.get_by_role("list", name="Try one task from start to finish:")
                warning = case.locator(".taskflow-sample-note")
                await expect(warning).to_be_visible()
                await expect(flow).to_have_accessible_description("Use a sample task, not client information.")
                assert await flow.evaluate("""el => {
                    const warning = el.previousElementSibling;
                    return warning.id === 'taskflow-sample-note' &&
                        warning.getBoundingClientRect().bottom <= el.getBoundingClientRect().top + 1;
                }"""), (engine.name, scripts)
                steps = flow.get_by_role("listitem")
                await expect(steps.locator("strong")).to_have_text(
                    ["1. Add a task", "2. Mark it done", "3. Refresh and check"])
                await expect(steps.last).to_contain_text("Reload the demo in the same browser")
                await expect(steps.last.locator("b")).to_have_text("Completed")
                assert await flow.evaluate("""el => {
                    const last = el.lastElementChild.getBoundingClientRect();
                    return Math.abs(last.width - el.getBoundingClientRect().width) <= 1;
                }"""), (engine.name, scripts)
                await expect(steps.first).to_contain_text("Review a proposal")
                await expect(steps.first.locator("b")).to_have_text("Today")
                await expect(steps.nth(1).locator("b")).to_have_text("Completed")
                assert await flow.evaluate("el => el.scrollWidth <= el.clientWidth")
                cleanup = case.locator(".taskflow-cleanup")
                await expect(cleanup).to_be_visible()
                await expect(cleanup).to_contain_text("trash icon on your sample task only")
                await expect(cleanup).to_contain_text("Reload to check that your sample is gone")
                await expect(cleanup.get_by_role("link")).to_have_count(0)
                assert await cleanup.evaluate("el => el.scrollWidth <= el.clientWidth")
                print(f"{engine.name} scripts={scripts}: all three task steps and sample cleanup are readable", flush=True)
                if not scripts:
                    # The stylesheet helper can hang while script execution is
                    # disabled. Change this single test preference directly.
                    root = page.locator("html")
                    await root.evaluate("el => el.style.setProperty('font-size', '200%', 'important')")
                    await expect(root).to_have_css("font-size", "32px")
                    assert await flow.evaluate("el => el.scrollWidth <= el.clientWidth")
                    assert await cleanup.evaluate("el => el.scrollWidth <= el.clientWidth")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await root.evaluate("el => el.style.removeProperty('font-size')")
                    print(f"{engine.name}: no-script layout stays readable at 200%", flush=True)

                await expect(case.get_by_role("link", name="Open demo page", exact=True)).to_have_attribute("href", DEMO)
                if not scripts:
                    frame = case.get_by_role("link", name="Open the TaskFlow Workspace demo", exact=True)
                    await expect(frame).to_have_attribute("href", DEMO)
                    await expect(frame.locator(".native-preview-badge")).to_have_text("Open demo page ↗")
                else:
                    frame = case.get_by_role("link", name="Enlarge preview of TaskFlow Workspace", exact=True)
                    await frame.press("Enter")
                    dialog = page.get_by_role("dialog", name="TaskFlow Workspace")
                    await expect(dialog.locator("#lightbox-view-description")).to_contain_text(
                        "does not sync them across devices"
                    )
                    await expect(dialog.get_by_role("link", name="Open demo page", exact=True)).to_have_attribute("href", DEMO)
                    await page.keyboard.press("Escape")
                    await expect(frame).to_be_focused()
                if engine.name == "chromium" and not scripts:
                    # Capture the normal-size card in a fresh layout. The
                    # prior test's zoom reset can compete with lazy-image
                    # loading and scroll anchoring on the same document.
                    await page.reload(wait_until="load")
                    await expect(frame).to_have_attribute("href", DEMO)
                    await frame.scroll_into_view_if_needed()
                    await asyncio.wait_for(frame.locator("img").evaluate("img => img.decode()"), timeout=10)
                    assert await frame.locator("img").evaluate("img => img.complete && img.naturalWidth > 0")
                    await frame.scroll_into_view_if_needed()
                    await expect(frame).to_be_in_viewport()
                    print("Chromium: capturing the TaskFlow card", flush=True)
                    await case.screenshot(path=output / "taskflow-demo-limits-390.png",
                                          animations="disabled", timeout=10000)
                await page.close()
                print(f"{engine.name} scripts={scripts}: demo destination and storage scope are clear")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
