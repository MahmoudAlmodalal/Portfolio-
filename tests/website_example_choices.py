"""Compare a simple enquiry site with a bilingual site a team can update."""
import asyncio
from pathlib import Path
from urllib.parse import quote

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
PAIRS = (
    ("summit", "andalusia", "Andalusia CMS", "See the Andalusia example",
     "Need your team to update events in both languages?"),
    ("andalusia", "summit", "Summit Creative Studio", "See the Summit example",
     "Only need to show services and take enquiries?"),
)


async def main():
    evidence = ROOT / "qa-artifacts"
    evidence.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if width == 320:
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
                for source, dest, title, label, purpose in PAIRS:
                    if width == 1440:
                        case_title = "Summit Creative Studio" if source == "summit" else "Andalusia CMS"
                        await page.goto(f"{HOME}?find={quote(case_title)}#projects")
                        result = page.locator(f".is-single-result > #case-{source}")
                        await expect(result).to_be_visible()
                        await result.locator("img").scroll_into_view_if_needed()
                        await result.locator("img").evaluate("img => img.decode()")
                        await page.evaluate("""async () => {
                            await document.fonts.ready;
                            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                        }""")
                        image, details, choice, actions = await result.evaluate("""card => [
                            '.project-card-img', '.project-desc', '.website-example-choice', '.website-example-actions'
                        ].map(selector => {
                            const {x, y, width, height} = card.querySelector(selector).getBoundingClientRect();
                            return {x, y, width, height};
                        })""")
                        if engine.name == "webkit":
                            await result.screenshot(path=evidence / f"website-choice-{source}-single-result-1440-webkit.png",
                                                    animations="disabled")
                        assert choice["x"] >= image["x"] + image["width"] - 1, (engine.name, source, image, choice)
                        assert abs(choice["x"] - details["x"]) <= 24, (engine.name, source, details, choice)
                        assert details["y"] + details["height"] <= choice["y"] + 1, (engine.name, source, details, choice)
                        assert choice["y"] + choice["height"] <= actions["y"] + 1, (engine.name, source, choice, actions)
                        if engine.name == "chromium":
                            await result.screenshot(path=evidence / f"website-choice-{source}-single-result-1440.png",
                                                    animations="disabled")
                    await page.goto(HOME + f"#case-{source}")
                    if width == 320:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    card = page.locator(f"#case-{source}")
                    if source == "summit":
                        journey = card.get_by_role("list", name="From browsing to getting in touch")
                        await expect(journey.locator("b")).to_have_text(["Services", "Selected work", "Start a project"])
                        assert await journey.evaluate("""el => [el, ...el.children].every(row =>
                            row.scrollWidth <= row.clientWidth + 1)"""), (engine.name, width)
                        if engine.name == "chromium" and width == 390:
                            await card.locator(".studio-journey").screenshot(
                                path=evidence / "summit-visit-steps-390.png", animations="disabled")
                    callout = card.locator(".website-example-choice")
                    link = callout.get_by_role("link", name=label, exact=True)
                    await expect(link).to_have_accessible_description(purpose)
                    await expect(link).to_have_attribute("href", f"#case-{dest}")
                    await expect(link).to_have_css("text-decoration-line", "underline")
                    assert await link.evaluate("el => parseFloat(getComputedStyle(el).fontSize)") >= 14
                    await link.focus()
                    await expect(link).to_be_focused()
                    box = await link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (engine.name, width, source, box)
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    if engine.name == "chromium" and width == 390:
                        await callout.screenshot(path=evidence / f"website-choice-{source}-390.png",
                                                 animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(HOME + f"#case-{dest}")
                    destination = page.get_by_role("article", name=title, exact=True)
                    await expect(destination).to_be_in_viewport()
                    heading = destination.get_by_role("heading", name=title, exact=True)
                    await expect(heading).to_be_in_viewport()
                    if scripts:
                        await expect(destination).to_be_focused()
                        await page.wait_for_function("""id => {
                            const title = document.querySelector('#case-' + id + ' .project-title').getBoundingClientRect();
                            const nav = document.querySelector('#site-nav').getBoundingClientRect();
                            const dock = document.querySelector('#mobile-dock').getBoundingClientRect();
                            return title.top >= Math.max(0, nav.bottom) &&
                                title.bottom <= (dock.height ? Math.min(innerHeight, dock.top) : innerHeight);
                        }""", arg=dest, timeout=5000)
                    if engine.name == "webkit" and width == 320 and dest == "andalusia":
                        await page.screenshot(path=evidence / "website-choice-andalusia-arrival-320-webkit.png",
                                              animations="disabled")
                    await page.go_back()
                    await expect(page).to_have_url(HOME + f"#case-{source}")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: both website choices and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
