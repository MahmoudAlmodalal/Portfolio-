"""Serve the recovery page for a nested missing path and test its real links."""
import asyncio
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class RecoveryHandler(SimpleHTTPRequestHandler):
    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (ROOT / "404.html").read_bytes()
        if self.path.startswith("/test/enlarged/"):
            body = body.replace(b"</head>", b"<style>:root { font-size: 200%; }</style></head>")
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


async def main():
    output = ROOT / "qa-artifacts"
    output.mkdir(exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(RecoveryHandler, directory=str(ROOT))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(args=["--no-sandbox"])
                for width in (320, 390, 768, 1440):
                    page = await browser.new_page(viewport={"width": width, "height": 844}, java_script_enabled=False)
                    response = await page.goto(origin + "/old/projects/removed.html")
                    assert response.status == 404
                    await expect(page.get_by_role("heading", level=1)).to_have_text("This page isn’t here.")
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    browse = page.get_by_role("link", name="Browse projects")
                    assert (await browse.bounding_box())["height"] >= 44
                    await page.keyboard.press("Tab")
                    await expect(page.get_by_role("link", name="المساعدة بالعربي")).to_be_focused()
                    await page.keyboard.press("Tab")
                    await expect(browse).to_be_focused()
                    if width in (390, 1440):
                        await page.screenshot(path=output / f"portfolio-not-found-{width}.png", animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(origin + "/#projects")
                    await expect(page.locator("#projects h2")).to_be_visible()
                    await page.go_back()
                    await page.get_by_role("link", name="شوف الأعمال بالعربي").click()
                    await expect(page).to_have_url(origin + "/ar.html#samples")
                    await expect(page.locator("#samples h2")).to_be_visible()
                    await page.go_back()
                    ar = page.get_by_role("region", name="الرابط مش موجود.")
                    await expect(ar).to_have_attribute("lang", "ar")
                    await expect(ar).to_have_attribute("dir", "rtl")
                    contact_ar = ar.get_by_role("link", name="انتقل للتواصل بالعربي")
                    assert (await contact_ar.bounding_box())["height"] >= 44
                    await contact_ar.press("Enter")
                    await expect(page).to_have_url(origin + "/ar.html#contact")
                    await expect(page.locator("#arabic-contact-email")).to_be_visible()
                    await page.go_back()
                    await page.get_by_role("link", name="Get in touch").click()
                    await expect(page).to_have_url(origin + "/#contact")
                    await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
                    print(f"{width}px: nested 404, keyboard and four recovery routes passed")
                    await page.close()
                await browser.close()
                for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
                    browser = await engine.launch()
                    page = await browser.new_page(viewport={"width": 320, "height": 480},
                                                  java_script_enabled=False)
                    response = await page.goto(origin + "/old/ar/broken-link")
                    assert response.status == 404
                    arabic_jump = page.get_by_role("link", name="المساعدة بالعربي")
                    await expect(arabic_jump).to_be_in_viewport(ratio=1)
                    assert await arabic_jump.evaluate("link => link.offsetHeight") >= 44
                    await page.keyboard.press("Tab")
                    await expect(arabic_jump).to_be_focused()
                    if engine.name == "chromium":
                        await page.screenshot(path=output / "not-found-arabic-shortcut-320.png", animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(origin + "/old/ar/broken-link#recovery-ar-title")
                    title = page.get_by_role("heading", name="الرابط مش موجود.")
                    await expect(title).to_be_focused()
                    await expect(title).to_be_in_viewport(ratio=1)
                    await page.keyboard.press("Tab")
                    work = page.get_by_role("link", name="شوف الأعمال بالعربي")
                    await expect(work).to_be_focused()
                    await expect(work).to_be_in_viewport(ratio=1)
                    if engine.name == "chromium":
                        await page.screenshot(path=output / "not-found-arabic-arrival-320.png", animations="disabled")
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(origin + "/ar.html#samples")
                    # The next URL can be visible before its HTML and CSS are ready.
                    await page.wait_for_load_state("domcontentloaded")
                    await expect(page.locator("#samples h2")).to_be_visible()
                    widths = await page.locator("html").evaluate("el => [el.scrollWidth, innerWidth]")
                    assert widths[0] == widths[1], (engine.name, widths)
                    print(f"{engine.name}: 320x480 Arabic recovery is visible, keyboard reachable and works without scripts")
                    await browser.close()
                for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
                    browser = await engine.launch()
                    page = await browser.new_page(viewport={"width": 320, "height": 560},
                                                  java_script_enabled=False, reduced_motion="reduce")
                    await page.route("https://**/*", lambda request: request.abort())
                    response = await page.goto(origin + "/test/enlarged/missing-link")
                    assert response.status == 404
                    assert await page.evaluate("getComputedStyle(document.documentElement).fontSize") == "32px"
                    assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                    link = page.get_by_role("link", name="المساعدة بالعربي")
                    await link.press("Enter")
                    title = page.get_by_role("heading", name="الرابط مش موجود.")
                    await expect(title).to_be_focused()
                    recovery = page.get_by_role("region", name="الرابط مش موجود.")
                    assert (await recovery.bounding_box())["width"] >= 250
                    first = recovery.get_by_role("link", name="شوف الأعمال بالعربي")
                    second = recovery.get_by_role("link", name="انتقل للتواصل بالعربي")
                    for action in (first, second):
                        assert await action.evaluate("""a => {
                            const r = a.getBoundingClientRect();
                            return r.left >= 0 && r.right <= innerWidth && r.height >= 44;
                        }""")
                    # Check that each destination remains reachable by keyboard.
                    await page.keyboard.press("Tab")
                    await expect(first).to_be_focused()
                    if engine.name == "chromium":
                        await recovery.screenshot(path=output / "not-found-arabic-enlarged-320.png", animations="disabled")
                    await page.keyboard.press("Tab")
                    await expect(second).to_be_focused()
                    await page.keyboard.press("Enter")
                    await expect(page).to_have_url(origin + "/ar.html#contact")
                    print(f"{engine.name}: 320px, 200% root text, no scripts: no horizontal scrolling; both Arabic links reachable")
                    await browser.close()
                for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
                    browser = await engine.launch()
                    for width, path in ((390, "/old/projects/moved"), (320, "/test/enlarged/moved")):
                        page = await browser.new_page(viewport={"width": width, "height": 844},
                                                      java_script_enabled=False, reduced_motion="reduce")
                        await page.route("https://**/*", lambda request: request.abort())
                        for lang, nav_name, label, dest, title in (
                            ("en", "Find your way back", "See services", "/#skills", "What I can build for your team."),
                            ("ar", "متابعة التصفّح بالعربي", "شوف الخدمات بالعربي",
                             "/ar.html#services-ar", "نبدأ بمشكلة واضحة"),
                        ):
                            assert (await page.goto(origin + path)).status == 404
                            nav = page.get_by_role("navigation", name=nav_name, exact=True)
                            link = nav.get_by_role("link", name=label, exact=True)
                            await expect(link).to_have_attribute("href", dest)
                            icons = nav.locator('svg.recovery-action-icon[aria-hidden="true"][focusable="false"]')
                            await expect(icons).to_have_count(3)
                            assert await icons.evaluate_all("""icons => icons.every(icon => {
                                const a = icon.closest('a'), i = icon.getBoundingClientRect();
                                const t = a.querySelector('span').getBoundingClientRect();
                                return i.width >= 14 && i.height >= 14 && (getComputedStyle(a).direction === "rtl"
                                    ? i.left >= t.right - 1 : i.right <= t.left + 1);
                            })""")
                            await link.focus()
                            await expect(link).to_be_focused()
                            box = await link.bounding_box()
                            assert box and box["height"] >= 44 and box["x"] >= -1
                            assert box["x"] + box["width"] <= width + 1
                            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                            if engine.name == "chromium" and width == 390:
                                await nav.screenshot(path=output / f"not-found-services-route-{lang}-390.png",
                                                     animations="disabled")
                            await link.press("Enter")
                            await expect(page).to_have_url(origin + dest)
                            await expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()

                        for lang, label, destination in (
                            ("en", "Portfolio home", "/"),
                            ("ar", "الصفحة الرئيسية بالعربي", "/ar.html"),
                        ):
                            assert (await page.goto(origin + path)).status == 404
                            homes = page.get_by_role("navigation", name="Portfolio home in English or Arabic")
                            home = homes.get_by_role("link", name=label, exact=True)
                            await expect(home).to_have_attribute("hreflang", lang)
                            await home.focus()
                            await expect(home).to_be_focused()
                            box = await home.bounding_box()
                            assert box and box["height"] >= 44 and box["x"] >= -1, (engine.name, width, lang, box)
                            assert box["x"] + box["width"] <= width + 1, (engine.name, width, lang, box)
                            if engine.name == "chromium" and width == 390 and lang == "ar":
                                await homes.screenshot(path=output / "not-found-home-languages-390.png",
                                                       animations="disabled")
                            await home.press("Enter")
                            await expect(page).to_have_url(origin + destination)
                            await expect(page.locator("html")).to_have_attribute("lang", lang)

                        probe = origin + path + "?example_private=not-for-email#private-fragment"
                        assert (await page.goto(probe)).status == 404
                        for lang, label, note in (
                            ("en", "Start an email about this link", "Nothing is sent automatically."),
                            ("ar", "جهّز رسالة عن الرابط", "ما بينبعت شي تلقائيًا."),
                        ):
                            report = page.locator(f'.recovery-link-report[lang="{lang}"]')
                            draft = report.get_by_role("link", name=label, exact=True)
                            await expect(draft).to_have_accessible_description(re.compile(re.escape(note)))
                            await draft.focus()
                            await expect(draft).to_be_focused()
                            box = await draft.bounding_box()
                            assert box and box["x"] >= -1 and box["height"] >= 44
                            assert box["x"] + box["width"] <= width + 1
                            parsed = urlsplit(await draft.get_attribute("href"))
                            assert parsed.scheme == "mailto" and parsed.path == "ghg17273@gmail.com"
                            assert set(parse_qs(parsed.query)) == {"subject", "body"}
                            assert not any(secret in parsed.query for secret in
                                           ("example_private", "not-for-email", "private-fragment", path))
                            if engine.name == "chromium" and width == 390:
                                await report.screenshot(path=output / f"not-found-link-report-{lang}-390.png",
                                                        animations="disabled")
                        for label, slug, title in (
                            ("Online booking", "2wash", "2Wash"),
                            ("School attendance", "edutracker", "EduTracker"),
                            ("Answers from documents", "clientmore", "clientMORE"),
                            ("Organize files", "doc-sorter", "Doc-sorter"),
                            ("Bilingual event website", "andalusia", "Andalusia CMS"),
                            ("Property website concept", "real-estate-landing-page", "Real Estate Landing Page"),
                        ):
                            assert (await page.goto(origin + path)).status == 404
                            if width == 320:
                                await expect(page.locator("html")).to_have_css("font-size", "32px")
                            nav = page.get_by_role("navigation", name="Jump to an example")
                            link = nav.get_by_role("link", name=label, exact=True)
                            await expect(link).to_have_attribute("href", "/#case-" + slug)
                            await link.focus()
                            await expect(link).to_be_focused()
                            assert await link.evaluate("""el => {
                                const b = el.getBoundingClientRect();
                                return b.left >= 0 && b.right <= innerWidth + 1 && b.height >= 44;
                            }""")
                            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                            if engine.name == "chromium" and width == 390 and slug == "2wash":
                                await page.screenshot(path=output / "not-found-direct-examples-390.png",
                                                      animations="disabled")
                            if engine.name == "chromium" and width == 390 and slug == "real-estate-landing-page":
                                await nav.screenshot(path=output / "not-found-property-en-390.png",
                                                       animations="disabled")
                            if engine.name == "chromium" and width == 390 and slug == "doc-sorter":
                                await nav.screenshot(path=output / "not-found-file-sorting-390.png",
                                                     animations="disabled")
                            await link.press("Enter")
                            await expect(page).to_have_url(origin + "/#case-" + slug)
                            target = page.locator("#case-" + slug)
                            await expect(target.get_by_role("heading", name=title, exact=True)).to_be_in_viewport()
                        for label, slug, title in (
                            ("حجز خدمات", "booking", "2Wash"),
                            ("حضور الطلاب", "edutracker", "EduTracker"),
                            ("إجابات من المستندات", "clientmore", "clientMORE"),
                            ("ترتيب الملفات", "doc-sorter", "Doc-sorter"),
                            ("موقع فعاليات بلغتين", "andalusia", "أندلسيا"),
                            ("تصوّر لموقع عقارات", "property", "البحث عن بيت حسب المنطقة"),
                        ):
                            assert (await page.goto(origin + path)).status == 404
                            panel = page.locator(".recovery-ar-examples")
                            summary = panel.locator("summary")
                            await summary.press("Enter")
                            await expect(panel).to_have_attribute("open", "")
                            link = panel.get_by_role("link", name=label, exact=True)
                            await link.focus()
                            await expect(link).to_be_focused()
                            box = await link.bounding_box()
                            assert box and box["height"] >= 44 and box["x"] >= -1, (engine.name, width, label, box)
                            assert box["x"] + box["width"] <= width + 1, (engine.name, width, label, box)
                            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                            if engine.name == "chromium" and width == 390 and slug == "property":
                                await panel.screenshot(path=output / "not-found-property-ar-390.png",
                                                       animations="disabled")
                            if engine.name == "chromium" and width == 390 and slug == "andalusia":
                                await panel.screenshot(path=output / "not-found-arabic-examples-390.png",
                                                       animations="disabled")
                            await link.press("Enter")
                            await expect(page).to_have_url(origin + f"/ar.html#example-{slug}-ar")
                            await expect(page.get_by_role("article", name=title, exact=True)).to_be_visible()
                        await page.close()
                        print(f"{engine.name} {width}px: 12 English and Arabic no-script examples from a nested 404")
                    for width, scripts, query, project in (
                        (390, True, "EduTracker", "EduTracker"),
                        (390, True, "مشغل وسائط", "VividPlay"),
                        (320, True, "مشغل وسائط", "VividPlay"),
                        (320, False, "EduTracker", None),
                    ):
                        page = await browser.new_page(viewport={"width": width, "height": 844},
                                                      java_script_enabled=scripts, reduced_motion="reduce")
                        await page.route("https://**/*", lambda request: request.abort())
                        path = "/test/enlarged/gone" if width == 320 else "/old/work/gone"
                        assert (await page.goto(origin + path)).status == 404
                        if width == 320:
                            await expect(page.locator("html")).to_have_css("font-size", "32px")
                        arabic_search = scripts and query.startswith("م")
                        search_label = "ابحث عن مشروع" if arabic_search else "Find a project by name"
                        search = page.get_by_role("search", name=search_label)
                        field = search.get_by_role("searchbox", name=search_label)
                        submit_label = "ابحث" if arabic_search else "Find project"
                        if arabic_search:
                            await page.get_by_role("link", name="انتقل للتواصل بالعربي").focus()
                            await page.keyboard.press("Tab")
                            await expect(page.get_by_role("link", name="شوف الخدمات بالعربي")).to_be_focused()
                            await page.keyboard.press("Tab")
                            await expect(field).to_be_focused()
                            await expect(search).to_have_css("direction", "rtl")
                            await expect(field).to_have_attribute("dir", "auto")
                            assert await field.evaluate("el => el.validity.valueMissing")
                        fallback = search.get_by_role("link", name="All projects", exact=True)
                        if scripts:
                            await expect(fallback).to_have_count(0)
                        else:
                            await expect(field).to_be_hidden()
                            await expect(search.get_by_role("button", name="Find project")).to_have_count(0)
                            await expect(page.locator(".recovery-search-ar")).to_be_hidden()
                            # The text engine skips noscript subtrees. Inspect the rendered node directly.
                            arabic_hint = page.locator(".recovery-ar-search-fallback")
                            await expect(arabic_hint).to_be_visible()
                            assert "اختَر مثال مباشرة" in (await arabic_hint.text_content() or "")
                            await expect(search.locator(".recovery-search-fallback")).to_contain_text(
                                "Search is off.")
                            assert (await fallback.bounding_box())["height"] >= 44
                            intact = await fallback.evaluate("""el => {
                              const text = el.firstChild;
                              const box = el.getBoundingClientRect();
                              return [...text.data.matchAll(/[^ ]+/g)].every(word => {
                                const range = new Range();
                                range.setStart(text, word.index);
                                range.setEnd(text, word.index + word[0].length);
                                const lines = Array.from(range.getClientRects());
                                return lines.length === 1 && lines[0].left >= box.left - 1
                                  && lines[0].right <= box.right + 1;
                              });
                            }""")
                            assert intact, f"{engine.name}: recovery label must wrap only between words"
                            await fallback.focus()
                            await expect(fallback).to_be_focused()
                            if engine.name == "chromium":
                                await search.locator(".recovery-search-fallback").screenshot(
                                    path=output / "not-found-search-fallback-320.png", animations="disabled")
                            await page.keyboard.press("Enter")
                            await expect(page).to_have_url(origin + "/#projects")
                            await expect(page.locator(".project-card:visible")).to_have_count(24)
                            await page.go_back()
                            assert urlsplit(page.url).path == path
                            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                            await page.close()
                            print(f"{engine.name} {width}px: gallery fallback works without scripts")
                            continue
                        await field.fill(query)
                        submit = search.get_by_role("button", name=submit_label)
                        await expect(submit).to_be_visible()
                        for control in (field, submit):
                            bounds = await control.bounding_box()
                            assert bounds and bounds["height"] >= 44 and bounds["x"] >= -1
                            assert bounds["x"] + bounds["width"] <= width + 1
                        assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                        if arabic_search and width == 320:
                            # Measure text with the input's font, allowing room for its native clear icon.
                            fit = await field.evaluate("""field => {
                                const css = getComputedStyle(field);
                                const ctx = document.createElement('canvas').getContext('2d');
                                ctx.font = css.fontWeight + ' ' + css.fontSize + ' ' + css.fontFamily;
                                const value = ctx.measureText(field.value).width;
                                const padding = parseFloat(css.paddingLeft) + parseFloat(css.paddingRight);
                                return {
                                    available: field.clientWidth - padding,
                                    needed: value + parseFloat(css.fontSize),
                                };
                            }""")
                            assert fit["available"] >= fit["needed"], (engine.name, fit)
                        if engine.name == "chromium" and arabic_search:
                            await search.screenshot(path=output / f"not-found-ar-search-{width}.png", animations="disabled")
                        if engine.name == "chromium" and scripts and query == "EduTracker":
                            await search.screenshot(path=output / "not-found-project-search-390.png", animations="disabled")
                        await field.press("Enter")
                        await expect(page).to_have_url(re.compile(r"/\?find=.*#projects$"))
                        address = urlsplit(page.url)
                        assert address.path == "/" and address.fragment == "projects", page.url
                        assert parse_qs(address.query) == {"find": [query]}, page.url
                        await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value(query)
                        await expect(page.locator(".project-card:visible .project-title")).to_have_text([project])
                        if engine.name == "chromium" and query == "EduTracker":
                            await page.locator("#case-edutracker").scroll_into_view_if_needed()
                            await page.screenshot(path=output / "not-found-edu-result-390.png", animations="disabled")
                        await page.go_back()
                        assert urlsplit(page.url).path == path
                        print(f"{engine.name} {width}px: same-origin recovery search preserved the name; scripts={scripts}")
                        await page.close()
                    await browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    asyncio.run(main())
