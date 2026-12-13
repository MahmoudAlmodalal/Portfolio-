"""Verify every rendered portfolio card, including the collapsed gallery."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"capture", "concept", "mockup"}


async def check_gallery(browser, width):
    page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
    await page.goto((ROOT / "index.html").as_uri() + "#projects")
    cards = page.locator(".project-card")
    await expect(cards).to_have_count(24)
    await page.locator("#projects-toggle-btn").click()
    await expect(page.locator(".project-card:visible")).to_have_count(24)
    checked = []
    for card in await cards.all():
        title = (await card.locator(".project-title").text_content()).strip()
        image = card.locator("img").first
        await image.scroll_into_view_if_needed()
        dimensions = await image.evaluate("""async img => {
            await img.decode();
            const b = img.getBoundingClientRect();
            return {width: img.naturalWidth, height: img.naturalHeight, left: b.left, right: b.right};
        }""")
        assert dimensions["width"] and dimensions["height"], (title, dimensions)
        assert 0 <= dimensions["left"] and dimensions["right"] <= width + 1, (title, dimensions)
        assert (await image.get_attribute("alt")).strip(), title
        assert await card.locator(".project-media-type").get_attribute("data-preview-type") in LABELS, title
        checked.append(title)
    assert len(set(checked)) == 24
    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
    if width in (390, 1440):
        example = cards.filter(has=page.get_by_role("heading", name="Itqan Quranic CMS", exact=True))
        await example.screenshot(path=ROOT / "qa-artifacts" / f"complete-gallery-{width}.png", animations="disabled")
    print(f"{width}px: all {len(checked)} project thumbnails decoded and fit their view; descriptions and media labels present")
    await page.close()


async def main():
    (ROOT / "qa-artifacts").mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(args=["--no-sandbox"])
        for width in (320, 390, 768, 1440):
            await check_gallery(browser, width)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
