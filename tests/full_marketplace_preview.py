"""Keep the original Souqi frame intact, including its lower rows."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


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
                await page.goto((ROOT / "index.html").as_uri() + "#case-souqi-marketplace")
                frame = page.locator("#case-souqi-marketplace .project-card-img")
                await frame.scroll_into_view_if_needed()
                photo = frame.locator("img")
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                             arg=await photo.element_handle())
                action = frame.locator(".additional-preview-badge" if scripts else ".native-preview-badge")
                await expect(action).to_be_visible()
                expected_text = "Enlarge preview" if scripts else "Visit site"
                await expect(action).to_contain_text(expected_text)
                rect = """(img) => {
                    const b = img.getBoundingClientRect();
                    return [b.width, b.height - parseFloat(getComputedStyle(img).paddingTop), b.bottom,
                            img.naturalWidth, img.naturalHeight];
                }"""
                img_w, img_h, img_bottom, src_w, src_h = await photo.evaluate(rect)
                assert abs(img_h - (img_w * src_h / src_w)) < 1.5, (engine.name, width, img_h, img_w)
                assert (await action.bounding_box())["y"] >= img_bottom - 1, (engine.name, width, scripts)
                if engine.name == "chromium" and width == 390 and scripts:
                    await frame.screenshot(path=output / "souqi-full-preview-after-390.png", animations="disabled")
                    await frame.evaluate("el => el.classList.remove('project-live-preview--full')")
                    _, previous_h, previous_bottom, _, _ = await photo.evaluate(rect)
                    assert previous_h < img_h - 30
                    assert (await action.bounding_box())["y"] < previous_bottom
                    await frame.screenshot(path=output / "souqi-full-preview-before-390.png", animations="disabled")
                    await frame.evaluate("el => el.classList.add('project-live-preview--full')")
                    print(f"Chromium 390: image area {previous_h:.0f}px -> {img_h:.0f}px before the action")
                if scripts:
                    await frame.press("Enter")
                    await expect(page.get_by_role("dialog", name="Souqi — Marketplace")).to_be_visible()
                    await page.keyboard.press("Escape")
                    await expect(frame).to_be_focused()
                print(f"{engine.name} {width}px scripts={scripts}: full image and separate action")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
