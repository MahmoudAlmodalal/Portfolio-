"""A client can find a student sign-up example without confusing the mockup for a portal."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()


async def check_fast_contact(browser, engine, output):
    """Hold the case's initial alignment until focus has moved to the contact link."""
    page = await browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    await page.route("https://**/*", lambda route: route.abort())
    search = "?find=Registration%20System"
    await page.goto(URL + search + "#skills")
    card = page.get_by_role("article", name="Registration System", exact=True)
    await expect(card).to_be_visible()
    shortcut = page.get_by_role("link", name="Student sign-ups Registration System")
    scheduled = await shortcut.evaluate("""link => {
        link.focus();
        const later = [];
        const nativeFrame = window.requestAnimationFrame;
        window.requestAnimationFrame = callback => later.push(callback);
        try { link.click(); } finally { window.requestAnimationFrame = nativeFrame; }
        window.releaseCaseAlignment = () => later.forEach(callback => callback(performance.now()));
        return later.length;
    }""")
    assert scheduled > 0, (engine.name, scheduled)
    await expect(page).to_have_url(URL + search + "#case-registration-system")
    # Let the browser complete its native fragment jump before moving focus;
    # the app's delayed alignment is the only callback still held.
    await page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    action = card.get_by_role("link", name="Plan a similar registration tool")
    await action.focus()
    await expect(action).to_be_focused()
    await page.evaluate("""() => {
        window.releaseCaseAlignment();
        delete window.releaseCaseAlignment;
        return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    }""")
    await expect(action).to_be_focused()
    await page.keyboard.press("Enter")
    await expect(page).to_have_url(URL + search + "#contact")
    await expect(page.locator("#contact-example-name")).to_have_text("Registration System")
    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
    if engine.name == "webkit":
        await page.screenshot(path=output / "webkit-registration-contact-keyboard.png", animations="disabled")
    print(f"{engine.name}: delayed case alignment does not take focus from the contact action")
    await page.close()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL + "#skills")
                shortcut = page.get_by_role("link", name="Student sign-ups Registration System")
                await shortcut.press("Enter")
                await expect(page).to_have_url(URL + "#case-registration-system")
                card = page.get_by_role("article", name="Registration System", exact=True)
                await expect(card.locator(".project-media-type")).to_have_text("Presentation mockup")
                list_ = card.get_by_role("list", name="Example: a new class starts next week")
                await expect(list_.locator("strong")).to_have_text(["Sign up:", "Take attendance:", "Review:"])
                await expect(card.locator(".case-access-note")).to_contain_text("not a live student portal")
                sample = card.locator(".registration-same-name")
                await expect(sample).to_contain_text("same name and different student numbers")
                await expect(sample).to_contain_text("Mark one present and one absent")
                await expect(sample).to_contain_text("keep their attendance separate")
                await expect(sample).to_contain_text("fictional records, not a live report")
                report = sample.locator('dl[aria-label="Expected example report"]')
                await expect(report.locator("dt")).to_have_text(["Samir A. Student 201", "Samir A. Student 202"])
                await expect(report.locator("dd")).to_have_text(["Present", "Absent"])
                assert await sample.evaluate("""el => [el, ...el.querySelectorAll('dt, dd')]
                    .every(row => row.scrollWidth <= row.clientWidth + 1)""")
                if engine.name == "chromium":
                    await sample.screenshot(path=output / f"registration-same-name-check-{width}.png",
                                            animations="disabled")
                assert await card.evaluate("""card =>
                    card.querySelector('.studio-journey').getBoundingClientRect().bottom <=
                    card.querySelector('.project-actions').getBoundingClientRect().top
                """)
                await expect(card.get_by_role("link", name="View on GitHub", exact=True)).to_have_attribute(
                    "href", "https://github.com/MahmoudAlmodalal/RegistrationSystem"
                )
                if engine.name == "chromium" and width == 390:
                    img = card.locator("img")
                    await img.scroll_into_view_if_needed()
                    await page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=await img.element_handle())
                    await card.screenshot(path=output / "registration-client-example-390.png", animations="disabled")
                action = card.get_by_role("link", name="Plan a similar registration tool")
                action_box = await action.bounding_box()
                assert action_box and action_box["height"] >= 44, (engine.name, width, scripts, action_box)
                if engine.name == "firefox" and width == 1440:
                    await card.locator(".project-actions").screenshot(
                        path=output / "registration-contact-actions-firefox-1440.png", animations="disabled")
                await action.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                if scripts:
                    await expect(page.locator("#contact-example-name")).to_have_text("Registration System")
                await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: course sign-up route and clearly labeled mockup")
            await check_fast_contact(browser, engine, output)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
