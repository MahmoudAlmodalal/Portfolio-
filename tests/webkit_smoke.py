"""Check core portfolio browsing in Playwright WebKit, not on physical Safari."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "qa-artifacts"
URL = (ROOT / "index.html").as_uri()


async def main():
    ARTIFACTS.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.webkit.launch()
        for name, width, height in (("desktop", 1440, 900), ("narrow", 390, 844)):
            page = await browser.new_page(
                viewport={"width": width, "height": height},
                has_touch=name == "narrow",
                reduced_motion="reduce",
            )
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(URL)
            await expect(page.get_by_role("heading", level=1)).to_have_accessible_name("Software for busy teams.")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.get_by_role("link", name="See selected work").click()
            await expect(page).to_have_url(URL + "#projects")
            await page.get_by_role("searchbox", name="Find a project").fill("حجز")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["2Wash"])
            await page.get_by_role("link", name="View 2Wash previews").click()
            overlay = page.get_by_role("dialog", name="2Wash")
            await expect(overlay).to_be_visible()
            caption = overlay.locator("#lightbox-view-description")
            await expect(caption).to_contain_text("Saved website screenshot:")
            controls = overlay.get_by_role("group", name="Preview navigation")
            await controls.get_by_role("button", name="Next preview").click()
            await expect(caption).to_contain_text("Illustration, not a live dashboard:")
            await expect(overlay.locator("#lightbox-view-label")).to_have_text("Preview 2 of 2: Partner workflow illustration")
            picture = overlay.locator('#lightbox-img[src$="car-care-queue.svg"]')
            await expect(picture).to_be_visible()
            assert await picture.evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
            await page.wait_for_timeout(220)
            if name == "desktop":
                await page.screenshot(path=ARTIFACTS / "webkit-desktop-portfolio-gallery.png", animations="disabled")
            else:
                await overlay.locator(".lightbox-caption").screenshot(
                    path=ARTIFACTS / "webkit-mobile-workflow-illustration-caption.png", animations="disabled"
                )
            await overlay.get_by_role("button", name="Close visual preview").click()
            await expect(overlay).to_be_hidden()
            await page.get_by_role("link", name="نبذة بالعربي").click()
            await expect(page.locator("html")).to_have_attribute("dir", "rtl")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.get_by_role("link", name="احكِ لي عن مشروعك").click()
            await page.get_by_label("مين رح يستخدمه؟").fill("فريق متجر")
            await page.get_by_label("شو المهمة اللي بدك تسهّلها؟").fill("متابعة طلبات العملاء")
            await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
            await expect(page.locator("#brief-draft")).to_be_visible()
            assert "متابعة طلبات العملاء" in await page.locator("#brief-draft").input_value()
            if name == "narrow":
                await page.locator("#brief-preview").screenshot(path=ARTIFACTS / "webkit-narrow-arabic-enquiry.png", animations="disabled")
            assert not errors, errors
            print(f"WebKit {width}x{height}: search, image gallery, RTL and local Arabic draft passed")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
