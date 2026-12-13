"""Thumbnails say where their native links go when the gallery is not active."""
import asyncio
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
EXAMPLES = (
    ("case-bookflow-lms", "Open Arabic demo", "Open the BookFlow LMS demo", "mahmoudalmodalal.github.io", "/bookflow-lms/"),
    ("case-doc-sorter", "Open demo page", "Open Doc-sorter demo page", "mahmoudalmodalal.github.io", "/docu-sort/"),
    ("case-mysellproject-shell", "Read project guide", "Read the MySellProject Shell guide", "mahmoudalmodalal.github.io", "/myshell-c/"),
    ("case-registration-system", "View on GitHub", "View Registration System on GitHub", "github.com", "/MahmoudAlmodalal/RegistrationSystem"),
    ("case-bookhaven", "Open image", "Open BookHaven mockup", "", "/images/v2-mockup-bookhaven.webp"),
)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for scripts in (False, True):
                for slug, action, label, host, path in EXAMPLES:
                    page = await browser.new_page(viewport={"width": 390, "height": 844},
                                                  reduced_motion="reduce", java_script_enabled=scripts)
                    await page.route("https://**/*", lambda route: route.abort())
                    await page.goto(f"{URL}#{slug}")
                    frame = page.locator(f"#{slug} .project-card-img")
                    await frame.scroll_into_view_if_needed()
                    if engine.name == "chromium" and slug in ("case-doc-sorter", "case-mysellproject-shell"):
                        image = frame.locator("img")
                        await page.wait_for_function("img => img.complete && img.naturalWidth > 0",
                                                     arg=await image.element_handle())
                        await asyncio.wait_for(image.evaluate("img => img.decode()"), timeout=10)
                    native = frame.locator(".native-preview-badge")
                    if scripts:
                        await expect(frame).to_have_attribute("aria-haspopup", "dialog")
                        await expect(native).to_be_hidden()
                        await expect(frame.locator(".additional-preview-badge").filter(has_text="Enlarge preview")).to_be_visible()
                    else:
                        await expect(native).to_be_visible()
                        await expect(native).to_contain_text(action)
                        await expect(frame).to_have_accessible_name(label)
                        dest = urlsplit(await frame.evaluate("a => a.href"))
                        if host:
                            await expect(frame).to_have_attribute("target", "_blank")
                            await expect(native).to_contain_text("↗")
                            assert dest.hostname == host
                        else:
                            assert await frame.get_attribute("target") is None
                            await expect(native).not_to_contain_text("↗")
                            assert dest.scheme == "file"
                        assert dest.path.endswith(path)
                    if engine.name == "chromium" and slug in ("case-doc-sorter", "case-mysellproject-shell"):
                        await frame.screenshot(path=output / f"native-preview-{slug}-{'yes' if scripts else 'no'}-js.png",
                                               animations="disabled")
                    await page.close()
                print(f"{engine.name}: correct preview action for all 5 examples with scripts={scripts}")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
