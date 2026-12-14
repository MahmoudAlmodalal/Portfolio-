"""One documented MyShell example, distinguished from a runnable terminal."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = (ROOT / "index.html").as_uri()


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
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
                await page.goto(BASE + "#case-mysellproject-shell")
                if width == 320:
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.get_by_role("article", name="MySellProject (Shell)")
                await expect(card.locator(".project-media-type")).to_have_text("Project guide screenshot")
                example = card.locator(".shell-example")
                await expect(example.locator("dt")).to_have_text(["Type", "See"])
                await expect(example.locator("dd")).to_have_text(["echo hello", "hello"])
                await expect(example).to_contain_text("not an interactive terminal")
                await expect(example.locator("input, button, [contenteditable]")).to_have_count(0)
                await expect(card.get_by_role("link", name="Read project guide", exact=True)).to_have_attribute(
                    "href", "https://mahmoudalmodalal.github.io/myshell-c/")
                await expect(card.get_by_role("link", name="View source code", exact=True)).to_have_attribute(
                    "href", "https://github.com/MahmoudAlmodalal/myshell-c")
                await example.scroll_into_view_if_needed()
                data = await example.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return [b.left, b.right, innerWidth, el.scrollWidth, el.clientWidth];
                }""")
                assert data[0] >= -1 and data[1] <= data[2] + 1 and data[3] <= data[4] + 1, (engine.name, width, data)
                if engine.name == "chromium" and not scripts:
                    await example.screenshot(path=output / "myshell-teaching-example-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: documented example, no interactive terminal",
                      flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
