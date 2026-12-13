"""Exercise each shareable card in a fresh navigation at both viewport sizes."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
OUT = ROOT / "qa-artifacts"


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(args=["--no-sandbox"])
        listing = await browser.new_page(java_script_enabled=False)
        await listing.route("https://**/*", lambda route: route.abort())
        await listing.goto(URL)
        ids = await listing.locator(".project-card").evaluate_all("cards => cards.map(c => c.id)")
        assert len(ids) == len(set(ids)) == 24
        assert all(id_.startswith("case-") for id_ in ids)
        for id_ in ("case-bookflow-lms", "case-taskflow-workspace"):
            await listing.goto(URL + "#" + id_)
            await expect(listing.locator("#" + id_)).to_be_focused()
            await listing.keyboard.press("Tab")
            await expect(listing.locator("#" + id_ + " .project-card-img")).to_be_focused()
        await listing.close()

        for width in (390, 1440):
            context = await browser.new_context(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            # Don't let an optional third-party font race the anchor geometry.
            await context.route("https://**/*", lambda route: route.abort())
            for id_ in ids:
                page = await context.new_page()
                # Test ordinary shared links on mobile and conflict recovery on desktop.
                before = "?work=web-design&find=qa-not-a-project-name" if width == 1440 else ""
                await page.goto(URL + before + "#" + id_)
                card = page.locator("#" + id_)
                await expect(card).to_be_visible()
                await expect(card).to_be_focused()
                await expect(card.locator(".project-title")).to_be_in_viewport()
                await expect(card).to_have_css("outline-style", "solid")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if width == 1440:
                    await expect(page.locator("#project-search")).to_have_value("")
                if id_ == ("case-bookflow-lms" if width == 390 else "case-taskflow-workspace"):
                    image = card.locator("img").first
                    await image.evaluate("img => img.decode()")
                    await card.screenshot(path=OUT / f"direct-case-matrix-{width}.png", animations="disabled")
                    await page.keyboard.press("Tab")
                    await expect(card.locator(".project-card-img")).to_be_focused()
                    await page.screenshot(path=OUT / f"direct-case-next-tab-{width}.png", animations="disabled")
                await page.close()
            print(f"{width}px: validated {len(ids)} case routes with visible titles, exact highlighting and no overflow")
            await context.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
