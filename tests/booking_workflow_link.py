"""The illustrated booking flow works independently of the JavaScript gallery."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASE = (ROOT / "index.html").as_uri() + "#case-2wash"
IMAGE = (ROOT / "images/illustrations/car-care-queue.svg").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1440, True)):
                context = await browser.new_context(viewport={"width": width, "height": 844},
                                                    java_script_enabled=scripts, reduced_motion="reduce")
                await context.route("https://**/*", lambda route: route.abort())
                page = await context.new_page()
                await page.goto(CASE)
                case = page.get_by_role("article", name="2Wash", exact=True)
                details = case.locator(".project-details")
                await details.locator("summary").press("Enter")
                await expect(details).to_have_attribute("open", "")
                note = details.locator(".booking-workflow-note")
                await expect(note.get_by_text("One visit, two views:", exact=False)).to_be_visible()
                link = note.get_by_role("link", name="Open the illustrated booking workflow")
                await expect(link).to_have_accessible_description(
                    "Opens in a new tab. This is an illustration, not a live dashboard."
                )
                await link.focus()
                assert await link.evaluate("a => a.offsetHeight") >= 44
                if engine.name == "chromium":
                    await note.screenshot(path=output / f"booking-two-views-{width}.png", animations="disabled")
                async with context.expect_page() as opened:
                    await link.press("Enter")
                popup = await opened.value
                await expect(popup).to_have_url(IMAGE)
                await expect(popup.locator("svg title")).to_have_text("Car-care partner workflow")
                steps = popup.locator("[data-workflow-step]")
                assert await steps.count() == 3
                await expect(steps.locator("text:nth-of-type(2)")).to_have_text(
                    ["Upcoming", "In service", "Done"])
                # Stages need written labels as well as colour, and the larger
                # letters must stay inside each card in each browser's font.
                for step in await steps.all():
                    assert await step.evaluate("""el => {
                        const tile = el.querySelector('rect').getBBox();
                        return [...el.querySelectorAll('text')].every(text => {
                            const box = text.getBBox();
                            return box.x >= tile.x + 12 && box.y >= tile.y + 12 &&
                                box.x + box.width <= tile.x + tile.width - 12 &&
                                box.y + box.height <= tile.y + tile.height - 12;
                        });
                    }"""), (engine.name, width, await step.text_content())
                fills = await steps.locator("rect").evaluate_all("tiles => tiles.map(t => t.getAttribute('fill'))")
                assert len(set(fills)) == 3
                await expect(popup.locator("svg")).to_contain_text("Not a live dashboard")
                await expect(page).to_have_url(CASE)
                await expect(page.get_by_role("dialog")).to_have_count(0)
                await popup.close()
                status_link = note.get_by_role("link", name="See example booking messages")
                assert (await status_link.bounding_box())["height"] >= 44
                await status_link.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#booking-status-question")
                summary = page.locator("#booking-status-question")
                await expect(summary).to_be_in_viewport()
                await summary.press("Enter")
                await expect(page.locator("#booking-status .booking-last-spot")).to_be_visible()
                await context.close()
                print(f"{engine.name} {width}px scripts={scripts}: actual local workflow illustration opens in a new tab")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
