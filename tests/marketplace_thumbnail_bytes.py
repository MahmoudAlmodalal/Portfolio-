"""Check saved thumbnail selection and recovery after an actual image request fails."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("case-souqi-marketplace", "souqi-market"),
    ("case-andalusia", "andalusia-cms"),
    ("case-bookflow-lms", "bookflow"),
    ("case-doc-sorter", "docu-sort"),
    ("case-mysellproject-shell", "myshell"),
    ("case-momentum-productivity-suite", "momentum"),
    ("case-bookhaven", "v2-mockup-bookhaven"),
)


async def loaded(img, page, context, original=False):
    try:
        await img.scroll_into_view_if_needed(timeout=7000)
        await page.wait_for_function(
            "([im, original]) => im.complete && im.naturalWidth > 0 && (!original || im.currentSrc === im.src)",
            arg=[await img.element_handle(), original], timeout=10000)
        await img.evaluate("im => im.decode()")
    except Exception as error:
        state = await img.evaluate("im => [im.currentSrc, im.srcset, im.complete, im.naturalWidth]")
        raise AssertionError((context, state)) from error


async def check(origin):
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, density, small in ((390, 1, True), (390, 2, False), (1440, 1, False)):
                actual, originals = 0, 0
                for slug, name in CASES:
                    page = await browser.new_page(viewport={"width": width, "height": 844},
                                                  device_scale_factor=density, reduced_motion="reduce")
                    await page.route("https://**/*", lambda route: route.abort())
                    target = f"{origin}/index.html#{slug}"
                    await page.goto(target)
                    card = page.locator("#" + slug)
                    frame = card.locator(".project-card-img")
                    img = frame.locator("img")
                    context = (engine.name, width, density, slug)
                    await loaded(img, page, context)
                    source = Path(urlsplit(await img.evaluate("im => im.currentSrc")).path).name
                    is_bookhaven = name == "v2-mockup-bookhaven"
                    image_dir = "images" if is_bookhaven else "images/live"
                    original = f"{name}.webp"
                    assert source == f"{name}{'-480' if small else ''}.webp", (context, source)
                    actual += (ROOT / image_dir / source).stat().st_size
                    originals += (ROOT / image_dir / original).stat().st_size
                    if small and name in ("souqi-market", "bookflow", "docu-sort", "myshell", "momentum", "v2-mockup-bookhaven"):
                        if name in ("myshell", "momentum", "v2-mockup-bookhaven"):
                            chosen = (ROOT / image_dir / source).stat().st_size
                            full_size = (ROOT / image_dir / original).stat().st_size
                            assert chosen < full_size * .4, (context, chosen, full_size)
                            print(f"{engine.name} {name} mobile: {chosen} selected / {full_size} original bytes", flush=True)
                        if engine.name == "chromium":
                            proof = frame if name in ("myshell", "momentum", "v2-mockup-bookhaven") else card
                            proof_name = {"souqi-market": "souqi", "v2-mockup-bookhaven": "bookhaven"}.get(name, name)
                            await proof.screenshot(path=output / f"{proof_name}-lightweight-thumbnail-390.png",
                                                   animations="disabled")
                        await frame.press("Enter")
                        full = page.get_by_role("dialog").locator("#lightbox-img")
                        await expect(full).to_have_attribute("src", f"{origin}/{image_dir}/{original}")
                        await loaded(full, page, (*context, "full-size"))
                        assert await full.evaluate("im => im.naturalWidth") == (1050 if is_bookhaven else 1200)
                        if is_bookhaven and engine.name == "chromium":
                            await full.screenshot(path=output / "bookhaven-original-preview-390.png", animations="disabled")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth"), context
                    await page.close()
                    if small:
                        fallback = await browser.new_page(viewport={"width": width, "height": 844},
                                                          reduced_motion="reduce", device_scale_factor=1)
                        requests = []
                        fallback.on("request", lambda req: requests.append(req.url.rsplit("/", 1)[-1])
                                    if req.url.endswith((f"/{source}", f"/{original}")) else None)
                        await fallback.route("https://**/*", lambda route: route.abort())
                        await fallback.route(f"**/{source}", lambda route: route.fulfill(status=404, body="missing"))
                        await fallback.goto(target)
                        recovered_frame = fallback.locator(f"#{slug} .project-card-img")
                        recovered = recovered_frame.locator("img")
                        await loaded(recovered, fallback, (*context, "fallback"), original=True)
                        assert await recovered.get_attribute("srcset") is None, context
                        # currentSrc and the network entries prove which file was decoded;
                        # naturalWidth may still reflect the density chosen before the retry.
                        ratio = await recovered.evaluate("im => im.naturalWidth / im.naturalHeight")
                        expected_ratio = 3 / 2 if is_bookhaven else (4 / 3 if name == "souqi-market" else 8 / 5)
                        assert abs(ratio - expected_ratio) < .02, (context, ratio)
                        assert requests == [source, original], (context, requests)
                        await expect(recovered_frame).to_have_attribute("aria-haspopup", "dialog")
                        await fallback.close()
                if small:
                    assert actual < originals * .4
                print(f"{engine.name} {width}px @{density}x: {actual} selected / {originals} original bytes", flush=True)
            await browser.close()


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(check(f"http://127.0.0.1:{server.server_port}"))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
