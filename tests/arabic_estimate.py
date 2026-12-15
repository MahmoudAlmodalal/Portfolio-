"""Check the first-version budgeting example and contact route in Arabic."""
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
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if scale == 200:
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
                await page.goto(URL + "#process-ar")
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.locator("#estimate-ar")
                question = card.locator("summary")
                next_step = card.get_by_role("link", name="احكِ لي شو لازم يكون بالنسخة الأولى")
                await expect(next_step).to_be_hidden()
                await question.focus()
                await page.keyboard.press("Enter")
                await expect(card).to_have_attribute("open", "")
                await expect(card.locator("li").nth(0)).to_contain_text("طلب حجز")
                await expect(card.locator("li").nth(1)).to_contain_text("الدفع من الموقع")
                overflow = await page.evaluate("""() => {
                    if (document.documentElement.scrollWidth === innerWidth) return [];
                    return [...document.querySelectorAll('body *')].flatMap(el => {
                        const box = el.getBoundingClientRect();
                        return box.width && (box.left < -1 || box.right > innerWidth + 1)
                            ? [[el.tagName, el.id, String(el.className), Math.round(box.left), Math.round(box.right)]] : [];
                    }).slice(0, 12);
                }""")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth"), overflow
                if engine.name == "chromium" and width in (390, 1440):
                    await card.screenshot(path=output / f"arabic-estimate-{width}.png", animations="disabled")
                await page.keyboard.press("Tab")
                await expect(next_step).to_be_focused()
                assert (await next_step.bounding_box())["height"] >= 44
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                await expect(page.get_by_role("heading", name="شو بدك يصير أسهل في مشروعك؟")).to_be_in_viewport()
                if scripts:
                    await expect(page.locator("#brief-form")).to_be_visible()
                else:
                    await expect(page.locator("#arabic-contact-email")).to_be_visible()
                await page.goto(URL + "#estimate-question-ar")
                if await card.get_attribute("open") is None:
                    await question.press("Enter")
                switch = card.get_by_role("link", name="Project estimate in English")
                await expect(switch).to_have_attribute("hreflang", "en")
                assert (await switch.bounding_box())["height"] >= 44
                await switch.press("Enter")
                english_url = (ROOT / "index.html").as_uri() + "#estimate-question"
                await expect(page).to_have_url(english_url)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                estimate = page.locator("#estimate-en")
                heading = estimate.locator("summary")
                await expect(heading).to_be_in_viewport()
                await heading.press("Enter")
                await expect(estimate).to_have_attribute("open", "")
                await expect(estimate.locator("li").first).to_contain_text("request a time")
                await expect(estimate.locator("li").nth(1)).to_contain_text("Estimate separately")
                back = estimate.get_by_role("link", name="شو يلزم لتقدير التكلفة؟ بالعربي")
                await expect(back).to_have_attribute("hreflang", "ar")
                assert (await back.bounding_box())["height"] >= 44
                if engine.name == "chromium" and width == 390:
                    await estimate.screenshot(path=output / "estimate-language-route-en-390.png", animations="disabled")
                await back.press("Enter")
                await expect(page).to_have_url(URL + "#estimate-question-ar")
                await expect(question).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: example and contact route work")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
