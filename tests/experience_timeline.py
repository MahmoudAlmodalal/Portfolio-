"""Professional roles are navigable headings; dates and places still read well."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#experience"


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await page.wait_for_function("parseFloat(getComputedStyle(document.documentElement).fontSize) === 32")
                timeline = page.locator("#experience-timeline")
                entries = timeline.get_by_role("list").get_by_role("listitem")
                await expect(entries).to_have_count(8)
                await expect(entries.first.get_by_role("heading", name="Technical Manager", level=4)).to_be_visible()
                await expect(timeline.get_by_role("heading", level=4)).to_have_count(8)
                teaching = entries.filter(has=page.get_by_role("heading", name="Teaching Assistant", level=4))
                await expect(teaching.locator(".tl-company")).to_have_text("Islamic University of Gaza")
                practice = teaching.locator(".tl-desc")
                await expect(practice).to_have_text(
                    "Help students practise programming in lab. In project discussions, "
                    "I ask them to explain their code, try a small change and test what happens.")
                fit = await practice.evaluate("""el => {
                    const box = el.getBoundingClientRect();
                    return {left: box.left, right: box.right, viewport: innerWidth,
                            scroll: el.scrollWidth, client: el.clientWidth};
                }""")
                assert fit["left"] >= -1 and fit["right"] <= fit["viewport"] + 1 \
                    and fit["scroll"] <= fit["client"] + 1, (engine.name, width, scale, fit)
                if scale == 200:
                    assert fit["right"] - fit["left"] >= 235, (engine.name, width, scale, fit)
                    role = teaching.get_by_role("heading", name="Teaching Assistant", level=4)
                    for word_box, word in ((role, "Assistant"), (practice, "programming")):
                        lines = await word_box.evaluate("""(el, word) => {
                            const text = el.firstChild;
                            const offset = text.data.indexOf(word);
                            if (offset < 0) return 0;
                            const range = document.createRange();
                            range.setStart(text, offset);
                            range.setEnd(text, offset + word.length);
                            return [...range.getClientRects()].filter(r => r.width > 0 && r.height > 0).length;
                        }""", word)
                        assert lines == 1, (engine.name, width, scale, word, lines)
                    if engine.name == "firefox":
                        await teaching.locator(".tl-content").screenshot(
                            path=output / "career-iug-project-discussion-wide-firefox-320-200pct.png",
                            animations="disabled")
                if engine.name == "chromium" and scale == 100:
                    await teaching.locator(".tl-content").screenshot(
                        path=output / f"career-iug-project-discussion-{width}.png", animations="disabled")
                first = entries.first
                date = first.locator(".tl-date")
                await expect(date.locator(".tl-period")).to_have_text("Jul 2026 – Present")
                await expect(date.locator(".tl-location")).to_have_text("Remote · Saudi Arabia")
                period, location, bounds = await date.evaluate("""el => [
                    el.querySelector('.tl-period'), el.querySelector('.tl-location'), el
                ].map(node => node.getBoundingClientRect().toJSON())""")
                assert bounds["left"] <= period["left"] < period["right"] <= bounds["right"] + 1
                assert bounds["left"] <= location["left"] < location["right"] <= bounds["right"] + 1
                if width == 390:
                    assert abs(period["top"] - location["top"]) < 1, (period, location)
                    assert period["right"] <= location["left"]
                elif width == 1440:
                    assert period["bottom"] <= location["top"] + 1
                operations = entries.filter(has=page.get_by_role("heading", name="Training Operations Manager", level=4))
                ops_description = operations.locator(".tl-desc")
                await expect(ops_description).to_have_text(
                    "Coordinate instructors and keep course schedules on track. For each class, I follow up "
                    "on what’s ready, what’s still missing and who needs to handle it.")
                assert await ops_description.evaluate("""el => {
                    const box = el.getBoundingClientRect();
                    return box.left >= -1 && box.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
                }"""), (engine.name, width, scale)
                evidence = operations.get_by_role("link", name="MET training recognition")
                await evidence.focus()
                await expect(evidence).to_be_focused()
                await expect(evidence).to_have_attribute("target", "_blank")
                assert (await evidence.bounding_box())["height"] >= 44
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and scale == 100:
                    await entries.nth(1).screenshot(path=output / f"career-entry-{width}.png", animations="disabled")
                followup = entries.nth(1).get_by_role("link", name="See a sample trainer follow-up")
                await expect(followup).to_have_attribute("href", "#team-followup-question")
                await evidence.focus()
                await page.keyboard.press("Tab")
                await expect(followup).to_be_focused()
                target = await followup.bounding_box()
                assert target and target["height"] >= 44, (engine.name, width, target)
                delayed_alignment = engine.name == "webkit" and scale == 200
                if delayed_alignment:
                    # Model a late browser scroll after the immediate fragment alignment.
                    await followup.evaluate("""el => el.addEventListener('click', () => {
                        setTimeout(() => {
                            window.scrollBy({top: innerHeight, behavior: 'instant'});
                            document.body.dataset.delayedTestScroll = 'done';
                        }, 40);
                    }, {once:true})""")
                await followup.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#team-followup-question")
                summary = page.locator("#team-followup-question")
                if delayed_alignment:
                    await expect(page.locator("body")).to_have_attribute("data-delayed-test-scroll", "done")
                await expect(summary).to_be_in_viewport()
                if delayed_alignment:
                    await page.wait_for_function("""() => {
                        const summary = document.getElementById('team-followup-question');
                        const headerBottom = document.querySelector('nav').getBoundingClientRect().bottom;
                        const dockTop = document.getElementById('mobile-dock').getBoundingClientRect().top;
                        const r = summary.getBoundingClientRect();
                        return r.top >= Math.max(0, headerBottom) && r.bottom <= Math.min(innerHeight, dockTop);
                    }""")
                    await page.screenshot(
                        path=output / "trainer-followup-webkit-320-enlarged.png", animations="disabled")
                if scripts:
                    await expect(summary).to_be_focused()
                    await page.keyboard.press("Enter")
                else:
                    await summary.press("Enter")
                demo = page.locator(".team-followup-preview")
                await expect(demo.locator(".team-followup-outcomes dd")).to_have_text(["Complete", "Still waiting"])
                await expect(demo.locator(".team-followup-note")).to_contain_text("not a live Telegram or OneDrive")
                edutracker = entries.filter(has=page.get_by_role("link", name="EduTracker", exact=True))
                await expect(edutracker.locator(".tl-desc")).to_have_text(
                    "Co-founded a school platform for attendance, tuition and family messages. "
                    "Teachers can keep marking attendance when the internet drops.")
                sample = edutracker.get_by_role("link", name="See how teachers take attendance offline")
                await expect(sample).to_have_attribute("href", "#case-edutracker")
                assert await sample.evaluate("""link => {
                    const b = link.getBoundingClientRect();
                    return b.height >= 44 && b.left >= -1 && b.right <= innerWidth + 1;
                }"""), (engine.name, width, scale)
                if engine.name == "chromium" and scale == 100:
                    await edutracker.locator(".tl-content").screenshot(
                        path=output / f"career-edutracker-offline-{width}.png", animations="disabled")
                await sample.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#case-edutracker")
                case = page.get_by_role("article", name="EduTracker", exact=True)
                await expect(case.locator(".project-outcome")).to_have_text(
                    "Take attendance even when the internet drops.")
                await expect(first.locator(".tl-desc")).to_have_text(
                    "Help decide what the product team builds next and coordinate how changes are delivered.")
                booking = first.get_by_role("link", name="See the car-care booking example")
                await expect(booking).to_have_attribute("href", "#case-2wash")
                for case_link in (booking, sample):
                    name = await case_link.inner_text()
                    await expect(case_link).to_have_css("text-decoration-line", "underline")
                    assert await case_link.evaluate("""el => {
                        const size = parseFloat(getComputedStyle(el).fontSize);
                        const rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
                        return size >= rootSize * .9 && el.scrollWidth <= el.clientWidth + 1;
                    }"""), (engine.name, width, scale, name)
                assert await booking.evaluate("""link => {
                    const b = link.getBoundingClientRect();
                    return b.height >= 44 && b.left >= -1 && b.right <= innerWidth + 1;
                }"""), (engine.name, width, scale)
                if engine.name == "chromium" and scale == 100:
                    await first.locator(".tl-content").screenshot(
                        path=output / f"career-washer-booking-{width}.png", animations="disabled")
                await booking.press("Enter")
                await expect(page).to_have_url((ROOT / "index.html").as_uri() + "#case-2wash")
                await expect(page.get_by_role("article", name="2Wash", exact=True).locator(".project-outcome")).to_have_text(
                    "Book car care without calling around.")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: career entry and local sample link")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
