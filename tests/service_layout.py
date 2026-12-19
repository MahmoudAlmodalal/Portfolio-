"""Put shorter service cards together without separating service text from its links."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#skills"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1099, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 1000},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                grid = page.locator("#skills .service-grid")
                cards = grid.locator(".service-card")
                await expect(cards.locator("h3")).to_have_text([
                    "Help customers take the next step", "Less admin for busy teams",
                    "Find answers in your documents",
                ])
                data = await grid.evaluate("""grid => Array.from(grid.children).map(el => {
                    const b = el.getBoundingClientRect();
                    const text = el.querySelector(':scope > p')?.getBoundingClientRect();
                    const first = el.querySelector('.service-proof-link')?.getBoundingClientRect();
                    return {x:b.left,right:b.right,y:b.top,bottom:b.bottom,gap:first && text ? first.top-text.bottom : null};
                })""")
                a, b, c, repair = data
                assert all(x["x"] >= -1 and x["right"] <= width + 1 for x in data), data
                if width >= 1100:
                    assert abs(a["y"] - b["y"]) < 2 and b["x"] > a["right"], data
                    assert abs(a["x"] - c["x"]) < 2 and a["bottom"] < c["y"], data
                    assert abs(repair["x"] - b["x"]) < 2 and abs(repair["y"] - c["y"]) < 2, data
                    assert abs(a["bottom"] - b["bottom"]) < 2 and abs(c["bottom"] - repair["bottom"]) < 2, data
                    assert all(0 <= x["gap"] <= 28 for x in (a, b, c)), data
                if width == 390:
                    assert abs(a["x"] - b["x"]) < 2 and abs(b["x"] - c["x"]) < 2 and a["bottom"] < b["y"] < c["y"], data
                if width == 1099:
                    assert abs(a["y"] - b["y"]) < 2 and b["x"] > a["right"], data
                proof = cards.locator(".service-proof-link")
                await expect(proof).to_have_count(10)
                await expect(proof.locator(".service-proof-arrow")).to_have_text(["↑"] * 10)
                for link in await proof.all():
                    assert await link.evaluate("""link => {
                        const target = document.getElementById(link.hash.slice(1));
                        const outer = link.getBoundingClientRect();
                        const arrow = link.querySelector('.service-proof-arrow').getBoundingClientRect();
                        const label = link.querySelector('.service-proof-label').getBoundingClientRect();
                        return target && !link.target &&
                            !!(target.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_FOLLOWING) &&
                            outer.height >= 44 && label.right <= arrow.left + 1 &&
                            outer.right - arrow.right <= 2;
                    }"""), (engine.name, width, await link.get_attribute("href"))
                team = cards.nth(1)
                for name, description in (
                    ("School attendance EduTracker", "Record attendance even if the internet drops."),
                    ("Student sign-ups Registration System", "See a design for adding students to a class list."),
                    ("Library loans BookFlow LMS", "See whether a book is on the shelf or on loan."),
                    ("File archiving Doc-sorter", "Sort invoices and spreadsheets into separate folders."),
                ):
                    link = team.get_by_role("link", name=name, exact=True)
                    await expect(link).to_have_accessible_description(description)
                    target = await link.bounding_box()
                    assert target and target["height"] >= 44, (engine.name, width, name, target)
                last_business = cards.nth(0).get_by_role("link", name="Multi-seller marketplace Souqi")
                first_team = cards.nth(1).get_by_role("link", name="School attendance EduTracker")
                compare = cards.nth(0).get_by_role("link", name="Compare ways to start selling online", exact=True)
                property_design = cards.nth(0).get_by_role("link", name="Property website Design concept")
                await last_business.focus()
                await page.keyboard.press("Tab")
                await expect(property_design).to_be_focused()
                await page.keyboard.press("Tab")
                await expect(compare).to_be_focused()
                await expect(compare).to_have_attribute("href", "#shop-scope")
                await page.keyboard.press("Tab")
                await expect(first_team).to_be_focused()
                if engine.name == "firefox" and width == 1099:
                    await team.screenshot(path=output / "team-service-outcomes-firefox-1099.png",
                                          animations="disabled", timeout=10000)
                if engine.name == "chromium" and width == 1440:
                    await grid.screenshot(path=output / "services-desktop-layout-1440.png", animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await cards.first.screenshot(path=output / "services-mobile-example-links-390.png", animations="disabled")
                    await team.screenshot(path=output / "team-service-outcomes-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px: service geometry and keyboard order verified", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
