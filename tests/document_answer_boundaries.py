"""The support example differentiates a source, a missing answer and an exception."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, js, scale in ((390, False, 100), (320, True, 200), (1440, True, 100)):
                page = await browser.new_page(
                    viewport={"width": width, "height": 900},
                    java_script_enabled=js, reduced_motion="reduce",
                )
                await page.route("https://**/*", lambda route: route.abort())
                for lang, filename, anchor, selector, labels, phrases in (
                    ("ar", "ar.html", "example-clientmore-ar", ".support-example-ar",
                     ["الجواب مكتوب", "الجواب مش موجود", "قرار لموظف"],
                     ["وين مذكورة", "ما لقيت جواب لهالسؤال", "الموظف بيراجع الطلب", "مش محادثة حقيقية"]),
                    ("en", "index.html", "case-clientmore", ".support-example",
                     ["Answer from the policy", "No answer in the policy", "Needs a decision"],
                     ["point to where it’s stated", "I can’t find that in our policy",
                      "Let a support person handle the exception", "not a customer conversation or a live test"]),
                ):
                    await page.goto((ROOT / filename).as_uri() + "#" + anchor)
                    if scale == 200:
                        await page.evaluate("document.documentElement.style.setProperty('font-size', '200%', 'important')")
                        await expect(page.locator("html")).to_have_css("font-size", "32px")
                    card = page.locator("#" + anchor)
                    if lang == "en":
                        await card.get_by_text("About clientMORE", exact=True).press("Enter")
                    example = card.locator(selector)
                    await expect(example).to_be_visible()
                    await expect(example.get_by_role("listitem").locator("strong")).to_have_text(labels)
                    for phrase in phrases:
                        await expect(example).to_contain_text(phrase)
                    await example.scroll_into_view_if_needed()
                    assert await example.evaluate("""el => {
                        const b = el.getBoundingClientRect();
                        return b.left >= -1 && b.right <= innerWidth + 1 &&
                            [el, ...el.querySelectorAll('li')].every(n => n.scrollWidth <= n.clientWidth + 1);
                    }""")
                    if engine.name == "chromium" and width == 390:
                        await example.screenshot(path=output / f"document-answer-boundaries-{lang}-390.png",
                                                 animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px scripts={js} text={scale}%: bilingual answer boundaries", flush=True)
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
