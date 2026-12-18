"""Client contact stays in the contact section when changing language."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#contact"
AR = (ROOT / "ar.html").as_uri() + "#contact"


async def check_focus_spacing(link):
    await expect(link).to_have_css("outline-style", "solid")
    above, below = await link.evaluate("""link => {
        const box = link.getBoundingClientRect();
        const style = getComputedStyle(link);
        const focusEdge = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
        const note = document.getElementById("contact-email-note").getBoundingClientRect();
        const heading = document.getElementById("contact-brief-title").getBoundingClientRect();
        return [box.top - focusEdge - note.bottom, heading.top - box.bottom - focusEdge];
    }""")
    assert min(above, below) >= 4, f"focus ring gap above/below: {above:.1f}px / {below:.1f}px"
    return above, below


async def check_arabic_examples(page, output, engine):
    form = page.locator("#brief-form")
    await expect(form).to_be_visible()
    fields = form.locator(":is(input, textarea)[placeholder]")
    await expect(fields).to_have_count(3)
    description = form.locator("textarea#brief-need[placeholder]")
    await expect(description).to_have_count(1)
    await expect(description).to_have_value("")
    await expect(description).to_have_css("direction", "rtl")
    contrast = """input => {
        const canvas = Object.assign(document.createElement('canvas'), {width: 1, height: 1});
        const ctx = canvas.getContext('2d', {willReadFrequently: true});
        const sample = (color, opacity, background) => {
            ctx.clearRect(0, 0, 1, 1);
            ctx.globalAlpha = 1;
            ctx.fillStyle = background;
            ctx.fillRect(0, 0, 1, 1);
            ctx.globalAlpha = opacity;
            ctx.fillStyle = color;
            ctx.fillRect(0, 0, 1, 1);
            return Array.from(ctx.getImageData(0, 0, 1, 1).data).slice(0, 3);
        };
        const luminance = rgb => rgb.map(c => c / 255).map(v => v <= .04045
            ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
            .reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0);
        const bg = getComputedStyle(input).backgroundColor;
        const placeholder = getComputedStyle(input, '::placeholder');
        const background = luminance(sample(bg, 1, bg));
        const text = luminance(sample(placeholder.color, parseFloat(placeholder.opacity), bg));
        return (Math.max(background, text) + .05) / (Math.min(background, text) + .05);
    }"""
    if engine == "webkit":
        # WebKit can report the host text color rather than the pseudo-element color.
        await form.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
        old = await page.add_style_tag(content=".brief-form :is(input, textarea)::placeholder {color: revert; opacity: revert;}")
        await page.screenshot(path=output / "webkit-arabic-examples-default-390.png", animations="disabled")
        await old.evaluate("el => el.remove()")
        await page.screenshot(path=output / "webkit-arabic-examples-readable-390.png", animations="disabled")
        return
    ratios = [await field.evaluate(contrast) for field in await fields.all()]
    assert min(ratios) >= 4.5, (engine, ratios)
    print(f"{engine}: all 3 Arabic placeholders at 390px: minimum {min(ratios):.2f}:1")


async def check_contact(browser, engine):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    for width in ((320, 390, 1440) if engine == "chromium" else (390, 1440)):
        for scripts in (False, True):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(EN)

            for target, label, language, heading in (
                (AR, "تواصل بالعربي", "ar", "شو بدك يصير أسهل في مشروعك؟"),
                (EN, "Contact in English", "en", "What would make work easier?"),
            ):
                contact = page.locator("section#contact")
                link = contact.get_by_role("link", name=label, exact=True)
                await expect(link).to_have_attribute("lang", language)
                await expect(link).to_have_attribute("hreflang", language)
                if target == EN:
                    await expect(link).to_have_accessible_description(
                        "إذا كتبت مسودة، انسخها قبل ما تبدّل اللغة. النص ما بينتقل للصفحة الإنجليزية.")
                    switch = contact.locator(".contact-language-switch")
                    await expect(switch.locator("#contact-language-draft-ar")).to_be_visible()
                    assert await switch.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if width == 390 and scripts and engine == "chromium":
                        await switch.screenshot(path=output / "contact-language-copy-first-390.png",
                                                animations="disabled")
                await link.scroll_into_view_if_needed()
                height = (await link.bounding_box())["height"]
                assert height >= 44, (engine, width, scripts, label, height)
                await link.focus()
                # Native focus can land at a fractional viewport boundary.
                # Require the control to be visible there, then verify full
                # visibility once framed away from the edge.
                await expect(link).to_be_in_viewport(ratio=.98)
                await link.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                await expect(link).to_be_in_viewport(ratio=1)
                await expect(link).to_be_focused()
                if target == AR:
                    gaps = await check_focus_spacing(link)
                    print(f"{engine} {width}px scripts={scripts}: clear space around focus ring (top={gaps[0]:.1f}px, bottom={gaps[1]:.1f}px)")
                    if engine == "chromium" and width == 390 and scripts:
                        await link.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                        await page.screenshot(path=output / "contact-language-focus-spacing-390.png",
                                              animations="disabled")
                        zoom = await page.add_style_tag(content="html {font-size: 200% !important;}")
                        await check_focus_spacing(link)
                        assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                        await zoom.evaluate("style => style.remove()")
                if width == 390 and scripts:
                    filename = f"contact-switch-to-{language}-390.png" if engine == "chromium" else (
                        f"{engine}-contact-switch-to-{language}-390.png"
                    )
                    await page.screenshot(path=output / filename, animations="disabled")
                await link.press("Enter")
                await expect(page).to_have_url(target)
                await expect(page.locator("html")).to_have_attribute("lang", language)
                await expect(contact.get_by_role("heading", name=heading, exact=True)).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if target == AR and width == 390 and scripts:
                    await check_arabic_examples(page, output, engine)

            await page.go_back()
            await expect(page).to_have_url(AR)
            assert (await page.locator("#arabic-contact-email").get_attribute("href")).startswith("mailto:")
            print(f"{engine} {width}px scripts={scripts}: both contact-language links and browser Back passed")
            await page.close()


async def main():
    async with async_playwright() as p:
        for engine, browser_type in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await browser_type.launch(**({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
            await check_contact(browser, engine)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
