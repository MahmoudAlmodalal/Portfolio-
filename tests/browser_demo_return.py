"""The browser-demo menu and each corresponding card have reciprocal routes."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
CASES = (
    ("Look up a sample book", "case-bookflow-lms"),
    ("See where files would go", "case-doc-sorter"),
    ("Plan a sample task", "case-taskflow-workspace"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, enlarged in ((390, False, False), (390, True, False),
                                               (320, True, True), (1440, True, False)):
                page = await browser.new_page(viewport={"width": width, "height": 880},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                start = HOME + ("?work=ai&find=clientMORE" if scripts else "") + "#browser-demo-title"
                await page.goto(start)
                if enlarged:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                menu = page.get_by_role("navigation", name="Examples you can try in a browser")
                heading = menu.get_by_role("heading", name="Examples you can try in a browser")
                for label, slug in CASES:
                    print(f"{engine.name} width={width} scripts={scripts} case={slug}", flush=True)
                    entry = menu.get_by_role("link", name=label, exact=True)
                    await entry.press("Enter")
                    await expect(page).to_have_url(re.compile(r"#" + re.escape(slug) + r"$"))
                    card = page.locator("#" + slug)
                    await expect(card).to_be_focused()
                    if scripts:
                        await expect(card.locator(".project-title")).to_be_in_viewport()
                    return_link = card.get_by_role("link", name="Back to the browser demos", exact=True)
                    await expect(return_link).to_have_attribute("href", "#browser-demo-title")
                    box = await return_link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
                    if engine.name == "chromium" and scripts and width in (390, 1440) and slug == CASES[-1][1]:
                        # Move keyboard focus off the card before framing its
                        # actions; the page then stops keeping the title in view.
                        await return_link.focus()
                        await expect(return_link).to_be_focused()
                        actions = return_link.locator("..")
                        await return_link.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                        await expect(return_link).to_be_in_viewport(ratio=1)
                        await expect(card).to_have_css("opacity", "1")
                        await actions.screenshot(
                            path=output / f"browser-demo-return-{width}.png", animations="disabled")
                    await return_link.press("Enter")
                    await expect(page).to_have_url(re.compile(r"#browser-demo-title$"))
                    await expect(heading).to_be_focused()
                    await expect(heading).to_be_in_viewport()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
