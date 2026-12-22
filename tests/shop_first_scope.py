"""Phone and desktop visitors can compare shop scope in English and Arabic."""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
LOCALES = (
    ("en", "index.html", "shop-scope", "What should your shop do first?",
     ["1. Show products", "2. Take orders online", "3. Bring in several sellers"],
     "#case-phone-sales", "#case-souqi-marketplace", "ar.html#shop-scope-ar"),
    ("ar", "ar.html", "shop-scope-ar", "شو لازم يعمل متجرك بأول نسخة؟",
     ["١. عرض المنتجات", "٢. استلام الطلبات من الموقع", "٣. سوق لعدّة بائعين"],
     "index.html#case-phone-sales", "#example-souqi-ar", "index.html#shop-scope"),
)


async def main():
    out = ROOT / "qa-artifacts"
    out.mkdir(exist_ok=True)
    async with async_playwright() as playwright:
        for engine in (playwright.chromium, playwright.firefox, playwright.webkit):
            browser = await engine.launch()
            for width, scripts in ((390, False), (1440, True)):
                page = await browser.new_page(viewport={"width": width, "height": 900},
                                              java_script_enabled=scripts, reduced_motion="reduce")
                await page.route("https://**/*", lambda route: route.abort())
                for language, filename, target, title, labels, catalogue, marketplace, other in LOCALES:
                    section_url = (ROOT / filename).as_uri() + "#" + target
                    if language == "ar":
                        await page.goto((ROOT / filename).as_uri() + "#services-ar")
                        overview = page.locator("#services-ar")
                        sell = overview.get_by_role("link", name="بدي أبيع أونلاين", exact=True)
                        await expect(sell).to_have_accessible_description(
                            "قارن بين عرض المنتجات، والطلب من الموقع، وسوق لعدّة بائعين."
                        )
                        bounds = await sell.bounding_box()
                        assert bounds and bounds["height"] >= 44 and bounds["x"] >= -1
                        assert bounds["x"] + bounds["width"] <= width + 1
                        if engine.name == "chromium":
                            await overview.screenshot(path=out / f"shop-first-scope-ar-overview-{width}.png",
                                                      animations="disabled")
                        await sell.press("Enter")
                        await expect(page).to_have_url(section_url)
                        destination = page.locator("#" + target)
                        await expect(destination).to_have_css("outline-style", "solid")
                        await expect(destination.get_by_role("heading", name=title, exact=True)).to_be_in_viewport()
                        await page.go_back()
                        await expect(sell).to_be_visible()
                    launch_from = "skills" if language == "en" else "example-souqi-ar"
                    name = "Compare ways to start selling online" if language == "en" else "قارن طرق البيع أونلاين"
                    await page.goto((ROOT / filename).as_uri() + "#" + launch_from)
                    route = page.locator("#" + launch_from).get_by_role("link", name=name, exact=True)
                    await expect(route).to_have_attribute("href", "#" + target)
                    await expect(route).to_have_css("text-decoration-line", "underline")
                    await expect(route).to_have_css("min-height", "46px")
                    box = await route.bounding_box()
                    route_context = (engine.name, width, language, name, box)
                    assert box and box["height"] >= 44, route_context
                    assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, route_context
                    if engine.name == "chromium":
                        await route.screenshot(path=out / f"shop-first-scope-route-{language}-{width}.png",
                                               animations="disabled")
                    await route.press("Enter")
                    await expect(page).to_have_url(section_url)
                    section = page.locator("#" + target)
                    await expect(section).to_have_css("outline-style", "solid")
                    await expect(section.get_by_role("heading", name=title, exact=True)).to_be_visible()
                    choices = section.locator(".commerce-scope-grid")
                    await expect(choices.locator("dt")).to_have_text(labels)
                    await expect(choices.locator("dd")).to_have_count(3)
                    await expect(choices.locator("dd").nth(1)).to_contain_text("قبل الدفع" if language == "ar" else "before payment")
                    await expect(choices.locator("dd").nth(2)).to_contain_text("إرجاع" if language == "ar" else "return")
                    enquiry_state = section.locator(".commerce-scope-grid .catalogue-order-boundary")
                    await expect(enquiry_state).to_contain_text(
                        "وصل استفسارك. لسه ما تمّ تأكيد أي طلب" if language == "ar"
                        else "We received your enquiry. No order has been placed yet.")
                    assert await enquiry_state.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    jumps = section.locator(".commerce-check-jump")
                    await expect(jumps).to_have_count(3)
                    if engine.name == "chromium" and width == 390:
                        await section.locator(".commerce-scope-grid").screenshot(
                            path=out / f"shop-check-shortcuts-{language}-390.png", animations="disabled")
                    suffix = "-ar" if language == "ar" else ""
                    jump_labels = (["جرّب تغيير السعر", "جرّب مناطق التوصيل", "افحص شو البائع بشوف"]
                                   if language == "ar" else
                                   ["Try a price change", "Check delivery coverage", "Check what sellers can see"])
                    for label, kind in zip(jump_labels, ("price", "delivery", "seller")):
                        jump = section.get_by_role("link", name=label, exact=True)
                        anchor = f"#shop-check-{kind}{suffix}"
                        await expect(jump).to_have_attribute("href", anchor)
                        box = await jump.bounding_box()
                        context = (engine.name, width, language, label, box)
                        assert box and box["height"] >= 44 and box["x"] >= -1, context
                        assert box["x"] + box["width"] <= width + 1, context
                        await jump.press("Enter")
                        await expect(page).to_have_url((ROOT / filename).as_uri() + anchor)
                        await expect(section.locator(anchor)).to_be_in_viewport()
                        await expect(section.locator(anchor)).to_be_focused()
                    await page.goto(section_url)
                    price_check = section.locator(".commerce-catalogue-check")
                    await expect(price_check).to_contain_text(
                        "مش عملية بيع حقيقية" if language == "ar" else "not a live sale")
                    await expect(price_check.locator(".catalogue-check-prices strong")).to_have_text(
                        ["٢٠", "٢٢"] if language == "ar" else ["20", "22"])
                    public_price = price_check.locator(".catalogue-public-price-check")
                    price_views = public_price.get_by_role("list").get_by_role("listitem")
                    await expect(price_views).to_have_text(
                        ["قائمة المنتجات ٢٢", "صفحة المنتج ٢٢"] if language == "ar"
                        else ["Product list 22", "Product page 22"])
                    assert await price_views.evaluate_all("""items => items.every(el =>
                        el.scrollWidth <= el.clientWidth + 1)"""), (engine.name, width, language)
                    await expect(public_price).to_contain_text(
                        "إذا وحدة لسه بتعرض ٢٠" if language == "ar" else "If one still shows 20")
                    await expect(price_check.locator("a, button, input, form")).to_have_count(0)
                    assert await price_check.evaluate("""el => [el, ...el.querySelectorAll('p')].every(part =>
                        part.scrollWidth <= part.clientWidth + 1)"""), (engine.name, width, language)
                    if engine.name == "chromium" and width == 390:
                        await price_check.screenshot(path=out / f"shop-catalogue-price-{language}-390.png",
                                                     animations="disabled")
                    delivery = section.locator(".commerce-delivery-check")
                    await expect(delivery).to_contain_text("خارج مناطق التوصيل" if language == "ar" else "Outside your delivery area")
                    await expect(delivery).to_contain_text("قبل طلب الدفع" if language == "ar" else "before asking for payment")
                    await expect(delivery).to_contain_text("إذا بتوفّره" if language == "ar" else "pickup if you have it")
                    states = delivery.locator(".delivery-check-state")
                    await expect(states).to_have_count(2)
                    await expect(states.first).to_contain_text(
                        "اعرض رسوم التوصيل قبل الدفع" if language == "ar" else "Show the delivery fee before payment")
                    assert await states.evaluate_all("""nodes => {
                        const [first, second] = nodes.map(node => node.getBoundingClientRect());
                        return first.bottom <= second.top &&
                            nodes.every(node => node.scrollWidth <= node.clientWidth + 1);
                    }""")
                    guard = delivery.locator(".delivery-check-guard")
                    await expect(guard.locator("strong")).to_have_text(
                        "ما تعرض رسوم صفر لعنوان خارج التغطية." if language == "ar"
                        else "Don’t show a zero fee for an unsupported address.")
                    await expect(guard).to_contain_text(
                        "التوصيل مجاني" if language == "ar" else "free delivery")
                    assert await guard.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    address_change = delivery.locator(".delivery-check-refresh")
                    await expect(address_change).to_contain_text(
                        "رسوم التوصيل والمجموع للعنوان الجديد" if language == "ar"
                        else "new delivery fee and total for that address")
                    assert await address_change.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    totals = address_change.locator(".delivery-total-example")
                    await expect(totals).to_contain_text("مثال للتوضيح" if language == "ar" else "Example only")
                    await expect(totals.locator("b")).to_have_text(
                        ["٤٥", "٤٨"] if language == "ar" else ["45", "48"])
                    assert await totals.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    rows = totals.locator(".delivery-total-row")
                    await expect(rows).to_have_count(2)
                    total_label = "المجموع" if language == "ar" else "Total"
                    await expect(rows.locator(".delivery-total-value small")).to_have_text([total_label, total_label])
                    for row in await rows.all():
                        assert await row.evaluate("""el => {
                            const amount = el.querySelector('.delivery-total-value').getBoundingClientRect();
                            const label = el.firstElementChild.getBoundingClientRect();
                            return el.scrollWidth <= el.clientWidth + 1 && Math.abs(amount.top - label.top) < 3;
                        }"""), (language, width)
                    assert await delivery.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await delivery.screenshot(path=out / f"shop-first-scope-delivery-{language}-390.png",
                                                  animations="disabled")
                    pickup = section.locator(".shop-pickup-check")
                    summary = pickup.locator("summary")
                    await expect(pickup).not_to_have_attribute("open", "")
                    box = await summary.bounding_box()
                    assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    await summary.press("Enter")
                    await expect(pickup).to_have_attribute("open", "")
                    await expect(pickup.locator(":scope > dl dt")).to_have_text(
                        ["وصلنا طلبك", "جاهز للاستلام"] if language == "ar"
                        else ["Order received", "Ready for pickup"])
                    await expect(pickup.locator(":scope > dl dd").first).to_contain_text(
                        "قبل ما تطلع" if language == "ar" else "before you leave")
                    await expect(pickup.locator(":scope > dl dd").last).to_contain_text(
                        "ساعات الدوام" if language == "ar" else "opening hours")
                    branch = pickup.locator(".shop-pickup-location")
                    await expect(branch).to_be_visible()
                    phrases = (
                        ("يختار الفرع قبل الدفع", "جاهز للاستلام من فرع الوسط", "العنوان وساعات الاستلام")
                        if language == "ar" else
                        ("choose a branch before payment", "Ready for pickup at the Central branch",
                         "address and pickup hours")
                    )
                    for phrase in phrases:
                        await expect(branch).to_contain_text(phrase)
                    await expect(branch.locator("form, button, input")).to_have_count(0)
                    assert await branch.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width in (390, 1440):
                        await branch.screenshot(path=out / f"shop-pickup-check-branch-{language}-{width}.png",
                                                animations="disabled")
                    pickup_total = pickup.locator(".shop-pickup-total")
                    await expect(pickup_total.locator("dt")).to_have_text(
                        ["توصيل", "استلام من المحل"] if language == "ar" else ["Delivery", "Pickup from the shop"])
                    await expect(pickup_total.locator("dd")).to_have_text(
                        ["٤٨ (منتجات ٤٠ وتوصيل ٨)", "٤٠ (المنتجات فقط بهالمثال)"] if language == "ar"
                        else ["48 (items 40 + delivery 8)", "40 (items only in this example)"])
                    for phrase in (("قبل الدفع", "مش «توصيل مجاني»") if language == "ar"
                                   else ("before payment", "not “free delivery”")):
                        await expect(pickup_total).to_contain_text(phrase)
                    await expect(pickup_total.locator("a, button, input, form")).to_have_count(0)
                    if engine.name == "chromium" and width == 390:
                        await pickup_total.screenshot(path=out / f"shop-pickup-check-total-{language}-390.png",
                                                     animations="disabled")
                    assert await pickup.evaluate("""el => [el, ...el.querySelectorAll('summary, p, dl, dd')].every(
                        node => node.scrollWidth <= node.clientWidth + 1)"""), (language, width, engine.name)
                    if engine.name == "chromium":
                        await pickup.screenshot(path=out / f"shop-pickup-check-{language}-{width}.png",
                                                animations="disabled")
                    await summary.press("Enter")
                    await expect(pickup).not_to_have_attribute("open", "")
                    seller = section.locator(".commerce-seller-check")
                    await expect(seller).to_contain_text("طلبين تجريبيين" if language == "ar" else "two sample orders")
                    await expect(seller).to_contain_text("مش طلب البائع الثاني أو رقم زبونه" if language == "ar"
                                                         else "not the other seller’s order or customer phone number")
                    await expect(seller.locator("form, input, button, a")).to_have_count(0)
                    sample = seller.locator(".seller-visibility-sample")
                    await expect(sample.locator("bdi")).to_have_text(["A-12", "B-24"])
                    await expect(sample.locator("strong")).to_have_text(
                        ["بيظهر للبائع أ:", "ما بيظهر للبائع أ:"] if language == "ar"
                        else ["Seller A can see:", "Seller A can’t see:"])
                    assert await sample.evaluate("""el => [el, ...el.children].every(node =>
                        node.scrollWidth <= node.clientWidth + 1)""")
                    switched = seller.locator(".seller-switch-sample")
                    await expect(switched.locator("bdi")).to_have_text(["B-24", "A-12"])
                    await expect(switched.locator("strong")).to_have_text(
                        "هلّأ جرّب من حساب البائع ب:" if language == "ar" else "Now sign in as Seller B:")
                    await expect(switched).to_contain_text(
                        "مخفي" if language == "ar" else "should stay hidden")
                    assert await switched.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    assert await seller.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
                    if engine.name == "chromium" and width == 390:
                        await seller.screenshot(path=out / f"shop-seller-order-{language}-390.png",
                                               animations="disabled")
                    for link_target in (catalogue, marketplace, other):
                        box = await section.locator(f'a[href="{link_target}"]').bounding_box()
                        assert box and box["height"] >= 44 and box["x"] >= -1 and box["x"] + box["width"] <= width + 1
                    assert await section.evaluate("""el => [el, ...el.querySelectorAll('dd, a')].every(part =>
                        part.scrollWidth <= part.clientWidth + 1)"""), (engine.name, language, width)
                    positions = await choices.locator("dt").evaluate_all(
                        "terms => terms.map(term => Math.round(term.getBoundingClientRect().top))")
                    assert len(positions) == 3, (engine.name, language, positions)
                    if width == 390:
                        assert positions[0] < positions[1] < positions[2], (engine.name, language, positions)
                    else:
                        assert max(positions) - min(positions) <= 2, (engine.name, language, positions)
                    if engine.name == "chromium":
                        await section.screenshot(path=out / f"shop-first-scope-{language}-{width}.png",
                                                 animations="disabled")
                    contact_name = "Tell me what shoppers should do first" if language == "en" else "احكِ لي شو بدّك الزبون يعمل أول شي"
                    contact = section.get_by_role("link", name=contact_name, exact=True)
                    await expect(contact).to_have_attribute("href", "#contact")
                    await contact.scroll_into_view_if_needed()
                    bounds = await contact.evaluate("el => el.getBoundingClientRect().toJSON()")
                    assert bounds["height"] >= 44 and bounds["left"] >= -1, (engine.name, language, width, bounds)
                    assert bounds["right"] <= width + 1, (engine.name, language, width, bounds)
                    if engine.name == "chromium" and width == 390:
                        await contact.screenshot(path=out / f"shop-first-scope-contact-{language}-390.png",
                                                 animations="disabled")
                    await contact.press("Enter")
                    await expect(page).to_have_url((ROOT / filename).as_uri() + "#contact")
                    contact_section = page.locator("#contact")
                    await expect(contact_section.get_by_role("heading", level=2)).to_be_in_viewport()
                    await expect(contact_section).to_be_focused()
                    await page.goto(section_url)
                    await section.locator(f'a[href="{other}"]').press("Enter")
                    other_path, other_target = other.split("#")
                    await expect(page).to_have_url((ROOT / other_path).as_uri() + "#" + other_target)
                    await expect(page.locator("#" + other_target)).to_be_visible()
                    await page.goto(section_url)
                    await section.locator(f'a[href="{marketplace}"]').press("Enter")
                    await expect(page).to_have_url((ROOT / filename).as_uri() + marketplace)
                    await expect(page.locator(marketplace)).to_be_visible()
                    if width == 390:
                        cases = (("example-souqi-ar", "شوف كيف تفحص صلاحيات البائع", "seller-ar", "souqi-ar"),) if language == "ar" else (
                            ("case-phone-sales", "See how to check a price change", "price", "catalogue-en"),
                            ("case-souqi-marketplace", "See how to check seller access", "seller", "souqi-en"),
                        )
                        for card, label, kind, proof in cases:
                            home = (ROOT / filename).as_uri()
                            target_hash = f"#shop-check-{kind}"
                            await page.goto(home + "#" + card)
                            route = page.locator("#" + card).get_by_role("link", name=label, exact=True)
                            await expect(route).to_have_attribute("href", target_hash)
                            assert (await route.bounding_box())["height"] >= 44
                            if engine.name == "chromium":
                                await route.locator("..").screenshot(
                                    path=out / f"shop-case-check-{proof}-390.png", animations="disabled")
                            await route.press("Enter")
                            await expect(page).to_have_url(home + target_hash)
                            await expect(page.locator(target_hash)).to_be_focused()
                            await expect(page.locator(target_hash)).to_be_in_viewport()
                await page.close()
            print(f"{engine.name}: shop scope compares three options with bilingual and example links")
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
