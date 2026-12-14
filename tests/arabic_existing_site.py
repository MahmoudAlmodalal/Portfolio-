"""Check that an Arabic visitor can describe a repair without using scripts."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for name, engine in (("chromium", p.chromium), ("firefox", p.firefox), ("webkit", p.webkit)):
            browser = await engine.launch()
            for width in (320, 390, 1440):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=False, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto((ROOT / "ar.html").as_uri() + "#process-ar")
                card = page.locator("#improve-existing-ar")
                title = card.locator("summary")
                email = card.get_by_role("link", name="جهّز رسالة عن المشكلة")
                await expect(email).to_be_hidden()
                await title.focus()
                await title.press("Enter")
                await expect(card).to_have_attribute("open", "")
                await expect(card.get_by_text("رسالة تأكيد", exact=False)).to_be_visible()
                check = card.locator(".repair-verification")
                await expect(check).to_contain_text("إذا فيه نسخة تجريبية")
                await expect(check).to_contain_text("مين يوافق قبل ما ننشر التعديل")
                await title.press("Tab")
                await expect(email).to_be_focused()
                height = (await email.bounding_box())["height"]
                assert height >= 44, (name, width, height)
                await expect(email).to_have_accessible_description(
                    "بتفتح مسودة بالبريد تقدر تعدّلها. ما بتنرسل تلقائيًا."
                )
                destination = urlsplit(await email.get_attribute("href"))
                assert (destination.scheme, destination.path) == ("mailto", "ghg17273@gmail.com")
                fields = parse_qs(destination.query)
                assert fields["subject"] == ["تحسين موقع أو أداة موجودة"]
                assert fields["body"][0].splitlines()[2:] == [
                    "رابط الصفحة إن كان عامًا:", "شو بيصير حاليًا؟", "شو المفروض يصير بدل هيك؟",
                    "نوع الجهاز أو المتصفح (اختياري):"
                ]
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                # Inspect the native link without launching any mail client or sending anything.
                if name == "chromium" and width in (390, 1440):
                    await card.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(card).to_be_in_viewport(ratio=1)
                    await card.screenshot(path=output / f"arabic-existing-site-{width}.png", animations="disabled")
                await page.close()
            print(f"{name}: 320/390/1440px, no scripts; keyboard opens repair example and reveals a correctly filled mailto")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
