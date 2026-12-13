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

## Recent portfolio updates

- Added **Phone Sales** (https://phone-sales-dusky.vercel.app/) with verified stack information from the repository.
- Added **OK FBI** (https://okfbi.com/) and **Andalusia CMS** (https://cms-drab-eight.vercel.app/).
- Replaced 12 placeholder project images with genuine screenshots captured in a browser from the live deployments; clickable previews use lightweight browser frames.
- Updated professional experience with Technical Manager at Washer, Training Operations Manager at MET Academy, and Teaching Assistant at Islamic University of Gaza.
- Added the MET training-recognition certificate and official university transcript; set GPA to **90.83%**.
- Updated the CV link to the latest HTML resume.

## Run locally

Open `index.html` in a browser or run `python3 -m http.server 8000` in the repository root.

The site is static HTML, CSS and JavaScript, and can be hosted with GitHub Pages.

## Verify changes

- Run `python tests/audit_suite.py` for content and accessibility checks.
- Run `node --test tests/lightbox-race.test.cjs` to check gallery navigation when screenshots finish loading out of order. For the same scenario in Chromium, run `python tests/lightbox_race_browser.py` after installing Playwright and Chromium.
- Install Python Playwright and its Chromium browser, then run `python tests/client_experience.py` for desktop, tablet and mobile interaction checks. Set `PORTFOLIO_URL` to check an HTTP preview instead of the local file.

## Image performance

Run the `Optimize portfolio images` GitHub Actions workflow to resize and compress the older project visuals in-place without changing their URLs. Live-site screenshots are already small optimized WebP assets; the five concept images are lightweight scalable SVGs.
