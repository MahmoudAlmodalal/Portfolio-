"""Open the matching Arabic case from the preview, never a generic landing page."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri()
AR = (ROOT / "ar.html").as_uri()
CASES = (
    ("2wash", "2Wash", "booking"),
    ("edutracker", "EduTracker", "edutracker"),
    ("clientmore", "clientMORE", "clientmore"),
    ("andalusia", "Andalusia CMS", "andalusia"),
    ("noor-al-huda", "Noor Al-Huda", "noor"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for slug, title, target in CASES:
                    origin = f"{EN}#case-{slug}"
                    await page.goto(origin)
                    card = page.locator(f"#case-{slug}")
                    await card.locator(".project-card-img").press("Enter")
                    dialog = page.get_by_role("dialog", name=title, exact=True)
                    arabic = dialog.get_by_role("link", name="المثال بالعربي", exact=True)
                    await expect(arabic).to_have_attribute("hreflang", "ar")
                    await expect(arabic).to_have_attribute("href", f"ar.html#example-{target}-ar")
                    if slug == "noor-al-huda":
                        note = dialog.locator("#lightbox-view-description")
                        await expect(note).to_have_text(
                            "This saved sign-in screen doesn’t show student records. "
                            "You can read the Arabic example without signing in."
                        )
                        assert await note.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                        sign_in = dialog.get_by_role("link", name="Open sign-in page")
                        await expect(sign_in).to_have_attribute("target", "_blank")
                        await expect(sign_in).to_have_class(re.compile(r"\bbtn-ghost\b"))
                        await expect(dialog).to_have_class(re.compile(r"\blightbox-prefers-case\b"))
                        assert await arabic.evaluate("el => getComputedStyle(el).backgroundColor") != (
                            await sign_in.evaluate("el => getComputedStyle(el).backgroundColor")
                        )
                        badge = arabic.locator(".case-language-code")
                        await expect(badge).to_have_css("background-color", "rgba(0, 0, 0, 0)")
                        contrast = await badge.evaluate(r"""el => {
                            const luminance = text => text.match(/\d+(?:\.\d+)?/g).slice(0, 3)
                                .map(Number).map(v => v / 255).map(v => v <= .04045
                                    ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
                                .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
                            const fg = luminance(getComputedStyle(el).color);
                            const bg = luminance(getComputedStyle(el.closest('a')).backgroundColor);
                            return (Math.max(fg, bg) + .05) / (Math.min(fg, bg) + .05);
                        }""")
                        assert contrast >= 4.5, (engine.name, width, contrast)
                    else:
                        await expect(dialog).not_to_have_class(re.compile(r"\blightbox-prefers-case\b"))
                    assert await arabic.evaluate("el => el.offsetHeight") >= 44
                    await arabic.focus()
                    if engine.name == "chromium" and slug == "andalusia" and width == 390:
                        await expect(dialog.locator("#lightbox-img")).to_be_visible()
                        await dialog.locator(".lightbox-footer").screenshot(
                            path=output / "gallery-arabic-switch-390.png", animations="disabled"
                        )
                    if engine.name == "chromium" and slug == "noor-al-huda" and width == 390:
                        await dialog.locator(".lightbox-footer").screenshot(
                            path=output / "noor-preview-arabic-link-390.png", animations="disabled"
                        )
                    await expect(arabic).to_be_focused()
                    if engine.name == "webkit" and slug == "andalusia" and width == 1440:
                        await dialog.locator(".lightbox-footer").screenshot(
                            path=output / "andalusia-preview-arabic-link-webkit-1440.png", animations="disabled"
                        )
                    await arabic.press("Enter")
                    await expect(page).to_have_url(f"{AR}#example-{target}-ar")
                    await expect(page.locator("html")).to_have_attribute("dir", "rtl")
                    await expect(page.locator(f"#example-{target}-ar h3")).to_be_in_viewport()
                    if engine.name == "webkit" and slug == "andalusia" and width == 1440:
                        await page.screenshot(path=output / "andalusia-arabic-arrival-webkit-1440.png",
                                              animations="disabled")
                    await page.go_back()
                    await expect(page).to_have_url(origin)
                    await expect(page.get_by_role("dialog")).to_have_count(0)
                await page.goto(EN + "#case-bookhaven")
                await page.locator("#case-bookhaven .project-card-img").press("Enter")
                untranslated = page.get_by_role("dialog", name="BookHaven", exact=True)
                await expect(untranslated).to_be_visible()
                await expect(untranslated.get_by_role("link", name="المثال بالعربي")).to_have_count(0)
                await page.close()
                print(f"{engine.name} {width}px: five exact Arabic destinations, browser Back, no stale link")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
