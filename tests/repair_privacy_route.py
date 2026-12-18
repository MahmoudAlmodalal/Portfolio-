"""People reporting a site issue can find the data-sharing advice directly."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("ar", "ar.html", "repair-question-ar", "share-safely-ar", "لا تبعث كلمة مرور حسابك"),
    ("en", "index.html", "existing-site-repair", "share-safely-en", "Don’t share your password"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for lang, name, repair_id, privacy_id, advice in CASES:
                    source = (ROOT / name).as_uri()
                    await page.goto(source + "#" + repair_id)
                    summary = page.locator("#" + repair_id)
                    panel = summary.locator("..")
                    if await panel.get_attribute("open") is None:
                        await summary.focus()
                        await summary.press("Enter")
                    await expect(panel).to_have_attribute("open", "")
                    route = panel.locator(".repair-privacy-route")
                    await expect(route).to_have_attribute("href", "#" + privacy_id)
                    await route.focus()
                    box = await route.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    await route.press("Enter")
                    await expect(page).to_have_url(source + "#" + privacy_id)
                    privacy = page.locator("#" + privacy_id)
                    await expect(privacy).to_be_in_viewport()
                    destination = privacy.locator("..")
                    if await destination.get_attribute("open") is None:
                        await privacy.focus()
                        await privacy.press("Enter")
                    await expect(destination).to_have_attribute("open", "")
                    await expect(destination).to_contain_text(advice)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and width == 390:
                        await destination.screenshot(path=output / f"repair-share-safely-{lang}-390.png",
                                                     animations="disabled")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
