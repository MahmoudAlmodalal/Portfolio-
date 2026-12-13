# Mahmoud Hisham Almodalal — Client Portfolio

Live site: https://mahmoud-almoudalal.me/

A responsive portfolio for clients looking for a website, a tool their team can use, or help automating repetitive work. Selected projects describe the problem and what the product changes in plain language. Technical career details remain in the separate CV.

## Files

- `index.html` — portfolio website, project showcase, experience, education, references and contact links.
- `css/style.css` — responsive design and project visual styles.
- `js/` — portfolio interactions, animations and project filtering.
- `images/mahmoud-headshot.jpg` — professional portrait, responsively positioned in desktop and mobile hero layouts.
- `images/live/*.webp` — genuine captures of 12 deployed projects (not invented screenshots).
- `images/illustrations/*.svg` — five original vector illustrations for projects without public visual previews. These are concept illustrations, not screenshots.
- `scripts/capture_live_previews.py` and `.github/workflows/capture-project-previews.yml` — reproducible Playwright screen capture workflow.
- `.github/workflows/portfolio-visual-qa.yml` — desktop/mobile automated visual preview artifacts.
- `resume.html` — up-to-date ATS-oriented resume; open in a browser and print to PDF when needed.

## What clients can explore
- Selected examples explain the task and result first; saved screenshots, concept illustrations, and mockups are labeled separately.
- Search by project name or need, including common Arabic terms. Share a case or filtered view without requiring a login.
- The Arabic page has its own project examples, work plan, and optional draft builder. Contact links open a draft; the site does not send enquiries.
- Career and education details remain available through the portfolio and the separate résumé.

## Run locally

Open `index.html` in a browser or run `python3 -m http.server 8000` in the repository root.

The site is static HTML, CSS and JavaScript, and can be hosted with GitHub Pages.

## Verify changes

- Run `python tests/audit_suite.py` for content and accessibility checks.
- Install Python Playwright and its Chromium browser, then run `python tests/client_experience.py` for desktop, tablet and mobile interaction checks. Set `PORTFOLIO_URL` to check an HTTP preview instead of the local file.
- **Portfolio visual QA** runs Chromium, Firefox and WebKit tests and saves current browser screenshots. Simulated viewports are not physical-device tests.
- **Portfolio release review** compares two exact checkouts, with a summary table and screenshots from identical browser viewports. It is a review, not a deployment. Locally, run `python tests/release_comparison.py /path/to/baseline /path/to/candidate` from a directory where you can write the comparison artifacts.

## Image performance

Run the `Optimize portfolio images` GitHub Actions workflow to resize and compress the older project visuals in-place without changing their URLs. Live-site screenshots are already small optimized WebP assets; the five concept images are lightweight scalable SVGs.
