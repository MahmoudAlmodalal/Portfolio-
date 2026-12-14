"""Verify that each social image tag resolves to a browser-decodable, local JPEG."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for page_name, image_name, locale in (
            ("ar.html", "portfolio-share-ar.jpg", "ar_PS"),
            ("index.html", "portfolio-share.jpg", "en_US"),
        ):
            page = await browser.new_page(viewport={"width": 1200, "height": 630},
                                          java_script_enabled=False)
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto((ROOT / page_name).as_uri())
            source = await page.locator('meta[property="og:image"]').get_attribute("content")
            url = urlsplit(source)
            assert (url.scheme, url.netloc, url.path) == (
                "https", "mahmoud-almoudalal.me", f"/images/{image_name}"
            )
            alt = page.locator('meta[property="og:image:alt"]')
            if page_name == "ar.html":
                await expect(alt).to_have_attribute("content", "محمود المدلل | تطوير مواقع الحجز وأدوات الفرق وأتمتة المهام")
                await expect(page.locator('meta[property="og:locale"]')).to_have_attribute("content", locale)
                await expect(page.locator('meta[name="twitter:image"]')).to_have_attribute("content", source)
                await expect(page.locator('meta[name="twitter:card"]')).to_have_count(1)
            else:
                await expect(alt).to_have_attribute("content", "Mahmoud Almodalal, Product Engineer. Software for busy teams.")
            await expect(page.locator('meta[property="og:image:type"]')).to_have_attribute("content", "image/jpeg")
            local_image = ROOT / url.path.lstrip("/")
            assert local_image.stat().st_size < 90_000
            await page.goto(local_image.as_uri())
            size = await page.locator("img").evaluate("img => [img.naturalWidth, img.naturalHeight]")
            assert size == [1200, 630], (page_name, size)
            await page.screenshot(path=output / f"social-share-browser-{page_name.rsplit('.', 1)[0]}.png")
            print(f"{page_name}: correct language metadata and 1200×630 {local_image.stat().st_size} byte JPEG")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
