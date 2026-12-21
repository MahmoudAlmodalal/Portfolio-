"""The mockup, browser demo, and desktop steps are distinct client destinations."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
ID = "#case-vividplay"
DEMO = ("https://htmlpreview.github.io/?https://raw.githubusercontent.com/"
        "MahmoudAlmodalal/vividplay-javafx/main/docs/index.html")
SETUP = "https://github.com/MahmoudAlmodalal/vividplay-javafx#run-the-desktop-app"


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
                await page.goto(HOME + ID)
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                card = page.get_by_role("article", name="VividPlay", exact=True)
                await expect(card.locator(".project-media-type")).to_have_text("Presentation mockup")
                await expect(card.locator(".comparison-example")).to_contain_text("without uploading them")
                await expect(card.locator(".comparison-example")).to_contain_text("not a mobile app download")
                sample = card.locator(".vividplay-sample")
                sequence = sample.get_by_role("list", name="Try a short sample in the browser")
                await expect(sequence.locator("strong")).to_have_text(["Choose a clip", "Play it", "Skip ahead"])
                await expect(sequence.locator("span")).to_have_text([
                    "Pick a short sample from your device.", "Check that the video or audio starts.",
                    "Move the playback bar to another point."])
                await expect(sample.locator(".vividplay-local-note")).to_contain_text("not a private recording")
                await expect(sample.locator(".vividplay-sample-fallback")).to_contain_text(
                    "Try a different short sample. Some files may not play in your browser.")
                await expect(sample.locator("input, video, audio, a, button")).to_have_count(0)
                assert await sample.evaluate("""el => [el, ...el.querySelectorAll('li')].every(
                    row => row.scrollWidth <= row.clientWidth + 1)"""), (engine.name, width)
                if engine.name == "chromium" and width in (390, 1440):
                    await sample.screenshot(path=output / f"vividplay-sample-steps-{width}.png",
                                            animations="disabled")
                demo = card.get_by_role("link", name="Try browser demo", exact=True)
                setup = card.get_by_role("link", name="Read desktop setup", exact=True)
                for control, href in ((demo, DEMO), (setup, SETUP)):
                    await expect(control).to_have_attribute("href", href)
                    await expect(control).to_have_attribute("target", "_blank")
                    assert await control.evaluate("""el => {
                        const r = el.getBoundingClientRect();
                        return r.height >= 44 && r.left >= 0 && r.right <= innerWidth + 1
                            && el.scrollWidth <= el.clientWidth + 1;
                    }"""), (engine.name, width, href)
                await expect(demo).to_have_accessible_description("Opens the browser demo in a new tab. No app installation.")
                await expect(setup).to_have_accessible_description("Opens instructions on GitHub in a new tab, not an installer.")
                await expect(card.locator(".vividplay-action-tag")).to_have_text(["New tab", "GitHub · new tab"])
                if engine.name == "chromium":
                    await card.locator(".vividplay-actions").screenshot(
                        path=output / f"vividplay-action-destinations-{width}.png", animations="disabled")
                if scripts:
                    preview = card.get_by_role("link", name="Enlarge preview of VividPlay")
                    await preview.press("Enter")
                    dialog = page.get_by_role("dialog", name="VividPlay")
                    await expect(dialog.locator("#lightbox-view-description")).to_contain_text("not a mobile app")
                    await expect(dialog.get_by_role("link", name="Try browser demo")).to_have_attribute("href", DEMO)
                    await page.keyboard.press("Escape")
                    await expect(preview).to_be_focused()
                    await page.get_by_role("searchbox", name="Find a project").fill("مشغل وسائط")
                    await expect(page.locator(".project-card:visible .project-title")).to_have_text(["VividPlay"])
                else:
                    preview = card.get_by_role("link", name="Open VividPlay mockup")
                    await expect(preview).to_have_attribute("href", "images/mockup-vividplay.webp")
                await demo.focus()
                await page.keyboard.press("Tab")
                await expect(setup).to_be_focused()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if engine.name == "chromium" and not scripts:
                    img = preview.locator("img")
                    await img.scroll_into_view_if_needed()
                    await img.evaluate("el => el.decode()")
                    await card.screenshot(path=output / "vividplay-demo-vs-desktop-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: mockup, browser and desktop destinations stay distinct")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
