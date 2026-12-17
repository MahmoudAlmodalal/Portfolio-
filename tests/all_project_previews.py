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
    guide = page.locator(".preview-guide")
    summary = guide.locator("summary")
    await expect(guide.locator("dl")).to_be_hidden()
    await summary.scroll_into_view_if_needed()
    assert (await summary.bounding_box())["height"] >= 44
    await summary.focus()
    await page.keyboard.press("Enter")
    await expect(guide.locator("dt")).to_have_text(["Website screenshot", "Concept illustration", "Presentation mockup"])
    await expect(guide.locator("dl")).to_be_visible()
    guide_labels = set(await guide.locator("[data-guide-label]").all_text_contents())
    card_labels = set(await cards.locator(".project-media-type").all_text_contents())
    assert guide_labels == card_labels and len(guide_labels) == 7, (guide_labels, card_labels)
    await expect(guide.locator("li").filter(has_text="Sign-in screen")).to_contain_text("not private records or a demo")
    await expect(guide.locator("li").filter(has_text="Project guide screenshot")).to_contain_text("not a running app")
    print(f"{width}px: guide explains all {len(guide_labels)} labels shown by the 24 cards")
    if width in (390, 1440):
        await guide.screenshot(path=ROOT / "qa-artifacts" / f"preview-label-guide-{width}.png", animations="disabled")
    await page.keyboard.press("Enter")
    await expect(guide.locator("dl")).to_be_hidden()
    await page.locator("#projects-toggle-btn").click()
    await expect(page.locator(".project-card:visible")).to_have_count(24)
    checked = []
    for card in await cards.all():
        title = (await card.locator(".project-title").text_content()).strip()
        assert await card.evaluate("el => el.tagName") == "ARTICLE", title
        await expect(card).to_have_accessible_name(title)
        matches = page.locator("#projects").get_by_role("article", name=title, exact=True)
        await expect(matches).to_have_count(1)
        image = card.locator("img").first
        await image.scroll_into_view_if_needed()
        dimensions = await image.evaluate("""async img => {
            await img.decode();
            const b = img.getBoundingClientRect();
            return {
                width: img.naturalWidth, height: img.naturalHeight, left: b.left, right: b.right,
                declaredWidth: Number(img.getAttribute('width')), declaredHeight: Number(img.getAttribute('height')),
                fit: getComputedStyle(img).objectFit
            };
        }""")
        assert dimensions["width"] and dimensions["height"], (title, dimensions)
        assert 0 <= dimensions["left"] and dimensions["right"] <= width + 1, (title, dimensions)
        assert (await image.get_attribute("alt")).strip(), title
        card_note = card.locator(":scope > .case-access-note")
        if await card_note.count():
            actions = card.locator(":scope > .project-actions")
            note_box, actions_box = await card_note.bounding_box(), await actions.bounding_box()
            assert note_box["y"] + note_box["height"] <= actions_box["y"] + 1, (title, width)
            ordered = await card_note.evaluate(
                "el => el.nextElementSibling.classList.contains('project-actions')"
            )
            assert ordered, title
            if width <= 390:
                assert await actions.evaluate("el => parseFloat(getComputedStyle(el).rowGap)") < 6
        contextual_return = card.locator(".preview-guide-return")
        if await contextual_return.count():
            assert title in ("Doc-sorter", "MySellProject (Shell)"), title
            await expect(contextual_return).to_be_hidden()
        for action in await card.locator(
            ".case-secondary-actions a.project-link, "
            ".project-actions:not(.case-actions) a.project-link:not(.preview-guide-return)"
        ).all():
            style = await action.evaluate("""el => {
                const css = getComputedStyle(el);
                const box = el.getBoundingClientRect();
                return {font: parseFloat(css.fontSize), decoration: css.textDecorationLine,
                        height: box.height, left: box.left, right: box.right};
            }""")
            assert style["font"] >= 13 and "underline" in style["decoration"], (title, style)
            assert style["height"] >= 44 and 0 <= style["left"] and style["right"] <= width + 1, (title, style)
        kind = await card.locator(".project-media-type").get_attribute("data-preview-type")
        assert kind in LABELS, title
        if kind == "mockup":
            assert dimensions["fit"] == "contain", (title, dimensions)
            if await image.get_attribute("srcset"):
                # Width descriptors make naturalWidth density-corrected for the
                # selected thumbnail. Verify both its shape and the original size.
                original = await image.evaluate("""async img => {
                    const original = new Image();
                    original.src = img.src;
                    await original.decode();
                    return [original.naturalWidth, original.naturalHeight];
                }""")
                expected_height = dimensions["width"] * original[1] / original[0]
                assert abs(dimensions["height"] - expected_height) <= 1, (title, dimensions, original)
            else:
                original = [dimensions["width"], dimensions["height"]]
            assert [dimensions["declaredWidth"], dimensions["declaredHeight"]] == original, (title, dimensions, original)
        checked.append(title)
    assert len(set(checked)) == 24
    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
    if width == 390:
        action_card = page.locator("#case-doc-sorter")
        await action_card.locator("img").scroll_into_view_if_needed()
        await action_card.locator("img").evaluate("img => img.decode()")
        await action_card.screenshot(path=ROOT / "qa-artifacts" / "readable-project-links-390.png", animations="disabled")
        frame = page.locator("#case-electricalpower-voltgrid .project-card-img")
        await frame.scroll_into_view_if_needed()
        await frame.locator("img").evaluate("img => img.decode()")
        art = await frame.locator("img").evaluate("""img => {
            const r = img.getBoundingClientRect();
            return {height: r.height, width: r.width, aspect: img.naturalWidth / img.naturalHeight};
        }""")
        clipped = 1 - art["height"] / (art["width"] / art["aspect"])
        assert clipped > .15, (art, clipped)
        cover = await page.add_style_tag(content="#case-electricalpower-voltgrid .project-card-img img{ object-fit: cover!important }")
        await frame.screenshot(path=ROOT / "qa-artifacts" / "mockup-crop-before-390.png", animations="disabled")
        await cover.evaluate("el => el.remove()")
        await frame.screenshot(path=ROOT / "qa-artifacts" / "mockup-crop-after-390.png", animations="disabled")
        print(f"VoltGrid at 390px: old cover crop removed {clipped:.1%} of source height; new contain shows full image")
    if width in (390, 1440):
        example = cards.filter(has=page.get_by_role("heading", name="Itqan Quranic CMS", exact=True))
        await example.screenshot(path=ROOT / "qa-artifacts" / f"complete-gallery-{width}.png", animations="disabled")
    print(f"{width}px: all {len(checked)} named project articles and thumbnails checked; descriptions and media labels present")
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
