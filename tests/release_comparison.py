"""Capture two exact Git checkouts at identical browser dimensions; does not deploy."""
import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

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
                requested_portraits = []
                page.on("request", lambda request: requested_portraits.append(request.url)
                        if "mahmoud-headshot" in request.url else None)
                await page.goto((source / "index.html").resolve().as_uri(), wait_until="load", timeout=30000)
                await page.evaluate("() => document.fonts.ready")
                await page.locator("h1").wait_for()
                portrait_url = await page.locator(".hero-art-portrait img").evaluate(
                    "async img => { await img.decode(); return img.currentSrc; }"
                )
                portrait_path = Path(unquote(urlsplit(portrait_url).path))
                assert len(requested_portraits) == 1 and requested_portraits[0] == portrait_url, requested_portraits
                await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                await page.screenshot(path=OUTPUT / f"{label}-{width}-home.png", animations="disabled")
                overflow = await page.evaluate("document.documentElement.scrollWidth > innerWidth")
                entry["viewports"][str(width)] = {
                    "height": height,
                    "hero_heading": await page.locator("h1").inner_text(),
                    "horizontal_overflow": overflow,
                    "requested_portrait_file": portrait_path.name,
                    "requested_portrait_file_bytes": portrait_path.stat().st_size,
                    "first_case_image_loading": await page.locator(".featured-project img").first.get_attribute("loading"),
                }
                if label == "candidate":
                    assert not overflow, f"Candidate has horizontal overflow at {width}px"
                projects = page.locator("#projects")
                await projects.evaluate("(el) => window.scrollTo({top:el.getBoundingClientRect().top + window.scrollY - 95,behavior:'instant'})")
                await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                entry["viewports"][str(width)]["heading_to_first_case_px"] = await page.evaluate("""() => Math.round(
                  document.querySelector('.featured-project').getBoundingClientRect().top -
                  document.querySelector('#projects h2').getBoundingClientRect().top
                )""")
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
    for width in ("390", "1440"):
        before = report["baseline"]["viewports"][width]
        after = report["candidate"]["viewports"][width]
        after["portrait_file_bytes_saved_vs_baseline"] = (
            before["requested_portrait_file_bytes"] - after["requested_portrait_file_bytes"]
        )
    data = json.dumps(report, ensure_ascii=False, indent=2)
    (OUTPUT / "comparison.json").write_text(data, encoding="utf-8")
    summary = [
        "# Portfolio branch review", "",
        f"Baseline: `{report['baseline']['commit'][:7]}`. Candidate: `{report['candidate']['commit'][:7]}`.", "",
        "These are local browser snapshots. This job does not merge, deploy, or measure live-site speed.", "",
        "| Check | Viewport | Baseline | Candidate | Difference |",
        "| :--- | :--- | ---: | ---: | ---: |",
    ]
    measures = (
        ("Heading to first project", "heading_to_first_case_px", "px"),
        ("Heading to contact email", "contact_heading_to_mail_px", "px"),
        ("Requested portrait file size", "requested_portrait_file_bytes", "B"),
    )
    for width in ("390", "1440"):
        before = report["baseline"]["viewports"][width]
        after = report["candidate"]["viewports"][width]
        for label, key, unit in measures:
            delta = after[key] - before[key]
            summary.append(
                f"| {label} | {width} px | {before[key]:,} {unit} | {after[key]:,} {unit} | {delta:+,} {unit} |"
            )
    summary += [
        "", "Negative differences mean less distance or a smaller file, not a measured speedup.",
        "Download the artifact for the exact JSON and same-width home, projects, and contact screenshots.",
        "The separate **Portfolio visual QA** workflow covers interactions and browser engines.",
    ]
    markdown = "\n".join(summary) + "\n"
    (OUTPUT / "review.md").write_text(markdown, encoding="utf-8")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as output:
            output.write(markdown)
    print(data)


if __name__ == "__main__":
    asyncio.run(main())
