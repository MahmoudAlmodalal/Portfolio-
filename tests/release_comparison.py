"""Capture two exact Git checkouts at identical browser dimensions; does not deploy."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from playwright.async_api import async_playwright

OUTPUT = Path("comparison-artifacts")
BASELINE, CANDIDATE = map(Path, sys.argv[1:])


def commit(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


async def main():
    OUTPUT.mkdir(exist_ok=True)
    report = {}
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        for label, source in (("baseline", BASELINE), ("candidate", CANDIDATE)):
            entry = report[label] = {"commit": commit(source), "viewports": {}}
            for width, height in ((390, 844), (1440, 900)):
                page = await browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                await page.goto((source / "index.html").resolve().as_uri(), wait_until="load", timeout=30000)
                await page.evaluate("() => document.fonts.ready")
                await page.locator("h1").wait_for()
                await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                await page.screenshot(path=OUTPUT / f"{label}-{width}-home.png", animations="disabled")
                overflow = await page.evaluate("document.documentElement.scrollWidth > innerWidth")
                entry["viewports"][str(width)] = {
                    "height": height,
                    "hero_heading": await page.locator("h1").inner_text(),
                    "horizontal_overflow": overflow,
                }
                distance = await page.evaluate("""() => Math.round(
                  document.querySelector('.featured-project').getBoundingClientRect().top -
                  document.querySelector('#projects h2').getBoundingClientRect().top
                )""")
                entry["viewports"][str(width)]["heading_to_first_case_px"] = distance
                if label == "candidate":
                    assert not overflow, f"Candidate has horizontal overflow at {width}px"
                projects = page.locator("#projects")
                await projects.evaluate("(el) => window.scrollTo({top:el.getBoundingClientRect().top + window.scrollY - 95,behavior:'instant'})")
                await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                await page.screenshot(path=OUTPUT / f"{label}-{width}-work.png", animations="disabled")
                contact = page.locator("#contact")
                await contact.evaluate("(el) => window.scrollTo({top:el.getBoundingClientRect().top + window.scrollY - 72,behavior:'instant'})")
                mail = contact.locator('a[href^="mailto:"]').first
                await mail.wait_for()
                await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                await page.wait_for_timeout(220)
                entry["viewports"][str(width)]["contact_heading_to_mail_px"] = await contact.evaluate("""el => Math.round(
                    el.querySelector('a[href^="mailto:"]').getBoundingClientRect().top -
                    el.querySelector('h2').getBoundingClientRect().top
                )""")
                await page.screenshot(path=OUTPUT / f"{label}-{width}-contact.png", animations="disabled")
                await page.close()
        await browser.close()
    assert report["baseline"]["commit"] != report["candidate"]["commit"], "Expected separate revisions"
    data = json.dumps(report, ensure_ascii=False, indent=2)
    (OUTPUT / "comparison.json").write_text(data, encoding="utf-8")
    print(data)


if __name__ == "__main__":
    asyncio.run(main())
