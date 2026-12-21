"""A storefront concept is distinct from the demo for lending books."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((320, True, 200), (390, False, 100), (1440, False, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(PAGE + "#case-bookhaven")
                if scale == 200:
                    await page.locator("html").evaluate(
                        "el => el.style.setProperty('font-size', '200%', 'important')")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                shop = page.get_by_role("article", name="BookHaven", exact=True)
                sample = shop.get_by_role("figure", name="Do readers buy books or borrow them?")
                await expect(sample.locator("dt")).to_have_text(["Bookstore · Buy a copy", "Library · Borrow a copy"])
                await expect(sample.locator("dd").first).to_have_text("Record a sale. The reader keeps the book.")
                await expect(sample.locator("dd").last).to_contain_text("when the copy is due back")
                await expect(sample.get_by_role("link")).to_have_count(0)
                await expect(shop).to_contain_text("no public storefront or checkout link")
                assert await sample.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')].every(row => {
                    const b = row.getBoundingClientRect();
                    return row.scrollWidth <= row.clientWidth + 1 && b.left >= -1 && b.right <= innerWidth + 1;
                })"""), (engine.name, width, scale)
                to_library = shop.get_by_role("link", name="Managing loans? See BookFlow")
                await expect(to_library).to_have_attribute("href", "#case-bookflow-lms")
                if engine.name == "chromium" and width in (390, 1440):
                    await sample.screenshot(path=output / f"bookshop-or-loan-{width}.png", animations="disabled")
                await to_library.press("Enter")
                await expect(page).to_have_url(PAGE + "#case-bookflow-lms")
                await expect(page.get_by_role("article", name="BookFlow LMS", exact=True)).to_be_visible()
                assert len(page.context.pages) == 1
                print(engine.name, width, scale, scripts, "book sale and loan remain distinct", flush=True)
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
