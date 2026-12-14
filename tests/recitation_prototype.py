"""A concept sketch must not present invented scores as measured project results."""
import asyncio
from pathlib import Path
from xml.etree import ElementTree

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EN = (ROOT / "index.html").as_uri()


async def main():
    svg = ElementTree.parse(ROOT / "images/illustrations/quran-recitation.svg")
    labels = [el.text or "" for el in svg.findall(".//{http://www.w3.org/2000/svg}text")]
    assert all("%" not in label for label in labels)
    assert {"Pronunciation", "Tajweed", "Fluency", "Sounds", "Rules", "Flow"}.issubset(labels)
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js in ((390, False), (320, True), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 920},
                                              java_script_enabled=js, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(EN + "#case-qur-an-recitation-evaluation")
                if width == 320:
                    await page.add_style_tag(content="html {font-size: 200% !important}")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                card = page.get_by_role("article", name="Qur'an Recitation Evaluation", exact=True)
                await expect(card.locator(".project-media-type")).to_have_text("Concept illustration")
                await expect(card.locator(".comparison-example")).to_contain_text("ask a teacher to review it")
                await expect(card.locator(".comparison-price-note")).to_contain_text("not a test result")
                await expect(card.locator("input[type=file]")).to_have_count(0)
                await expect(card.get_by_role("link", name="Read about the prototype")).to_have_attribute(
                    "href", "https://github.com/MahmoudAlmodalal/Quran_Recitation_model")
                img = card.locator("img")
                await img.scroll_into_view_if_needed()
                await page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=await img.element_handle())
                assert await card.evaluate("""el => {
                    const b = el.getBoundingClientRect();
                    return b.left >= -1 && b.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
                }"""), (engine.name, width)
                if engine.name == "chromium" and width == 390:
                    await card.screenshot(path=output / "recitation-prototype-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={js}: illustrative feedback, no scores or upload", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
