"""An old clipboard response must not announce or show a stale results link."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            page = await browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto((ROOT / "index.html").as_uri() + "?find=appointment#projects")
            await page.evaluate("""() => {
                window.shareAttempts = [];
                Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
                    writeText: value => new Promise((resolve, reject) => {
                        window.shareAttempts.push({value, resolve, deny: () => reject(new Error('QA permission denied'))});
                    })
                }});
            }""")
            button = page.get_by_role("button", name="Copy results link")
            category_share = page.get_by_role("button", name="Copy category only")
            search = page.get_by_role("searchbox", name="Find a project")
            status = page.locator("#project-share-status")
            fallback = page.locator("#project-share-fallback")
            field = page.locator("#project-share-url")

            scope = page.locator("#project-share-scope")
            await expect(scope).to_be_visible()
            await expect(category_share).to_be_hidden()
            await expect(button).to_have_accessible_description("Copying the results link includes your search text.")
            await button.click()
            await page.wait_for_function("window.shareAttempts.length === 1")
            await search.fill("حضور")
            await expect(page.locator("#case-edutracker")).to_be_visible()
            assert parse_qs(urlsplit(await page.evaluate("window.shareAttempts[0].value")).query) == {
                "find": ["appointment"]
            }
            await page.evaluate("window.shareAttempts[0].deny()")
            await expect(fallback).to_be_hidden()
            await expect(status).to_be_empty()
            await expect(search).to_be_focused()

            # If two requests are pending, even an older success must not hide the latest fallback.
            await button.click()
            await page.wait_for_function("window.shareAttempts.length === 2")
            await button.click()
            await page.wait_for_function("window.shareAttempts.length === 3")
            await page.evaluate("window.shareAttempts[2].deny()")
            await expect(fallback).to_be_visible()
            await expect(field).to_be_focused()
            current = await field.input_value()
            assert parse_qs(urlsplit(current).query) == {"find": ["حضور"]}
            await page.evaluate("window.shareAttempts[1].resolve()")
            await expect(fallback).to_be_visible()
            await expect(status).to_have_text("Copy the results link below.")
            await expect(field).to_have_accessible_name("Results link to copy")
            await expect(field).to_have_value(current)
            if engine.name == "chromium":
                finder = page.locator(".project-discovery")
                await finder.scroll_into_view_if_needed()
                await finder.screenshot(path=output / "share-current-results-390.png", animations="disabled")
            await page.get_by_role("button", name="Business tools", exact=True).click()
            await expect(button).to_have_accessible_description("Copying the results link includes your search text and selected category.")
            await expect(category_share).to_have_accessible_description(
                "Category-only links leave out what you typed.")
            await category_share.press("Enter")
            await page.wait_for_function("window.shareAttempts.length === 4")
            await page.evaluate("window.shareAttempts[3].deny()")
            await expect(status).to_have_text("Copy the category link below. It leaves out search text.")
            await expect(field).to_have_accessible_name("Category-only link to copy")
            await expect(field).to_be_focused()
            assert parse_qs(urlsplit(await field.input_value()).query) == {"work": ["business"]}
            await expect(search).to_have_value("حضور")
            await expect(page.locator("#case-edutracker")).to_be_visible()
            assert (await category_share.bounding_box())["height"] >= 44
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if engine.name == "chromium":
                await page.locator(".project-discovery").screenshot(
                    path=output / "share-category-only-390.png", animations="disabled")
                await page.set_viewport_size({"width": 1440, "height": 900})
                await page.locator(".project-discovery").screenshot(
                    path=output / "share-category-only-1440.png", animations="disabled")
            await search.fill("« ، ؟ »")
            await expect(category_share).to_be_hidden()
            category_link = page.get_by_role("button", name="Copy category link", exact=True)
            await expect(button).to_be_hidden()
            await expect(category_link).to_be_visible()
            await expect(category_link).to_have_accessible_description(
                "This link opens the selected category without search text.")
            await category_link.press("Enter")
            await page.wait_for_function("window.shareAttempts.length === 5")
            assert parse_qs(urlsplit(await page.evaluate("window.shareAttempts[4].value")).query) == {"work": ["business"]}
            await page.evaluate("window.shareAttempts[4].deny()")
            await expect(field).to_have_accessible_name("Category-only link to copy")
            await expect(status).to_have_text("Copy the category link below. It leaves out search text.")
            if engine.name == "chromium":
                await page.set_viewport_size({"width": 390, "height": 844})
                await page.locator(".project-discovery").screenshot(
                    path=output / "share-category-scope-390.png", animations="disabled")
                await page.set_viewport_size({"width": 1440, "height": 900})
                await page.locator(".project-discovery").screenshot(
                    path=output / "share-category-scope-1440.png", animations="disabled")
            await category_link.press("Enter")
            await page.wait_for_function("window.shareAttempts.length === 6")
            await page.evaluate("window.shareAttempts[5].resolve()")
            await expect(status).to_have_text("Category link copied without search text.")
            await expect(fallback).to_be_hidden()
            await page.get_by_role("button", name="All", exact=True).click()
            await expect(scope).to_be_hidden()
            # With the Arabic example link adjacent to Copy results link, describe
            # search disclosure only on the copy action, never on the local case.
            await page.set_viewport_size({"width": 390, "height": 844})
            params = urlencode({"find": "موقع بلغتين"})
            await page.goto((ROOT / "index.html").as_uri() + "?" + params + "#projects")
            arabic = page.get_by_role("link", name="النتيجة بالعربي", exact=True)
            await expect(arabic).to_have_attribute("href", "ar.html#example-andalusia-ar")
            await expect(arabic).to_have_attribute("referrerpolicy", "no-referrer")
            await expect(arabic).to_have_accessible_description("")
            await expect(button).to_have_accessible_description("Copying the results link includes your search text.")
            await expect(scope).to_have_text("Copying the results link includes your search text.")
            assert (await arabic.bounding_box())["height"] >= 44
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if engine.name == "chromium":
                finder = page.locator(".project-discovery")
                for width in (390, 1440):
                    await page.set_viewport_size({"width": width, "height": 900})
                    await finder.screenshot(path=output / f"search-copy-disclosure-{width}.png",
                                            animations="disabled")
            # A late refusal must not steal focus when the visitor already
            # returned to the Arabic case shortcut with the keyboard.
            await page.evaluate("""() => {
                Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
                    writeText: value => new Promise((resolve, reject) => {
                        window.denyLateCopy = () => reject(new Error('QA permission denied after navigation'));
                    })
                }});
            }""")
            await button.focus()
            await page.keyboard.press("Enter")
            await page.wait_for_function("typeof window.denyLateCopy === 'function'")
            await page.keyboard.press("Shift+Tab")
            await expect(arabic).to_be_focused()
            await page.evaluate("window.denyLateCopy()")
            await expect(fallback).to_be_visible()
            await expect(arabic).to_be_focused()
            await expect(status).to_have_text("Copy the results link below.")
            await expect(field).to_have_accessible_name("Results link to copy")
            assert parse_qs(urlsplit(await field.input_value()).query) == {"find": ["موقع بلغتين"]}
            if engine.name == "chromium":
                finder = page.locator(".project-discovery")
                for width in (390, 1440):
                    await page.set_viewport_size({"width": width, "height": 900})
                    await finder.screenshot(path=output / f"gallery-copy-keeps-focus-{width}.png",
                                            animations="disabled")
            print(f"{engine.name}: ignores stale copy replies and describes exactly what the link includes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
