"""A native Arabic email draft remains available when the script cannot run."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def check(origin):
    url = origin + "/ar.html#contact"
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for mode, width in (("none", 390), ("blocked", 1440), ("normal", 320)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=(mode != "none"), reduced_motion="reduce")
                if mode == "blocked":
                    await page.route("**/arabic-brief.js", lambda route: route.abort())
                await page.goto(url)
                rest = page.locator("#brief-fallback")
                draft = rest.get_by_role("link", name="افتح مسودة جاهزة بالبريد")
                form = page.locator("#brief-form")
                if mode == "normal":
                    await expect(form).to_be_visible()
                    await expect(rest).to_be_hidden()
                else:
                    await expect(form).to_be_hidden()
                    await expect(draft).to_be_visible()
                    await draft.focus()
                    await expect(draft).to_be_focused()
                    assert (await draft.bounding_box())["height"] >= 44
                    await expect(draft).to_have_accessible_description(
                        "بتفتح مسودة تقدر تعدّلها في تطبيق البريد. ما بتنرسل أي رسالة من الصفحة. "
                        "شو تبعث؟ رابط عام أو وصف قصير بكفّي. إذا أرفقت صورة، غطّي أسماء العملاء وأرقامهم. "
                        "ما تبعث كلمات مرور أو بيانات عملاء."
                    )
                    target = urlsplit(await draft.get_attribute("href"))
                    assert (target.scheme, target.path) == ("mailto", "ghg17273@gmail.com")
                    fields = parse_qs(target.query)
                    assert fields["subject"] == ["استفسار عن مشروع"]
                    assert fields["body"][0].splitlines()[2:7:2] == [
                        "مين رح يستخدم المشروع؟", "شو المهمة اللي بدنا نسهّلها؟", "موعد أو رابط عام (اختياري):"
                    ]
                    if engine.name == "chromium":
                        await page.locator("#contact .wrap").screenshot(
                            path=output / f"arabic-draft-fallback-{width}.png", animations="disabled"
                        )
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.close()
                print(f"{engine.name} {mode}: correct draft path; no mail client launched")
            await browser.close()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(check(f"http://127.0.0.1:{server.server_port}"))
        finally:
            server.shutdown()
            thread.join()
