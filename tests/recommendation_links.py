"""Reference links are distinguishable and usable before opening external files."""
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


async def check(origin):
    url = origin + "/index.html#references"
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scale in ((390, 100), (320, 200), (1440, 100)):
                page = await browser.new_page(viewport={"width": width, "height": 844},
                                              java_script_enabled=(scale == 200), reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                page.set_default_timeout(10000)
                print(f"Checking {engine.name} {width}px text={scale}%", flush=True)
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                references = page.get_by_role("region", name="Letters of recommendation")
                await expect(references.get_by_text("Academic and education-sector references.", exact=False)).to_be_visible()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                destinations = set()
                for name in ("Walid Mizyed", "Dr. Ahmed Mahdi"):
                    link = references.get_by_role("link", name=f"Read letter {name}", exact=True)
                    await link.focus()
                    await expect(link).to_be_focused()
                    assert (await link.bounding_box())["height"] >= 44
                    await expect(link).to_have_attribute("target", "_blank")
                    await expect(link).to_have_attribute("rel", "noopener noreferrer")
                    target = urlsplit(await link.get_attribute("href"))
                    assert target.scheme == "https" and target.hostname == "drive.google.com"
                    assert target.path.startswith("/file/d/")
                    destinations.add(target.path)
                assert len(destinations) == 2
                # Inspect the native destinations without opening or reading private files.
                if engine.name == "chromium" and scale == 100:
                    box = await references.bounding_box()
                    assert box and box["height"] < 800
                    await references.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
                    await expect(references).to_be_in_viewport(ratio=.9)
                    await page.screenshot(path=output / f"recommendation-links-{width}.png",
                                          animations="disabled", timeout=12000)
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: clear recommendation links with distinct names")
            await browser.close()


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            asyncio.run(asyncio.wait_for(check(f"http://127.0.0.1:{server.server_port}"), timeout=100))
        finally:
            server.shutdown()
            worker.join()
