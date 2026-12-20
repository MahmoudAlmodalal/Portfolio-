"""Native disclosure for the synthetic team follow-up example."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#skills"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, False, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                disclosure = page.locator(".team-followup-preview")
                summary = disclosure.locator("summary")
                steps = disclosure.get_by_role("list")
                await expect(steps).to_be_hidden()
                await summary.press("Enter")
                await expect(disclosure).to_have_attribute("open", "")
                rows = steps.get_by_role("listitem")
                await expect(rows).to_have_count(2)
                await expect(rows.nth(0)).to_contain_text("waits for the coordinator")
                await expect(rows.nth(1)).to_contain_text("reminder stops")
                outcome = disclosure.locator(".team-followup-outcomes")
                await expect(outcome.locator("dt")).to_have_text(["Attendance report", "Slide deck"])
                await expect(outcome.locator("dd")).to_have_text(["Complete", "Still waiting"])
                assert await outcome.evaluate("el => el.scrollWidth <= el.clientWidth")
                unclear = disclosure.locator(".team-followup-unclear")
                await expect(unclear).to_contain_text("Keep both tasks open")
                await expect(unclear).to_contain_text("Don’t stop either reminder")
                assert await unclear.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await unclear.screenshot(path=output / "team-followup-unclear-390.png", animations="disabled")
                missing = disclosure.locator(".team-followup-missing")
                await expect(missing).to_contain_text("Ask the trainer to resend it")
                await expect(missing).to_contain_text("Keep the report open")
                await expect(missing).to_contain_text("the file arrives and opens")
                assert await missing.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await missing.screenshot(path=output / "team-followup-missing-en-390.png", animations="disabled")
                await expect(disclosure.locator(".team-followup-note")).to_contain_text("not a live Telegram or OneDrive")
                await page.keyboard.press("Tab")
                notes = disclosure.get_by_role("link", name="Read the demo notes (Arabic)")
                await expect(notes).to_be_focused()
                await expect(notes).to_have_attribute("hreflang", "ar")
                await expect(notes).to_have_attribute("target", "_blank")
                await expect(notes).to_have_attribute("href", "https://github.com/MahmoudAlmodalal/CORDNATOR#cordnator")
                assert await disclosure.evaluate("el => el.scrollWidth <= el.clientWidth")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scale == 100:
                    await disclosure.screenshot(path=output / f"team-followup-example-{width}.png", animations="disabled")
                await summary.press("Enter")
                await expect(steps).to_be_hidden()
                await summary.press("Enter")
                arabic = disclosure.get_by_role("link", name="مثال متابعة الفريق بالعربي")
                await expect(arabic).to_have_attribute("hreflang", "ar")
                assert (await arabic.bounding_box())["height"] >= 44
                await arabic.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#team-followup-ar-question")
                panel = page.locator("#team-followup-ar")
                title = panel.locator("summary")
                await expect(title).to_be_in_viewport()
                await title.press("Enter")
                await expect(panel.get_by_role("listitem").first).to_contain_text("خلّي المهمتين مفتوحتين")
                await expect(panel.get_by_role("listitem").last).to_contain_text("مهمة الشرائح بتضلّ مفتوحة")
                missing = panel.locator(".team-followup-missing")
                await expect(missing).to_contain_text("يبعته مرة ثانية")
                await expect(missing).to_contain_text("مهمة التقرير مفتوحة")
                await expect(missing).to_contain_text("يوصل الملف وتقدر تفتحه")
                assert await missing.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await missing.screenshot(path=output / "team-followup-missing-ar-390.png", animations="disabled")
                await expect(panel).to_contain_text("مش محادثة حقيقية")
                assert await panel.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await panel.screenshot(path=output / "team-followup-example-ar-390.png", animations="disabled")
                reverse = panel.get_by_role("link", name="Team follow-up example in English")
                await expect(reverse).to_have_attribute("hreflang", "en")
                await reverse.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#team-followup-question")
                await expect(summary).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: sample reply, human confirmation, local-demo label")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
