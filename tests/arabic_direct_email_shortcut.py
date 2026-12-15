"""The Arabic contact block can reveal the address without opening email."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "ar.html").as_uri()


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
                if width == 320:
                    await page.add_init_script("""(() => {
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
                await page.goto(URL + "#contact")
                if width == 320:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                if scripts:
                    await page.get_by_label("مين رح يستخدمه؟").fill("فريق صغير")
                shortcut = page.get_by_role("link", name="شوف البريد المباشر بدون تعبئة النموذج")
                await shortcut.scroll_into_view_if_needed()
                await shortcut.focus()
                await expect(shortcut).to_be_focused()
                box = await shortcut.bounding_box()
                assert box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1, (
                    engine.name, width, scripts, box)
                if engine.name == "firefox" and width == 390:
                    await shortcut.screenshot(path=output / "arabic-direct-email-firefox-390.png", animations="disabled")
                if engine.name == "chromium" and width == 390:
                    await shortcut.screenshot(path=output / "arabic-direct-email-shortcut-390.png",
                                              animations="disabled")
                await shortcut.press("Enter")
                await expect(page).to_have_url(URL + "#direct-email-ar")
                group = page.get_by_role("group", name="البريد المباشر")
                await expect(group).to_be_focused()
                await expect(group).to_be_in_viewport()
                await page.keyboard.press("Tab")
                email = group.get_by_role("link")
                await expect(email).to_be_focused()
                await expect(email).to_have_attribute("href", "mailto:ghg17273@gmail.com")
                await expect(page).to_have_url(URL + "#direct-email-ar")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if scripts:
                    await expect(page.get_by_label("مين رح يستخدمه؟")).to_have_value("فريق صغير")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: reveal address without email or losing input")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
