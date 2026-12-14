"""The capability panel distinguishes starting a conversation from booking a slot."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
CHOICES = (
    ("Service website Summit Creative Studio", "Get an enquiry first when you need to discuss the work.",
     "#case-summit", "Summit Creative Studio"),
    ("Online booking 2Wash", "Let the customer choose a service and a time slot online.",
     "#case-2wash", "2Wash"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=js, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                if scale == 200:
                    await page.add_init_script("""(() => {
                        const setScale = () => {
                            if (!document.documentElement) return false;
                            document.documentElement.style.setProperty('font-size', '200%', 'important');
                            return true;
                        };
                        if (!setScale()) {
                            const observer = new MutationObserver(() => {
                                if (setScale()) observer.disconnect();
                            });
                            observer.observe(document, {childList: true});
                        }
                    })()""")
                for label, note, fragment, name in CHOICES:
                    await page.goto(URL + "#skills")
                    if scale == 200:
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    panel = page.locator("#skills").get_by_role("article").filter(
                        has=page.get_by_role("heading", name="Help customers take the next step"))
                    link = panel.get_by_role("link", name=label, exact=True)
                    await expect(link).to_have_attribute("href", fragment)
                    await expect(link).to_have_accessible_description(note)
                    await link.focus()
                    await expect(link).to_be_focused()
                    geometry = await link.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return {left: b.left, right: b.right, viewport: innerWidth, height: b.height,
                            scrollWidth: el.scrollWidth, clientWidth: el.clientWidth};
                    }""")
                    assert (geometry["left"] >= -1 and geometry["right"] <= geometry["viewport"] + 1
                            and geometry["height"] >= 44
                            and geometry["scrollWidth"] <= geometry["clientWidth"] + 1
                            ), (engine.name, width, scale, label, geometry)
                    if width == 320 and name == "Summit Creative Studio":
                        # Compare with the old 1.5rem section gutter while keeping the same 32px text.
                        widths = await panel.locator(".service-proof-options").evaluate("""rows => {
                            const container = rows.closest('#skills > .container');
                            const now = rows.clientWidth;
                            const oldStyle = container.getAttribute('style');
                            container.style.paddingInline = '1.5rem';
                            const before = rows.clientWidth;
                            if (oldStyle === null) container.removeAttribute('style');
                            else container.setAttribute('style', oldStyle);
                            return [before, now];
                        }""")
                        assert widths[1] >= 248 and widths[1] - widths[0] >= 56, (engine.name, widths)
                        print(f"{engine.name} 320px at 200%: usable text width {widths[0]} → {widths[1]}px", flush=True)
                        if engine.name == "chromium":
                            await link.evaluate("el => el.scrollIntoView({block:'center',behavior:'instant'})")
                            await page.screenshot(path=output / "service-text-width-320-200.png",
                                                  animations="disabled")
                    if engine.name == "chromium" and width == 390 and name == "Summit Creative Studio":
                        await panel.screenshot(path=output / "enquiry-booking-options-390.png", animations="disabled")
                    await link.press("Enter")
                    await expect(page).to_have_url(URL + fragment)
                    example = page.get_by_role("article", name=name, exact=True)
                    await expect(example.get_by_role("heading", name=name, exact=True)).to_be_in_viewport()
                await page.close()
                print(f"{engine.name} {width}px scripts={js} text={scale}%: enquiry and booking routes", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
