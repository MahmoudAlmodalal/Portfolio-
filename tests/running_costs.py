"""Launch-cost guidance is readable and keyboard-operable without JavaScript."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = (
    ("en", "index.html", "#running-costs", "What might I pay for after launch?", "Optional services:"),
    ("ar", "ar.html", "#running-costs-ar", "شو ممكن أدفع بعد إطلاق الموقع؟", "خدمات اختيارية:"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for lang, file, selector, question, optional in SCENARIOS:
                    await page.goto((ROOT / file).as_uri())
                    panel = page.locator(selector)
                    summary = panel.locator("summary")
                    await expect(summary).to_have_text(question)
                    await expect(panel.locator("li").first).to_be_hidden()
                    await summary.focus()
                    await expect(summary).to_be_focused()
                    await page.keyboard.press("Enter")
                    assert await panel.evaluate("(node) => node.open")
                    await expect(panel.get_by_role("listitem")).to_have_count(3)
                    await expect(panel.get_by_text(optional, exact=True)).to_be_visible()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    assert await panel.evaluate("(node) => node.scrollWidth === node.clientWidth")
                    if engine.name == "chromium" and width == 390:
                        await panel.screenshot(path=output / f"launch-costs-{lang}-390.png", animations="disabled")
                    await page.keyboard.press("Space")
                    await expect(panel.locator("li").first).to_be_hidden()
                    await summary.press("Enter")
                    other = SCENARIOS[1] if lang == "en" else SCENARIOS[0]
                    other_lang, other_file, other_panel, other_question, other_optional = other
                    transfer = panel.get_by_role("link", name=(
                        "تكاليف التشغيل بالعربي" if lang == "en" else "Running costs in English"))
                    await expect(transfer).to_have_attribute("hreflang", other_lang)
                    expected_hash = other_panel + "-question"
                    await expect(transfer).to_have_attribute("href", other_file + expected_hash)
                    touched = await transfer.bounding_box()
                    assert touched and touched["height"] >= 44, (engine.name, width, lang, touched)
                    await transfer.press("Enter")
                    await expect(page).to_have_url((ROOT / other_file).as_uri() + expected_hash)
                    other_summary = page.locator(expected_hash)
                    await expect(other_summary).to_have_text(other_question)
                    await expect(other_summary).to_be_focused()
                    await other_summary.press("Enter")
                    await expect(page.locator(other_panel).get_by_text(other_optional, exact=True)).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px: keyboard opens and closes operating costs in both languages")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
