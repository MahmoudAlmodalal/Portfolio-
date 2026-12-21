"""Project steps stay in view when changing the page's language."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri() + "#process"
AR = (ROOT / "ar.html").as_uri() + "#process-ar"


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
                if scale == 200:
                    # Apply the reading preference before layout on both pages,
                    # rather than resizing everything above an already-set anchor.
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
                await page.goto(EN)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                english = page.locator("#process")
                await expect(english.locator(".process-example")).to_contain_text("add online payments only if they’re needed")
                await expect(english.locator(".process-steps li")).to_have_count(3)
                messages = english.locator(".process-preview-messages")
                await expect(messages.locator("dt")).to_have_text(
                    ["Before the team approves", "After the team approves"])
                await expect(messages.locator("dd")).to_have_text(["Request received", "Booking confirmed"])
                assert await messages.evaluate("el => el.scrollWidth <= el.clientWidth")
                if engine.name == "chromium" and width == 390:
                    await messages.screenshot(path=output / "english-project-preview-messages-390.png",
                                              animations="disabled")
                switch = english.get_by_role("link", name="خطوات الشغل بالعربي", exact=True)
                await expect(switch).to_have_attribute("hreflang", "ar")
                await switch.focus()
                await expect(switch).to_be_focused()
                assert await switch.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                }""")
                if engine.name == "chromium" and width == 390:
                    await english.locator(".section-heading").screenshot(
                        path=output / "process-language-en-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(AR)
                if scale == 200:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                arabic = page.locator("#process-ar")
                await expect(arabic.get_by_role("heading", level=2)).to_be_in_viewport()
                await expect(arabic.locator(".plan-steps li")).to_have_count(3)
                back = arabic.get_by_role("link", name="Project steps in English", exact=True)
                await expect(back).to_have_attribute("hreflang", "en")
                await back.focus()
                await expect(back).to_be_focused()
                assert await back.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1;
                }""")
                if engine.name == "chromium" and width == 390:
                    await page.screenshot(path=output / "process-language-ar-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(EN)
                await expect(english.get_by_role("heading", level=2)).to_be_in_viewport()
                for home, section, target, language in (
                    (EN, ".process-steps", "#booking-status-question", "en"),
                    (AR, ".plan-steps", "#booking-status-ar-question", "ar"),
                ):
                    await page.goto(home)
                    step = page.locator(section).get_by_role("listitem").nth(1)
                    both_roles = step.locator(".preview-two-roles")
                    for phrase in (
                        ('The customer sees “Request received,” not a confirmed seat', "Staff see that request waiting for approval")
                        if language == "en" else
                        ("الزبون بشوف «طلبك وصل»، مش تأكيد لمقعده", "موظف المركز بشوف نفس الطلب بانتظار الموافقة")
                    ):
                        await expect(both_roles).to_contain_text(phrase)
                    assert await both_roles.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return b.left >= -1 && b.right <= innerWidth + 1
                            && el.scrollWidth <= el.clientWidth + 1;
                    }""")
                    compare = step.locator(".booking-preview-jump")
                    await expect(compare).to_have_accessible_name(
                        "Full slots, cancelled bookings" if language == "en"
                        else "الموعد ممتلئ أو الحجز ملغى؟")
                    await expect(compare).to_have_attribute("href", target)
                    await expect(compare).to_have_css("text-decoration-line", "none")
                    await expect(compare.locator(".booking-preview-label")).to_have_css("text-decoration-line", "underline")
                    await expect(compare.locator('[aria-hidden="true"]')).to_have_text("↓")
                    box = await compare.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    await compare.focus()
                    await expect(compare).to_be_focused()
                    await expect(compare).to_have_css("outline-offset", "-3px")
                    outline = await compare.evaluate("""el => ({
                        width: parseFloat(getComputedStyle(el).outlineWidth),
                        style: getComputedStyle(el).outlineStyle,
                    })""")
                    assert outline["width"] >= 2 and outline["style"] != "none", (engine.name, width, outline)
                    if width == 320:
                        assert await step.evaluate("""el => {
                            const [number, body] = el.children;
                            const n = number.getBoundingClientRect(), b = body.getBoundingClientRect();
                            return n.bottom <= b.top && b.width >= el.clientWidth - 64;
                        }"""), (engine.name, language, "step must use one column at 320px")
                    label = await compare.evaluate("""el => {
                        const bounds = el.getBoundingClientRect();
                        const text = document.createRange();
                        text.selectNodeContents(el.querySelector(".booking-preview-label"));
                        const lines = [...text.getClientRects()].filter(r => r.width > 0);
                        return {count: lines.length, inside: lines.every(r =>
                            r.left >= bounds.left + 5 && r.right <= bounds.right - 5)};
                    }""")
                    assert label["inside"] and 1 <= label["count"] <= (1 if width == 390 and language == "ar" else 5), (
                        engine.name, width, language, label)
                    if engine.name == "chromium" and width == 390:
                        await step.screenshot(path=output / f"process-booking-more-{language}-390.png", animations="disabled")
                    if engine.name == "chromium" and width == 320:
                        await compare.screenshot(path=output / f"process-booking-focus-{language}-320.png",
                                                 animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(home.split("#")[0] + target)
                    question = page.locator(target)
                    await expect(question).to_be_focused()
                    await question.press("Enter")
                    for state in ("full", "cancelled"):
                        await expect(question.locator("..").locator(f'[data-booking-state="{state}"]')).to_be_visible()
                    await page.go_back()
                    await expect(page).to_have_url(home)
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts} text={scale}%: both process routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
