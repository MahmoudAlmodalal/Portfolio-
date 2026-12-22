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
            for width, scripts, source, scale in (
                (390, True, "skills", 100), (390, False, "skills", 100), (1440, True, "skills", 100),
                (390, True, "hero", 100), (390, False, "hero", 100), (320, True, "hero", 200),
                (1440, True, "hero", 100),
                (390, True, "contact", 100), (390, False, "contact", 100),
                (320, True, "contact", 200),
            ):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                start = URL + "#" + source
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
                await page.goto(start)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                if source == "hero":
                    card = page.locator("#hero .hero-copy")
                    jump = card.get_by_role("link", name="Improve an existing site")
                elif source == "contact":
                    card = page.locator("#contact .contact-repair-route")
                    jump = card.get_by_role("link", name="How to describe a site problem")
                    await expect(jump).to_have_accessible_description(
                        "Already have a website? Start with the page or task that isn’t working as expected.")
                    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                else:
                    card = page.get_by_role("complementary", name="Already have a site or a tool?")
                    jump = card.get_by_role("link", name="See how to describe the issue")
                await jump.focus()
                await expect(jump).to_be_focused()
                geometry = await jump.evaluate("""a => {
                    const b = a.getBoundingClientRect();
                    return [b.height, b.left, b.right, innerWidth, a.scrollWidth, a.clientWidth];
                }""")
                assert (geometry[0] >= 44 and geometry[1] >= 0 and geometry[2] <= geometry[3] + 1
                        and geometry[4] <= geometry[5] + 1), (engine.name, width, scale, source, geometry)
                if engine.name == "webkit" and width == 320 and source == "hero":
                    await page.screenshot(path=output / "existing-site-shortcut-320-text200-webkit.png",
                                          animations="disabled")
                if engine.name == "chromium" and width == 390 and scripts:
                    await card.screenshot(path=output / f"existing-site-shortcut-{source}-390.png", animations="disabled")
                replay_late_scroll = engine.name == "webkit" and scripts and source == "skills" and width == 390
                if replay_late_scroll:
                    await jump.evaluate("""el => {
                        const events = [];
                        window.repairTestEvents = events;
                        const snapshot = (type, target) => {
                            if (events.length < 20) events.push([type, target?.id || target?.tagName,
                                Math.round(performance.now()), Math.round(window.scrollY)]);
                        };
                        for (const type of ['keydown', 'click', 'popstate', 'hashchange', 'scroll']) {
                            window.addEventListener(type, ev => snapshot(type, ev.target), {capture: true});
                        }
                        el.addEventListener('click', () => {
                            setTimeout(() => {
                                window.scrollBy({top: innerHeight, behavior: 'instant'});
                                snapshot('simulated scroll', el);
                                document.body.dataset.repairScrollTest = 'done';
                            }, 70);
                        }, {once: true});
                    }""")
                await jump.press("Enter")
                await expect(page).to_have_url(URL + "#existing-site-repair")
                question = page.locator("#existing-site-repair")
                await expect(question).to_have_text("I already have a site or tool.")
                if replay_late_scroll:
                    await expect(page.locator("body")).to_have_attribute("data-repair-scroll-test", "done")
                try:
                    await expect(question).to_be_in_viewport()
                    await expect(question).to_be_focused()
                except AssertionError:
                    snapshot = await question.evaluate("""el => ({
                        active: document.activeElement?.id || document.activeElement?.tagName,
                        top: el.getBoundingClientRect().top, scroll: window.scrollY,
                        open: el.parentElement.open, viewport: innerHeight, events: window.repairTestEvents
                    })""")
                    print(f"{engine.name} {width}px {source} scripts={scripts}: {snapshot}", flush=True)
                    raise
                if replay_late_scroll:
                    await page.screenshot(path=output / "existing-site-landing-webkit-390.png",
                                          animations="disabled")
                if not scripts:
                    await question.press("Enter")
                await expect(page.locator("details:has(#existing-site-repair)")).to_have_attribute("open", "")
                compare = page.locator(".repair-scope-compare")
                await expect(compare.locator("dt")).to_have_text(['One step is broken', 'The same issue affects several steps'])
                await expect(compare.locator("dd").first).to_contain_text('Keep the pages and actions people already use')
                await expect(compare.locator("dd").last).to_contain_text('Test a small change on a copy')
                assert await compare.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390 and source == "hero" and scripts:
                    await compare.screenshot(path=output / "repair-scope-compare-en-390.png", animations="disabled")
                answer = page.locator(".process-repair-example")
                await expect(answer).to_contain_text("don’t see a confirmation")
                record = answer.locator(".repair-reproduce")
                await expect(record).to_contain_text("last button the customer tapped")
                await expect(record).to_contain_text("not a real booking")
                await expect(record).to_contain_text("staff can edit the booking after the customer sends it")
                preserve = record.locator(".repair-preserve-note")
                await expect(preserve.locator("strong")).to_have_text("Keep working:")
                await expect(preserve).to_have_css("display", "block")
                assert await preserve.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                assert await record.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390 and source == "hero":
                    await record.screenshot(path=output / "repair-keep-working-en-390.png", animations="disabled")
                check = answer.locator(".repair-verification")
                await expect(check).to_contain_text("on the same phone")
                if engine.name == "chromium" and width == 1440 and source == "hero":
                    await check.screenshot(path=output / "repair-same-phone-en-1440.png", animations="disabled")
                await expect(check).to_contain_text("If there’s a test copy")
                await expect(check).to_contain_text("approve the change before it goes live")
                await expect(check).to_contain_text("“Request received,” not “Booking confirmed.”")
                repeat = answer.locator(".repair-repeat-submit")
                await expect(repeat).to_contain_text("In the test copy")
                await expect(repeat).to_contain_text("tap Send twice on the same sample request")
                await expect(repeat).to_contain_text("one request, not two")
                await expect(repeat).to_contain_text("one receipt")
                uncertain = page.locator(".repair-uncertain-receipt")
                await expect(uncertain).to_be_visible()
                await expect(uncertain).to_contain_text("Keep what the visitor typed")
                await expect(uncertain).to_contain_text("We can’t confirm your request arrived yet.")
                await expect(uncertain).to_contain_text("Check whether it arrived before sending it again")
                assert await uncertain.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 1440 and source == "hero":
                    # Move beyond the initially aligned FAQ summary like a keyboard reader.
                    # Otherwise its short-lived anchor recovery can undo the screenshot scroll.
                    await page.keyboard.press("Tab")
                    await expect(answer.get_by_role("link", name="Draft an email about the issue")).to_be_focused()
                    await uncertain.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(uncertain).to_be_in_viewport(ratio=1)
                    await uncertain.screenshot(path=output / "repair-uncertain-receipt-en-1440.png", animations="disabled")
                assert await repeat.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 1440 and source == "hero":
                    await repeat.screenshot(path=output / "repair-repeat-submit-en-1440.png", animations="disabled")
                saved = answer.locator(".repair-saved-link")
                await expect(saved).to_contain_text("open the old booking address as a visitor")
                await expect(saved).to_contain_text("not an error page or the home page")
                await expect(saved).to_have_css("overflow-wrap", "anywhere")
                sizes = await saved.evaluate("""el => ({
                    scroll: el.scrollWidth,
                    client: el.clientWidth,
                    gap: el.getBoundingClientRect().top - el.previousElementSibling.getBoundingClientRect().bottom
                })""")
                assert sizes["scroll"] <= sizes["client"] and sizes["gap"] > 0, (engine.name, width, scale, sizes)
                email = answer.get_by_role("link", name="Draft an email about the issue")
                if width == 320 and scale == 200:
                    assert sizes["client"] >= width * .65, (engine.name, width, scale, sizes)
                if engine.name == "chromium" and width == 320 and source == "hero":
                    # Move past the summary as a keyboard reader would. Its
                    # navigation alignment must not pull the screenshot back.
                    await page.keyboard.press("Tab")
                    await expect(email).to_be_focused()
                    await saved.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(saved).to_be_in_viewport(ratio=1)
                    await saved.screenshot(path=output / "repair-saved-link-en-320-text200.png", animations="disabled")
                if engine.name == "chromium" and width == 1440 and source == "hero":
                    await saved.screenshot(path=output / "repair-saved-link-en-1440.png", animations="disabled")
                statuses = answer.get_by_role("link", name="Compare request received and booking confirmed")
                await expect(statuses).to_have_attribute("href", "#booking-status-question")
                assert (await statuses.bounding_box())["height"] >= 44
                target = urlsplit(await email.get_attribute("href"))
                assert target.scheme == "mailto"
                assert parse_qs(target.query)["subject"] == ["Improve an existing site or tool"]
                if engine.name == "chromium" and width == 390 and scripts and source == "hero":
                    await page.locator("details:has(#existing-site-repair)").screenshot(
                        path=output / "existing-site-checklist-390.png", animations="disabled"
                    )
                if source == "contact":
                    back_to_contact = answer.get_by_role("link", name="Back to contact")
                    await expect(back_to_contact).to_have_attribute("href", "#contact")
                    assert (await back_to_contact.bounding_box())["height"] >= 44
                    contrast = await back_to_contact.evaluate(r"""link => {
                        function light(color) {
                            return color.match(/[\d.]+/g).slice(0, 3).map(Number).map(c => {
                                c /= 255;
                                return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
                            }).reduce((sum, channel, i) => sum + channel * [.2126, .7152, .0722][i], 0);
                        }
                        const text = light(getComputedStyle(link).color);
                        const bg = light(getComputedStyle(link.closest('.process-repair-example')).backgroundColor);
                        return (Math.max(text, bg) + .05) / (Math.min(text, bg) + .05);
                    }""")
                    assert contrast >= 4.5, (engine.name, width, scale, contrast)
                    await back_to_contact.press("Enter")
                    await expect(page).to_have_url(start)
                    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                else:
                    await page.go_back()
                    await expect(page).to_have_url(start)
                await page.close()
                print(f"{engine.name} {width}px text={scale}% scripts={scripts} {source}: correct FAQ, draft target, and browser Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
