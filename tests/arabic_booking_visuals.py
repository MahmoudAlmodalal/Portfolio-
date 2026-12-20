"""Arabic visitors can compare the saved booking screen and the workflow illustration."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "ar.html").as_uri()


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width in (390, 320, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(HOME + "#example-booking-ar")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                trigger = page.locator("#example-booking-ar [data-sample-original]")
                await trigger.press("Enter")
                dialog = page.get_by_role("dialog", name="معاينة: 2Wash")
                switch = dialog.get_by_role("group", name="صور رحلة الحجز")
                customer = switch.get_by_role("button", name="لقطة العميل")
                center = switch.get_by_role("button", name="رسم رحلة المركز")
                image = dialog.locator("#sample-zoom-image")
                original = dialog.locator("#sample-zoom-original")
                await expect(customer).to_have_attribute("aria-pressed", "true")
                await expect(image).to_be_visible()
                await center.press("Enter")
                await expect(center).to_be_focused()
                await expect(center).to_have_attribute("aria-pressed", "true")
                await expect(customer).to_have_attribute("aria-pressed", "false")
                await expect(image).to_be_visible()
                await expect(image).to_have_attribute("src", "images/illustrations/car-care-queue-ar.svg")
                await expect(original).to_have_attribute("href", "images/illustrations/car-care-queue-ar.svg")
                await expect(dialog.locator("#sample-zoom-caption")).to_contain_text("مش لقطة من لوحة حجوزات حيّة")
                assert await switch.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await dialog.screenshot(path=out / "arabic-booking-visual-390.png", animations="disabled")
                await customer.press("Enter")
                await expect(image).to_have_attribute("src", (ROOT / "images/live/2wash.webp").as_uri())
                await expect(image).to_be_visible()
                await page.keyboard.press("Escape")
                await expect(trigger).to_be_focused()
                await page.locator("#example-edutracker-ar [data-sample-original]").press("Enter")
                await expect(page.locator("#booking-visual-chooser")).to_be_hidden()
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
