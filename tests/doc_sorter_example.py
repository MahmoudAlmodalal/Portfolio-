"""Check the sample file mapping and the distinction between preview and local copy."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri() + "#case-doc-sorter"


async def check_scope_panel(scope, heading, leading_edge):
    await expect(scope.locator("strong")).to_have_text(heading)
    await expect(scope.locator(":scope > span")).to_have_count(2)
    assert await scope.evaluate(
        """(el, edge) => {
            const style = getComputedStyle(el);
            const [head, first, second] = Array.from(el.children, node => node.getBoundingClientRect());
            return style["border" + edge + "Width"] === "3px"
                && getComputedStyle(el.lastElementChild).borderTopWidth === "1px"
                && head.bottom <= first.top && first.bottom <= second.top
                && el.scrollWidth <= el.clientWidth + 1;
        }""",
        leading_edge,
    )


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    async with async_playwright() as p:
        for engine in (p.chromium, p.firefox, p.webkit):
            browser = await engine.launch()
            for width, scripts, scale in ((390, False, 100), (320, True, 200)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                await page.goto(URL)
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await page.wait_for_function("parseFloat(getComputedStyle(document.documentElement).fontSize) === 32")
                case = page.get_by_role("article", name="Doc-sorter")
                example = case.locator(".archive-example")
                await expect(example).to_be_visible()
                for file, folder in (("invoice.pdf", "PDF folder"), ("expenses.xlsx", "XLSX folder")):
                    row = example.locator(":scope > dl > div").filter(has_text=file)
                    await expect(row.locator("dd")).to_have_text(folder)
                await expect(example).to_contain_text("without uploading or changing files")
                await expect(example).to_contain_text("leaves the originals in place")
                scope = example.locator(".archive-sorting-scope")
                await expect(scope).to_contain_text("An invoice PDF and a contract PDF both go in the PDF folder.")
                await expect(scope).to_contain_text("branch or month need a separate rule")
                await check_scope_panel(scope, "By file type, not by content", "Left")
                if engine.name == "chromium" and width == 390:
                    await scope.screenshot(path=output / "doc-sorter-type-scope-en-390.png", animations="disabled")
                preflight = example.locator(".archive-preflight")
                await expect(preflight).to_contain_text("three fictional filenames")
                await expect(preflight).to_contain_text("leave alone")
                await expect(preflight).to_contain_text("before copying files")
                await expect(preflight.locator("dt code")).to_have_text(["invoice.pdf", "expenses.xlsx", "template.pdf"])
                await expect(preflight.locator("dd")).to_have_text(['Preview → PDF folder', 'Preview → XLSX folder', 'Keep out of the batch'])
                await expect(preflight.locator("a, button, input")).to_have_count(0)
                assert await preflight.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await preflight.screenshot(path=output / "doc-sorter-preflight-en-390.png", animations="disabled")
                review = example.locator(".archive-review-note")
                names = review.locator(".archive-name-example")
                await expect(names).to_have_attribute("dir", "ltr")
                await expect(names.locator("bdi")).to_have_text(["north-may.pdf", "south-may.pdf"])
                assert await names.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                await expect(review).to_contain_text("by branch and month")
                await expect(review).to_contain_text("not duplicate detection")
                assert await review.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if engine.name == "chromium" and width == 390:
                    await review.screenshot(path=output / "doc-sorter-review-en-390.png", animations="disabled")
                demo = case.get_by_role("link", name="Open demo page", exact=True)
                setup = case.get_by_role("link", name="Read setup instructions", exact=False)
                await expect(demo).to_have_attribute("href", "https://mahmoudalmodalal.github.io/docu-sort/")
                await expect(setup).to_have_attribute("href", "https://github.com/MahmoudAlmodalal/docu-sort#quick-start")
                await demo.focus()
                await page.keyboard.press("Tab")
                await expect(setup).to_be_focused()
                # Scope this to the updated card: unrelated cards may also
                # be visible on a direct link into the expanded gallery.
                dimensions = await example.evaluate("""el => {
                    const box = el.getBoundingClientRect();
                    return [el.scrollWidth, el.clientWidth, box.left, box.right, innerWidth];
                }""")
                used, available, left, right, viewport = dimensions
                assert used <= available and left >= 0 and right <= viewport, (engine.name, width, dimensions)
                if scale == 200:
                    # A block can fit the card yet still break a short filename
                    # letter by letter. Measure text fragments, not block width.
                    reading_width, fragments = await example.evaluate("""el => {
                        const rows = Array.from(el.querySelectorAll(':scope > dl code'), node => {
                            const range = document.createRange();
                            range.selectNodeContents(node);
                            return range.getClientRects().length;
                        });
                        return [el.querySelector(':scope > dl').getBoundingClientRect().width, rows];
                    }""")
                    assert reading_width >= 230 and fragments == [1, 1], (
                        engine.name, width, reading_width, fragments)
                    print(f"{engine.name}: {reading_width:.1f}px for the sample at 200%; both filenames stay whole")
                if engine.name == "chromium":
                    img = case.locator("img")
                    await img.scroll_into_view_if_needed()
                    await img.evaluate("el => el.decode()")
                    target = example if scale == 200 else case
                    await target.screenshot(path=output / f"doc-sorter-reading-{width}.png", animations="disabled")
                compare = case.get_by_role("link", name="See the policy answers example")
                await expect(compare).to_have_accessible_description(
                    "If the files are already organized but staff keep digging for the same answer, start with one policy.")
                assert (await compare.bounding_box())["height"] >= 44
                await compare.focus()
                if engine.name == "chromium" and width == 390:
                    await case.locator(".website-example-choice").screenshot(
                        path=output / "sort-files-or-answer-questions-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL.split("#")[0] + "#case-clientmore")
                support = page.get_by_role("article", name="clientMORE", exact=True)
                await expect(support).to_be_in_viewport()
                heading = support.get_by_role("heading", name="clientMORE", exact=True)
                await expect(heading).to_be_in_viewport()
                assert await heading.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), (
                    engine.name, width, scale)
                bounds = await heading.bounding_box()
                assert bounds and bounds["x"] >= -1 and bounds["x"] + bounds["width"] <= width + 1
                if engine.name == "webkit" and scale == 200:
                    await page.screenshot(path=output / "document-answer-jump-webkit-200.png", animations="disabled")
                actions = support.locator(".case-main-actions").get_by_role("link")
                await expect(actions.nth(1)).to_have_text("Discuss a project")
                # Read both rectangles together, after the same layout pass.
                first, second = await actions.evaluate_all('''links => links.map(link => {
                    const {x, y, width, height} = link.getBoundingClientRect();
                    return {x, y, width, height};
                })''')
                for box in (first, second):
                    assert box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                if scale == 200:
                    assert second["y"] >= first["y"] + first["height"] - 1, (engine.name, first, second)
                    assert abs(first["width"] - second["width"]) <= 1
                    if engine.name in ("firefox", "webkit"):
                        await support.locator(".case-main-actions").screenshot(
                            path=output / f"clientmore-actions-{engine.name}-200.png", animations="disabled")
                else:
                    assert abs(first["y"] - second["y"]) <= 1, (engine.name, first, second)
                    label_lines = await actions.nth(1).evaluate('''link => {
                        const range = document.createRange();
                        range.selectNodeContents(link);
                        return new Set(Array.from(range.getClientRects(), rect => Math.round(rect.y))).size;
                    }''')
                    if engine.name == "firefox":
                        await support.locator(".case-main-actions").screenshot(
                            path=output / "clientmore-actions-firefox-390.png", animations="disabled")
                    assert label_lines == 1, (engine.name, first, second, label_lines)
                await support.get_by_text("About clientMORE", exact=True).press("Enter")
                await expect(support.locator(".support-example")).to_contain_text("No answer in the policy")
                back = support.get_by_role("link", name="See the file sorting example")
                await expect(back).to_have_accessible_description(
                    "If the files are scattered, organize them first. The team may not need an answer tool yet.")
                await back.press("Enter")
                await expect(page).to_have_url(URL)
                await expect(case).to_be_in_viewport()
                await page.goto((ROOT / "ar.html").as_uri() + "#example-doc-sorter-ar")
                if scale == 200:
                    await page.add_style_tag(content="html { font-size: 200% !important; }")
                    await expect(page.locator("html")).to_have_css("font-size", "32px")
                ar_case = page.locator("#example-doc-sorter-ar")
                ar_scope = ar_case.locator(".archive-sorting-scope")
                await expect(ar_scope).to_contain_text("بيروحوا لنفس المجلد")
                await expect(ar_scope).to_contain_text("الفرز حسب الفرع أو الشهر بده قاعدة ثانية")
                await expect(ar_scope.locator("bdi")).to_have_text("PDF")
                await check_scope_panel(ar_scope, "حسب نوع الملف، مش محتواه", "Right")
                if engine.name == "chromium" and width == 390:
                    await ar_scope.screenshot(path=output / "doc-sorter-type-scope-ar-390.png", animations="disabled")
                await page.close()
                print(f"{engine.name} {width}px text={scale}%: file preview and reciprocal policy decision routes")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
