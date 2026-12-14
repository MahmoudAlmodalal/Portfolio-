"""Customers with an existing site can reach the right issue checklist."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, True), (390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#skills")
                card = page.get_by_role("complementary", name="Already have a site or a tool?")
                jump = card.get_by_role("link", name="See how to describe the issue")
                await jump.focus()
                assert await jump.evaluate("a => a.offsetHeight") >= 44
                if engine.name == "chromium" and width == 390 and scripts:
                    await card.screenshot(path=output / "existing-site-shortcut-390.png", animations="disabled")
                await jump.press("Enter")
                await expect(page).to_have_url(URL + "#existing-site-repair")
                question = page.locator("#existing-site-repair")
                await expect(question).to_have_text("I already have a site or tool.")
                await expect(question).to_be_in_viewport()
                await expect(question).to_be_focused()
                if not scripts:
                    await question.press("Enter")
                await expect(page.locator("details:has(#existing-site-repair)")).to_have_attribute("open", "")
                answer = page.locator(".process-repair-example")
                await expect(answer).to_contain_text("don’t see a confirmation")
                check = answer.locator(".repair-verification")
                await expect(check).to_contain_text("If there’s a test copy")
                await expect(check).to_contain_text("approve the change before it goes live")
                email = answer.get_by_role("link", name="Draft an email about the issue")
                target = urlsplit(await email.get_attribute("href"))
                assert target.scheme == "mailto"
                assert parse_qs(target.query)["subject"] == ["Improve an existing site or tool"]
                if engine.name == "chromium" and width == 390 and scripts:
                    await page.locator("details:has(#existing-site-repair)").screenshot(
                        path=output / "existing-site-checklist-390.png", animations="disabled"
                    )
                await page.go_back()
                await expect(page).to_have_url(URL + "#skills")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: correct FAQ, draft target, and browser Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
