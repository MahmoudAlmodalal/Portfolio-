"""Preview labels lead to accurate, same-page examples with and without scripts."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
EXAMPLES = (
    ("See EduTracker’s home page example", "case-edutracker", "Public home page"),
    ("See the property page concept", "case-real-estate-landing-page", "Concept illustration"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (390, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(HOME + "#projects")
                guide = page.locator(".preview-guide")
                summary = guide.locator("summary")
                await summary.press("Enter")
                await expect(guide).to_have_attribute("open", "")
                if engine.name == "chromium" and not scripts:
                    await guide.screenshot(path=output / "preview-guide-examples-390.png", animations="disabled")
                for label, case_id, media_type in EXAMPLES:
                    link = guide.get_by_role("link", name=label)
                    await link.scroll_into_view_if_needed()
                    assert (await link.bounding_box())["height"] >= 44
                    await expect(link).to_have_attribute("href", f"#{case_id}")
                    await link.press("Enter")
                    await expect(page).to_have_url(f"{HOME}#{case_id}")
                    case = page.locator(f"#{case_id}")
                    await expect(case.locator(".project-media-type")).to_have_text(media_type)
                    await expect(case).to_be_in_viewport()
                    await page.go_back()
                    await expect(page).to_have_url(HOME + "#projects")
                    await expect(guide).to_have_attribute("open", "")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: labelled screenshot vs concept, same-page keyboard and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
