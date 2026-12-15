"""Keep selected saved screenshots intact with the enlargement action below."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("souqi-marketplace", "souqi", "Souqi — Marketplace", "Visit site"),
    ("bookflow-lms", "bookflow", "BookFlow LMS", "Open Arabic demo"),
    ("doc-sorter", "doc-sorter", "Doc-sorter", "Open demo page"),
)
RECT = """(frame, selector) => {
    const img = frame.querySelector('img');
    const b = img.getBoundingClientRect();
    const action = frame.querySelector(selector).getBoundingClientRect();
    return [b.width, b.height - parseFloat(getComputedStyle(img).paddingTop), b.bottom,
            img.naturalWidth, img.naturalHeight, action.top];
}"""


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              reduced_motion="reduce", java_script_enabled=scripts)
                await page.route("https://**/*", lambda route: route.abort())
                for slug, image_name, title, native_text in CASES:
                    target = URL + "#case-" + slug
                    await page.goto(target)
                    frame = page.locator(f"#case-{slug} .project-card-img")
                    await frame.scroll_into_view_if_needed()
                    photo = frame.locator("img")
                    await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                                 arg=await photo.element_handle())
                    badge = ".additional-preview-badge" if scripts else ".native-preview-badge"
                    action = frame.locator(badge)
                    await expect(action).to_be_visible()
                    await expect(action).to_contain_text("Enlarge preview" if scripts else native_text)
                    img_w, img_h, img_bottom, src_w, src_h, action_top = await frame.evaluate(RECT, badge)
                    case = (engine.name, width, scripts, slug)
                    assert abs(img_h - (img_w * src_h / src_w)) < 1.5, (case, img_h, img_w)
                    assert action_top >= img_bottom - 1, (case, action_top, img_bottom)
                    if engine.name == "chromium" and width == 390 and scripts:
                        await frame.screenshot(path=output / f"{image_name}-full-preview-after-390.png",
                                               animations="disabled")
                        await frame.evaluate("el => el.classList.remove('project-live-preview--full')")
                        _, previous_h, previous_bottom, _, _, previous_top = await frame.evaluate(RECT, badge)
                        if image_name == "souqi":
                            assert previous_h < img_h - 30
                        assert previous_top < previous_bottom, (case, previous_top, previous_bottom)
                        await frame.screenshot(path=output / f"{image_name}-full-preview-before-390.png",
                                               animations="disabled")
                        await frame.evaluate("el => el.classList.add('project-live-preview--full')")
                    if scripts:
                        await frame.press("Enter")
                        await expect(page.get_by_role("dialog", name=title, exact=True)).to_be_visible()
                        await page.keyboard.press("Escape")
                        await expect(frame).to_be_focused()
                    assert page.url == target
                    print(f"{engine.name} {width}px scripts={scripts} {slug}: image and action do not overlap")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
