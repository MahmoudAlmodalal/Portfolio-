"""Browser checks for the public portfolio. Requires Python Playwright and Chromium."""
import asyncio
from base64 import b64decode
import os
import re
from urllib.parse import parse_qs, urlsplit
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = os.getenv("PORTFOLIO_URL", (ROOT / "index.html").as_uri())


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"),
            args=["--no-sandbox"],
        )
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, java_script_enabled=False, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            for lang, address, question, example, redaction, cleanup in (
                ("en", URL + "#process", "Do I need to share access or real data?", "made-up customer and appointment", "phone numbers", "remove it when the work is done"),
                ("ar", (ROOT / "ar.html").as_uri() + "#process-ar", "لازم أشارك بيانات أو صلاحيات؟", "اسم وموعد افتراضيين", "أرقام التلفونات", "شيل صلاحياته بعد انتهاء الشغل"),
            ):
                await page.goto(address)
                summary = page.locator("summary").filter(has_text=question)
                detail = summary.locator("..")
                body = detail.get_by_text(example, exact=False)
                await expect(body).to_be_hidden()
                assert (await summary.bounding_box())["height"] >= 44
                await summary.press("Enter")
                await expect(body).to_be_visible()
                steps = detail.get_by_role("listitem")
                await expect(steps).to_have_count(2)
                await expect(steps.nth(0)).to_contain_text(redaction)
                await expect(steps.nth(1)).to_contain_text(cleanup)
                await expect(summary).to_be_focused()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if width == 390:
                    await detail.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                    await expect(body).to_be_in_viewport()
                    await detail.screenshot(path=f"qa-artifacts/before-sharing-access-{lang}-390.png", animations="disabled")
                await summary.press("Enter")
                await expect(body).to_be_hidden()
            print(f"{width}px: bilingual access guidance opens and closes by keyboard without JavaScript")
            await page.close()
        arabic_url = (ROOT / "ar.html").as_uri()
        for width, scripts in ((320, False), (390, True), (1440, True)):
            page = await browser.new_page(viewport={"width": width, "height": 900},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(arabic_url + "#samples")
            link = page.get_by_role("navigation", name="أمثلة حسب احتياجك").get_by_role("link", name="دعم العملاء")
            await link.press("Enter")
            sample_url = arabic_url + "#example-clientmore-ar"
            await expect(page).to_have_url(sample_url)
            example = page.get_by_role("article", name="clientMORE", exact=True)
            await expect(example).to_be_focused()
            returns = example.locator(".support-example-ar")
            await expect(returns.locator("[data-answer-path] strong")).to_have_text(["الجواب مكتوب", "الجواب مش موجود", "قرار لموظف"])
            await expect(returns.locator(".answer-source")).to_contain_text("سياسة افتراضية، بند ٢")
            await expect(returns.locator('[data-answer-path="policy"]')).to_contain_text("١٤ يوم من الاستلام، حسب البند ٢")
            await expect(returns).to_contain_text("الموظف بيراجع الطلب")
            await expect(returns).to_contain_text("مش محادثة حقيقية")
            await expect(example.locator("figcaption")).to_contain_text("ليست لوحة محادثات العملاء")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width == 390:
                await example.locator("img").scroll_into_view_if_needed()
                await example.locator("img").evaluate("img => img.decode()")
                await example.screenshot(path="qa-artifacts/arabic-clientmore-case-390.png", animations="disabled")
                await returns.screenshot(path="qa-artifacts/arabic-clientmore-returns-390.png", animations="disabled")
            await example.get_by_role("link", name="التفاصيل بالإنجليزي").press("Enter")
            await expect(page).to_have_url(URL + "#case-clientmore")
            english = page.locator("#case-clientmore")
            await english.get_by_role("link", name="المثال بالعربي").press("Enter")
            await expect(page).to_have_url(sample_url)
            await example.get_by_role("link", name="بدي مشروع مشابه").click()
            await expect(page).to_have_url(arabic_url + "#contact")
            if scripts:
                await expect(page.locator("#brief-example-title")).to_have_text("clientMORE")
                await page.locator("#brief-audience").fill("فريق الدعم")
                await page.locator("#brief-need").fill("الرد على أسئلة المتجر")
                await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
                await expect(page.locator("#brief-draft")).to_have_value(re.compile("clientMORE"))
            print(f"{width}px scripts={scripts}: Arabic support case, reciprocal link, and contact path")
            await page.close()
        for width in (320, 390, 768, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # Keep this anchor/geometry test independent of third-party font timing.
            await page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            await page.goto(URL)
            await expect(page.get_by_role("heading", level=1)).to_have_accessible_name(
                "Software for busy teams."
            )
            await expect(page.locator("#hero-title .hero-line-mask")).to_have_count(2)
            await expect(page.locator("#hero-title em")).to_have_css("color", "rgb(159, 54, 0)")
            await expect(page.locator(".hero-actions .btn-primary")).to_have_css("background-color", "rgb(43, 29, 20)")
            assert await page.locator("#hero-title").evaluate("(h) => h.scrollWidth <= h.clientWidth + 1")
            await expect(page.locator(".hero-art img")).to_be_visible()
            if width <= 390:
                buttons = [await page.locator(f".hero-actions .{kind}").bounding_box() for kind in ("btn-primary", "btn-ghost")]
                assert all(box and box["height"] >= 44 for box in buttons)
                assert abs(buttons[0]["y"] - buttons[1]["y"]) <= 1
            assert await page.locator("img[fetchpriority=high]").count() == 1
            await expect(page.locator(".hero-art img")).to_have_attribute("fetchpriority", "high")
            await expect(page.locator("#case-2wash img")).to_have_attribute("loading", "lazy")
            noor = page.locator("#case-noor-al-huda")
            await expect(noor.get_by_role("link", name="Open sign-in page")).to_have_attribute(
                "href", "https://nooralhodaa.vercel.app/login"
            )
            assert await page.locator("#lightbox-img").get_attribute("src") is None
            dock = page.get_by_role("navigation", name="Mobile bottom navigation")
            if await dock.is_visible():
                await expect(dock.locator('[aria-current="location"]')).to_have_count(0)
                process_link = dock.get_by_role("link", name="How I work")
                await process_link.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#process")
                await expect(process_link).to_have_attribute("aria-current", "location")
                contact_link = dock.get_by_role("link", name="Contact")
                await contact_link.click()
                await expect(page).to_have_url(URL + "#contact")
                await expect(contact_link).to_have_attribute("aria-current", "location")
                await page.go_back()
                await expect(page).to_have_url(URL + "#process")
                await expect(process_link).to_have_attribute("aria-current", "location")
                await page.goto(URL)
                await expect(dock.locator('[aria-current="location"]')).to_have_count(0)
            meta = page.locator('meta[property="og:image"]')
            await expect(meta).to_have_attribute("content", "https://mahmoud-almoudalal.me/images/portfolio-share.jpg")
            await expect(page.locator('meta[name="twitter:card"]')).to_have_attribute("content", "summary_large_image")
            size = await page.evaluate("""async () => {
                const img = new Image();
                img.src = new URL('images/portfolio-share.jpg', location.href).href;
                await img.decode();
                return [img.naturalWidth, img.naturalHeight];
            }""")
            assert size == [1200, 630]
            await expect(page.locator(".service-card")).to_have_count(3)
            await expect(page.locator(".process-steps li")).to_have_count(3)
            await expect(page.get_by_role("heading", name="I build products and teach programming.")).to_have_count(1)
            await expect(page.locator(".about-note")).to_have_count(2)
            await expect(page.get_by_role("link", name="View my CV")).to_have_attribute("href", "professional-cv.html")
            await expect(page.get_by_role("heading", name="Professional experience")).to_have_count(1)
            await expect(page.get_by_role("link", name="See qualifications")).to_have_attribute("href", "#education")
            credentials = page.locator("#education")
            disclosure = credentials.get_by_text("Browse certificates", exact=True)
            certificate_links = credentials.locator(".cert-item")
            await expect(certificate_links).to_have_count(11)
            await expect(certificate_links.first).to_be_hidden()
            transcript = credentials.get_by_role("link", name="Official university transcript")
            await expect(transcript).to_be_visible()
            await credentials.focus()
            await page.keyboard.press("Tab")
            await expect(transcript).to_be_focused()
            assert (await transcript.bounding_box())["height"] >= 44
            await expect(transcript).to_have_css("outline-style", "solid")
            ratios = await transcript.evaluate(r"""link => {
                const rgb = color => color.match(/\d+(?:\.\d+)?/g).slice(0, 3).map(Number);
                const luma = color => rgb(color).map(v => {
                    const s = v / 255;
                    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
                }).reduce((sum, value, i) => sum + value * [0.2126, 0.7152, 0.0722][i], 0);
                const bg = luma(getComputedStyle(link.closest(".edu-card")).backgroundColor);
                const ratio = color => {
                    const fg = luma(color);
                    return (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05);
                };
                const probe = document.createElement("span");
                probe.style.color = "var(--accent-dark)";
                link.append(probe);
                const legacy = ratio(getComputedStyle(probe).color);
                probe.remove();
                const style = getComputedStyle(link);
                return {legacy, text: ratio(style.color), outline: ratio(style.outlineColor)};
            }""")
            assert ratios["legacy"] < 4.5 <= ratios["text"], ratios
            assert ratios["outline"] >= 3, ratios
            print(f"{width}px transcript contrast: previous {ratios['legacy']:.2f}:1; text {ratios['text']:.2f}:1; keyboard ring {ratios['outline']:.2f}:1")
            await disclosure.locator("xpath=ancestor::summary").focus()
            await page.keyboard.press("Enter")
            await expect(certificate_links.first).to_be_visible()
            await page.keyboard.press("Tab")
            await expect(certificate_links.first).to_be_focused()
            await disclosure.click()
            await expect(certificate_links.first).to_be_hidden()
            await expect(page.locator(".process-deliverable")).to_have_count(3)
            for step in await page.locator(".process-steps li").all():
                await expect(step.locator(".process-deliverable")).to_be_visible()
            questions = page.locator(".process-questions-list")
            await expect(questions.locator("details")).to_have_count(8)
            await expect(questions.locator("#booking-status-question")).to_have_text(
                "When is my booking confirmed?"
            )
            question = questions.get_by_text("I already have a site or tool.", exact=True)
            await question.scroll_into_view_if_needed()
            assert (await question.bounding_box())["height"] >= 44
            await question.focus()
            await page.keyboard.press("Enter")
            await expect(questions.locator("details[open] p").first).to_contain_text("without assuming you need to start over")
            await expect(questions.get_by_text("the team received their request.", exact=False)).to_be_visible()
            repair_email = questions.get_by_role("link", name="Draft an email about the issue")
            assert (await repair_email.bounding_box())["height"] >= 44
            await page.keyboard.press("Tab")
            await expect(repair_email).to_be_focused()
            draft = urlsplit(await repair_email.get_attribute("href"))
            payload = parse_qs(draft.query)
            assert (draft.scheme, draft.path) == ("mailto", "ghg17273@gmail.com")
            assert payload["subject"] == ["Improve an existing site or tool"]
            assert all(item in payload["body"][0] for item in (
                "Public link, if available", "What happens now?", "What should happen instead?",
                "Which device or browser?"
            ))
            await question.focus()
            await page.keyboard.press("Enter")
            await expect(questions.locator("details[open]")).to_have_count(0)
            handover = questions.get_by_text("What happens when it’s ready?", exact=True)
            handover_link = page.get_by_role("link", name="Go to the handover checklist")
            await expect(handover_link).to_have_attribute("href", "#handover-question")
            await handover_link.press("Enter")
            await expect(page).to_have_url(URL + "#handover-question")
            await expect(handover).to_be_focused()
            await handover.press("Enter")
            checklist = handover.locator("..").locator(".process-handover")
            await expect(checklist).to_be_visible()
            await expect(checklist.locator("li")).to_have_text([
                "Try it: Send a test booking request from a phone and label it “Test booking 01”. Ask the booking lead to find that exact request in the agreed inbox. A “Request sent” message on the site isn’t proof the team received it.",
                "Update it: Ask someone on your team to change a sample class time from 5 to 6 p.m. "
                "Open the class page in a private window without signing in. It should show 6 p.m. "
                "Visitors still see 5 p.m.? Check that the edit was published, not saved as a draft. "
                "Reopen the public course page before sending the link to students.",
                "Keep access: Confirm who manages the domain and website accounts, and check that they can sign in on their own. "
                "Try two accounts: The booking coordinator should be able to review a test booking from their own account, "
                "but shouldn’t be able to change billing. The owner can manage both.",
            ])
            await expect(checklist.get_by_role("list")).to_have_class("handover-checklist")
            note = checklist.locator(".handover-recheck")
            await expect(note).to_be_visible()
            await expect(note).to_contain_text("try again before opening the form to customers")
            assert await note.evaluate("el => el.scrollWidth <= el.clientWidth")
            if width == 390:
                Path("qa-artifacts").mkdir(exist_ok=True)
                await checklist.screenshot(path="qa-artifacts/english-handover-steps-390.png",
                                           animations="disabled")
            await page.keyboard.press("Enter")
            await expect(checklist).to_be_hidden()
            await expect(page.get_by_role("link", name="Tell me what you need")).to_have_attribute("href", "#contact")
            await expect(page.locator("#prototype-switcher, #architecture-canvas, [data-arch-trigger]")).to_have_count(0)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            cta = page.get_by_role("link", name="Tell me about your project")
            await expect(cta).to_have_attribute("href", "#contact")
            work = page.get_by_role("link", name="See selected work")
            await expect(work).to_have_attribute("href", "#projects")
            await work.click()
            await expect(page).to_have_url(URL + "#projects")
            await page.goto(URL)
            assert (await cta.bounding_box())["y"] < 700
            await cta.click()
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.locator(".contact-brief li")).to_have_count(3)
            email = page.get_by_role("link", name="Start a project email")
            await expect(email).to_be_visible()
            # Compare against the former order with the same style and viewport.
            contact_positions = await email.evaluate("""link => {
                const card = link.closest('.contact-card');
                const checklistTitle = card.querySelector('#contact-brief-title');
                const checklist = card.querySelector('.contact-brief');
                const otherLinks = card.querySelector('.contact-links');
                const controls = card.querySelector('.contact-email-start');
                const measure = () => link.getBoundingClientRect().top - card.getBoundingClientRect().top;
                const now = measure();
                const precedes = !!(controls.compareDocumentPosition(checklistTitle) & Node.DOCUMENT_POSITION_FOLLOWING);
                card.insertBefore(checklistTitle, controls);
                card.insertBefore(checklist, controls);
                const oldOrder = measure();
                card.insertBefore(checklistTitle, otherLinks);
                card.insertBefore(checklist, otherLinks);
                return {now, oldOrder, precedes};
            }""")
            assert contact_positions["precedes"], contact_positions
            if width <= 390:
                assert contact_positions["oldOrder"] - contact_positions["now"] >= 100, contact_positions
            print(f"{width}px contact CTA: {contact_positions['oldOrder'] - contact_positions['now']:.0f}px closer than former order")
            href = urlsplit(await email.get_attribute("href"))
            assert (href.scheme, href.path) == ("mailto", "ghg17273@gmail.com")
            payload = parse_qs(href.query)
            assert payload["subject"] == ["Project enquiry"]
            assert all(prompt in payload["body"][0] for prompt in (
                "Who will use it?", "What should be easier?", "Is there a deadline"
            ))
            assert (await email.bounding_box())["height"] >= 44
            copy_email = page.get_by_role("button", name="Copy email")
            assert (await copy_email.bounding_box())["height"] >= 44
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async (address) => { window.qaCopiedEmail = address; }}
            })""")
            await copy_email.focus()
            await page.keyboard.press("Enter")
            await expect(page.locator("#contact-copy-status")).to_have_text("Email address copied.")
            assert await page.evaluate("window.qaCopiedEmail") == href.path
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async () => { throw new Error('clipboard denied'); }}
            })""")
            await copy_email.click()
            manual = page.get_by_label("Email address")
            await expect(manual).to_be_focused()
            await expect(manual).to_have_value(href.path)
            assert await manual.evaluate("(el) => el.selectionStart === 0 && el.selectionEnd === el.value.length")
            await expect(manual).to_have_accessible_description(
                "Copy the address below and paste it into the To field of a new email.")
            if width == 390:
                await page.locator("#contact-copy-manual").screenshot(
                    path="qa-artifacts/contact-manual-address-390.png", animations="disabled")

            category_group = page.get_by_role("group", name="Project categories")
            await expect(category_group.get_by_role("button")).to_have_count(4)
            for button in await category_group.get_by_role("button").all():
                box = await button.bounding_box()
                assert box and box["height"] >= 44 and box["x"] >= 0
                assert box["x"] + box["width"] <= width
            assert await category_group.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
            await expect(page.locator("#project-count")).to_contain_text("Showing")
            counts_before = await page.locator("#project-count").inner_text()
            await page.get_by_role("button", name="AI & automation").click()
            assert await page.locator("#project-count").inner_text() != counts_before
            await expect(page.get_by_role("button", name="AI & automation")).to_have_attribute("aria-pressed", "true")
            await expect(page.locator(".featured-project:visible .project-title")).to_have_text("clientMORE")
            await page.locator("#skills").get_by_role("link", name="Online booking 2Wash").click()
            await expect(page).to_have_url(URL + "#case-2wash")
            await expect(page.locator("#case-2wash")).to_be_visible()
            await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            shortcut_toggle = page.get_by_text("Jump to an example", exact=True)
            if width <= 390:
                await expect(shortcut_toggle).to_be_visible()
                assert (await shortcut_toggle.bounding_box())["height"] >= 44
                await expect(page.get_by_role("navigation", name="Start by project need")).to_have_count(0)
                await shortcut_toggle.focus()
                await page.keyboard.press("Enter")
            index = page.get_by_role("navigation", name="Start by project need")
            await expect(index.get_by_role("link")).to_have_count(6)
            await index.scroll_into_view_if_needed()
            links = [await link.bounding_box() for link in await index.get_by_role("link").all()]
            assert all(box and box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width for box in links)
            columns = 1 if width <= 340 else (2 if width <= 390 else (3 if width < 1200 else 6))
            for row_start in range(0, len(links), columns):
                row = links[row_start:row_start + columns]
                assert all(abs(row[0]["y"] - box["y"]) <= 1 for box in row)
                if row_start:
                    previous = links[row_start - columns]
                    assert row[0]["y"] >= previous["y"] + previous["height"] - 1
            await page.get_by_role("button", name="AI & automation").click()
            await page.get_by_role("searchbox", name="Find a project").fill("clientMORE")
            business = index.get_by_role("link", name="Business website Summit Creative Studio")
            await business.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#case-summit")
            await expect(page.locator("#case-summit")).to_be_visible()
            await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
            await expect(page.locator("#case-summit")).to_have_css("outline-style", "solid")
            summit = page.get_by_role("article", name="Summit Creative Studio")
            journey = summit.get_by_role("list", name="From browsing to getting in touch")
            await expect(journey.get_by_role("listitem")).to_have_text([
                "See what’s offered. Start with Services.",
                "Check the fit. Browse Selected work.",
                "Take the next step. Find Start a project in the header.",
            ])
            assert await summit.evaluate("""card => (
                card.querySelector('.studio-journey').getBoundingClientRect().bottom <=
                card.querySelector('.website-example-actions').getBoundingClientRect().top + 1
            )""")
            await summit.locator("img").scroll_into_view_if_needed()
            await summit.locator("img").evaluate("img => img.decode()")
            if width in (390, 1440):
                await summit.screenshot(path=f"qa-artifacts/summit-client-journey-{width}.png", animations="disabled")
            await summit.get_by_role("link", name="Enlarge preview of Summit Creative Studio").press("Enter")
            modal = page.get_by_role("dialog", name="Summit Creative Studio")
            await expect(modal.locator("#lightbox-view-description")).to_contain_text("Start a project")
            await page.keyboard.press("Escape")
            for slug, title in (("summit", "Summit Creative Studio"), ("andalusia", "Andalusia CMS")):
                action = page.locator(f"#case-{slug}").get_by_role("link", name="Plan a similar website")
                await action.scroll_into_view_if_needed()
                assert (await action.bounding_box())["height"] >= 44
                await action.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#contact")
                await expect(page.locator("#contact-example-name")).to_have_text(title)
                starter = page.get_by_role("link", name="Start a project email")
                contextual_body = parse_qs(urlsplit(await starter.get_attribute("href")).query)["body"][0]
                assert f"I saw {title} in your portfolio" in contextual_body
            await page.get_by_role("button", name="Remove reference").click()
            await page.get_by_role("button", name="Web & design").click()
            jump = index.get_by_role("link", name="Customer support clientMORE")
            assert (await jump.bounding_box())["height"] >= 44
            await jump.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#case-clientmore")
            await expect(page.locator("#case-clientmore")).to_be_visible()
            ai_case = page.locator("#case-clientmore")
            await ai_case.get_by_text("About clientMORE", exact=True).click()
            support_example = ai_case.locator(".support-example")
            await expect(support_example.locator("#support-example-title")).to_have_text("Example: a customer asks about returns")
            await expect(support_example.locator("[data-answer-path]")).to_have_count(3)
            await expect(support_example.get_by_text("Let a support person handle the exception.", exact=False)).to_be_visible()
            assert await support_example.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
            await ai_case.get_by_text("About clientMORE", exact=True).click()
            await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            expanded = page.locator("#projects-toggle-btn")
            before = await page.locator(".additional-projects-grid .project-card:visible").count()
            first_new = page.locator(".additional-projects-grid .project-card.is-collapsed").first.locator(".project-title")
            first_new_title = await first_new.text_content()
            await expanded.click()
            await expect(expanded).to_have_attribute("aria-expanded", "true")
            await expect(page.get_by_role("heading", name=first_new_title, exact=True)).to_be_focused()
            await expect(page.get_by_role("heading", name=first_new_title, exact=True)).to_be_in_viewport()
            assert await page.locator(".additional-projects-grid .project-card:visible").count() > before
            assert await page.locator("#project-count").inner_text() != counts_before
            await expanded.click()
            await expect(expanded).to_have_attribute("aria-expanded", "false")
            await expect(page.locator(".additional-projects-head h3")).to_be_focused()
            await expect(page.locator(".featured-project .project-outcome")).to_have_count(4)
            search = page.get_by_role("searchbox", name="Find a project")
            for term, title in (("حَجْز", "2Wash"), ("حضور", "EduTracker"), ("أجوبة مستندات", "clientMORE"),
                                ("موقع شركة", "Summit Creative Studio"), ("appointment", "2Wash")):
                await search.fill(term)
                await expect(page.locator(".project-card:visible .project-title")).to_have_text([title])
                await expect(search).to_have_value(term)
                if term == "حَجْز":
                    await expect(search).to_have_css("direction", "rtl")
            await search.fill("")
            await search.fill("Phone Sales")
            comparison = page.locator("#case-phone-sales")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["Phone Sales"])
            await comparison.scroll_into_view_if_needed()
            await expect(comparison.locator(".comparison-example")).to_contain_text("compare them side by side")
            await expect(comparison.locator(".comparison-price-note")).to_contain_text("aren’t current offers")
            await expect(comparison.get_by_role("link", name="View website")).to_have_attribute(
                "href", "https://phone-sales-dusky.vercel.app/"
            )
            assert await comparison.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
            example_box = await comparison.locator(".comparison-example").bounding_box()
            photo_box = await comparison.locator(".project-card-img").bounding_box()
            action_box = await comparison.locator(".project-actions").bounding_box()
            assert example_box["y"] + example_box["height"] <= action_box["y"] + 1
            if width >= 701:
                assert example_box["x"] >= photo_box["x"] + photo_box["width"] - 1
            await search.fill("  EDUtracker ")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["EduTracker"])
            await expect(page.locator("#project-count")).to_have_text("1 matching project")
            await page.get_by_role("button", name="Web & design").click()
            await expect(page.locator("#project-no-results")).to_be_visible()
            across = page.get_by_role("button", name="Search all categories")
            await expect(across).to_be_visible()
            assert (await across.bounding_box())["height"] >= 44
            await across.focus()
            await page.keyboard.press("Enter")
            await expect(search).to_be_focused()
            await expect(search).to_have_value("  EDUtracker ")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["EduTracker"])
            await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            await page.get_by_role("button", name="Web & design").click()
            await page.locator("#skills").get_by_role("link", name="Online booking 2Wash").click()
            await expect(search).to_have_value("")
            await expect(page.locator("#case-2wash")).to_be_visible()
            await page.get_by_role("button", name="Web & design").click()
            await search.fill("no-matching-example")
            recovery = page.get_by_role("group", name="Suggested project searches")
            await expect(recovery).to_be_visible()
            await expect(across).to_be_hidden()
            attendance = recovery.get_by_role("button", name="Attendance example")
            assert (await attendance.bounding_box())["height"] >= 44
            await attendance.focus()
            await page.keyboard.press("Enter")
            await expect(page.get_by_role("heading", name="EduTracker", exact=True)).to_be_focused()
            await expect(search).to_have_value("EduTracker")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["EduTracker"])
            await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            await search.fill("no-matching-example")
            await page.get_by_role("group", name="Change search scope").get_by_role(
                "button", name="Show all projects").click()
            await expect(search).to_have_value("")
            await expect(recovery).not_to_be_visible()
            await search.fill("not-a-portfolio-project")
            await page.get_by_role("button", name="Clear", exact=True).click()
            await expect(search).to_be_focused()
            await expect(page.locator("#project-no-results")).not_to_be_visible()
            await expect(page.get_by_role("button", name="Copy results link")).not_to_be_visible()
            await page.get_by_role("button", name="Web & design").click()
            category_link = page.get_by_role("button", name="Copy category link", exact=True)
            await expect(category_link).to_be_visible()
            await search.fill("Summit Creative Studio")
            await expect(category_link).to_be_hidden()
            await expect(page.get_by_role("button", name="Copy category only", exact=True)).to_be_visible()
            # Verify both writing the generated link and the fallback when denied.
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async (value) => { window.qaCopiedLink = value; }}
            })""")
            share = page.get_by_role("button", name="Copy results link")
            assert (await share.bounding_box())["height"] >= 44
            await share.click()
            await expect(page.locator("#project-share-status")).to_have_text("Results link copied.")
            copied = await page.evaluate("window.qaCopiedLink")
            assert parse_qs(urlsplit(copied).query) == {"work": ["web-design"], "find": ["Summit Creative Studio"]}
            assert urlsplit(copied).fragment == "projects"
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async () => { throw new Error('clipboard denied'); }}
            })""")
            await share.click()
            fallback = page.get_by_label("Results link to copy", exact=True)
            await expect(fallback).to_be_focused()
            await expect(fallback).to_have_value(copied)
            shared_page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
            await shared_page.goto(copied)
            await expect(shared_page.get_by_role("searchbox", name="Find a project")).to_have_value("Summit Creative Studio")
            await expect(shared_page.get_by_role("button", name="Web & design")).to_have_attribute("aria-pressed", "true")
            await expect(shared_page.locator(".project-card:visible .project-title")).to_have_text(["Summit Creative Studio"])
            lone = shared_page.locator(".project-card:visible")
            await lone.scroll_into_view_if_needed()
            image, title, grid = await lone.evaluate("""el => [
                el.querySelector('.project-card-img'),
                el.querySelector('.project-title'),
                el.parentElement,
            ].map(item => item.getBoundingClientRect().toJSON())""")
            if width >= 701:
                assert image["width"] >= grid["width"] * .5
                assert title["x"] >= image["right"] and title["y"] < image["bottom"]
            else:
                assert image["width"] >= grid["width"] * .94
                assert title["y"] >= image["bottom"]
            assert 1.48 <= image["width"] / image["height"] <= 1.72
            assert await shared_page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await shared_page.close()
            await page.get_by_role("button", name="All", exact=True).click()
            await page.get_by_role("button", name="Clear", exact=True).click()
            case = page.locator("#case-2wash")
            await case.locator(".case-main-actions").scroll_into_view_if_needed()
            main_actions = case.get_by_role("group", name="Explore or discuss this project")
            buttons = await main_actions.get_by_role("link").all()
            bounds = [await button.bounding_box() for button in buttons]
            assert len(bounds) == 2 and all(box and box["height"] >= 44 for box in bounds)
            secondary = await case.get_by_role("button", name="Copy case link").bounding_box()
            assert secondary and secondary["y"] >= max(box["y"] + box["height"] for box in bounds) - 1
            await case.get_by_role("link", name="Discuss a project", exact=True).click()
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.locator("#contact-example")).to_contain_text("2Wash")
            contextual = parse_qs(urlsplit(await email.get_attribute("href")).query)
            assert "I saw 2Wash in your portfolio" in contextual["body"][0]
            draft_copy = page.get_by_role("button", name="Copy message draft")
            assert (await draft_copy.bounding_box())["height"] >= 44
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true, value: {writeText: async (value) => { window.qaMessageDraft = value; }}
            })""")
            await draft_copy.focus()
            await page.keyboard.press("Enter")
            await expect(page.locator("#contact-draft-status")).to_contain_text("Draft copied")
            assert await page.evaluate("window.qaMessageDraft") == contextual["body"][0]
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true, value: {writeText: async () => { throw new Error('clipboard denied'); }}
            })""")
            await draft_copy.click()
            manual_draft = page.get_by_role("textbox", name="Message draft")
            await expect(manual_draft).to_be_focused()
            await expect(page.get_by_label("Email address")).to_be_hidden()
            await expect(manual_draft).to_have_value(contextual["body"][0].replace("\r\n", "\n"))
            await expect(manual_draft).to_have_accessible_description(
                "Copy the selected text into a new email and edit it before sending. "
                "Coming back later? Copy the text before closing this page.")
            assert await manual_draft.evaluate(
                "el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
            reminder = page.locator("#contact-draft-copy-before-close")
            assert await reminder.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            if width == 390:
                await page.locator("#contact-draft-manual").screenshot(
                    path="qa-artifacts/contact-manual-draft-390.png", animations="disabled")

            assert "Who will use it?" in contextual["body"][0]
            await page.get_by_role("button", name="Remove reference").click()
            await expect(manual_draft).to_be_hidden()
            await expect(email).to_be_focused()
            assert parse_qs(urlsplit(await email.get_attribute("href")).query) == payload
            share_case = case.get_by_role("button", name="Copy case link")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async (value) => { window.qaCopiedCase = value; }}
            })""")
            await share_case.click()
            await expect(case.locator(".case-share-feedback")).to_have_text("Case link copied.")
            assert await page.evaluate("window.qaCopiedCase") == URL + "#case-2wash"
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: {writeText: async () => { throw new Error('clipboard denied'); }}
            })""")
            await share_case.click()
            case_link = case.get_by_role("textbox", name="Copy this case link")
            await expect(case_link).to_be_focused()
            await expect(case_link).to_have_value(URL + "#case-2wash")
            detail = case.locator(".project-details")
            summary = detail.locator("summary")
            await expect(detail.locator(".project-facts")).not_to_be_visible()
            await summary.focus()
            await page.keyboard.press("Enter")
            await expect(detail.locator(".project-facts")).to_be_visible()
            await expect(detail.get_by_role("heading", name="Customer booking and owner tools")).to_be_visible()
            edu = page.locator("#case-edutracker")
            await edu.get_by_text("About EduTracker", exact=True).click()
            await expect(edu.get_by_role("heading", name="Co-founder and backend developer")).to_be_visible()
            await edu.get_by_text("About EduTracker", exact=True).click()
            await summary.focus()
            await expect(detail.locator(".project-facts")).to_contain_text("Manage queues and payouts")
            await page.keyboard.press("Enter")
            await expect(detail.locator(".project-facts")).not_to_be_visible()
            await noor.get_by_text("About Noor Al-Huda", exact=True).click()
            await expect(noor.locator(".case-access-note")).to_contain_text("don’t show student records or a public demo")
            await expect(noor.locator(".project-facts dt")).to_have_text(["01 · Record", "02 · Review", "03 · Share"])
            await noor.get_by_role("link", name="Preview Noor Al-Huda sign-in").click()
            noor_preview = page.get_by_role("dialog", name="Noor Al-Huda")
            await expect(noor_preview.get_by_text("Sign-in screen", exact=True)).to_be_visible()
            await expect(noor_preview.locator("#lightbox-view-description")).to_contain_text(
                "You can read the Arabic example without signing in."
            )
            await expect(noor_preview.get_by_role("link", name="Open sign-in page")).to_have_attribute(
                "href", "https://nooralhodaa.vercel.app/login"
            )
            await expect(noor_preview.get_by_role("button", name="Next preview")).to_have_count(0)
            await noor_preview.get_by_role("button", name="Close visual preview").click()
            preview = page.get_by_role("link", name="View 2Wash previews")
            await preview.focus()
            await page.keyboard.press("Enter")
            await expect(page.get_by_role("dialog", name="2Wash")).to_be_visible()
            await expect(page.get_by_role("button", name="Close visual preview")).to_be_focused()
            assert await page.locator("#main-content").evaluate("(el) => el.inert")
            await page.locator("#main-content").evaluate("(el) => el.focus()")
            await expect(page.get_by_role("button", name="Close visual preview")).to_be_focused()
            if width >= 801:
                await expect(page.locator("#lightbox-keys")).to_be_visible()
            await page.keyboard.press("Shift+Tab")
            await expect(page.get_by_role("link", name="Visit project website")).to_be_focused()
            await expect(page.locator("#lightbox-img")).to_be_visible()
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "images/live/2wash.webp")
            gallery_description = page.locator("#lightbox-view-description")
            await expect(gallery_description).to_be_visible()
            await expect(gallery_description).to_have_text("Saved website screenshot: customers can find a nearby car care center and start a booking.")
            assert await page.locator("#lightbox-img").evaluate("async (img) => { await img.decode(); return img.naturalWidth > 0; }")
            image_box = await page.locator("#lightbox-img").bounding_box()
            nav_box = await page.get_by_role("group", name="Preview navigation").bounding_box()
            assert image_box and nav_box and image_box["y"] + image_box["height"] <= nav_box["y"] + 1
            await page.keyboard.press("ArrowRight")
            await expect(page.locator("#lightbox-counter")).to_have_text("2 / 2")
            await expect(gallery_description).to_have_text("Illustration, not a live dashboard: it shows how a center follows upcoming visits and the service queue.")
            await expect(page.locator("#lightbox-img")).to_have_attribute("src", "images/illustrations/car-care-queue.svg")
            await expect(page.locator("#lightbox-view-label")).to_have_text("Preview 2 of 2: Partner workflow illustration")
            await page.get_by_role("button", name="Previous preview").click()
            await expect(page.locator("#lightbox-view-label")).to_have_text("Preview 1 of 2: Customer booking screen")
            await expect(page.locator("#lightbox-img")).to_have_attribute("alt", "2Wash: Customer booking screen")
            await page.keyboard.press("Escape")
            await expect(preview).to_be_focused()
            assert not await page.locator("#main-content").evaluate("(el) => el.inert")
            await expect(page.get_by_role("dialog")).to_have_count(0)
            # Use a deliberately missing path, then move to an available screenshot.
            await preview.evaluate("(el) => el.dataset.images = 'images/qa-missing-preview.webp,images/live/2wash.webp'")
            await preview.click()
            unavailable = page.get_by_text("Preview unavailable", exact=True)
            await expect(unavailable).to_be_visible()
            await expect(gallery_description).to_be_hidden()
            await expect(page.locator("#lightbox-img")).not_to_be_visible()
            await expect(page.locator("#lightbox-original")).to_be_hidden()
            assert await page.locator("#lightbox-original").get_attribute("href") is None
            await expect(page.get_by_role("link", name="Visit project website")).to_be_visible()
            await page.get_by_role("button", name="Next preview").click()
            await expect(page.locator("#lightbox-img")).to_be_visible()
            await expect(unavailable).not_to_be_visible()
            await expect(page.locator("#lightbox-original")).to_have_attribute("href", re.compile(r"/2wash\.webp$"))
            await page.keyboard.press("Escape")
            await expect(preview).to_be_focused()
            media_types = {
                "Summit Creative Studio": "Website screenshot",
                "Real Estate Landing Page": "Concept illustration",
                "BookHaven": "Presentation mockup",
            }
            assert await page.locator(".project-media-type").count() == 24
            for name, label in media_types.items():
                await search.fill(name)
                card = page.locator(".project-card:visible")
                await expect(card.locator(".project-meta .project-media-type")).to_have_text(label)
                await card.scroll_into_view_if_needed()
                # Sample within one layout frame; reveal animations can move the card.
                meta, number, badge, title = await card.evaluate("""el =>
                    ['.project-meta', '.project-num', '.project-media-type', '.project-title']
                    .map(selector => el.querySelector(selector).getBoundingClientRect().toJSON())
                """)
                assert badge["y"] + badge["height"] <= title["y"] + 1
                assert badge["x"] > number["x"] and badge["width"] < meta["width"], (width, name, meta, number, badge)
                assert abs(badge["y"] + badge["height"] / 2 - number["y"] - number["height"] / 2) <= 1
            await search.fill("Real Estate Landing Page")
            real_estate = page.get_by_role("link", name="Enlarge preview of Real Estate Landing Page")
            await real_estate.click()
            await expect(page.locator("#lightbox-view-label")).to_have_text("Concept illustration")
            await expect(page.get_by_role("link", name="View portfolio entry")).to_be_visible()
            await page.keyboard.press("Escape")
            await search.fill("Itqan Quranic CMS")
            itqan = page.locator(".project-card:visible")
            await expect(itqan.get_by_text("Concept illustration", exact=True)).to_be_visible()
            diagram = itqan.get_by_role("img", name="Concept diagram: a shared Quranic library supplies text and recitations to connected apps")
            await diagram.scroll_into_view_if_needed()
            await page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=await diagram.element_handle())
            assert await diagram.evaluate("async img => { await img.decode(); return img.naturalWidth === 1200 && img.naturalHeight === 750; }")
            await expect(itqan.get_by_text("My contributions, merged by Itqan")).to_be_visible()
            await expect(itqan.get_by_text("even when both are managed by the same account", exact=False)).to_be_visible()
            await expect(itqan.get_by_text("This change was documentation, not an installer.", exact=False)).to_be_visible()
            for link_text, pr in (("Code: identify connected apps", 453), ("Design: reuse the same resource release", 455)):
                link = itqan.get_by_role("link", name=link_text)
                await expect(link).to_have_attribute("href", f"https://github.com/Itqan-community/cms-backend/pull/{pr}")
                await link.scroll_into_view_if_needed()
                assert (await link.bounding_box())["height"] >= 44
            await search.fill("Summit Creative Studio")
            summit = page.locator(".project-card:visible")
            summit_img = summit.locator("img")
            await summit_img.scroll_into_view_if_needed()
            # Exercise the same both-sources-missing fixture as the render job.
            await summit_img.evaluate("""img => {
                img.setAttribute('srcset', 'images/qa-unavailable-small.webp 480w, images/qa-unavailable-large.webp 1200w');
                img.src = 'images/qa-unavailable-original.webp';
            }""")
            await expect(summit.get_by_text("Preview image unavailable")).to_be_visible()
            fallback_link = summit.get_by_role("link", name="Summit Creative Studio: Visit website", exact=True)
            await expect(fallback_link).to_have_attribute("href", "https://mahmoudalmodalal.github.io/summit-creative-studio/")
            await expect(fallback_link).to_have_attribute("target", "_blank")
            await expect(fallback_link).to_have_accessible_description("Preview image unavailable Opens in a new tab")
            await expect(summit.get_by_text("Opens in a new tab", exact=True)).to_be_visible()
            await expect(summit.get_by_role("heading", name="Summit Creative Studio")).to_be_visible()
            fallback = summit.locator(".card-image-fallback")
            await expect(fallback.locator(".card-image-fallback-next")).to_have_text("Visit website")
            assert await fallback.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            if width == 390:
                await fallback.screenshot(path="qa-artifacts/card-image-fallback-link-390.png",
                                          animations="disabled")
            await search.fill("Noor Al-Huda")
            noor = page.locator("#case-noor-al-huda")
            noor_img = noor.locator(".project-card-img img")
            await noor_img.scroll_into_view_if_needed()
            await noor_img.evaluate("""img => {
                img.setAttribute('srcset', 'images/qa-noor-missing-small.webp 480w, images/qa-noor-missing-large.webp 1200w');
                img.src = 'images/qa-noor-missing-original.webp';
            }""")
            sign_in = noor.get_by_role("link", name="Noor Al-Huda: Open sign-in page", exact=True)
            await expect(sign_in).to_be_visible()
            await expect(sign_in).to_have_accessible_description("Preview image unavailable Opens in a new tab")
            await expect(sign_in).to_have_attribute("href", "https://nooralhodaa.vercel.app/login")
            await expect(sign_in).to_have_attribute("target", "_blank")
            await expect(sign_in.locator(".card-image-fallback-next")).to_have_text("Open sign-in page")
            await expect(noor.locator('a[href$="/pull/19"]')).to_contain_text("See the merged fix")
            assert await sign_in.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            if width == 390:
                await sign_in.locator(".card-image-fallback").screenshot(
                    path="qa-artifacts/card-image-fallback-sign-in-390.png", animations="disabled")
            assert not errors, errors
            print(f"{width}px: contact, categories, gallery, keyboard, and layout passed")
            await page.close()
        for width, scripts in ((320, True), (390, True), (390, False), (1440, True)):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            mobile = width <= 800
            dock = page.get_by_role("navigation", name="Mobile bottom navigation")
            back = dock.get_by_role("link", name="Back to top") if mobile else page.get_by_role("button", name="Back to top")
            floating = page.get_by_role("button", name="Back to top")
            await expect(floating).to_have_count(0)
            await page.get_by_role("link", name="See selected work").click()
            await expect(back).to_be_visible()
            assert (await back.bounding_box())["height"] >= 44
            if mobile:
                await expect(floating).to_have_count(0)
                hit_areas = dock.locator("a")
                await expect(hit_areas).to_have_count(6)
                for item in await hit_areas.all():
                    box = await item.bounding_box()
                    assert box["width"] >= 44, box
                    assert await item.locator(".dock-label").evaluate(
                        "el => el.scrollWidth <= el.parentElement.clientWidth"
                    )
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await back.focus()
            if mobile and scripts:
                first = page.locator("#case-2wash")
                await first.locator("img").scroll_into_view_if_needed()
                await first.locator("img").evaluate("img => img.decode()")
                await back.focus()
                Path("qa-artifacts").mkdir(exist_ok=True)
                await page.screenshot(path=f"qa-artifacts/mobile-top-in-dock-{width}.png", animations="disabled")
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#hero-title")
            await expect(page.locator("#hero-title")).to_be_focused()
            await expect(page.locator("#hero-title")).to_be_in_viewport()
            heading_box = await page.locator("#hero-title").bounding_box()
            nav_box = await page.locator("#site-nav").bounding_box()
            assert heading_box["y"] >= nav_box["y"] + nav_box["height"] - 1, (heading_box, nav_box)
            if scripts:
                assert await page.evaluate("window.scrollY <= 1")
            await expect(floating).to_have_count(0)
            await page.keyboard.press("Tab")
            await expect(page.get_by_role("link", name="Tell me about your project")).to_be_focused()
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            await page.get_by_role("link", name="View EduTracker screenshot").click()
            gallery = page.get_by_role("dialog", name="EduTracker")
            enquiry = gallery.get_by_role("link", name="Discuss a similar project")
            await expect(enquiry).to_be_visible()
            assert (await enquiry.bounding_box())["height"] >= 44
            await enquiry.focus()
            await page.keyboard.press("Enter")
            await expect(gallery).not_to_be_visible()
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.locator("#contact-example-name")).to_have_text("EduTracker")
            starter = page.get_by_role("link", name="Start a project email")
            await expect(starter).to_be_focused()
            body = parse_qs(urlsplit(await starter.get_attribute("href")).query)["body"][0]
            assert "I saw EduTracker in your portfolio" in body
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            conflicting_url = URL + "?work=ai-automation&find=clientMORE#case-summit"
            await page.goto(conflicting_url)
            for _ in range(2):
                await expect(page).to_have_url(conflicting_url)
                await expect(page.locator("#case-summit")).to_be_in_viewport()
                await expect(page.locator("#case-summit")).to_have_css("outline-style", "solid")
                await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
                await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
                await page.reload()
            matching_url = URL + "?work=web-design&find=Summit+Creative+Studio#case-summit"
            await page.goto(matching_url)
            await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("Summit Creative Studio")
            await expect(page.get_by_role("button", name="Web & design")).to_have_attribute("aria-pressed", "true")
            await expect(page.locator("#case-summit")).to_be_visible()
            print(f"{width}px: case links recover from conflicting filters and keep matching filters")
            await page.close()
        for width, height in ((844, 390), (320, 480)):
            page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            await page.goto(URL)
            await page.get_by_role("link", name="View 2Wash previews").click()
            dialog = page.get_by_role("dialog", name="2Wash")
            await expect(dialog).to_be_visible()
            close = dialog.get_by_role("button", name="Close visual preview")
            await expect(close).to_be_focused()
            image = dialog.locator("#lightbox-img")
            await image.evaluate("(img) => img.decode()")
            nav = dialog.get_by_role("group", name="Preview navigation")
            image_box, nav_box = await image.bounding_box(), await nav.bounding_box()
            assert image_box and nav_box
            if width >= 580:
                assert image_box["x"] + image_box["width"] <= nav_box["x"] + 1
            else:
                assert image_box["y"] + image_box["height"] <= nav_box["y"] + 1
            await nav.get_by_role("button", name="Next preview").click()
            await expect(dialog.locator("#lightbox-counter")).to_have_text("2 / 2")
            await dialog.get_by_role("link", name="Visit project website").focus()
            close_box = await close.bounding_box()
            assert close_box and close_box["y"] >= 0 and close_box["y"] + close_box["height"] <= height
            await page.keyboard.press("Escape")
            await expect(dialog).not_to_be_visible()
            print(f"{width}x{height}: compact gallery, navigation and close passed")
            await page.close()
        for width in (320, 390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            await page.get_by_role("link", name="نبذة بالعربي").click()
            await expect(page.locator("html")).to_have_attribute("dir", "rtl")
            await expect(page.locator("html")).to_have_attribute("lang", "ar")
            await expect(page.get_by_role("heading", level=1)).to_have_text("خلّي الشغل اليومي أسهل.")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await expect(page.locator('meta[property="og:locale"]')).to_have_attribute("content", "ar_PS")
            await expect(page.locator('link[rel="alternate"][hreflang="en"]')).to_have_attribute(
                "href", "https://mahmoud-almoudalal.me/"
            )
            share_intro = page.get_by_role("button", name="انسخ رابط النبذة")
            await page.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
                configurable: true, value: {writeText: async (value) => { window.qaArabicLink = value; }}
            })""")
            await share_intro.click()
            await expect(page.locator("#intro-share-status")).to_have_text("تم نسخ رابط النبذة.")
            assert await page.evaluate("window.qaArabicLink") == (ROOT / "ar.html").as_uri()
            await page.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
                configurable: true, value: {writeText: async () => { throw new Error("clipboard denied"); }}
            })""")
            await share_intro.click()
            share_field = page.get_by_role("textbox", name="رابط النبذة للنسخ")
            await expect(share_field).to_be_focused()
            await expect(share_field).to_have_value((ROOT / "ar.html").as_uri())
            await page.get_by_role("link", name="شوف أمثلة").click()
            samples = page.locator("#samples")
            await expect(samples.locator(".sample-grid article h3")).to_have_text(
                ["2Wash", "EduTracker", "clientMORE", "أندلسيا", "سوقي", "Doc-sorter"]
            )
            await expect(samples.locator(".sample-grid article figure figcaption")).to_have_count(6)
            edutracker = samples.get_by_role("link", name="افتح موقع EduTracker")
            await expect(edutracker).to_have_attribute("href", "https://edutracker.site/")
            await edutracker.scroll_into_view_if_needed()
            assert (await edutracker.bounding_box())["height"] >= 44
            andalusia = samples.get_by_role("article", name="أندلسيا")
            await expect(andalusia.get_by_role("link", name="كبّر لقطة أندلسيا")).to_have_attribute(
                "href", "images/live/andalusia-cms.webp"
            )
            image = andalusia.get_by_role("img", name="الصفحة الرئيسية العربية لموقع أندلسيا الثقافي")
            await image.scroll_into_view_if_needed()
            # Responsive preview may be smaller; the separate original link
            # above still opens the 1200px capture.
            assert await image.evaluate("""async img => {
                await img.decode();
                return img.naturalWidth > 0 && Math.abs(img.naturalWidth / img.naturalHeight - 1.6) < .02;
            }""")
            if width == 390:
                await andalusia.get_by_role("link", name="التفاصيل بالإنجليزي").click()
                await expect(page).to_have_url(URL + "#case-andalusia")
                await expect(page.locator("#case-andalusia")).to_have_css("outline-style", "solid")
                link_back = page.locator("#case-andalusia").get_by_role("link", name="المثال بالعربي")
                await link_back.scroll_into_view_if_needed()
                assert (await link_back.bounding_box())["height"] >= 44
                await link_back.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-andalusia-ar")
                await expect(andalusia).to_have_css("outline-style", "solid")
            await page.get_by_role("link", name="احكِ لي عن مشروعك").click()
            await expect(page.get_by_role("link", name="ghg17273@gmail.com")).to_have_attribute("href", "mailto:ghg17273@gmail.com")
            await page.get_by_label("مين رح يستخدمه؟").fill("الموظفين")
            await page.get_by_label("شو المهمة اللي بدك تسهّلها؟").fill("تنظيم المواعيد")
            await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
            draft = page.get_by_role("textbox", name="المسودة جاهزة. بتقدر تعدّلها أو تنسخها.")
            await expect(draft).to_be_focused()
            assert await draft.evaluate("(el) => el.selectionStart === 0 && el.scrollTop === 0")
            assert "الموظفين" in await draft.input_value()
            assert "تنظيم المواعيد" in await draft.input_value()
            await draft.fill("نص معدّل & موعد الخميس")
            draft_link = await page.get_by_role("link", name="افتح المسودة في بريدك").get_attribute("href")
            assert parse_qs(urlsplit(draft_link).query) == {
                "subject": ["استفسار عن مشروع"], "body": ["نص معدّل & موعد الخميس"]
            }
            draft_copy = page.get_by_role("button", name="انسخ نص المسودة")
            assert (await draft_copy.bounding_box())["height"] >= 44
            await page.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
                configurable: true, value: {writeText: async (value) => { window.qaEditedArabicDraft = value; }}
            })""")
            await draft_copy.focus()
            await page.keyboard.press("Enter")
            await expect(page.locator("#brief-copy-status")).to_contain_text("تم نسخ النص")
            assert await page.evaluate("window.qaEditedArabicDraft") == "نص معدّل & موعد الخميس"
            await page.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
                configurable: true, value: {writeText: async () => { throw new Error("clipboard denied"); }}
            })""")
            await draft_copy.click()
            await expect(draft).to_be_focused()
            assert await draft.evaluate("(el) => el.selectionStart === 0 && el.selectionEnd === el.value.length")
            await expect(page.locator("#brief-copy-status")).to_contain_text("تنسخه يدويًا")
            await page.get_by_role("article", name="أندلسيا").get_by_role("link", name="بدي مشروع مشابه").click()
            await expect(page.locator("#brief-example-title")).to_have_text("أندلسيا")
            await expect(draft).to_have_value("نص معدّل & موعد الخميس")
            await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
            await expect(draft).to_have_value("نص معدّل & موعد الخميس")
            await page.get_by_role("button", name="استبدل النص", exact=True).click()
            assert "شفت مثال أندلسيا" in await draft.input_value()
            await page.get_by_role("button", name="شيل المثال").click()
            await expect(page.get_by_label("مين رح يستخدمه؟")).to_be_focused()
            await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
            assert "أندلسيا" not in await draft.input_value()
            await page.get_by_role("link", name="English", exact=True).click()
            await expect(page.get_by_role("heading", level=1)).to_have_accessible_name("Software for busy teams.")
            print(f"{width}px: Arabic overview, contact anchor and language return passed")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=False,
                reduced_motion="reduce",
            )
            await page.goto(URL)
            skip = page.get_by_role("link", name="Skip to content")
            await page.keyboard.press("Tab")
            await expect(skip).to_be_focused()
            await page.keyboard.press("Enter")
            await expect(page.locator("#main-content")).to_be_focused()
            await expect(page.get_by_role("group", name="Project categories")).to_have_count(0)
            await expect(page.get_by_role("button", name="Show more projects")).to_have_count(0)
            await page.get_by_text("I already have a site or tool.", exact=True).click()
            issue_email = page.get_by_role("link", name="Draft an email about the issue")
            await expect(issue_email).to_be_visible()
            assert urlsplit(await issue_email.get_attribute("href")).scheme == "mailto"
            await expect(page.get_by_text("Browse the full list and follow the project links.")).to_be_visible()
            await expect(page.locator(".project-card:visible")).to_have_count(24)
            await page.get_by_role("link", name="Business website Summit Creative Studio").click()
            await expect(page).to_have_url(URL + "#case-summit")
            await expect(page.locator("#case-summit")).to_be_visible()
            await page.locator("#case-edutracker").get_by_role("link", name="المثال بالعربي").click()
            await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-edutracker-ar")
            await page.get_by_role("article", name="EduTracker").get_by_role("link", name="التفاصيل بالإنجليزي").click()
            await expect(page).to_have_url(URL + "#case-edutracker")
            contact = page.get_by_role("navigation", name="Mobile bottom navigation").get_by_role("link", name="Contact") if width < 801 else page.get_by_role("link", name="Let’s talk")
            await contact.click()
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
            await page.locator("footer").get_by_role("link", name="Back to top").click()
            await expect(page).to_have_url(URL + "#hero-title")
            await expect(page.locator("#hero-title")).to_be_in_viewport()
            print(f"{width}px: keyboard skip, complete gallery and contact without JavaScript passed")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844})
            failures = []
            page.on("pageerror", lambda error: failures.append(str(error)))
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            await expect(page.locator(".hero-word.revealed")).to_have_count(4)
            await expect(page.locator(".hero-actions")).to_have_css("opacity", "1")
            await page.get_by_role("link", name="See selected work").click()
            await expect(page).to_have_url(URL + "#projects")
            await page.get_by_role("button", name="Business tools").click()
            await expect(page.get_by_role("button", name="Business tools")).to_have_attribute("aria-pressed", "true")
            await page.get_by_role("link", name="View 2Wash previews").click()
            await expect(page.get_by_role("dialog", name="2Wash")).to_be_visible()
            assert not failures, failures
            print(f"{width}px: local animation, navigation and projects with external services blocked passed")
            await page.close()
        for width in (800, 801):
            page = await browser.new_page(viewport={"width": width, "height": 740}, reduced_motion="reduce")
            # Anchor measurements should not race a late third-party font swap.
            await page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            await page.goto(URL)
            primary = page.get_by_role("navigation", name="Primary navigation")
            dock = page.get_by_role("navigation", name="Mobile bottom navigation")
            navigation = dock if width == 800 else primary
            if width == 800:
                await expect(dock).to_be_visible()
                await expect(primary.get_by_role("link", name="How I work")).to_have_count(0)
            else:
                await expect(dock).not_to_be_visible()
            for title, fragment in (("How I work", "process"), ("About", "experience")):
                link = navigation.get_by_role("link", name=title, exact=True)
                await link.focus()
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(URL + "#" + fragment)
                await expect(link).to_have_attribute("aria-current", "location")
                await expect(navigation.locator('[aria-current="location"]')).to_have_count(1)
                if width == 801:
                    header = await primary.bounding_box()
                    assert header and 0 <= header["y"] <= 1

            await page.go_back()
            await expect(navigation.get_by_role("link", name="How I work")).to_have_attribute("aria-current", "location")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: current section, back navigation and no overflow passed")
            await page.close()
        for width in (801, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
            await page.goto(URL)
            nav = page.get_by_role("navigation", name="Primary navigation")
            cta = nav.get_by_role("link", name="Let’s talk")
            await cta.hover()
            await expect(cta).to_have_css("background-color", "rgb(159, 54, 0)")
            await expect(cta).to_have_css("color", "rgb(255, 248, 237)")
            await cta.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#contact")
            await page.mouse.move(5, 120)
            await expect(cta).to_have_attribute("aria-current", "location")
            await expect(cta).to_have_css("text-decoration-line", "underline")
            contrast = await cta.evaluate(r"""el => {
                const rgb = value => value.match(/\d+/g).slice(0, 3).map(Number);
                const luminance = color => rgb(color).reduce((sum, n, i) => {
                    const v = n / 255;
                    const linear = v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
                    return sum + linear * [.2126, .7152, .0722][i];
                }, 0);
                const style = getComputedStyle(el);
                const a = luminance(style.color);
                const b = luminance(style.backgroundColor);
                return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
            }""")
            assert contrast >= 4.5, contrast
            print(f"{width}px: desktop contact button contrast {contrast:.2f}:1 and active underline")
            await page.close()
        for width, height in ((390, 844), (1440, 900)):
            page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            await page.emulate_media(forced_colors="active")
            await page.goto(URL)
            await expect(page.get_by_role("heading", level=1)).to_be_visible()
            await page.get_by_role("button", name="AI & automation").click()
            chosen = page.get_by_role("button", name="AI & automation")
            await expect(chosen).to_have_attribute("aria-pressed", "true")
            await expect(chosen).to_have_css("outline-style", "solid")
            await expect(chosen).to_have_css("outline-width", "2px")
            await expect(page.locator(".featured-project:visible .project-title")).to_have_text("clientMORE")
            nav_name = "Mobile bottom navigation" if width == 390 else "Primary navigation"
            work = page.get_by_role("navigation", name=nav_name).get_by_role("link", name="Work", exact=True)
            await work.focus()
            await page.keyboard.press("Enter")
            await expect(work).to_have_attribute("aria-current", "location")
            await expect(work).to_have_css("text-decoration-line", "underline")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.get_by_role("link", name="نبذة بالعربي").click()
            await expect(page.locator("html")).to_have_attribute("dir", "rtl")
            await page.keyboard.press("Tab")
            await expect(page.get_by_role("link", name="انتقل إلى المحتوى")).to_have_css("outline-style", "solid")
            print(f"{width}px: keyboard focus and selected states in system high contrast passed")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            await page.add_style_tag(content="html { font-size: 200% !important; }")
            await expect(page.locator("html")).to_have_css("font-size", "32px")
            assert await page.evaluate("""() => {
                const title = document.querySelector('#hero-title');
                const box = title.getBoundingClientRect();
                return document.documentElement.scrollWidth === innerWidth &&
                    [...title.querySelectorAll('.hero-word')].every(word => {
                        const r = word.getBoundingClientRect();
                        return r.left >= box.left - 1 && r.right <= box.right + 1;
                    });
            }""")
            await page.get_by_role("link", name="See selected work").click()
            if width == 390:
                await page.get_by_text("Jump to an example", exact=True).click()
            await page.get_by_role("navigation", name="Start by project need").get_by_role("link", name="Online booking 2Wash").click()
            await expect(page.locator("#case-2wash")).to_be_visible()
            await page.get_by_role("link", name="نبذة بالعربي").click()
            await page.add_style_tag(content="html { font-size: 200% !important; }")
            await expect(page.get_by_role("heading", level=1)).to_be_visible()
            await page.get_by_role("link", name="احكِ لي عن مشروعك").click()
            await expect(page.get_by_role("link", name="ghg17273@gmail.com")).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: 200% root text scale with English navigation and Arabic contact passed")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, reduced_motion="reduce", has_touch=width == 390
            )
            await page.goto(URL)
            await page.get_by_role("searchbox", name="Find a project").fill("Andalusia")
            card = page.locator("#case-andalusia")
            preview = card.get_by_role("link", name="Enlarge preview of Andalusia CMS")
            badge = preview.locator(".additional-preview-badge")
            await expect(badge).to_have_css("opacity", "1")
            await expect(badge).to_have_text("Enlarge preview")
            await expect(preview).to_have_attribute("aria-haspopup", "dialog")
            await expect(card.get_by_role("link", name="View website")).to_have_attribute(
                "href", "https://cms-drab-eight.vercel.app/"
            )
            await preview.locator("img").scroll_into_view_if_needed()
            assert await preview.locator("img").evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
            await badge.scroll_into_view_if_needed()
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.screenshot(path=f"qa-artifacts/enlarge-preview-{width}.png", animations="disabled")
            if width == 390:
                await preview.tap()
            else:
                await preview.focus()
                await expect(badge).to_have_css("outline-style", "solid")
                await page.keyboard.press("Enter")
            dialog = page.get_by_role("dialog", name="Andalusia CMS")
            await expect(dialog).to_be_visible()
            await expect(dialog.get_by_role("link", name="Visit project website")).to_have_attribute(
                "href", "https://cms-drab-eight.vercel.app/"
            )
            await expect(dialog.locator("img#lightbox-img")).to_have_attribute("src", re.compile(r"andalusia-cms\.webp$"))
            await dialog.locator("img#lightbox-img").evaluate("img => img.decode()")
            original = dialog.get_by_role("link", name="Open original image")
            await expect(original).to_have_attribute("href", re.compile(r"andalusia-cms\.webp$"))
            external = dialog.get_by_role("link", name="Visit project website")
            internal = dialog.get_by_role("link", name="Discuss a similar project")
            for action in (original, external):
                await expect(action).to_have_attribute("target", "_blank")
                await expect(action).to_have_accessible_description("Opens in a new tab.")
                await expect(action.get_by_text("New tab", exact=True)).to_be_visible()
                assert (await action.bounding_box())["height"] >= 44
            await expect(internal.get_by_text("New tab", exact=True)).to_have_count(0)
            await expect(internal).not_to_have_attribute("target", "_blank")
            if width == 390:
                await page.screenshot(path="qa-artifacts/lightbox-original-link-390.png", animations="disabled")
                async with page.expect_popup() as popup_info:
                    await original.tap()
                popup = await popup_info.value
                await popup.wait_for_load_state()
                assert popup.url.endswith("/images/live/andalusia-cms.webp"), popup.url
                raw = popup.locator("img")
                assert await raw.evaluate("async img => { await img.decode(); return img.naturalWidth === 1200; }")
                await popup.screenshot(path="qa-artifacts/lightbox-original-image-390.png", animations="disabled")
                await popup.close()
                await expect(dialog).to_be_visible()
            else:
                await original.focus()
                await expect(original).to_be_focused()
            await page.keyboard.press("Escape")
            await expect(dialog).to_be_hidden()
            await expect(preview).to_be_focused()
            await page.close()
        plain = await browser.new_page(java_script_enabled=False)
        await plain.goto(URL)
        preview = plain.locator("#case-andalusia .project-card-img")
        await expect(preview).to_have_attribute("href", "https://cms-drab-eight.vercel.app/")
        await expect(preview.locator(".additional-preview-badge")).to_have_count(0)
        await plain.close()
        print("Additional project preview: 390px touch, 1440px keyboard, separate site link, 1200px original image popup and no-JS fallback passed")
        for width in (320, 390, 768, 1440):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=False, reduced_motion="reduce"
            )
            address = (ROOT / "ar.html").as_uri()
            await page.goto(address)
            entry = page.get_by_role("link", name="كيف بنشتغل؟")
            assert (await entry.bounding_box())["height"] >= 44
            await entry.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(address + "#process-ar")
            plan = page.get_by_role("region", name="كيف بنشتغل على مشروعك؟")
            steps = plan.locator(".plan-steps")
            headings = steps.get_by_role("heading", level=3)
            await expect(headings).to_have_text([
                "نتّفق على أول نسخة", "بتجرّبها قبل الإطلاق", "بنسلّمك طريقة التشغيل"
            ])
            entries = steps.get_by_role("listitem")
            await expect(entries).to_have_count(3)
            boxes = [await el.bounding_box() for el in await entries.all()]
            if width <= 760:
                assert boxes[0]["y"] < boxes[1]["y"] < boxes[2]["y"]
            else:
                assert boxes[0]["x"] > boxes[1]["x"] > boxes[2]["x"]
                assert boxes[0]["y"] == boxes[1]["y"] == boxes[2]["y"]
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width in (390, 1440):
                Path("qa-artifacts").mkdir(exist_ok=True)
                await plan.screenshot(path=f"qa-artifacts/arabic-client-process-{width}.png", animations="disabled")
            next_step = plan.get_by_role("link", name="احكِ لي عن أول مهمة بدك تسهّلها")
            assert (await next_step.bounding_box())["height"] >= 44
            await next_step.press("Enter")
            await expect(page).to_have_url(address + "#contact")
            await expect(page.get_by_role("link", name="ghg17273@gmail.com")).to_be_visible()
            print(f"{width}px: Arabic process order and contact work without JavaScript")
            await page.close()
        for width in (320, 390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto((ROOT / "ar.html").as_uri() + "#contact")
            await page.get_by_label("مين رح يستخدمه؟").fill("موظفو مركز التدريب")
            await page.get_by_label("شو المهمة اللي بدك تسهّلها؟").fill("حجز الدورات من الموقع")
            extra = page.get_by_label("موعد أو رابط مثال اختياري")
            assert (await extra.bounding_box())["height"] >= 44
            submit = page.get_by_role("button", name="جهّز مسودة الرسالة")
            await submit.click()
            draft = page.locator("#brief-draft")
            assert "موعد أو رابط مثال:" not in await draft.input_value()
            assert (await draft.input_value()).endswith("حجز الدورات من الموقع\n\nشكراً!")
            concrete = "قبل ٢٠ يناير، مثال: https://example.org/?page=booking&lang=ar"
            await extra.fill("  " + concrete + "  ")
            assert "example.org" not in await draft.input_value()
            await submit.click()
            mailto = await page.locator("#brief-email").get_attribute("href")
            assert parse_qs(urlsplit(mailto).query)["body"][0] == (await draft.input_value()).replace("\n", "\r\n")
            assert f"موعد أو رابط مثال: {concrete}" in await draft.input_value()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width == 390:
                Path("qa-artifacts").mkdir(exist_ok=True)
                await page.locator("#brief-form").screenshot(path="qa-artifacts/arabic-optional-brief-390.png", animations="disabled")
            await extra.fill("   ")
            await submit.click()
            assert "example.org" not in await draft.input_value()
            assert "موعد أو رابط مثال:" not in await draft.input_value()
            assert "موعد أو رابط مثال:" not in parse_qs(urlsplit(
                await page.locator("#brief-email").get_attribute("href")).query)["body"][0]
            print(f"{width}px: Arabic optional date/link drafting and mailto encoding passed")
            await page.close()
        for width, ratio, expected in (
            (390, 3, "mahmoud-headshot-mobile.webp"),
            (1440, 2, "mahmoud-headshot.jpg"),
        ):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, device_scale_factor=ratio, reduced_motion="reduce"
            )
            portrait_requests = []
            page.on("request", lambda request: portrait_requests.append(urlsplit(request.url).path.rsplit("/", 1)[-1])
                    if "mahmoud-headshot" in request.url else None)
            await page.goto(URL)
            photo = page.locator(".hero-art img")
            await photo.evaluate("img => img.decode()")
            assert await photo.evaluate("img => img.currentSrc.split('/').pop()") == expected
            assert portrait_requests == [expected], portrait_requests
            if width == 390:
                # With width descriptors, naturalWidth is density-corrected.
                # Read the selected file as a single image for its actual pixel width.
                assert await photo.evaluate("""async img => {
                    const full = new Image();
                    full.src = img.currentSrc;
                    await full.decode();
                    return full.naturalWidth >= img.getBoundingClientRect().width * devicePixelRatio;
                }""")
                await expect(photo).to_have_css("object-fit", "cover")
                assert (ROOT / "images" / expected).stat().st_size < (ROOT / "images" / "mahmoud-headshot.jpg").stat().st_size * .6
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.locator(".hero-art").screenshot(path=f"qa-artifacts/hero-portrait-sizes-{width}.png",
                                                      animations="disabled", scale="css")
            print(f"{width}px at {ratio}x: requested only {expected}, decoded and displayed")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            search = page.get_by_role("searchbox", name="Find a project")
            results = page.locator(".project-card:visible .project-title")
            for term in ("enlarge preview", "copy case link"):
                await search.fill(term)
                await expect(results).to_have_count(0)
                await expect(page.get_by_role("heading", name="No projects match this search.")).to_be_visible()
                if width == 390 and term == "enlarge preview":
                    Path("qa-artifacts").mkdir(exist_ok=True)
                    await page.locator("#project-no-results").scroll_into_view_if_needed()
                    await page.screenshot(path="qa-artifacts/project-search-ignore-actions-390.png", animations="disabled")
            for term, expected in (("price drops", "Phone Sales"), ("تقدّم", "Noor Al-Huda"),
                                   ("studio", "Summit Creative Studio")):
                await search.fill(term)
                await expect(results).to_have_text([expected])
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if width == 390 and term == "price drops":
                    Path("qa-artifacts").mkdir(exist_ok=True)
                    card = page.locator("#case-phone-sales")
                    await card.locator("img").scroll_into_view_if_needed()
                    await card.locator("img").evaluate("img => img.decode()")
                    await card.screenshot(path="qa-artifacts/project-search-by-detail-390.png", animations="disabled")
            print(f"{width}px: search uses project details and aliases, ignores repeated action text")
            await page.close()
        for width, with_js in ((320, False), (390, True), (1440, True)):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=with_js, reduced_motion="reduce"
            )
            await page.goto(URL)
            if with_js:
                await page.get_by_role("button", name="AI & automation").click()
                await page.get_by_role("searchbox", name="Find a project").fill("clientMORE")
            card = page.locator("#skills .service-card").filter(has_text="Help customers take the next step")
            site = card.get_by_role("link", name="Service website Summit Creative Studio")
            booking = card.get_by_role("link", name="Online booking 2Wash")
            catalogue = card.get_by_role("link", name="Product catalogue Phone Sales")
            for control in (site, booking, catalogue):
                assert (await control.bounding_box())["height"] >= 44
            if width in (390, 1440):
                Path("qa-artifacts").mkdir(exist_ok=True)
                await card.screenshot(path=f"qa-artifacts/business-website-paths-{width}.png", animations="disabled")
            await site.press("Enter")
            await expect(page).to_have_url(URL + "#case-summit")
            await expect(page.locator("#case-summit")).to_be_visible()
            if with_js:
                await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
                await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            await booking.press("Enter")
            await expect(page).to_have_url(URL + "#case-2wash")
            await expect(page.locator("#case-2wash")).to_be_visible()
            if with_js:
                await page.get_by_role("button", name="AI & automation").click()
                await page.get_by_role("searchbox", name="Find a project").fill("clientMORE")
            await catalogue.press("Enter")
            await expect(page).to_have_url(URL + "#case-phone-sales")
            catalogue_case = page.locator("#case-phone-sales")
            await expect(catalogue_case).to_be_focused()
            await expect(catalogue_case.get_by_role("heading", name="Phone Sales")).to_be_in_viewport()
            await expect(catalogue_case.locator(".comparison-price-note")).to_contain_text("aren’t current offers")
            if with_js:
                await expect(page.get_by_role("searchbox", name="Find a project")).to_have_value("")
                await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            if width == 390:
                await catalogue_case.locator("img").evaluate("img => img.decode()")
                await page.screenshot(path="qa-artifacts/catalogue-example-arrival-390.png", animations="disabled")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: service website, booking and product catalogue examples reached, JS={with_js}")
            await page.close()
        for width, locale in ((320, "en"), (390, "ar"), (801, "en"), (1440, "en")):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL if locale == "en" else (ROOT / "ar.html").as_uri())
            icon = page.locator('link[rel="icon"]')
            await expect(icon).to_have_attribute("href", "images/site-mark.svg")
            nav = page.locator("#site-nav" if locale == "en" else ".top")
            mark = nav.locator("img")
            assert await mark.evaluate("async img => { await img.decode(); return img.naturalWidth === 32; }")
            await expect(mark).to_have_attribute("alt", "")
            logo = nav.get_by_role("link", name="Mahmoud Almodalal home" if locale == "en" else "محمود المدلل")
            await expect(logo).to_be_visible()
            assert (await logo.bounding_box())["height"] >= 44
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if locale == "en":
                assert await page.title() == "Mahmoud Almodalal | Websites, Business Tools & Automation"
            if width in (390, 1440):
                Path("qa-artifacts").mkdir(exist_ok=True)
                await nav.screenshot(path=f"qa-artifacts/portfolio-identity-{locale}.png", animations="disabled")
            print(f"{width}px {locale}: portfolio identity visible without increasing page width")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto((ROOT / "ar.html").as_uri())
            await page.locator("#example-andalusia-ar").get_by_role("link", name="بدي مشروع مشابه").click()
            audience = page.locator("#brief-audience")
            await audience.fill("فريق حجوزات")
            await page.locator("#brief-need").fill("تنظيم الطلبات")
            submit = page.get_by_role("button", name="جهّز مسودة الرسالة")
            await submit.click()
            draft = page.locator("#brief-draft")
            note = page.locator("#brief-update-note")
            await expect(note).to_be_empty()
            await draft.fill("ملاحظتي الخاصة: بدنا نجرب أول نسخة مع فريق صغير.")
            original = await draft.input_value()
            await audience.fill("فريق التدريب")
            await expect(note).to_contain_text("نص المسودة ما تغيّر")
            assert await draft.input_value() == original
            await audience.fill("فريق حجوزات")
            await expect(note).to_be_empty()
            await page.get_by_role("button", name="شيل المثال").click()
            await expect(note).to_contain_text("نص المسودة ما تغيّر")
            assert await draft.input_value() == original
            mailto = await page.locator("#brief-email").get_attribute("href")
            assert parse_qs(urlsplit(mailto).query)["body"][0] == original
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.locator("#brief-preview").screenshot(
                path=f"qa-artifacts/arabic-brief-edits-{width}.png", animations="disabled"
            )
            await submit.click()
            await expect(draft).to_have_value(original)
            await page.get_by_role("button", name="استبدل النص", exact=True).click()
            await expect(note).to_be_empty()
            assert "فريق حجوزات" in await draft.input_value()
            assert "شفت مثال" not in await draft.input_value()
            await page.close()
        print("Arabic brief: changes show a notice, reverting clears it, and manual edits survive until requested rebuild")
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL + "#case-edutracker")
            card = page.locator("#case-edutracker")
            await card.get_by_text("About EduTracker", exact=True).click()
            await expect(card.locator(".attendance-journey")).to_contain_text("not offline payments or messaging")
            await expect(card.locator(".project-media-type")).to_have_text("Public home page")
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await card.locator(".project-details").screenshot(path="qa-artifacts/attendance-example-390.png", animations="disabled")
            await card.get_by_role("link", name="View EduTracker screenshot").click()
            overlay = page.get_by_role("dialog", name="EduTracker")
            await expect(overlay.get_by_text("This is the public site, not a demo of classroom attendance or student records.")).to_be_visible()
            await overlay.locator("#lightbox-img").evaluate("img => img.decode()")
            if width == 1440:
                await overlay.locator(".lightbox-panel").screenshot(path="qa-artifacts/attendance-public-preview.png", animations="disabled")
            await page.keyboard.press("Escape")
            await card.get_by_role("link", name="المثال بالعربي").click()
            arabic = page.locator("#example-edutracker-ar")
            await expect(arabic.locator("figcaption")).to_contain_text("مش من سجلّ الطلاب")
            await expect(arabic.locator(".attendance-journey")).to_contain_text("المثال عن الحضور فقط")
            print(f"{width}px: attendance example distinguishes offline task and public preview in English and Arabic")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto((ROOT / "ar.html").as_uri() + "#samples")
            andalusia = page.locator("#example-andalusia-ar")
            edu = page.locator("#example-edutracker-ar")
            souqi = page.locator("#example-souqi-ar")
            for card, name, action in ((andalusia, "andalusia", "افتح فعاليات أندلسيا"),
                                       (edu, "edutracker", "افتح موقع EduTracker"),
                                       (souqi, "souqi", None)):
                img = card.locator("img")
                await img.scroll_into_view_if_needed()
                await img.evaluate("img => img.decode()")
                await img.evaluate("(img, name) => { img.removeAttribute('srcset'); img.src = 'images/qa-not-present-' + name + '.webp'; }", name)
                caption = card.locator("figcaption")
                await expect(caption).to_contain_text("الصورة مش متاحة الآن")
                await expect(caption).to_contain_text("بتقدر تقرأ المثال من نفس البطاقة")
                if action:
                    await expect(caption.locator("[data-sample-caption] strong")).to_have_text(action)
                else:
                    await expect(caption.locator("[data-sample-caption] strong")).to_have_count(0)
                    await expect(card.locator(".sample-site")).to_have_count(0)
                assert await caption.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                if width == 390 and name in ("andalusia", "souqi"):
                    await caption.screenshot(path=f"qa-artifacts/arabic-missing-preview-next-{name}-390.png",
                                             animations="disabled")
                await expect(img).to_be_hidden()
                await expect(card.get_by_role("link", name="التفاصيل بالإنجليزي")).to_be_visible()
            await expect(andalusia.get_by_role("link", name="كبّر لقطة أندلسيا")).to_have_count(0)
            await expect(edu.get_by_role("link", name="افتح موقع EduTracker")).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.locator("#samples").screenshot(path=f"qa-artifacts/arabic-previews-unavailable-{width}.png", animations="disabled")
            await andalusia.get_by_role("link", name="بدي مشروع مشابه").click()
            await expect(page.locator("#brief-example-title")).to_have_text("أندلسيا")
            print(f"{width}px: missing Arabic previews preserve project details, public site and enquiry")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, java_script_enabled=False)
            await page.goto(URL + "#process")
            question = page.get_by_text("What do you need to estimate my project?", exact=True)
            wrapper = question.locator("..")
            action = wrapper.get_by_role("link", name="Tell me what your first version needs")
            await expect(action).to_have_count(0)
            await question.press("Enter")
            await expect(wrapper.locator("li")).to_have_count(2)
            await expect(wrapper.locator("li").nth(1)).to_contain_text("Taking payments or connecting a calendar")
            await expect(action).to_be_visible()
            assert (await action.bounding_box())["height"] >= 44
            await page.keyboard.press("Tab")
            await expect(action).to_be_focused()
            Path("qa-artifacts").mkdir(exist_ok=True)
            await wrapper.evaluate("(el) => el.scrollIntoView({block: 'center', behavior: 'instant'})")
            await page.screenshot(path=f"qa-artifacts/project-estimate-guide-{width}.png", animations="disabled")
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: estimation guide opens with keyboard and links to contact without JavaScript")
            await page.close()
        filters = (
            ("library loans", "BookFlow LMS", "on the shelf, on loan, or sold"),
            ("أرشفة ملفات", "Doc-sorter", "organized archive"),
            ("student sign-ups", "Registration System", "record attendance"),
        )
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            search = page.get_by_role("searchbox", name="Find a project")
            for i, (term, title, excerpt) in enumerate(filters):
                await search.fill(term)
                only_result = page.locator(".project-card:visible")
                await expect(only_result.locator(".project-title")).to_have_text([title])
                await expect(only_result.locator(".project-desc")).to_contain_text(excerpt)
                assert await only_result.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
                if width == 390 and i < 2:
                    img = only_result.locator("img")
                    await img.scroll_into_view_if_needed()
                    await img.evaluate("img => img.decode()")
                    Path("qa-artifacts").mkdir(exist_ok=True)
                    await only_result.screenshot(path=f"qa-artifacts/plain-team-tools-{i}.png", animations="disabled")
            print(f"{width}px: library loans, document filing and sign-up search match their intended projects")
            await page.close()
        for width, height in ((667, 300), (844, 390)):
            page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            await page.goto(URL)
            card = page.locator("#case-2wash")
            title = card.get_by_role("heading", name="2Wash", exact=True)
            await card.scroll_into_view_if_needed()
            await card.locator("img").evaluate("img => img.decode()")
            await page.evaluate("() => document.fonts.ready")
            prior = await page.add_style_tag(content="html{scroll-padding-top:80px!important} #case-2wash{scroll-margin-top:84px!important}")
            await card.evaluate("el => el.scrollIntoView({block:'start',behavior:'instant'})")
            await page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            before = await title.bounding_box()
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 667:
                await page.screenshot(path="qa-artifacts/short-case-before-667.png", animations="disabled")
            await prior.evaluate("el => el.remove()")
            jump = page.locator("#skills").get_by_role("link", name="Online booking 2Wash")
            await jump.focus()
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#case-2wash")
            await page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            after = await title.bounding_box()
            header = await page.locator("#site-nav").bounding_box()
            dock = page.locator("#mobile-dock")
            usable_bottom = (await dock.bounding_box())["y"] if await dock.is_visible() else height
            assert before["y"] - after["y"] >= 60, (before, after)
            assert after["y"] >= header["y"] + header["height"] - 1
            assert after["y"] + after["height"] < usable_bottom, (after, usable_bottom)
            await page.screenshot(path=f"qa-artifacts/short-case-after-{width}.png", animations="disabled")
            print(f"{width}x{height}: project title starts at {before['y']:.0f}px before, {after['y']:.0f}px after")
            await page.close()
        for width, from_gallery in ((390, True), (1440, False)):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            card = page.locator("#case-edutracker")
            source = card
            if from_gallery:
                await card.get_by_role("link", name="View EduTracker screenshot").click()
                source = page.get_by_role("dialog", name="EduTracker")
            label = "Discuss a similar project" if from_gallery else "Discuss a project"
            await source.get_by_role("link", name=label, exact=True).click()
            await expect(page).to_have_url(URL + "#contact")
            note = page.locator("#contact-example")
            review = note.get_by_role("link", name="Review this example")
            await expect(review).to_have_attribute("href", "#case-edutracker")
            assert (await review.bounding_box())["height"] >= 44
            await review.focus()
            Path("qa-artifacts").mkdir(exist_ok=True)
            await note.screenshot(path=f"qa-artifacts/review-enquiry-example-{width}.png", animations="disabled")
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(URL + "#case-edutracker")
            await expect(card).to_be_in_viewport()
            await page.go_back()
            await expect(page).to_have_url(URL + "#contact")
            await expect(review).to_be_visible()
            email = page.get_by_role("link", name="Start a project email")
            assert "I saw EduTracker" in parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
            await note.get_by_role("button", name="Remove reference").click()
            await expect(review).to_have_count(0)
            assert "I saw EduTracker" not in parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
            print(f"{width}px: enquiry → review exact case → browser Back preserves reference; remove clears it")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            address = (ROOT / "ar.html").as_uri()
            await page.goto(address + "?temporary=1#samples")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: async value => { window.copiedSample = value; }}})""")
            edu = page.get_by_role("article", name="EduTracker")
            await edu.get_by_role("button", name="انسخ رابط المثال").click()
            await expect(edu.locator("[data-sample-share-status]")).to_have_text("تم نسخ رابط المثال.")
            copied = await page.evaluate("window.copiedSample")
            assert copied == address + "#example-edutracker-ar"
            await page.goto(copied)
            await expect(edu).to_have_css("outline-style", "solid")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: async () => { throw Error('denied'); }}})""")
            andalusia = page.get_by_role("article", name="أندلسيا")
            button = andalusia.get_by_role("button", name="انسخ رابط المثال")
            assert (await button.bounding_box())["height"] >= 44
            await button.press("Enter")
            field = andalusia.get_by_role("textbox", name="رابط المثال للنسخ")
            await expect(field).to_have_value(address + "#example-andalusia-ar")
            await expect(field).to_be_focused()
            assert await field.evaluate("(el) => el.selectionStart === 0 && el.selectionEnd === el.value.length")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: () => new Promise((resolve, reject) => {
                    window.rejectSampleClipboard = reject;
                })}})""")
            await button.press("Enter")
            other = andalusia.get_by_role("link", name="التفاصيل بالإنجليزي")
            await other.focus()
            await page.evaluate("() => window.rejectSampleClipboard(new Error('simulated denial'))")
            await expect(andalusia.locator("[data-sample-share-status]")).to_have_text(
                "النسخ التلقائي غير متاح. بتقدر تنسخ الرابط من الحقل.")
            await expect(field).to_have_value(address + "#example-andalusia-ar")
            await expect(other).to_be_focused()
            if width == 390:
                await andalusia.locator("[data-sample-share-manual]").screenshot(
                    path="qa-artifacts/arabic-share-fallback-preserves-focus-390.png", animations="disabled")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: async () => {}}})""")
            target = edu if width == 1440 else andalusia
            await target.get_by_role("button", name="انسخ رابط المثال").click()
            await expect(target.locator("[data-sample-share-status]")).to_have_text("تم نسخ رابط المثال.")
            await target.locator("img").scroll_into_view_if_needed()
            await target.locator("img").evaluate("img => img.decode()")
            await target.screenshot(path=f"qa-artifacts/arabic-example-share-{width}.png", animations="disabled")
            print(f"{width}px: copied Arabic deep link opens exact card; denied clipboard falls back to selected URL")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            await page.get_by_role("searchbox", name="Find a project").fill("BookHaven")
            preview = page.get_by_role("link", name="Enlarge preview of BookHaven")
            assert await preview.evaluate("el => el.tabIndex === 0")
            await preview.focus()
            await page.keyboard.press("Enter")
            dialog = page.get_by_role("dialog", name="BookHaven")
            await expect(dialog.get_by_text("Presentation mockup", exact=True)).to_be_visible()
            await expect(dialog.get_by_text("It does not open a working storefront or checkout.", exact=False)).to_be_visible()
            await expect(dialog.get_by_role("link", name="Visit project website")).to_have_count(0)
            original = dialog.get_by_role("link", name="Open original image")
            await expect(original).to_have_attribute("href", re.compile(r"v2-mockup-bookhaven\.webp$"))
            await dialog.locator("img#lightbox-img").evaluate("img => img.decode()")
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await page.screenshot(path="qa-artifacts/bookhaven-keyboard-preview.png", animations="disabled")
            await page.keyboard.press("Escape")
            await expect(preview).to_be_focused()
            card = page.locator(".project-card:visible")
            if width == 1440:
                await card.screenshot(path="qa-artifacts/bookhaven-keyboard-card.png", animations="disabled")
            frame = card.locator(".project-card-img")
            original_height = (await frame.bounding_box())["height"]
            await preview.focus()
            await expect(preview).to_be_focused()
            await preview.locator("img").evaluate("""img => {
                img.srcset = 'images/qa-mockup-unavailable-small.webp 480w, images/qa-mockup-unavailable-large.webp 1050w';
                img.src = 'images/qa-mockup-unavailable-original.webp';
            }""")
            await expect(card.get_by_text("Preview image unavailable")).to_be_visible()
            assert await frame.locator("img").get_attribute("srcset") is None
            await expect(frame).not_to_have_attribute("href", re.compile(".+"))
            fallback = card.locator(".card-image-fallback")
            await expect(fallback.locator(".card-image-fallback-next")).to_have_text("Read the project details below")
            await expect(fallback.locator(".card-image-fallback-destination")).to_have_count(0)
            title = card.get_by_role("heading", name="BookHaven", exact=True)
            await expect(title).to_be_focused()
            await expect(title).to_be_in_viewport()
            assert (await frame.bounding_box())["height"] <= original_height * .8
            assert await fallback.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            await fallback.screenshot(path=f"qa-artifacts/card-image-fallback-mockup-{width}.png",
                                      animations="disabled")
            await page.close()
        plain = await browser.new_page(java_script_enabled=False, reduced_motion="reduce")
        await plain.goto(URL)
        await plain.get_by_role("link", name="Open BookHaven mockup").press("Enter")
        await expect(plain).to_have_url(re.compile(r"v2-mockup-bookhaven\.webp$"))
        assert await plain.locator("img").evaluate("async img => { await img.decode(); return img.naturalWidth === 1050; }")
        await plain.close()
        print("BookHaven: keyboard access and focus return, no fake site link, image fallback without JavaScript")
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            search = page.get_by_role("searchbox", name="Find a project")
            await expect(search).to_have_attribute("enterkeyhint", "search")
            await search.focus()
            await page.keyboard.press("Enter")
            await expect(search).to_be_focused()
            await search.fill("EduTracker")
            await expect(search).to_be_focused()
            await search.dispatch_event("keydown", {"key": "Enter", "isComposing": True})
            await expect(search).to_be_focused()
            await page.keyboard.press("Enter")
            heading = page.locator("#case-edutracker").get_by_role("heading", name="EduTracker", exact=True)
            await expect(heading).to_be_focused()
            await expect(heading).to_be_in_viewport()
            await expect(heading).to_have_css("outline-style", "solid")
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await page.screenshot(path="qa-artifacts/search-enter-result-390.png", animations="disabled")
            await search.fill("no-portfolio-match-7x9z")
            await search.press("Enter")
            empty = page.get_by_role("heading", name="No projects match this search.")
            await expect(empty).to_be_focused()
            await expect(empty).to_be_in_viewport()
            await page.keyboard.press("Tab")
            await expect(page.get_by_role("button", name="Show all projects")).to_be_focused()
            if width == 390:
                await page.screenshot(path="qa-artifacts/search-enter-recovery-390.png", animations="disabled")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: Enter jumps to result or recovery; blank search and IME keep focus")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            address = (ROOT / "ar.html").as_uri()
            await page.goto(URL + "#case-2wash")
            first = page.locator("#case-2wash")
            await first.get_by_role("link", name="المثال بالعربي").press("Enter")
            await expect(page).to_have_url(address + "#example-booking-ar")
            booking = page.get_by_role("article", name="2Wash")
            await expect(booking.locator("[data-sample-caption]")).to_have_text("لقطة محفوظة من الصفحة الرئيسية للموقع")
            await expect(booking.get_by_role("link", name="افتح موقع 2Wash")).to_have_attribute("href", "https://2wash.app/")
            await booking.locator("img").evaluate("img => img.decode()")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            Path("qa-artifacts").mkdir(exist_ok=True)
            await booking.screenshot(path=f"qa-artifacts/arabic-booking-example-{width}.png", animations="disabled")
            await booking.get_by_role("link", name="بدي مشروع مشابه").click()
            await expect(page.locator("#brief-example-title")).to_have_text("2Wash")
            await page.locator("#brief-audience").fill("عملاء مركز السيارات")
            await page.locator("#brief-need").fill("حجز خدمة")
            await page.get_by_role("button", name="جهّز مسودة الرسالة").click()
            assert "شفت مثال 2Wash" in await page.locator("#brief-draft").input_value()
            await booking.get_by_role("link", name="التفاصيل بالإنجليزي").click()
            await expect(page).to_have_url(URL + "#case-2wash")
            print(f"{width}px: Arabic booking example, public preview, enquiry and reciprocal case links passed")
            await page.close()
        for width, scripts in ((390, True), (1440, False)):
            page = await browser.new_page(viewport={"width": width, "height": 844}, java_script_enabled=scripts,
                                          reduced_motion="reduce")
            await page.goto(URL + "#contact")
            start = page.get_by_role("link", name="Start a project email")
            await expect(start).to_have_accessible_description(
                "Opens an editable draft in your email app. Nothing is sent from this page. "
                "Before you share: A public link or a short description is enough. "
                "Hide customer names and numbers in screenshots. Leave out passwords and customer records."
            )
            assert urlsplit(await start.get_attribute("href")).scheme == "mailto"
            await expect(page.locator(".contact-first-message-note")).to_contain_text("Leave out passwords and customer records.")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if scripts:
                await expect(page.get_by_role("button", name="Copy message draft")).to_be_visible()
            else:
                await expect(page.get_by_role("button", name="Copy message draft")).to_have_count(0)
            Path("qa-artifacts").mkdir(exist_ok=True)
            await page.locator(".contact-card").screenshot(path=f"qa-artifacts/contact-expectations-{width}.png", animations="disabled")
            print(f"{width}px: email explains edit-before-send and no sensitive data in first message; scripts={scripts}")
            await page.close()
        for width, locale, scripts in ((390, "en", False), (390, "ar", True), (1440, "en", True)):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=scripts, reduced_motion="reduce"
            )
            address = URL if locale == "en" else (ROOT / "ar.html").as_uri()
            await page.goto(address)
            common = page.get_by_role("link", name="Skip to content" if locale == "en" else "انتقل إلى المحتوى")
            direct = page.get_by_role("link", name="Skip to contact" if locale == "en" else "انتقل إلى التواصل")
            await page.keyboard.press("Tab")
            await expect(common).to_be_focused()
            await page.keyboard.press("Tab")
            await expect(direct).to_be_focused()
            await expect(direct).to_be_in_viewport()
            Path("qa-artifacts").mkdir(exist_ok=True)
            if locale == "ar":
                await page.screenshot(path="qa-artifacts/contact-skip-focused-ar.png", animations="disabled")
            await page.keyboard.press("Enter")
            await expect(page).to_have_url(address + "#contact")
            await expect(page.locator("section#contact")).to_be_focused()
            # The optional privacy guide now precedes the email/form actions.
            # Verify both stops so the shortcut still reaches the contact controls.
            privacy = page.locator("#contact .contact-privacy-route")
            await page.keyboard.press("Tab")
            await expect(privacy).to_be_focused()
            await expect(privacy).to_be_in_viewport()
            if width == 390:
                await page.screenshot(path=f"qa-artifacts/contact-skip-privacy-{locale}-390.png",
                                      animations="disabled")
            await page.keyboard.press("Tab")
            if locale == "en":
                await expect(page.get_by_role("link", name="Start a project email")).to_be_focused()
            else:
                await expect(page.get_by_role("link", name="شوف البريد المباشر بدون تعبئة النموذج")).to_be_focused()
                await page.keyboard.press("Tab")
                await expect(page.get_by_label("مين رح يستخدمه؟")).to_be_focused()
            if locale == "en" and width == 390:
                await page.screenshot(path="qa-artifacts/contact-skip-arrival-en.png", animations="disabled")
            print(f"{width}px {locale}: second Tab offers contact shortcut; Enter and Tab reach privacy, then contact actions")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL + "?find=doc-sorter")
            case = page.locator("#case-doc-sorter")
            await expect(case.locator(".case-access-note")).to_contain_text("without uploading or changing files")
            await expect(case.get_by_role("link", name="Read setup instructions")).to_have_attribute(
                "href", "https://github.com/MahmoudAlmodalal/docu-sort#quick-start"
            )
            await expect(case.get_by_role("link", name="Open demo page")).to_have_attribute(
                "href", "https://mahmoudalmodalal.github.io/docu-sort/"
            )
            if width == 390:
                await case.locator("img").scroll_into_view_if_needed()
                await case.locator("img").evaluate("img => img.decode()")
                await case.screenshot(path="qa-artifacts/doc-sorter-demo-vs-local-390.png", animations="disabled")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: async value => { window.sharedExample = value; }}})""")
            await page.get_by_role("link", name="Enlarge preview of Doc-sorter").click()
            dialog = page.get_by_role("dialog", name="Doc-sorter")
            await expect(dialog.locator("#lightbox-view-description")).to_contain_text("without uploading or changing them")
            button = dialog.get_by_role("button", name="Copy example link")
            assert (await button.bounding_box())["height"] >= 44
            await button.click()
            await expect(dialog.get_by_text("Example link copied.", exact=True)).to_be_visible()
            assert await page.evaluate("window.sharedExample") == URL + "#case-doc-sorter"
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await dialog.locator("img").evaluate("img => img.decode()")
                await page.screenshot(path="qa-artifacts/english-share-example-390.png", animations="disabled")
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                {configurable: true, value: {writeText: async () => { throw Error('denied'); }}})""")
            await button.click()
            manual = dialog.get_by_role("textbox", name="Copy this example link")
            await expect(manual).to_be_focused()
            await expect(manual).to_have_value(URL + "#case-doc-sorter")
            await page.keyboard.press("Tab")
            await expect(dialog.get_by_role("button", name="Close visual preview")).to_be_focused()
            await page.keyboard.press("Escape")
            await page.goto(URL + "#case-doc-sorter")
            case = page.locator("#case-doc-sorter")
            await expect(case).to_be_visible()
            await expect(case).to_be_in_viewport()
            await expect(case).to_have_css("outline-style", "solid")
            if width == 1440:
                await case.locator("img").evaluate("img => img.decode()")
                await case.screenshot(path="qa-artifacts/english-share-target-1440.png", animations="disabled")
            print(f"{width}px: English example link, denied clipboard and direct route passed")
            await page.close()
        for width, height in ((320, 540), (390, 600), (801, 844), (1440, 900)):
            page = await browser.new_page(
                viewport={"width": width, "height": height}, java_script_enabled=False, reduced_motion="reduce"
            )
            await page.goto(URL)
            header = page.get_by_role("navigation", name="Primary navigation")
            switch = header.get_by_role("link", name="نبذة بالعربي")
            await expect(switch).to_have_attribute("lang", "ar")
            await expect(switch).to_have_attribute("hreflang", "ar")
            bounds = await switch.bounding_box()
            assert bounds and bounds["height"] >= 44 and bounds["y"] >= 0 and bounds["x"] + bounds["width"] <= width
            assert bounds["y"] + bounds["height"] <= 80
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width in (390, 1440):
                Path("qa-artifacts").mkdir(exist_ok=True)
                await page.screenshot(path=f"qa-artifacts/language-switch-first-screen-{width}.png", animations="disabled")
            await switch.press("Enter")
            await expect(page.locator("html")).to_have_attribute("dir", "rtl")
            await page.get_by_role("link", name="English", exact=True).press("Enter")
            await expect(page).to_have_url(URL)
            print(f"{width}px: first-screen Arabic switch and return work without JavaScript")
            await page.close()
        page = await browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        font_requested = asyncio.Event()
        release_fonts = asyncio.Event()

        async def slow_fonts(route):
            font_requested.set()
            await release_fonts.wait()
            await route.fulfill(status=200, content_type="text/css", body="/* deferred font stylesheet fixture */")

        await page.route("https://fonts.googleapis.com/**", slow_fonts)
        capture = await page.context.new_cdp_session(page)

        async def capture_visible_pixels(filename):
            # Playwright's normal screenshot waits for fonts; this scenario tests before they arrive.
            frame = await capture.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            (Path("qa-artifacts") / filename).write_bytes(b64decode(frame["data"]))

        try:
            await page.goto(URL, wait_until="domcontentloaded")
            await asyncio.wait_for(font_requested.wait(), timeout=10)
            font_tag = page.locator("#portfolio-web-fonts")
            await expect(font_tag).to_have_attribute("media", "print")
            await expect(page.get_by_role("heading", level=1)).to_be_visible()
            assert await page.evaluate("document.fonts.status === 'loaded'")
            Path("qa-artifacts").mkdir(exist_ok=True)
            await capture_visible_pixels("deferred-fonts-home-390.png")
            await page.get_by_role("link", name="See selected work").click()
            await page.get_by_role("searchbox", name="Find a project").fill("EduTracker")
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["EduTracker"])
            await expect(font_tag).to_have_attribute("media", "print")
            await page.locator("#case-edutracker img").scroll_into_view_if_needed()
            await page.locator("#case-edutracker img").evaluate("img => img.decode()")
            await capture_visible_pixels("deferred-fonts-work-390.png")
        finally:
            release_fonts.set()
        await expect(font_tag).to_have_attribute("media", "all")
        await page.close()
        print("390px: page rendered and project search worked with the third-party font stylesheet held")
        for width in (320, 390, 1440):
            page = await browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=False, reduced_motion="reduce"
            )
            address = (ROOT / "ar.html").as_uri()
            await page.goto(address + "#samples")
            index = page.get_by_role("navigation", name="أمثلة حسب احتياجك")
            for label, slug in (("حضور الطلاب", "edutracker"), ("موقع بلغتين", "andalusia"), ("حجز خدمات", "booking"), ("دعم العملاء", "clientmore"), ("سوق لعدّة بائعين", "souqi")):
                link = index.get_by_role("link", name=label)
                await link.focus()
                assert (await link.bounding_box())["height"] >= 44
                if width == 390 and slug == "edutracker":
                    Path("qa-artifacts").mkdir(exist_ok=True)
                    await page.screenshot(path="qa-artifacts/arabic-project-jump-390.png", animations="disabled")
                await page.keyboard.press("Enter")
                await expect(page).to_have_url(address + "#example-" + slug + "-ar")
                case = page.locator("#example-" + slug + "-ar")
                await expect(case).to_be_focused()
                await expect(case).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                if width == 390 and slug == "edutracker":
                    await case.locator("img").evaluate("img => img.decode()")
                    await case.screenshot(path="qa-artifacts/arabic-project-jump-target-390.png", animations="disabled")
            print(f"{width}px: all five Arabic example shortcuts reach the exact card without JavaScript")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            await page.evaluate("window.portfolioRouteMarker = 42")
            search = page.get_by_role("searchbox", name="Find a project")
            await search.fill("clientMORE")
            await page.get_by_role("button", name="AI & automation").click()
            await expect(page.locator(".project-card:visible .project-title")).to_have_text(["clientMORE"])
            await page.evaluate("location.hash = 'case-doc-sorter'")
            await expect(page).to_have_url(URL + "#case-doc-sorter")
            case = page.locator("#case-doc-sorter")
            await expect(case).to_be_visible()
            await expect(case).to_be_in_viewport()
            await expect(search).to_have_value("")
            await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
            assert await page.evaluate("window.portfolioRouteMarker") == 42
            await expect(case).to_have_css("outline-style", "solid")
            await case.locator("img").evaluate("img => img.decode()")
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await page.screenshot(path="qa-artifacts/same-tab-case-link-390.png", animations="disabled")
            await page.get_by_role("button", name="Business tools").click()
            await search.fill("أرشفة ملفات")
            await page.evaluate("location.hash = 'projects'")
            await expect(page).to_have_url(URL + "#projects")
            await page.evaluate("location.hash = 'case-doc-sorter'")
            await expect(case).to_be_in_viewport()
            await expect(search).to_have_value("أرشفة ملفات")
            await expect(page.get_by_role("button", name="Business tools")).to_have_attribute("aria-pressed", "true")
            if width == 1440:
                await case.screenshot(path="qa-artifacts/same-tab-case-link-1440.png", animations="disabled")
            print(f"{width}px: same-document case link recovers from conflicting filters without disturbing compatible search")
            await page.close()
        for width in (320, 390, 768):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL + "#case-edutracker")
            card = page.locator("#case-edutracker")
            preview = card.get_by_role("link", name="View EduTracker screenshot")
            details = card.get_by_text("About EduTracker", exact=True)
            await preview.locator("img").evaluate("img => img.decode()")
            await page.evaluate("() => document.fonts.ready")
            gap = """el => Math.round(el.querySelector('.project-card-img').getBoundingClientRect().top -
                                   el.querySelector('.project-title').getBoundingClientRect().top)"""
            prior = await page.add_style_tag(content="""#case-edutracker {
                grid-template-areas: "kicker" "meta" "title" "desc" "facts" "image" "actions" !important;
                }
                #case-edutracker .featured-card-heading, #case-edutracker .project-details { grid-area: auto !important; }
                #case-edutracker .project-card-img { margin-block: var(--space-4) !important; }""")
            before = await card.evaluate(gap)
            Path("qa-artifacts").mkdir(exist_ok=True)
            if width == 390:
                await card.screenshot(path="qa-artifacts/mobile-case-preview-before.png", animations="disabled")
            await prior.evaluate("el => el.remove()")
            after = await card.evaluate(gap)
            assert before - after >= 50, (width, before, after)
            area = await preview.bounding_box()
            detail_box = await details.bounding_box()
            assert area["y"] + area["height"] <= detail_box["y"] + 1
            await preview.focus()
            await page.keyboard.press("Tab")
            await expect(details).to_be_focused()
            if width == 390:
                await card.screenshot(path="qa-artifacts/mobile-case-preview-after.png", animations="disabled")
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            print(f"{width}px: featured project title to preview {before}px before, {after}px after")
            await page.close()
        demos = (
            ("doc-sorter", "Doc-sorter", "Demo page screenshot", "Open demo page", "docu-sort"),
            ("taskflow-workspace", "TaskFlow Workspace", "Demo page screenshot", "Open demo page", "taskflow-workspace"),
            ("mysellproject-shell", "MySellProject (Shell)", "Project guide screenshot", "Read project guide", "myshell-c"),
        )
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.goto(URL)
            finder = page.get_by_role("searchbox", name="Find a project")
            for slug, title, label, action, path in demos:
                await finder.fill(title)
                card = page.locator("#case-" + slug)
                await expect(card.locator(".project-media-type")).to_have_text(label)
                link = card.get_by_role("link", name=action)
                await expect(link).to_have_attribute("href", "https://mahmoudalmodalal.github.io/" + path + "/")
                await card.get_by_role("link", name="Enlarge preview of " + title).click()
                dialog = page.get_by_role("dialog", name=title)
                await expect(dialog.get_by_text(label, exact=True)).to_be_visible()
                await expect(dialog.get_by_role("link", name=action)).to_have_attribute("href", "https://mahmoudalmodalal.github.io/" + path + "/")
                await expect(dialog.get_by_role("link", name="Visit project website")).to_have_count(0)
                if (width, slug) in ((390, "taskflow-workspace"), (1440, "mysellproject-shell")):
                    await expect(dialog.locator("img")).to_be_visible()
                    await dialog.locator("img").evaluate("img => img.decode()")
                    Path("qa-artifacts").mkdir(exist_ok=True)
                    await dialog.locator(".lightbox-panel").screenshot(path=f"qa-artifacts/project-demo-label-{width}.png", animations="disabled")
                await page.keyboard.press("Escape")
            print(f"{width}px: 3 demo and guide cards accurately label the same original destination")
            await page.close()
        plain_examples = (
            ("electricalpower-voltgrid", "power dashboard", "مراقبة الكهرباء", "Power people are using."),
            ("quick-tasks", "to-do list", "ترتيب المهام", "mark what matters first"),
            ("qur-an-recitation-evaluation", "recitation feedback", "تقييم التلاوة", "pronunciation, Tajweed, and fluency"),
        )
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            search = page.get_by_role("searchbox", name="Find a project")
            for slug, english, arabic, description in plain_examples:
                for term in (english, arabic):
                    await search.fill(term)
                    result = page.locator(".project-card:visible, .featured-project:visible")
                    await expect(result).to_have_count(1)
                    await expect(result).to_have_attribute("id", "case-" + slug)
                    await expect(result.locator(".project-desc")).to_contain_text(description)
                if width == 390:
                    await result.locator("img").evaluate("img => img.decode()")
                    await result.screenshot(path=f"qa-artifacts/plain-example-{slug}-390.png", animations="disabled")
            print(f"{width}px: six everyday English and Arabic searches locate the intended cases")
            await page.close()
        for width, slug, title in (
            (390, "doc-sorter", "Doc-sorter"),
            (1440, "bookhaven", "BookHaven"),
        ):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#projects")
            await page.get_by_role("searchbox", name="Find a project").fill(title)
            case = page.locator("#case-" + slug)
            await case.locator(".project-card-img").press("Enter")
            dialog = page.get_by_role("dialog", name=title)
            start = dialog.get_by_role("link", name="Discuss a similar project")
            await expect(start).to_have_attribute("href", "#contact")
            if width == 390:
                await dialog.locator("img").evaluate("img => img.decode()")
                await start.scroll_into_view_if_needed()
                await page.screenshot(path="qa-artifacts/extra-example-enquiry-preview-390.png", animations="disabled")
            await start.press("Enter")
            await expect(dialog).to_be_hidden()
            await expect(page).to_have_url(URL + "#contact")
            email = page.get_by_role("link", name="Start a project email")
            await expect(email).to_be_focused()
            body = parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
            assert f"I saw {title} in your portfolio" in body
            reference = page.locator("#contact-example")
            await expect(reference.locator("#contact-example-name")).to_have_text(title)
            review = reference.get_by_role("link", name="Review this example")
            await expect(review).to_have_attribute("href", "#case-" + slug)
            if width == 390:
                await reference.screenshot(path="qa-artifacts/extra-example-enquiry-reference-390.png", animations="disabled")
            await review.press("Enter")
            await expect(page).to_have_url(URL + "#case-" + slug)
            await expect(case).to_be_in_viewport()
            await page.go_back()
            await expect(page).to_have_url(URL + "#contact")
            await expect(reference).to_be_visible()
            await reference.get_by_role("button", name="Remove reference").click()
            assert title not in parse_qs(urlsplit(await email.get_attribute("href")).query)["body"][0]
            print(f"{width}px: {title} preview adds removable reference to editable email")
            await page.close()
        for width in (320, 390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            search = page.get_by_role("searchbox", name="Find a project")
            for label, expected in (
                ("Customer support example", "clientMORE"),
                ("Booking example", "2Wash"),
                ("Attendance example", "EduTracker"),
            ):
                await page.get_by_role("button", name="Web & design").click()
                await search.fill("no-matching-example")
                await search.press("Enter")
                no_results = page.locator("#project-no-results")
                await expect(no_results.get_by_role("heading")).to_be_focused()
                button = no_results.get_by_role("button", name=label, exact=True)
                assert (await button.bounding_box())["height"] >= 44
                if width == 390 and expected == "clientMORE":
                    await no_results.screenshot(path="qa-artifacts/empty-search-example-actions-390.png", animations="disabled")
                await button.press("Enter")
                await expect(no_results).to_be_hidden()
                await expect(search).to_have_value(expected)
                await expect(page.get_by_role("button", name="All", exact=True)).to_have_attribute("aria-pressed", "true")
                title = page.get_by_role("heading", name=expected, exact=True)
                await expect(title).to_be_focused()
                await expect(title).to_be_in_viewport()
                if width == 390 and expected == "clientMORE":
                    await page.screenshot(path="qa-artifacts/empty-search-example-arrival-390.png", animations="disabled")
            print(f"{width}px: the three empty-search shortcuts focus their exact project")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true, value: {writeText: async () => { throw Error('denied'); }}
            })""")
            trigger = page.get_by_role("link", name="View 2Wash previews")
            await trigger.press("Enter")
            dialog = page.get_by_role("dialog", name="2Wash")
            label = dialog.locator("#lightbox-view-label")
            await expect(label).to_have_text("Preview 1 of 2: Customer booking screen")
            await dialog.get_by_role("button", name="Copy example link").press("Enter")
            field = dialog.get_by_role("textbox", name="Copy this example link")
            await expect(field).to_be_focused()
            await expect(field).to_have_value(URL + "#case-2wash")
            await field.evaluate("""el => {
                window.shareArrowEvents = [];
                window.addEventListener("keydown", e => {
                    if (e.target === el && e.key.startsWith("Arrow")) {
                        window.shareArrowEvents.push([e.key, e.shiftKey, e.defaultPrevented]);
                    }
                });
            }""")
            await page.keyboard.press("ArrowRight")
            await page.keyboard.press("Shift+ArrowLeft")
            assert await page.evaluate("window.shareArrowEvents") == [
                ["ArrowRight", False, False],
                ["ArrowLeft", True, False],
            ]
            await expect(label).to_have_text("Preview 1 of 2: Customer booking screen")
            await field.evaluate("el => el.select()")
            if width == 390:
                await dialog.locator("img").evaluate("img => img.decode()")
                await field.scroll_into_view_if_needed()
                await page.screenshot(path="qa-artifacts/gallery-copy-caret-390.png", animations="disabled")
            await dialog.get_by_role("button", name="Next preview").focus()
            await page.keyboard.press("ArrowRight")
            await expect(label).to_have_text("Preview 2 of 2: Partner workflow illustration")
            await page.keyboard.press("Escape")
            await expect(dialog).to_be_hidden()
            await expect(trigger).to_be_focused()
            print(f"{width}px: arrow keys stay with the URL field or browse previews based on keyboard focus")
            await page.close()
        for width in (390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=False, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#case-noor-al-huda")
            case = page.locator("#case-noor-al-huda")
            await case.get_by_text("About Noor Al-Huda", exact=True).press("Enter")
            contribution = case.get_by_role("complementary", name="Show what’s saved when the connection drops")
            await expect(contribution.get_by_role("listitem").locator("strong")).to_have_text([
                "Saved on this device:", "Not saved:",
            ])
            await expect(contribution).to_contain_text("It hasn’t reached the school’s records yet.")
            await expect(contribution).to_contain_text("the app doesn’t show it as saved.")
            proof = contribution.get_by_role("link", name="See the merged fix")
            await expect(proof).to_have_attribute("href", "https://github.com/MahmoudAlmodalal/noor_alhoda/pull/19")
            await expect(case.get_by_text("They don’t show student records or a public demo.", exact=False)).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width == 390:
                await contribution.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                await page.screenshot(path="qa-artifacts/noor-offline-contribution-390.png", animations="disabled")
            print(f"{width}px: the Noor case separates the merged offline fix from its sign-in screenshot")
            await page.close()
        for width in (320, 390, 1440):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=False, reduced_motion="reduce")
            await page.goto((ROOT / "ar.html").as_uri())
            choices = page.get_by_role("complementary", name="نبدأ بمشكلة واضحة")
            for idx, (text, slug, title) in enumerate((
                ("بدي موقع تعريفي لشركتي", "andalusia", "أندلسيا"),
                ("الحجز كله بالمكالمات", "booking", "2Wash"),
                ("الحضور موزّع على دفاتر", "edutracker", "EduTracker"),
                ("نفس أسئلة الزبائن كل يوم", "clientmore", "clientMORE"),
            )):
                link = choices.get_by_role("link", name=text, exact=True)
                box = await link.bounding_box()
                row = await link.locator("..").bounding_box()
                assert box["height"] >= 60 and abs(box["width"] - row["width"]) < 1
                await link.focus()
                await expect(link).to_have_css("outline-offset", "-3px")
                if width in (390, 1440) and idx == 0:
                    await choices.evaluate("el => el.scrollIntoView({block: 'center', behavior: 'instant'})")
                    await page.screenshot(path=f"qa-artifacts/arabic-intro-need-links-{width}.png", animations="disabled")
                if width == 390 and idx == 1:
                    await link.locator(".outline-desc").click()
                else:
                    await page.keyboard.press("Enter")
                await expect(page).to_have_url((ROOT / "ar.html").as_uri() + "#example-" + slug + "-ar")
                case = page.get_by_role("article", name=title, exact=True)
                await expect(case).to_be_focused()
                await expect(case).to_be_in_viewport()
                assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
                await page.go_back()
                await expect(page).to_have_url((ROOT / "ar.html").as_uri())
            print(f"{width}px: four Arabic first-page needs link directly to matching examples without scripts")
            await page.close()
        for width, scripts in ((390, True), (1440, False)):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#case-bookhaven")
            case = page.locator("#case-bookhaven")
            await expect(case.locator(".case-access-note")).to_have_text(
                "Design preview only: This example has no public storefront or checkout link."
            )
            action = case.get_by_role("link", name="Discuss a bookstore project")
            assert (await action.bounding_box())["height"] >= 44
            if scripts:
                await case.locator("img").scroll_into_view_if_needed()
                await case.locator("img").evaluate("img => img.decode()")
                await case.screenshot(path="qa-artifacts/bookhaven-design-and-contact-390.png", animations="disabled")
            await action.press("Enter")
            await expect(page).to_have_url(URL + "#contact")
            await expect(page.get_by_role("link", name="Start a project email")).to_be_visible()
            if scripts:
                await expect(page.locator("#contact-example-name")).to_have_text("BookHaven")
            print(f"{width}px scripts={scripts}: BookHaven identifies design-only work and opens contact")
            await page.close()
        for width in (320, 360, 390, 580, 768):
            page = await browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL + "#projects")
            filters = page.get_by_role("group", name="Project categories")
            items = filters.get_by_role("button")
            await expect(items).to_have_count(4)
            boxes = [await control.bounding_box() for control in await items.all()]
            assert all(box["height"] >= 44 and box["width"] >= 44 for box in boxes)
            for control in await items.all():
                assert await control.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            within_band = 360 <= width <= 580
            if within_band:
                assert max(box["y"] for box in boxes) - min(box["y"] for box in boxes) <= 1
            if width == 320:
                assert boxes[2]["y"] >= boxes[0]["y"] + boxes[0]["height"]
            if width == 390:
                measure = """() => Math.round(document.querySelector('#case-2wash').getBoundingClientRect().top
                    - document.querySelector('#projects h2').getBoundingClientRect().top)"""
                scroll = """el => window.scrollTo({top:el.getBoundingClientRect().top + window.scrollY - 75,behavior:'instant'})"""
                after = await page.evaluate(measure)
                prior = await page.add_style_tag(content="""
                    .project-filter-tools .filter-bar {grid-template-columns: repeat(2,minmax(0,1fr))}
                    .project-filter-tools .filter-btn {padding-inline: .4rem}
                """)
                before = await page.evaluate(measure)
                await page.locator("#projects").evaluate(scroll)
                await page.screenshot(path="qa-artifacts/project-filter-two-rows-390.png", animations="disabled")
                await prior.evaluate("el => el.remove()")
                await page.locator("#projects").evaluate(scroll)
                await page.screenshot(path="qa-artifacts/project-filter-one-row-390.png", animations="disabled")
                assert before - after >= 44, (before, after)
                print(f"390px: project heading to first case {before}px before and {after}px after")
            ai = filters.get_by_role("button", name="AI & automation")
            await ai.press("Enter")
            await expect(ai).to_have_attribute("aria-pressed", "true")
            await expect(page.locator("#case-clientmore")).to_be_visible()
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            await page.close()
        for width, height in ((320, 540), (390, 600), (1440, 900)):
            page = await browser.new_page(viewport={"width": width, "height": height},
                                          java_script_enabled=False, reduced_motion="reduce")
            await page.route("https://**/*", lambda route: route.abort())
            await page.goto(URL)
            pitch = page.locator(".hero-desc")
            for outcome in (
                "Show what your company offers",
                "let customers book online",
                "give your team tools that cut repeat work",
                "improve ones you already use",
            ):
                await expect(pitch).to_contain_text(outcome)
            nav = page.locator("#mobile-dock")
            bottom = (await nav.bounding_box())["y"] if await nav.is_visible() else height
            hero = page.locator("#hero")
            for link in ("Tell me about your project", "See selected work"):
                cta = hero.get_by_role("link", name=link)
                await expect(cta).to_be_in_viewport(ratio=1)
                box = await cta.bounding_box()
                assert box["height"] >= 44 and box["y"] + box["height"] <= bottom, (width, box, bottom)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width in (320, 1440):
                await page.screenshot(path=f"qa-artifacts/hero-outcomes-{width}.png", animations="disabled")
            print(f"{width}x{height}: client outcomes and both actions visible without JavaScript")
            await page.close()
        for width, scripts in ((320, False), (390, True), (1440, True)):
            page = await browser.new_page(viewport={"width": width, "height": 844},
                                          java_script_enabled=scripts, reduced_motion="reduce")
            address = (ROOT / "ar.html").as_uri() + "#contact"
            await page.goto(address)
            direct = page.get_by_role("link", name="ghg17273@gmail.com", exact=True)
            await expect(direct).to_have_attribute("href", "mailto:ghg17273@gmail.com")
            button = page.get_by_role("button", name="انسخ البريد")
            if not scripts:
                await expect(button).to_have_count(0)
                await page.close()
                continue
            assert (await button.bounding_box())["height"] >= 44
            await page.evaluate("""() => {
                window.copiedAddresses = [];
                Object.defineProperty(navigator, 'clipboard', {
                    configurable: true, value: {writeText: async v => window.copiedAddresses.push(v)}
                });
            }""")
            await button.press("Enter")
            await expect(page.locator("#arabic-copy-email-status")).to_have_text("تم نسخ عنوان البريد.")
            assert await page.evaluate("window.copiedAddresses") == ["ghg17273@gmail.com"]
            await page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
                configurable: true, value: {writeText: async () => { throw Error('denied'); }}
            })""")
            await button.press("Enter")
            field = page.get_by_role("textbox", name="عنوان البريد للنسخ اليدوي")
            await expect(field).to_be_focused()
            await expect(field).to_have_value("ghg17273@gmail.com")
            assert await field.evaluate("el => el.selectionStart === 0 && el.selectionEnd === el.value.length")
            await expect(page).to_have_url(address)
            assert await page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if width == 390:
                await field.scroll_into_view_if_needed()
                await page.screenshot(path="qa-artifacts/arabic-email-manual-390.png", animations="disabled")
            print(f"{width}px: Arabic email copies or selects the address without opening the mail app")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
