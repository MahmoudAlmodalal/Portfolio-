"""Preview labels lead to accurate, same-page examples with and without scripts."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").as_uri()
EXAMPLES = (
    ("See EduTracker’s home page example", "case-edutracker", "Public home page"),
    ("See the Noor Al-Huda sign-in preview", "case-noor-al-huda", "Sign-in screen"),
    ("Find the Doc-sorter demo link", "case-doc-sorter", "Demo page screenshot"),
    ("Find the MyShell project guide", "case-mysellproject-shell", "Project guide screenshot"),
    ("See the property page concept", "case-real-estate-landing-page", "Concept illustration"),
    ("See the BookHaven bookstore mockup", "case-bookhaven", "Presentation mockup"),
)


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
                await page.goto(HOME + "#project-shortcuts")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                chooser = page.locator("#project-shortcuts")
                library_link = chooser.get_by_role("link", name="See a library loan example", exact=True)
                await expect(library_link).to_have_attribute("href", "#case-bookflow-lms")
                await expect(library_link).not_to_have_attribute("target", "_blank")
                bounds = await library_link.bounding_box()
                assert bounds and bounds["height"] >= 44 and bounds["x"] >= -1, bounds
                assert bounds["x"] + bounds["width"] <= width + 1, bounds
                if engine.name == "chromium" and width == 390:
                    await library_link.screenshot(path=output / "library-gallery-shortcut-390.png", animations="disabled")
                await library_link.press("Enter")
                await expect(page).to_have_url(HOME + "#case-bookflow-lms")
                library = page.get_by_role("article", name="BookFlow LMS", exact=True)
                context = f"{engine.name}, {width}px, scripts={scripts}, library shortcut"
                await expect(library, context).to_be_in_viewport()
                title = library.get_by_role("heading", name="BookFlow LMS", exact=True)
                await expect(title, context).to_be_in_viewport()
                if scripts:
                    await expect(library, context).to_be_focused()
                if engine.name == "webkit" and width == 1440:
                    await title.screenshot(path=output / "library-gallery-destination-webkit.png", animations="disabled")
                await expect(library.locator(".project-media-type")).to_have_text("Demo page screenshot")
                assert len(page.context.pages) == 1
                await page.go_back()
                await expect(page).to_have_url(HOME + "#project-shortcuts")
                noor_link = chooser.get_by_role("link", name="See a memorization tracking example", exact=True)
                await expect(noor_link).to_have_attribute("href", "#case-noor-al-huda")
                await expect(noor_link).not_to_have_attribute("target", "_blank")
                bounds = await noor_link.bounding_box()
                assert bounds and bounds["height"] >= 44 and bounds["x"] >= 0
                assert bounds["x"] + bounds["width"] <= width + 1
                if engine.name == "chromium" and width == 390:
                    await chooser.screenshot(path=output / "noor-gallery-shortcut-390.png", animations="disabled")
                await noor_link.press("Enter")
                await expect(page).to_have_url(HOME + "#case-noor-al-huda")
                noor_case = page.locator("#case-noor-al-huda")
                await expect(noor_case.locator(".project-media-type")).to_have_text("Sign-in screen")
                await expect(noor_case.get_by_role("heading", level=3)).to_be_in_viewport()
                await expect(page.get_by_role("dialog")).to_have_count(0)
                assert len(page.context.pages) == 1
                await page.goto(HOME + "#projects")
                if width == 320:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                guide = page.locator(".preview-guide")
                summary = guide.locator("summary")
                await summary.press("Enter")
                await expect(guide).to_have_attribute("open", "")
                if engine.name == "chromium" and not scripts:
                    await guide.screenshot(path=output / "preview-guide-examples-390.png", animations="disabled")
                    row = guide.locator("li").filter(has_text="Project guide screenshot")
                    await row.screenshot(path=output / "guide-myshell-entry-390.png", animations="disabled")
                for label, case_id, media_type in EXAMPLES:
                    link = guide.get_by_role("link", name=label)
                    await link.scroll_into_view_if_needed()
                    try:
                        await page.wait_for_function("""link => {
                            const box = link.getBoundingClientRect();
                            return box.height >= 44 && box.x >= 0 && box.right <= innerWidth + 1;
                        }""", arg=await link.element_handle(), timeout=4000)
                    except Exception:
                        dims = await link.bounding_box()
                        print(f"{engine.name} {width}px {label}: actual geometry {dims}", flush=True)
                        await page.screenshot(path=output / f"preview-guide-layout-{engine.name}-{width}.png",
                                              animations="disabled")
                        raise
                    destination = {
                        "case-doc-sorter": "doc-sorter-demo-link",
                        "case-mysellproject-shell": "myshell-project-guide",
                    }.get(case_id, case_id)
                    await expect(link).to_have_attribute("href", f"#{destination}")
                    await link.press("Enter")
                    await expect(page).to_have_url(f"{HOME}#{destination}")
                    case = page.locator(f"#{case_id}")
                    await expect(case.locator(".project-media-type")).to_have_text(media_type)
                    if case_id != "case-doc-sorter":
                        await expect(case).to_be_in_viewport()
                    if case_id == "case-noor-al-huda":
                        await expect(case.locator("img")).to_have_attribute("src", "images/live/noor-al-huda.webp")
                        await expect(page.get_by_role("dialog")).to_have_count(0)
                        if engine.name == "chromium" and not scripts:
                            await case.locator(".featured-card-heading").screenshot(
                                path=output / "noor-sign-in-label-390.png", animations="disabled")
                    if case_id == "case-doc-sorter":
                        demo = case.get_by_role("link", name="Open demo page", exact=True)
                        try:
                            await expect(case).to_be_in_viewport()
                            await expect(demo).to_be_in_viewport()
                            if scripts:
                                await expect(demo).to_be_focused()
                        except AssertionError:
                            print(await demo.evaluate('el => ({rect: el.getBoundingClientRect().toJSON(), viewport: innerHeight, scrollY, focus: document.activeElement?.id})'))
                            await page.screenshot(path=output / f"guide-doc-sorter-failure-{engine.name}-{width}.png", animations="disabled")
                            raise
                        await expect(demo).to_have_attribute("href", "https://mahmoudalmodalal.github.io/docu-sort/")
                        await expect(case.get_by_text("Previews the folders without uploading or changing files.",
                                                      exact=False)).to_be_visible()
                        if engine.name == "webkit" and width == 1440:
                            await page.screenshot(path=output / "guide-doc-sorter-webkit-desktop.png", animations="disabled")
                    if case_id == "case-mysellproject-shell":
                        guide_action = case.get_by_role("link", name="Read project guide", exact=True)
                        await expect(guide_action).to_be_in_viewport()
                        if scripts:
                            await expect(guide_action).to_be_focused()
                        await expect(guide_action).to_have_attribute("href", "https://mahmoudalmodalal.github.io/myshell-c/")
                        await expect(guide_action).to_have_attribute("target", "_blank")
                        await expect(case.get_by_text("A written example, not an interactive terminal.")).to_be_visible()
                        await expect(page.get_by_role("dialog")).to_have_count(0)
                    if case_id == "case-bookhaven":
                        await expect(case.locator(".case-access-note")).to_contain_text(
                            "no public storefront or checkout link")
                        await expect(page.get_by_role("dialog")).to_have_count(0)
                        if engine.name == "chromium" and not scripts:
                            await case.locator(".case-access-note").screenshot(
                                path=output / "bookhaven-mockup-boundary-390.png", animations="disabled")
                    if case_id in ("case-doc-sorter", "case-mysellproject-shell"):
                        back_to_guide = case.get_by_role("link", name="Back to preview guide", exact=True)
                        await expect(back_to_guide).to_have_attribute("href", "#preview-guide-title")
                        await back_to_guide.scroll_into_view_if_needed()
                        height = await back_to_guide.evaluate("el => el.getBoundingClientRect().height")
                        assert height >= 44, (engine.name, width, case_id, height)
                        if width == 390:
                            if engine.name == "chromium":
                                if case_id == "case-doc-sorter":
                                    await back_to_guide.screenshot(
                                        path=output / "back-to-preview-guide-390.png", animations="disabled")
                                else:
                                    await case.locator(".project-actions").screenshot(
                                        path=output / "myshell-return-options-390.png", animations="disabled")
                            await back_to_guide.press("Enter")
                            await expect(page).to_have_url(HOME + "#preview-guide-title")
                            await expect(summary).to_be_in_viewport()
                            await expect(guide).to_have_attribute("open", "")
                            await page.go_back()
                            await expect(page).to_have_url(f"{HOME}#{destination}")
                    await page.go_back()
                    await expect(page).to_have_url(HOME + "#projects")
                    await expect(guide).to_have_attribute("open", "")
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if scripts and width == 1440:
                    for action_id in ("doc-sorter-demo-link", "myshell-project-guide"):
                        direct = await browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
                        await direct.route("https://**/*", lambda route: route.abort())
                        await direct.goto(HOME + "#" + action_id)
                        action = direct.locator("#" + action_id)
                        await expect(action).to_be_in_viewport()
                        await expect(action).to_be_focused()
                        await direct.close()
                    await page.goto(HOME + "#case-doc-sorter")
                    await expect(page.get_by_role("link", name="Back to preview guide", exact=True)).to_have_count(0)
                await page.close()
                print(f"{engine.name} {width}px scripts={scripts}: labelled screenshot, demo, and concept, same-page keyboard and Back")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
