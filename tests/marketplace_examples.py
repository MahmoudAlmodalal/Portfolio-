"""Distinguish a catalogue from a multi-seller marketplace without a live checkout."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for scripts in (True, False):
                page = await browser.new_page(viewport={"width": 390, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "?work=web-design&find=Phone+Sales#case-phone-sales")
                catalogue = page.get_by_role("article", name="Phone Sales", exact=True)
                market = page.get_by_role("article", name="Souqi — Marketplace")
                journey = catalogue.get_by_role("list", name="Choosing between two phones?")
                await expect(journey.get_by_role("listitem")).to_have_text([
                    "Find: Search by brand or model.",
                    "Compare: Pick two phones and compare them side by side.",
                    "Decide: Check the highlighted price drops before choosing.",
                ])
                await expect(catalogue.locator(".comparison-price-note")).to_contain_text("aren’t current offers")
                assert await journey.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and scripts:
                    await catalogue.locator(".comparison-example").screenshot(
                        path=output / "phone-sales-comparison-steps-390.png", animations="disabled")
                if scripts:
                    await expect(market).to_be_hidden()
                await catalogue.get_by_role("link", name="Need several sellers? See Souqi").press("Enter")
                await expect(page).to_have_url(re.compile(r"#case-souqi-marketplace$"))
                await expect(market.get_by_role("heading")).to_be_in_viewport()
                if scripts:
                    await expect(market).to_be_focused()
                    if engine.name == "webkit":
                        # Mimic a late gallery shift without fetching an external image.
                        shift = await page.add_style_tag(
                            content="html { overflow-anchor: none; } #case-souqi-marketplace { margin-top: 560px; }")
                        await expect(market.get_by_role("heading")).to_be_in_viewport(ratio=1)
                        await expect(market).to_be_focused()
                        await shift.evaluate("el => el.remove()")
                await expect(market.get_by_text("browse the harvest collection", exact=False)).to_be_visible()
                await expect(market.get_by_text("does not show a completed order or payment.", exact=False)).to_be_visible()
                decision = market.locator(".marketplace-owner-note")
                await expect(decision).to_be_visible()
                await expect(decision).to_contain_text("that seller or someone on your team")
                assert await decision.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and scripts:
                    await page.screenshot(path=output / "souqi-catalogue-jump-390.png", animations="disabled")
                    photo = market.locator("img")
                    await photo.scroll_into_view_if_needed()
                    await asyncio.wait_for(photo.evaluate("img => img.decode()"), timeout=10)
                    await market.screenshot(path=output / "souqi-marketplace-story-390.png", animations="disabled")
                await market.get_by_role("link", name="Just need a product catalogue? See Phone Sales").press("Enter")
                await expect(page).to_have_url(re.compile(r"#case-phone-sales$"))
                await expect(catalogue.get_by_role("heading")).to_be_in_viewport()
                await page.go_back()
                await expect(page).to_have_url(re.compile(r"#case-souqi-marketplace$"))
                if scripts:
                    await expect(market.get_by_role("heading")).to_be_in_viewport()
                    if engine.name == "firefox":
                        await page.screenshot(
                            path=output / "firefox-marketplace-back-390.png", animations="disabled")
                else:
                    # Native history may restore the source link's scroll position
                    # rather than scrolling to a heading above that link again.
                    await expect(market).to_be_in_viewport()
                await page.go_forward()
                await expect(page).to_have_url(re.compile(r"#case-phone-sales$"))
                await expect(catalogue).to_be_in_viewport()
                if scripts:
                    await expect(catalogue.get_by_role("heading")).to_be_in_viewport()
                    # Test discovery from the search page independently of the prior case anchor.
                    await page.goto(URL + "#projects")
                    await page.reload()
                    await page.get_by_role("searchbox", name="Find a project").fill("متجر متعدد البائعين")
                    await expect(market).to_be_visible()
                    await expect(catalogue).to_be_hidden()
                for anchor, label, project in (
                    ("case-phone-sales", "Plan a product catalogue", "Phone Sales"),
                    ("case-souqi-marketplace", "Plan a multi-seller marketplace", "Souqi — Marketplace"),
                ):
                    await page.goto(URL + "#" + anchor)
                    route = page.locator("#" + anchor).get_by_role("link", name=label)
                    await expect(route).to_be_visible()
                    actions = page.locator("#" + anchor + " .commerce-actions")
                    await expect(actions.get_by_role("link").first).to_have_text(re.compile(label))
                    await route.focus()
                    await expect(route).to_be_focused()
                    await page.keyboard.press("Tab")
                    site = actions.get_by_role("link", name=re.compile(r"^(View|Visit) website"))
                    await expect(site).to_be_focused()
                    await page.keyboard.press("Shift+Tab")
                    await expect(route).to_be_focused()
                    assert (await route.bounding_box())["height"] >= 44
                    if scripts and engine.name == "chromium":
                        await route.locator("..").screenshot(
                            path=output / f"{anchor}-enquiry-choice-390.png", animations="disabled")
                    await route.press("Enter")
                    await expect(page).to_have_url(URL + "#contact")
                    contact = page.locator("#contact")
                    example = contact.locator("#contact-example")
                    email = contact.get_by_role("link", name="Start a project email")
                    await expect(email).to_have_attribute("href", re.compile(r"^mailto:"))
                    if scripts:
                        await expect(example.locator("strong")).to_have_text(project)
                        await expect(example.get_by_role("link", name="Review this example")).to_have_attribute("href", "#" + anchor)
                        await expect(email).to_have_attribute("href", re.compile(r"I%20saw"))
                    else:
                        await expect(example).to_be_hidden()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} scripts={scripts}: reciprocal catalogue links and native browser history")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
