"""Clients can distinguish a comparison catalogue from a marketplace."""
import asyncio
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                start = HOME + ("?work=ai&find=clientMORE" if scripts else "") + "#skills"
                await page.goto(start)
                card = page.get_by_role("article").filter(
                    has=page.get_by_role("heading", name="Help customers take the next step"))
                catalogue = card.get_by_role("link", name="Product catalogue Phone Sales")
                marketplace = card.get_by_role("link", name="Multi-seller marketplace Souqi")
                await expect(catalogue).to_have_accessible_description("Compare products in one catalogue.")
                await expect(marketplace).to_have_accessible_description("Browse listings from different sellers.")
                await expect(catalogue).to_have_attribute("href", "#case-phone-sales")
                await expect(marketplace).to_have_attribute("href", "#case-souqi-marketplace")
                await catalogue.focus()
                await page.keyboard.press("Tab")
                await expect(marketplace).to_be_focused()
                if engine.name == "chromium" and scripts and width == 390:
                    await card.screenshot(path=output / "commerce-service-options-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                # Existing history can retain the visitor's incoming query;
                # the destination and rendered gallery state are the contract.
                await expect(page).to_have_url(re.compile(r"#case-souqi-marketplace$"))
                example = page.locator("#case-souqi-marketplace")
                title = example.get_by_role("heading", name="Souqi — Marketplace")
                await expect(title).to_be_in_viewport()
                if scripts:
                    await expect(example).to_be_focused()
                    await page.wait_for_function("""() => {
                        const title = document.querySelector('#title-case-souqi-marketplace').getBoundingClientRect();
                        const header = document.querySelector('#site-nav')?.getBoundingClientRect();
                        const dock = document.querySelector('#mobile-dock')?.getBoundingClientRect();
                        return title.top >= Math.max(0, header?.bottom ?? 0) &&
                               title.bottom <= (dock?.height ? Math.min(innerHeight, dock.top) : innerHeight);
                    }""")
                await expect(example.locator(".comparison-price-note")).to_contain_text("not show a completed order or payment")
                if scripts:
                    await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
                    await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
                if engine.name == "chromium" and scripts and width == 390:
                    await example.screenshot(path=output / "commerce-marketplace-arrival-390.png", animations="disabled")
                await page.go_back()
                assert urlsplit(page.url).fragment == "skills"
                await expect(marketplace).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: distinct catalogue and marketplace, keyboard and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
