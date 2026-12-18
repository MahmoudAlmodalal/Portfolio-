"""Reset a shared gallery view without losing the current section or keyboard focus."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "?work=web-design&find=Phone+Sales&from=sample#projects")
                search = page.get_by_role("searchbox", name="Find a project")
                reset = page.get_by_role("button", name="Reset search & category", exact=True)
                category = page.get_by_role("button", name="Web & design", exact=True)
                all_category = page.get_by_role("button", name="All", exact=True)
                matches = page.locator(".project-card:visible")
                await expect(category).to_have_attribute("aria-pressed", "true")
                await expect(search).to_have_value("Phone Sales")
                await expect(matches).to_have_count(1)
                await reset.focus()
                await expect(reset).to_be_focused()
                assert (await reset.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await page.locator(".project-discovery").screenshot(
                        path=output / "gallery-reset-before-390.png", animations="disabled"
                    )
                await page.keyboard.press("Enter")
                await expect(all_category).to_have_attribute("aria-pressed", "true")
                await expect(matches).to_have_count(10)
                await expect(search).to_have_value("")
                await expect(search).to_be_focused()
                await expect(reset).to_be_hidden()
                await expect(page.locator("#project-share-btn")).to_be_hidden()
                query = urlsplit(page.url)
                assert parse_qs(query.query) == {"from": ["sample"]} and query.fragment == "projects"
                if engine.name == "chromium" and width == 390:
                    await page.locator(".project-discovery").screenshot(
                        path=output / "gallery-reset-after-390.png", animations="disabled"
                    )
                await page.reload()
                await expect(all_category).to_have_attribute("aria-pressed", "true")
                await expect(matches).to_have_count(10)
                await expect(search).to_have_value("")
                await category.click()
                await expect(reset).to_be_hidden()
                await search.fill("no portfolio match 7x9z")
                await expect(page.locator("#project-no-results")).to_be_visible()
                await expect(page.get_by_role("heading", name="No projects match this search.")).to_be_visible()
                await expect(page.locator("#project-count")).to_have_text("No matching projects")
                await expect(page.get_by_role("button", name="Search all categories")).to_be_hidden()
                await expect(reset).to_be_visible()
                await reset.click()
                await expect(page.locator("#project-no-results")).to_be_hidden()
                await expect(matches).to_have_count(10)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                # Clearing a query (not resetting everything) keeps the shared category.
                entry = URL + "?work=web-design&find=Phone+Sales&from=sample#projects"
                for method in ("button", "Escape"):
                    await page.goto(entry)
                    await expect(search).to_have_value("Phone Sales")
                    if method == "button":
                        await page.get_by_role("button", name="Clear", exact=True).press("Enter")
                    else:
                        await search.focus()
                        await search.dispatch_event("keydown", {"key": "Escape", "isComposing": True})
                        await expect(search).to_have_value("Phone Sales")
                        await search.press("Escape")
                    await expect(category).to_have_attribute("aria-pressed", "true")
                    await expect(search).to_have_value("")
                    await expect(search).to_be_focused()
                    assert parse_qs(urlsplit(page.url).query) == {"from": ["sample"], "work": ["web-design"]}
                    assert urlsplit(page.url).fragment == "projects"
                    await page.reload()
                    await expect(search).to_have_value("")
                    await expect(category).to_have_attribute("aria-pressed", "true")
                    if engine.name == "chromium" and width == 390 and method == "Escape":
                        await page.locator(".project-discovery").screenshot(
                            path=output / "gallery-clear-keeps-category-390.png", animations="disabled")
                shared = URL + "?work=ai-automation&find=Phone+Sales&from=sample#projects"
                await page.goto(shared)
                across = page.get_by_role("button", name="Search all categories")
                await expect(across).to_be_visible()
                await expect(page.locator("#project-count")).to_have_text(
                    "No matches in this category; 1 across all categories.")
                await search.press("Enter")
                await expect(page.get_by_role("heading", name="No matches in this category.")).to_be_focused()
                await page.keyboard.press("Tab")
                await expect(across).to_be_focused()
                suggestions = page.get_by_role("group", name="Suggested project searches")
                await expect(suggestions.get_by_role("button")).to_have_count(6)
                boxes = await suggestions.get_by_role("button").evaluate_all(
                    "buttons => buttons.map(b => b.getBoundingClientRect().toJSON())")
                assert all(box["height"] >= 44 and abs(box["width"] - boxes[0]["width"]) < 1
                           for box in boxes), (engine.name, width, boxes)
                assert boxes[0]["y"] == boxes[1]["y"]
                assert (boxes[2]["y"] > boxes[0]["y"]) == (width == 390)
                assert boxes[4]["y"] > boxes[0]["y"]
                if engine.name == "chromium" and width == 390:
                    await suggestions.screenshot(path=output / "gallery-website-recovery-options-390.png",
                                                 animations="disabled")
                    await page.locator("#project-no-results").screenshot(
                        path=output / "gallery-shared-category-recovery-before-390.png", animations="disabled")
                await across.press("Enter")
                await expect(search).to_be_focused()
                await expect(matches.locator(".project-title")).to_have_text(["Phone Sales"])
                assert parse_qs(urlsplit(page.url).query) == {"find": ["Phone Sales"], "from": ["sample"]}
                assert urlsplit(page.url).fragment == "projects"
                await page.reload()
                await expect(search).to_have_value("Phone Sales")
                await expect(all_category).to_have_attribute("aria-pressed", "true")
                await expect(matches.locator(".project-title")).to_have_text(["Phone Sales"])
                if engine.name == "chromium" and width == 390:
                    await page.locator(".project-discovery").screenshot(
                        path=output / "gallery-shared-category-recovery-after-390.png", animations="disabled")
                await page.goto(shared)
                await search.fill("EduTracker")
                await across.press("Enter")
                await expect(search).to_have_value("EduTracker")
                await expect(matches.locator(".project-title")).to_have_text(["EduTracker"])
                assert parse_qs(urlsplit(page.url).query) == {"from": ["sample"]}
                if width == 390:
                    for label, project in (("Customer support example", "clientMORE"),
                                           ("Business website", "Summit Creative Studio"),
                                           ("Product catalogue", "Phone Sales")):
                        await page.get_by_role("button", name="AI & automation", exact=True).click()
                        await search.fill("no matching example")
                        await search.press("Enter")
                        panel = page.locator("#project-no-results")
                        await expect(panel.get_by_role("heading")).to_be_focused()
                        await panel.get_by_role("button", name=label, exact=True).press("Enter")
                        await expect(panel).to_be_hidden()
                        await expect(all_category).to_have_attribute("aria-pressed", "true")
                        await expect(search).to_have_value(project)
                        await expect(matches.locator(".project-title")).to_have_text([project])
                        await expect(page.get_by_role("heading", name=project, exact=True)).to_be_focused()
                await page.close()
                print(f"{engine.name} {width}px: reset, broaden shared searches, focus and reload")
            narrow = await browser.new_page(viewport={"width": 320, "height": 844}, reduced_motion="reduce")
            await narrow.route("https://**/*", lambda route: route.abort())
            await narrow.goto(URL + "?work=ai-automation&find=Phone+Sales#projects")
            await narrow.add_style_tag(content="html { font-size: 200% !important; }")
            suggestions = narrow.get_by_role("group", name="Suggested project searches")
            await expect(suggestions).to_be_visible()
            boxes = await suggestions.get_by_role("button").evaluate_all(
                "buttons => buttons.map(b => b.getBoundingClientRect().toJSON())")
            assert all(a["bottom"] <= b["top"] and abs(a["width"] - b["width"]) < 1
                       for a, b in zip(boxes, boxes[1:])), (engine.name, boxes)
            assert await narrow.evaluate("document.documentElement.scrollWidth === innerWidth")
            if engine.name == "chromium":
                await suggestions.screenshot(path=output / "gallery-recovery-suggestions-320-200pct.png",
                                             animations="disabled")
            await narrow.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
