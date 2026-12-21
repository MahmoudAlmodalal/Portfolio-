"""Either language can open the matching event scenario rather than the gallery top."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PAGES = {lang: (ROOT / file).as_uri() for lang, file in (("en", "index.html"), ("ar", "ar.html"))}


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (320, True), (1440, True)):
                context = await browser.new_context(viewport={"width": width, "height": 880},
                                                    java_script_enabled=scripts, reduced_motion="reduce")
                await context.route("https://**/*", lambda route: route.abort())
                if width == 320:
                    await context.add_init_script("""(() => {
                        const apply = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!apply()) {
                            const observer = new MutationObserver(() => {
                                if (apply()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                page = await context.new_page()
                await page.goto(PAGES["en"] + "#event-publish-example-en")
                for source, target in (("en", "ar"), ("ar", "en")):
                    summary = page.locator("#event-publish-example-" + source)
                    body = summary.locator("..")
                    print(f"{engine.name} {width}px scripts={scripts}: {source} to {target}", flush=True)
                    if width == 320:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    await expect(summary, f"{engine.name} {width}px event link: {source}").to_be_in_viewport()
                    if engine.name == "webkit" and width == 320:
                        await page.screenshot(path=out / f"event-language-{source}-webkit-320.png",
                                              animations="disabled")
                    if not scripts:
                        await expect(body.locator("dd").last).to_be_hidden()
                        await summary.press("Enter")
                    await expect(body).to_have_attribute("open", "")
                    link = body.locator(".event-publish-language")
                    await expect(link).to_have_attribute("hreflang", target)
                    await expect(link).to_have_attribute("href",
                        ("ar.html" if target == "ar" else "index.html") + "#event-publish-example-" + target)
                    bounds = await link.bounding_box()
                    assert bounds and bounds["height"] >= 44 and bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= width + 1
                    if engine.name == "chromium" and width == 390 and scripts:
                        await link.screenshot(path=out / f"event-language-{source}-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(PAGES[target] + "#event-publish-example-" + target)
                await page.go_back()
                await expect(page).to_have_url(PAGES["ar"] + "#event-publish-example-ar")
                await context.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
