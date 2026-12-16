"""A relevant demo can prefill a removable example in an unsent enquiry."""
import asyncio
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CASES = (
    ("case-bookflow-lms", "BookFlow LMS", "Plan a library tool"),
    ("case-doc-sorter", "Doc-sorter", "Plan a file-sorting tool"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (320, True), (1440, True), (390, True)):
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
                for slug, title, label in CASES:
                    await page.goto(URL + "#" + slug)
                    if width == 320:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    card = page.get_by_role("article", name=title, exact=True)
                    link = card.get_by_role("link", name=label, exact=True)
                    await expect(link).to_have_attribute("href", "#contact")
                    box = await link.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    actions = card.locator(".project-actions")
                    panel = actions.locator(".case-enquiry-choice")
                    await panel.scroll_into_view_if_needed()
                    # Read all rectangles in one layout pass. Lazy cards above this one
                    # can move the viewport between independent WebKit calls.
                    panel_top, bottoms = await actions.evaluate("""el => [
                        el.querySelector('.case-enquiry-choice').getBoundingClientRect().top,
                        [...el.querySelectorAll(':scope > a')].map(a => a.getBoundingClientRect().bottom),
                    ]""")
                    assert bottoms and all(edge <= panel_top + 1 for edge in bottoms), (engine.name, width, title, panel_top, bottoms)
                    if width == 320:
                        action_width, panel_width = await actions.evaluate("""el => [
                            el.clientWidth, el.querySelector('.case-enquiry-choice p').clientWidth
                        ]""")
                        assert action_width >= 246 and panel_width >= 225, (engine.name, title, action_width, panel_width)
                    if engine.name == "webkit" and width == 320 and slug == "case-bookflow-lms":
                        await actions.screenshot(path=output / "bookflow-actions-webkit-320-text200.png", animations="disabled")
                    if engine.name == "chromium" and width == 390 and scripts and slug == "case-doc-sorter":
                        await actions.screenshot(path=output / "demo-enquiry-actions-390.png", animations="disabled")
                    await link.focus()
                    await expect(link).to_be_focused()
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + "#contact")
                    note = page.locator("#contact-example")
                    email = page.get_by_role("link", name="Start a project email")
                    await expect(email).to_be_visible()
                    body = parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
                    if scripts:
                        await expect(note.locator("#contact-example-name")).to_have_text(title)
                        assert f"I saw {title} in your portfolio" in body
                        await expect(note.get_by_role("link", name="Review this example")).to_have_attribute("href", "#" + slug)
                        if width == 390 and slug == "case-bookflow-lms":
                            other = page.locator("#case-doc-sorter [data-contact-example]")
                            await other.evaluate('''link => {
                                // Verify that modified activations do not edit this tab.
                                // Suppress OS/tab actions after site handlers have run.
                                for (const option of ["ctrlKey", "metaKey", "shiftKey", "altKey"]) {
                                    const suppressDefault = event => event.preventDefault();
                                    document.addEventListener("click", suppressDefault, {once: true});
                                    link.dispatchEvent(new MouseEvent("click", {
                                        bubbles: true, cancelable: true, [option]: true,
                                    }));
                                    document.removeEventListener("click", suppressDefault);
                                }
                            }''')
                            await expect(page).to_have_url(URL + "#contact")
                            await expect(note.locator("#contact-example-name")).to_have_text(title)
                            assert parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0] == body
                            if engine.name == "chromium":
                                await note.screenshot(path=output / "enquiry-unchanged-after-modified-click-390.png",
                                                      animations="disabled")
                        if engine.name == "chromium" and width == 390 and slug == "case-doc-sorter":
                            await note.screenshot(path=output / "demo-enquiry-reference-390.png", animations="disabled")
                        await note.get_by_role("button", name="Remove reference").press("Enter")
                        await expect(note).to_be_hidden()
                        await expect(email).to_be_focused()
                        assert title not in parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
                    else:
                        await expect(note).to_be_hidden()
                        assert title not in body
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: both enquiries, optional exact reference, no send")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
