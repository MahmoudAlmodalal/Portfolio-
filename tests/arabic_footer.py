"""Arabic header and footer routes work on mobile and desktop without scripts."""
import asyncio
import re
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                print(f"{engine.name} {width}px: checking footer routes", flush=True)
                for label, suffix, destination in (
                    ("ارجع لبداية الصفحة", "ar.html#hero-title", "#hero-title"),
                    ("أمثلة الأعمال بالعربي", "ar.html#samples", "#samples-heading"),
                    ("الخدمات", "ar.html#services-ar", "#examples-title"),
                    ("خطوات الشغل", "ar.html#process-ar", "#process-ar-heading"),
                    ("معرض الأعمال الكامل بالإنجليزي", "index.html#projects", "#projects h2"),
                ):
                    page = await browser.new_page(viewport={"width": width, "height": 600},
                                                  reduced_motion="reduce", java_script_enabled=False)
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto((ROOT / "ar.html").as_uri() + "#contact")
                    footer = page.get_by_role("contentinfo")
                    nav = footer.get_by_role("navigation", name="روابط آخر الصفحة")
                    link = nav.get_by_role("link", name=label, exact=True)
                    await link.scroll_into_view_if_needed()
                    assert await link.evaluate("link => link.offsetHeight") >= 44
                    if engine.name == "chromium" and label == "خطوات الشغل" and width in (390, 1440):
                        await footer.screenshot(path=output / f"arabic-footer-nav-{width}.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(re.compile(re.escape(suffix) + r"$"))
                    await expect(page.locator(destination)).to_be_in_viewport()
                    if suffix.startswith("ar.html"):
                        await expect(page.locator("#" + suffix.split("#")[1])).to_be_focused()
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    await page.close()
                page = await browser.new_page(viewport={"width": width, "height": 700},
                                              reduced_motion="reduce", java_script_enabled=False)
                await page.route("https://**/*", lambda route: route.abort())
                print(f"{engine.name} {width}px: checking header", flush=True)
                await page.goto((ROOT / "ar.html").as_uri(), wait_until="domcontentloaded")
                header = page.get_by_role("banner")
                top = header.get_by_role("navigation", name="التنقل الرئيسي")
                language = header.get_by_role("link", name="English", exact=True)
                await expect(language).to_have_attribute("hreflang", "en")
                await expect(language).to_have_attribute("href", "index.html")
                await expect(top.get_by_role("link")).to_have_text(
                    ["أمثلة الأعمال", "الخدمات", "كيف بنشتغل؟", "عني", "تواصل معي"])
                if width == 390:
                    assert await header.evaluate("""header => {
                        const mark = header.querySelector('.mark').getBoundingClientRect();
                        const language = header.querySelector('.language').getBoundingClientRect();
                        const nav = header.querySelector('nav').getBoundingClientRect();
                        const rows = new Set([...header.querySelectorAll('nav a')]
                          .map(link => Math.round(link.getBoundingClientRect().top)));
                        return Math.abs(mark.top - language.top) <= 1 &&
                          nav.top >= Math.max(mark.bottom, language.bottom) &&
                          language.right < mark.left && language.width >= 44 &&
                          language.height >= 44 && rows.size === 1;
                    }"""), (engine.name, width)
                    if engine.name == "chromium":
                        await header.screenshot(path=output / "arabic-compact-header-390.png",
                                                animations="disabled")
                if width == 320:
                    # Set the inline test style through the browser protocol; do
                    # not use the style-tag helper in a JS-disabled context.
                    print(f"{engine.name} {width}px: enlarging text", flush=True)
                    await page.evaluate(
                        "() => document.documentElement.style.setProperty('font-size', '200%', 'important')"
                    )
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                    assert await header.evaluate("""header => [...header.querySelectorAll('a')].every(link => {
                        const r = link.getBoundingClientRect();
                        return r.left >= -1 && r.right <= innerWidth + 1 && r.height >= 44;
                    })"""), (engine.name, width)
                    if engine.name == "chromium":
                        await header.screenshot(path=output / "arabic-compact-header-320-zoom.png",
                                                animations="disabled")
                about = top.get_by_role("link", name="عني", exact=True)
                await expect(about).to_have_attribute("href", "#about-ar")
                await about.focus()
                await expect(about).to_be_focused()
                # Check the CSS minimum independently and use layout CSS pixels
                # for the hit area. At fractional x offsets Firefox may return
                # 43.999992 for the 44px border box through getBoundingClientRect.
                await expect(about).to_have_css("min-inline-size", "44px")
                target = await about.evaluate("a => [a.offsetWidth, a.offsetHeight]")
                assert min(target) >= 44, (engine.name, width, target)
                if width == 390:
                    async def check_ring():
                        ring = await about.evaluate("""a => {
                            const style = getComputedStyle(a);
                            const here = a.getBoundingClientRect();
                            const siblings = [...a.parentElement.querySelectorAll('a')]
                                .filter(link => link !== a)
                                .map(link => link.getBoundingClientRect())
                                .filter(rect => Math.abs(rect.top - here.top) <= 1);
                            return {
                                width: parseFloat(style.outlineWidth),
                                offset: parseFloat(style.outlineOffset),
                                style: style.outlineStyle,
                                gap: Math.min(...siblings.map(rect =>
                                    Math.max(rect.left - here.right, here.left - rect.right)))
                            };
                        }""")
                        assert ring["style"] == "solid" and ring["width"] >= 2, (engine.name, ring)
                        assert ring["gap"] >= ring["width"] + ring["offset"] + 2, (engine.name, ring)
                    await check_ring()
                    if engine.name == "chromium":
                        await page.emulate_media(forced_colors="active")
                        assert await page.evaluate("matchMedia('(forced-colors: active)').matches")
                        await check_ring()
                        if width == 390:
                            await header.screenshot(path=output / "arabic-header-about-high-contrast-390.png",
                                                    animations="disabled")
                        await page.emulate_media(forced_colors="none")
                if engine.name == "chromium" and width in (390, 1440):
                    await header.screenshot(path=output / f"arabic-header-about-{width}.png",
                                            animations="disabled")
                await about.press("Enter")
                await expect(page).to_have_url(re.compile(r"ar\.html#about-ar$"))
                await expect(page.locator("#about-ar")).to_be_focused()
                await expect(page.locator("#about-ar-heading")).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.go_back()
                await expect(page).to_have_url(re.compile(r"ar\.html$"))
                services = top.get_by_role("link", name="الخدمات", exact=True)
                await expect(services).to_have_attribute("href", "#services-ar")
                await services.focus()
                await expect(services).to_be_focused()
                assert await services.evaluate("""link => {
                    const r = link.getBoundingClientRect();
                    return r.left >= -1 && r.right <= innerWidth + 1 && r.height >= 44;
                }""")
                if engine.name == "chromium" and width in (390, 1440):
                    await top.screenshot(path=output / f"arabic-header-services-{width}.png",
                                         animations="disabled")
                await services.press("Enter")
                await expect(page).to_have_url(re.compile(r"ar\.html#services-ar$"))
                await expect(page.locator("#services-ar")).to_be_focused()
                await expect(page.locator("#examples-title")).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px without scripts: footer headings and header Services route")
            await browser.close()


if __name__ == "__main__":
    async def bounded_main():
        await asyncio.wait_for(main(), timeout=150)

    asyncio.run(bounded_main())
