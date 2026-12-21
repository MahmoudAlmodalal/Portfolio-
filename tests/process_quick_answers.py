"""Quick answers let clients jump to the relevant process question."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
TARGETS = (
    ("Before you start What affects the estimate?", "#estimate-question"),
    ("While reviewing a preview How do booking messages differ?", "#booking-status-question"),
    ("At handover What should my team check?", "#handover-question"),
    ("After launch What might I keep paying for?", "#running-costs-question"),
)


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((320, True, 200), (390, False, 100), (1440, False, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for index, (name, target) in enumerate(TARGETS):
                    await page.goto(URL + "#process")
                    if scale == 200:
                        await page.locator("html").evaluate(
                            "el => el.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    nav = page.get_by_role("navigation", name="Quick answers by stage")
                    items = nav.get_by_role("link")
                    await expect(items).to_have_count(4)
                    link = nav.get_by_role("link", name=name, exact=True)
                    await expect(link).to_have_attribute("href", target)
                    await expect(link).to_have_attribute("data-stable-heading-jump", "")
                    await expect(link).not_to_have_attribute("target", "_blank")
                    if index == 0:
                        boxes = await items.evaluate_all("""els => els.map(el => {
                            const {top, left, right, height} = el.getBoundingClientRect();
                            return {top, left, right, height, fits: el.scrollWidth <= el.clientWidth + 1};
                        })""")
                        assert all(b["height"] >= 44 and b["left"] >= -1 and b["right"] <= width + 1
                                   and b["fits"] for b in boxes), (engine.name, width, boxes)
                        assert len({round(b["top"]) for b in boxes}) == (1 if width == 1440 else 4)
                        if engine.name == "chromium" and width in (390, 1440):
                            await nav.screenshot(path=out / f"process-quick-answers-en-{width}.png",
                                                 animations="disabled")
                    await link.focus()
                    await expect(link).to_be_focused()
                    context = f"{engine.name} {width}px scripts={scripts} text={scale}% {target}"
                    print(context, flush=True)
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + target)
                    summary = page.locator(target)
                    await expect(summary).to_be_focused()
                    await expect(summary, context).to_be_in_viewport()
                    await expect(summary).to_have_css("outline-style", "solid")
                    await expect(summary).to_have_css("outline-width", "2px")
                    if index == 0 and engine.name == "chromium" and width == 320:
                        await page.screenshot(path=out / "process-quick-answers-en-focus-320.png",
                                              animations="disabled")
                    owner = summary.locator("..")
                    if await owner.get_attribute("open") is None:
                        await summary.press("Enter")
                    await expect(owner).to_have_attribute("open", "")
                await page.close()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
