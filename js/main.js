// ===========================================================================
// js/main.js — Core Functionality & UI Interactions
// Mahmoud Hisham Almodalal Portfolio
// ===========================================================================

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

// ---------------------------------------------------------------------------
// 1. Mobile Menu Controls
// ---------------------------------------------------------------------------
function closeMenu() {
  const button = document.querySelector('.hamburger');
  const menu = document.querySelector('nav ul');
  if (!button || !menu) return;
  button.classList.remove('active');
  menu.classList.remove('open');
  button.setAttribute('aria-expanded', 'false');
}
window.closeMenu = closeMenu;

const menuButton = document.querySelector('.hamburger');
const navMenu = document.querySelector('nav ul');

if (menuButton && navMenu) {
  menuButton.addEventListener('click', () => {
    const open = !navMenu.classList.contains('open');
    menuButton.classList.toggle('active', open);
    navMenu.classList.toggle('open', open);
    menuButton.setAttribute('aria-expanded', String(open));
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') closeMenu();
  });

  document.addEventListener('click', (event) => {
    if (
      navMenu.classList.contains('open') &&
      !navMenu.contains(event.target) &&
      !menuButton.contains(event.target)
    ) {
      closeMenu();
    }
  });
}

// ---------------------------------------------------------------------------
// 2. Navigation Scroll Elevation & Back-To-Top Interaction
// ---------------------------------------------------------------------------
const nav = document.getElementById('site-nav');
const progressBar = document.getElementById('scroll-progress-bar');
const backToTopBtn = document.getElementById('back-to-top');

const primaryIndicator = nav?.querySelector('.nav-indicator-track');
const primarySections = Array.from(nav?.querySelectorAll('#primary-nav-links a[href^="#"]') || [], link => ({
  link,
  section: document.getElementById(link.hash.slice(1)),
})).filter(pair => pair.section);

function updatePrimaryLocation() {
  if (!nav || !primaryIndicator) return;
  let current = null;
  if (window.innerWidth > 800) {
    const readingLine = Math.max(174, Math.min(190, window.innerHeight * .24));
    for (const pair of primarySections) {
      if (pair.section.getBoundingClientRect().top <= readingLine) current = pair;
    }
    const last = primarySections.at(-1);
    const atPageEnd = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
    if (atPageEnd && last && last.section.getBoundingClientRect().top < window.innerHeight) current = last;
  }
  for (const {link} of primarySections) {
    const active = link === current?.link;
    link.classList.toggle('active', active);
    if (active) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
  primaryIndicator.style.opacity = current ? '1' : '0';
  if (current) {
    const bounds = current.link.getBoundingClientRect();
    const parentBounds = current.link.closest('ul').getBoundingClientRect();
    primaryIndicator.style.transform = `translateX(${bounds.left - parentBounds.left}px) scaleX(${bounds.width})`;
  }
}

let scrollTick = false;
function onWindowScroll() {
  scrollTick = false;
  const scrollTop = window.scrollY || document.documentElement.scrollTop;
  const docHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;

  // Header elevation
  if (nav) nav.classList.toggle('scrolled', scrollTop > 24);
  updatePrimaryLocation();

  // Scroll Progress Bar
  if (progressBar && docHeight > 0) {
    const pct = Math.min(100, Math.max(0, (scrollTop / docHeight) * 100));
    progressBar.style.width = `${pct}%`;
  }

  // Floating Back to Top Button
  if (backToTopBtn) {
    if (scrollTop > 400) backToTopBtn.classList.add('visible');
    else backToTopBtn.classList.remove('visible');
  }
}

window.addEventListener(
  'scroll',
  () => {
    if (!scrollTick) {
      scrollTick = true;
      requestAnimationFrame(onWindowScroll);
    }
  },
  { passive: true }
);
window.addEventListener('resize', updatePrimaryLocation, { passive: true });
window.addEventListener('hashchange', updatePrimaryLocation);

// Lazy content can move a jumped-to heading after native or scripted scrolling.
function keepFocusedJumpVisible(target, heading, hash, { trackLateScroll = false, settleCommerce = false, from = null } = {}) {
  const correction = new AbortController();
  const stop = (event) => {
    // WebKit can finish dispatching the key activation of the source link
    // after its click handler started this adjustment.
    if (trackLateScroll && event?.type === 'keydown' && event.target === from && event.key === 'Enter') return;
    if (trackLateScroll && (event?.type === 'hashchange' || event?.type === 'popstate') &&
        location.hash === hash) return;
    correction.abort();
  };
  for (const type of ['wheel', 'touchstart', 'pointerdown', 'keydown', 'hashchange', 'popstate']) {
    window.addEventListener(type, stop, { signal: correction.signal, passive: true, capture: true });
  }
  const align = () => {
    if (correction.signal.aborted || location.hash !== hash) return;
    if (document.activeElement !== target) {
      if (!trackLateScroll || !canFinishCaseFocus(target, from)) return stop();
      target.focus({ preventScroll: true });
    }
    const box = heading?.getBoundingClientRect();
    if (!box?.height) return;
    const top = Math.max(0, nav?.getBoundingClientRect().bottom ?? 0);
    const dock = document.getElementById('mobile-dock')?.getBoundingClientRect();
    const bottom = dock?.height ? Math.min(innerHeight, dock.top) : innerHeight;
    const bottomClipped = box.bottom > bottom - 12 && box.height <= bottom - top - 36;
    if (box.top < top + 12 || box.top >= bottom || bottomClipped) {
      if (settleCommerce) {
        // Use fresh document coordinates instead of a possibly stale fragment scroll.
        const y = window.scrollY + (box.top + box.bottom - top - bottom) / 2;
        window.scrollTo({ top: y, behavior: 'instant' });
      } else if (trackLateScroll) {
        heading.scrollIntoView({ behavior: 'instant', block: 'center' });
      } else {
        window.scrollTo({ top: window.scrollY + box.top - top - 24, behavior: 'instant' });
      }
    }
  };
  if (trackLateScroll) {
    // A late scroll can land between the layout checks. Recheck on the next
    // frame, but stop after user input or when focus leaves this jump.
    let pending = false;
    const scheduleAlign = () => {
      if (pending || correction.signal.aborted) return;
      pending = true;
      requestAnimationFrame(() => {
        pending = false;
        align();
      });
    };
    window.addEventListener('scroll', scheduleAlign, { signal: correction.signal, passive: true });
    if (settleCommerce) {
      // Above-the-fold image decodes and gallery reflow can shift a deeper case.
      document.addEventListener('load', scheduleAlign, { signal: correction.signal, capture: true });
      if (typeof ResizeObserver === 'function') {
        const observer = new ResizeObserver(scheduleAlign);
        observer.observe(document.body);
        correction.signal.addEventListener('abort', () => observer.disconnect(), { once: true });
      }
    }
  }
  align();
  requestAnimationFrame(align);
  const checks = settleCommerce ? [80, 220, 420, 650, 950, 1250] : trackLateScroll ? [80, 220, 420, 650] : [80, 220, 420];
  for (const delay of checks) setTimeout(align, delay);
  setTimeout(stop, settleCommerce ? 1500 : trackLateScroll ? 850 : 500);
}

// Open and align the repair answer as one action. Native fragment scrolling
// can otherwise compete with the layout change when the answer opens.
const repairSummary = document.getElementById('existing-site-repair');
const repairHash = '#existing-site-repair';
function focusExistingSiteAnswer() {
  const from = document.activeElement;
  repairSummary.parentElement.open = true;
  repairSummary.focus({ preventScroll: true });
  repairSummary.scrollIntoView({ behavior: 'instant', block: 'start' });
  keepFocusedJumpVisible(repairSummary, repairSummary, repairHash, { trackLateScroll: true, from });
}

function revealExistingSiteAnswer() {
  if (location.hash !== repairHash || !repairSummary?.parentElement) return;
  const previousFocus = document.activeElement;
  repairSummary.parentElement.open = true;
  requestAnimationFrame(() => {
    if (location.hash !== repairHash || !canFinishCaseFocus(repairSummary, previousFocus)) return;
    focusExistingSiteAnswer();
  });
}
window.addEventListener('hashchange', revealExistingSiteAnswer);
revealExistingSiteAnswer();

document.querySelectorAll('a[href="#existing-site-repair"]').forEach(link => {
  link.addEventListener('click', event => {
    if (!repairSummary?.parentElement || event.defaultPrevented || event.button > 0 ||
        event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    if (location.hash !== repairHash) history.pushState(history.state, '', repairHash);
    focusExistingSiteAnswer();
    updatePrimaryLocation();
  });
});

onWindowScroll();

function returnToTop() {
  document.getElementById('hero-title')?.focus({ preventScroll: true });
  if (window.location.hash) history.replaceState(history.state, '', '#hero-title');
  window.scrollTo({
    top: 0,
    behavior: reducedMotion.matches ? 'instant' : 'smooth',
  });
}
backToTopBtn?.addEventListener('click', returnToTop);
// The mobile Top link is handled with the other dock destinations below.

// ---------------------------------------------------------------------------
// 3. Interactive Visual Lightbox Controller ("الصور تفتح عدل")
// ---------------------------------------------------------------------------
const lightbox = document.getElementById('project-lightbox');
const lightboxImg = document.getElementById('lightbox-img');
const lightboxTitle = document.getElementById('lightbox-title');
const lightboxKicker = document.getElementById('lightbox-kicker');
const lightboxFooterKicker = document.getElementById('lightbox-footer-kicker');
const lightboxKeys = document.getElementById('lightbox-keys');
const lightboxLink = document.getElementById('lightbox-link');
const lightboxLinkText = document.getElementById('lightbox-link-text');
const lightboxEnquiry = document.getElementById('lightbox-enquiry');
const lightboxArabic = document.getElementById('lightbox-arabic');
const lightboxOriginal = document.getElementById('lightbox-original');
const lightboxRetry = document.getElementById('lightbox-retry');
const lightboxCopyExample = document.getElementById('lightbox-copy-example');
const lightboxCopyStatus = document.getElementById('lightbox-copy-status');
const lightboxCopyField = document.getElementById('lightbox-copy-field');
let lightboxCopyVersion = 0;

function resetLightboxCopy(caseId = '') {
  lightboxCopyVersion++;
  if (lightboxCopyExample) {
    lightboxCopyExample.dataset.caseId = caseId;
    lightboxCopyExample.hidden = !caseId;
  }
  if (lightboxCopyStatus) lightboxCopyStatus.textContent = '';
  if (lightboxCopyField) {
    lightboxCopyField.hidden = true;
    lightboxCopyField.value = '';
  }
}
const lightboxNav = document.getElementById('lightbox-gallery-nav');
const lightboxMedia = lightbox?.querySelector('.lightbox-media-container');
const lightboxSwipeHint = document.getElementById('lightbox-swipe-hint');
let previewSwipe = null;
const lightboxPrevBtn = document.getElementById('lightbox-prev-btn');
const lightboxNextBtn = document.getElementById('lightbox-next-btn');
const lightboxCounter = document.getElementById('lightbox-counter');
const lightboxViewLabel = document.getElementById('lightbox-view-label');
const lightboxViewDescription = document.getElementById('lightbox-view-description');
const lightboxImageState = document.getElementById('lightbox-image-state');
const lightboxImageStateTitle = document.getElementById('lightbox-image-state-title');
const lightboxImageStateNote = document.getElementById('lightbox-image-state-note');

let currentGallery = [];
let currentGalleryIndex = 0;
let lastActiveElement = null;
let lightboxRequest = 0;
let lightboxBackground = [];

function suspendLightboxBackground() {
  lightboxBackground = Array.from(document.body.children).filter(el =>
    el !== lightbox && !el.inert && !el.matches('script, style, template')
  );
  lightboxBackground.forEach(el => { el.inert = true; });
}

function restoreLightboxBackground() {
  lightboxBackground.forEach(el => { el.inert = false; });
  lightboxBackground = [];
}

function setLightboxImageState(title, note = '') {
  if (!lightboxImageState || !lightboxImageStateTitle || !lightboxImageStateNote) return;
  lightboxImageState.hidden = !title;
  lightboxImageStateTitle.textContent = title;
  lightboxImageStateNote.textContent = note;
}

function updateLightboxImage(retry = false) {
  if (!currentGallery.length || !lightboxImg) return;
  const currentItem = currentGallery[currentGalleryIndex];
  const request = ++lightboxRequest;
  const source = new URL(currentItem.src, document.baseURI);
  if (retry) source.searchParams.set('preview_retry', String(Date.now()));
  if (lightboxRetry) {
    if (!retry && document.activeElement === lightboxRetry) lightboxNextBtn?.focus();
    lightboxRetry.hidden = !retry;
    if (retry) {
      lightboxRetry.setAttribute('aria-busy', 'true');
      lightboxRetry.setAttribute('aria-disabled', 'true');
    } else {
      lightboxRetry.removeAttribute('aria-busy');
      lightboxRetry.removeAttribute('aria-disabled');
    }
    lightboxRetry.textContent = retry ? 'Retrying preview…' : 'Try loading the preview again';
  }
  lightboxImg.hidden = true;
  if (lightboxOriginal) {
    if (document.activeElement === lightboxOriginal) lightboxNextBtn?.focus();
    lightboxOriginal.hidden = true;
    lightboxOriginal.removeAttribute('href');
  }
  if (lightboxViewDescription) {
    lightboxViewDescription.hidden = true;
    lightboxViewDescription.textContent = '';
  }
  setLightboxImageState('Loading preview…');
  lightboxImg.style.opacity = '0';
  lightboxImg.style.transform = 'scale(0.98)';

  const tempImg = new Image();
  tempImg.onload = () => {
    if (request !== lightboxRequest) return;
    lightboxImg.src = retry ? source.href : currentItem.src;
    lightboxImg.alt = currentItem.alt || (lightboxTitle ? lightboxTitle.textContent : 'Project visual');
    lightboxImg.style.opacity = '1';
    lightboxImg.style.transform = 'scale(1)';
    lightboxImg.hidden = false;
    if (lightboxOriginal) {
      lightboxOriginal.href = retry ? source.href : currentItem.src;
      lightboxOriginal.hidden = false;
    }
    if (lightboxViewDescription && currentItem.description) {
      lightboxViewDescription.textContent = currentItem.description;
      lightboxViewDescription.hidden = false;
    }
    if (lightboxRetry) {
      if (document.activeElement === lightboxRetry) lightboxOriginal?.focus();
      lightboxRetry.hidden = true;
      lightboxRetry.removeAttribute('aria-busy');
      lightboxRetry.removeAttribute('aria-disabled');
    }
    setLightboxImageState('');
  };
  tempImg.onerror = () => {
    if (request !== lightboxRequest) return;
    const canFollowLink = lightboxLink?.style.display !== 'none' && Boolean(lightboxLink?.href);
    const linkAction = canFollowLink && lightboxLinkText?.textContent.trim();
    const nextAction = currentGallery.length > 1 ? 'Use Previous or Next to try another preview.' : '';
    const alternative = linkAction ? `You can still choose “${linkAction}” below.` :
      'You can close this preview and keep browsing.';
    setLightboxImageState('Preview unavailable', [nextAction, alternative].filter(Boolean).join(' '));
    if (lightboxRetry) {
      lightboxRetry.textContent = 'Try loading the preview again';
      lightboxRetry.removeAttribute('aria-busy');
      lightboxRetry.removeAttribute('aria-disabled');
      lightboxRetry.hidden = false;
    }
  };
  tempImg.src = source.href;

  if (lightboxCounter) {
    lightboxCounter.textContent = `${currentGalleryIndex + 1} / ${currentGallery.length}`;
  }
  if (lightboxViewLabel) {
    const position = currentGallery.length > 1 ? `Preview ${currentGalleryIndex + 1} of ${currentGallery.length}: ` : '';
    lightboxViewLabel.textContent = position + (currentItem.label || 'Project preview');
  }
}

function openLightbox(gallery, initialIndex = 0, meta = {}) {
  if (!lightbox) return;
  lastActiveElement = meta.trigger || document.activeElement;
  resetLightboxCopy(meta.caseId);
  currentGallery = gallery;
  currentGalleryIndex = initialIndex;

  if (lightboxTitle) lightboxTitle.textContent = meta.title || '';
  const kicker = meta.kicker || 'PROJECT PREVIEW';
  if (lightboxKicker) lightboxKicker.textContent = kicker;
  if (lightboxFooterKicker) lightboxFooterKicker.textContent = kicker;
  const preferCaseLink = Boolean(meta.preferCaseLink && meta.arabic);
  lightbox.classList.toggle('lightbox-prefers-case', preferCaseLink);
  if (lightboxLink) {
    lightboxLink.classList.toggle('btn-primary', !preferCaseLink);
    lightboxLink.classList.toggle('btn-ghost', preferCaseLink);
    if (meta.link) {
      lightboxLink.href = meta.link;
      lightboxLink.style.display = 'inline-flex';
      if (lightboxLinkText) {
        const host = lightboxLink.hostname;
        lightboxLinkText.textContent = meta.linkLabel || (host === 'github.com' ? 'View on GitHub' :
          (host === 'mostaql.com' ? 'View portfolio entry' : 'Visit project website'));
      }
    } else {
      lightboxLink.style.display = 'none';
    }
  }

  if (lightboxEnquiry) {
    lightboxEnquiry.dataset.caseName = meta.enquiry || '';
    lightboxEnquiry.dataset.caseId = meta.caseId || '';
    lightboxEnquiry.hidden = !meta.enquiry;
  }
  if (lightboxArabic) {
    lightboxArabic.hidden = !meta.arabic;
    if (meta.arabic) lightboxArabic.href = meta.arabic;
    else lightboxArabic.removeAttribute('href');
  }
  if (lightboxNav) lightboxNav.hidden = currentGallery.length <= 1;
  if (lightboxKeys) lightboxKeys.hidden = currentGallery.length <= 1;
  if (lightboxSwipeHint) lightboxSwipeHint.hidden = currentGallery.length <= 1;
  lightboxMedia?.toggleAttribute('data-swipe-preview', currentGallery.length > 1);
  previewSwipe = null;

  updateLightboxImage();

  lightbox.hidden = false;
  lightbox.classList.add('active');
  // A new opening starts with its image, not the previous preview's footer.
  lightbox.querySelector('.lightbox-panel')?.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  lightbox.setAttribute('aria-hidden', 'false');
  document.body.classList.add('lightbox-open');
  if (!lightboxBackground.length) suspendLightboxBackground();

  const closeBtn = lightbox.querySelector('.lightbox-close');
  if (closeBtn) requestAnimationFrame(() => {
    // Don't pull focus back from a control the visitor already reached.
    if (lightbox.classList.contains('active') && !lightbox.contains(document.activeElement)) {
      closeBtn.focus({ preventScroll: true });
    }
  });
}

function closeLightbox() {
  if (!lightbox || !lightbox.classList.contains('active')) return;
  lightboxRequest++;
  previewSwipe = null;
  resetLightboxCopy();
  lightbox.classList.remove('active');
  document.body.classList.remove('lightbox-open');
  restoreLightboxBackground();
  if (lastActiveElement && typeof lastActiveElement.focus === 'function') {
    lastActiveElement.focus({ preventScroll: true });
  }
  lightbox.hidden = true;
  lightbox.setAttribute('aria-hidden', 'true');
}

if (lightbox) {
  lightbox.querySelector('#lightbox-jump-links')?.addEventListener('click', () => {
    const panel = lightbox.querySelector('.lightbox-panel');
    const header = panel?.querySelector('.lightbox-header');
    const controls = panel?.querySelectorAll('.lightbox-actions a[href], .lightbox-actions button') ?? [];
    const target = Array.from(controls).find(control =>
      control.getClientRects().length && !control.disabled && control.getAttribute('aria-disabled') !== 'true'
    );
    if (!panel || !header || !target) return;
    const offset = target.getBoundingClientRect().top - header.getBoundingClientRect().bottom - 12;
    panel.scrollTo({ top: panel.scrollTop + offset, behavior: 'instant' });
    target.focus({ preventScroll: true });
  });
  lightboxArabic?.addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const destination = lightboxArabic.href;
    // Closing hides the link. Navigate explicitly so WebKit doesn't lose
    // the default activation; other click types retain native link behavior.
    event.preventDefault();
    closeLightbox();
    window.location.assign(destination);
  });
  lightboxRetry?.addEventListener('click', () => {
    if (lightboxRetry.getAttribute('aria-disabled') !== 'true') updateLightboxImage(true);
  });
  lightboxCopyExample?.addEventListener('click', async () => {
    if (!lightboxCopyStatus || !lightboxCopyField || !lightboxCopyExample.dataset.caseId) return;
    const version = ++lightboxCopyVersion;
    const url = new URL(location.href);
    url.search = '';
    url.hash = lightboxCopyExample.dataset.caseId;
    try {
      await navigator.clipboard.writeText(url.href);
      if (version !== lightboxCopyVersion) return;
      lightboxCopyStatus.textContent = 'Example link copied.';
      lightboxCopyField.hidden = true;
    } catch {
      if (version !== lightboxCopyVersion) return;
      lightboxCopyStatus.textContent = 'Copy the selected example link manually.';
      lightboxCopyField.value = url.href;
      lightboxCopyField.hidden = false;
      lightboxCopyField.focus();
      lightboxCopyField.select();
    }
  });

  lightbox.querySelectorAll('[data-close="lightbox"]').forEach((el) => {
    el.addEventListener('click', closeLightbox);
  });

  if (lightboxPrevBtn) {
    lightboxPrevBtn.addEventListener('click', () => {
      if (currentGallery.length <= 1) return;
      currentGalleryIndex = (currentGalleryIndex - 1 + currentGallery.length) % currentGallery.length;
      updateLightboxImage();
    });
  }

  if (lightboxNextBtn) {
    lightboxNextBtn.addEventListener('click', () => {
      if (currentGallery.length <= 1) return;
      currentGalleryIndex = (currentGalleryIndex + 1) % currentGallery.length;
      updateLightboxImage();
    });
  }

  // Touch only. The browser keeps vertical scrolling and pinch-to-zoom.
  lightboxMedia?.addEventListener('pointerdown', (event) => {
    if (event.pointerType !== 'touch') return;
    previewSwipe = event.isPrimary && currentGallery.length > 1 && !lightboxImg?.hidden &&
      (window.visualViewport?.scale ?? 1) <= 1.01
      ? { id: event.pointerId, x: event.clientX, y: event.clientY } : null;
  });
  lightboxMedia?.addEventListener('pointercancel', () => { previewSwipe = null; });
  lightboxMedia?.addEventListener('pointerup', (event) => {
    const start = previewSwipe;
    previewSwipe = null;
    if (!start || event.pointerId !== start.id || !lightbox.classList.contains('active')) return;
    const x = event.clientX - start.x;
    const y = event.clientY - start.y;
    if (Math.abs(x) < 50 || Math.abs(x) < Math.abs(y) * 1.5) return;
    (x < 0 ? lightboxNextBtn : lightboxPrevBtn)?.click();
  });

  document.addEventListener('keydown', (e) => {
    if (!lightbox.classList.contains('active')) return;
    if (e.key === 'Escape') closeLightbox();
    if (e.key === 'Tab') {
      const controls = [...lightbox.querySelectorAll('button, a[href], input')].filter((el) => el.getClientRects().length);
      const first = controls[0];
      const last = controls.at(-1);
      if (!first) return;
      if (e.shiftKey && (document.activeElement === first || !lightbox.contains(document.activeElement))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (document.activeElement === last || !lightbox.contains(document.activeElement))) {
        e.preventDefault();
        first.focus();
      }
    }
    // Arrow keys stay with the share field while the visitor selects the URL.
    if (e.target === lightboxCopyField || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowLeft') {
      if (lightboxPrevBtn && currentGallery.length > 1) { e.preventDefault(); lightboxPrevBtn.click(); }
    }
    if (e.key === 'ArrowRight') {
      if (lightboxNextBtn && currentGallery.length > 1) { e.preventDefault(); lightboxNextBtn.click(); }
    }
  });

  // Keep card text and its destination usable if a thumbnail cannot load.
  document.querySelectorAll('.project-card .project-card-img img').forEach(img => {
    const frame = img.closest('.project-card-img');
    const card = img.closest('.project-card');
    const title = card?.querySelector('.project-title')?.textContent.trim() || 'Project';
    function showThumbnailFallback() {
      // Try the saved original once before declaring a small preview unavailable.
      if (img.hasAttribute('data-responsive-preview') && img.hasAttribute('srcset') && img.currentSrc !== img.src) {
        img.removeAttribute('srcset');
        img.removeAttribute('sizes');
        return;
      }
      if (frame.classList.contains('preview-unavailable')) return;
      const focusWasOnPreview = document.activeElement === frame;
      frame.classList.add('preview-unavailable');
      frame.removeAttribute('aria-haspopup');
      let actionLabel = 'Open project link';
      if (frame.hasAttribute('data-local-preview')) {
        frame.removeAttribute('href');
        frame.removeAttribute('aria-label');
      } else if (frame.matches('a[href]')) {
        // Match the existing destination; another link on the card may be a repository or demo.
        const matchingAction = [...card.querySelectorAll('.project-link[href]')]
          .find(link => link.href === frame.href);
        if (matchingAction) {
          const label = matchingAction.cloneNode(true);
          label.querySelectorAll('[aria-hidden="true"], .project-link-arrow').forEach(el => el.remove());
          actionLabel = label.getAttribute('aria-label')?.trim() ||
            label.textContent.replace(/\s+/g, ' ').trim() || actionLabel;
        }
        frame.setAttribute('aria-label', title + ': ' + actionLabel);
      }
      const fallback = document.createElement('span');
      fallback.className = 'card-image-fallback';
      const name = document.createElement('strong');
      name.textContent = title;
      const note = document.createElement('span');
      note.textContent = 'Preview image unavailable';
      const next = document.createElement('span');
      next.className = 'card-image-fallback-next';
      fallback.append(name, note, next);
      if (frame.matches('a[href]')) {
        next.textContent = actionLabel;
        if (card.id) {
          note.id = `${card.id}-preview-unavailable`;
          const descriptions = (frame.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
          descriptions.push(note.id);
          if (frame.target === '_blank') {
            const destination = document.createElement('span');
            destination.id = `${card.id}-fallback-new-tab`;
            destination.className = 'card-image-fallback-destination';
            destination.textContent = 'Opens in a new tab';
            fallback.append(destination);
            descriptions.push(destination.id);
          }
          frame.setAttribute('aria-describedby', descriptions.join(' '));
        }
      } else {
        next.textContent = 'Read the project details below';
      }
      frame.append(fallback);
      if (focusWasOnPreview && !frame.matches('a[href]')) {
        // A missing local illustration has no remaining link. Let keyboard
        // readers continue at the project title rather than losing their place.
        const heading = card.querySelector('.project-title');
        if (heading) {
          heading.setAttribute('tabindex', '-1');
          heading.focus();
        }
      }
    }
    img.addEventListener('error', showThumbnailFallback);
    if (img.complete && img.getAttribute('src') && img.naturalWidth === 0) showThumbnailFallback();
  });

  // Attach Lightbox triggers to all project card visual containers
  document.querySelectorAll('.project-card').forEach((card) => {
    const cardImgAnchor = card.querySelector('.project-card-img');
    if (!cardImgAnchor || cardImgAnchor.classList.contains('preview-unavailable')) return;
    cardImgAnchor.setAttribute('aria-haspopup', 'dialog');
    if (card.closest('.additional-projects-grid')) {
      const title = card.querySelector('.project-title')?.textContent.trim();
      if (title) cardImgAnchor.setAttribute('aria-label', 'Enlarge preview of ' + title);
      const badge = document.createElement('span');
      badge.className = 'lightbox-trigger-badge additional-preview-badge';
      badge.setAttribute('aria-hidden', 'true');
      badge.textContent = 'Enlarge preview';
      cardImgAnchor.append(badge);
    }

    cardImgAnchor.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      if (cardImgAnchor.classList.contains('preview-unavailable')) return;
      e.preventDefault();
      e.stopPropagation();

      const imgEl = cardImgAnchor.querySelector('img');
      const titleEl = card.querySelector('.project-title');
      const kickerEl = card.querySelector('.project-kicker') || card.querySelector('.project-kicker-row');
      const primaryLink = card.querySelector('.project-link[href]:not([href^="#"])');

      let customImages = [];
      if (cardImgAnchor.dataset.images) {
        customImages = cardImgAnchor.dataset.images.split(',').map((s) => s.trim());
      } else if (imgEl && imgEl.src) {
        customImages = [imgEl.src];
      }

      const labels = cardImgAnchor.dataset.imageLabels?.split('|') || [];
      const descriptions = cardImgAnchor.dataset.imageDescriptions?.split('|') || [];
      const mediaType = card.querySelector('.project-media-type')?.textContent.trim();
      const gallery = customImages.map((src, i) => ({
        src,
        alt: labels[i] ? `${titleEl?.textContent.trim() || 'Project'}: ${labels[i]}` :
          (imgEl?.alt && i === 0 ? imgEl.alt : `${titleEl?.textContent.trim() || 'Project'} preview ${i + 1}`),
        label: labels[i] || mediaType,
        description: descriptions[i]?.trim(),
      }));

      openLightbox(gallery, 0, {
        trigger: cardImgAnchor,
        title: cardImgAnchor.dataset.title || (titleEl ? titleEl.textContent.trim() : ''),
        kicker: cardImgAnchor.dataset.kicker || (kickerEl ? kickerEl.textContent.trim() : 'CASE STUDY PREVIEW'),
        link: cardImgAnchor.dataset.link || (primaryLink ? primaryLink.href : ''),
        linkLabel: cardImgAnchor.dataset.linkLabel,
        preferCaseLink: cardImgAnchor.dataset.preferCaseLink === 'true',
        enquiry: card.id ? titleEl?.textContent.trim() : '',
        arabic: card.querySelector('a[hreflang="ar"][href^="ar.html#example-"]')?.getAttribute('href'),
        caseId: card.id,
      });
    });
  });
}

// ---------------------------------------------------------------------------
// 5. Desktop 3D Tilt Micro-Interaction for Featured Case Studies
// ---------------------------------------------------------------------------
const tiltPreference = window.matchMedia('(prefers-reduced-motion: no-preference) and (pointer: fine) and (min-width: 768px)');
const tiltFrames = [];
document.querySelectorAll('[data-tilt="true"]').forEach((card) => {
  const frame = card.querySelector('.project-card-img');
  if (!frame) return;
  tiltFrames.push(frame);

  card.addEventListener('mousemove', (event) => {
    if (!tiltPreference.matches) return;
    const rect = card.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const ratio = (offset, span) => Math.max(-1, Math.min(1, (offset / span - .5) * 2));
    const rotX = -ratio(event.clientY - rect.top, rect.height) * 3;
    const rotY = ratio(event.clientX - rect.left, rect.width) * 3;
    frame.style.transform = `perspective(1000px) rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg) scale3d(1.01, 1.01, 1.01)`;
  });
  card.addEventListener('mouseleave', () => frame.style.removeProperty('transform'));
});
tiltPreference.addEventListener('change', ({ matches }) => {
  if (!matches) tiltFrames.forEach(frame => frame.style.removeProperty('transform'));
});

// ---------------------------------------------------------------------------
// 6. Project Filter Controls & Expand/Collapse Pagination
// ---------------------------------------------------------------------------
const filterBar = document.querySelector('.filter-bar');
const filterButtons = document.querySelectorAll('.filter-btn');
const filterIndicator = document.querySelector('.filter-indicator');
const additionalGrid = document.getElementById('additional-projects-grid') || document.querySelector('.additional-projects-grid');
const additionalCards = additionalGrid ? Array.from(additionalGrid.querySelectorAll('.project-card')) : [];
const featuredCards = Array.from(document.querySelectorAll('.featured-project'));
const toggleProjectsBtn = document.getElementById('projects-toggle-btn');

let isProjectsExpanded = false;
let activeCategory = 'all';
let projectSearchTerms = [];
let exactProjectTitles = new Set();
const searchField = document.getElementById('project-search');
const searchClear = document.getElementById('project-search-clear');
const searchUI = document.getElementById('project-search-ui');
const projectNoResults = document.getElementById('project-no-results');
const projectRecoveryHeading = projectNoResults?.querySelector('h3');
const projectRecoveryPrompt = document.getElementById('project-recovery-prompt');
const projectRecoveryArabic = document.getElementById('project-recovery-ar');
const projectRecoveryArabicActions = document.getElementById('project-recovery-ar-actions');
const projectRecoveryAllCategories = document.getElementById('project-recovery-all-categories');
const moreExamplesHead = document.querySelector('.additional-projects-head');
const galleryBrowseCopy = moreExamplesHead?.querySelectorAll('[data-gallery-browse-copy]');
const galleryQueryCopy = moreExamplesHead?.querySelectorAll('[data-gallery-query-copy]');
const featuredGrid = document.querySelector('.featured-projects');
const galleryPrintPanel = document.getElementById('gallery-print-summary');
const galleryExpandArea = document.querySelector('.projects-expand-wrapper');
const projectShareBtn = document.getElementById('project-share-btn');
const projectShareScope = document.getElementById('project-share-scope');
const projectShareCategory = document.getElementById('project-share-category');
const projectShareCategoryNote = document.getElementById('project-share-category-note');
const projectResetBtn = document.getElementById('project-reset-btn');
const projectResultsToggle = document.getElementById('project-results-toggle');
const projectResultJump = document.getElementById('project-result-jump');
const projectResultName = document.getElementById('project-result-name');
const projectResultArabic = document.getElementById('project-result-arabic');
const projectShareStatus = document.getElementById('project-share-status');
const projectShareFallback = document.getElementById('project-share-fallback');
const projectShareUrl = document.getElementById('project-share-url');
const projectShareUrlLabel = document.getElementById('project-share-url-label');
let projectShareVersion = 0;
const projectCategorySlugs = new Map([
  ['backend', 'business'], ['frontend', 'web-design'], ['ai', 'ai-automation']
]);
const sharedParams = new URLSearchParams(window.location.search);
const sharedCategory = [...projectCategorySlugs].find(([, slug]) => slug === sharedParams.get('work'))?.[0];
const sharedQuery = (sharedParams.get('find') || '').slice(0, 120);

function applyProjectCategory(btn) {
  filterButtons.forEach(b => {
    b.classList.toggle('active', b === btn);
    b.setAttribute('aria-pressed', String(b === btn));
  });
  activeCategory = btn.dataset.filter || 'all';
  updateFilterIndicator(btn);
}

// Match common Arabic spelling and diacritic variants without changing what visitors typed.
function normalizeProjectSearch(text) {
  return text.normalize('NFKC').toLowerCase()
    .replace(/[\u0640\u064B-\u065F\u0670]/g, '')
    .replace(/[أإآٱ]/g, 'ا')
    .replace(/ى/g, 'ي')
    // Pasted phrases can carry direction marks and punctuation that are not search terms.
    .replace(/[\u061C\u200C-\u200F\u202A-\u202E\u2066-\u2069]/g, '')
    // Keep ASCII hyphens in existing terms like to-do and Doc-sorter.
    .replace(/\p{P}/gu, mark => mark === '-' ? mark : ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function applyProjectQuery() {
  const query = searchField.value;
  const normalized = normalizeProjectSearch(query);
  projectSearchTerms = normalized.split(' ').filter(Boolean);
  exactProjectTitles = normalized ? (projectTitlesByName.get(normalized) || new Set()) : new Set();
  searchClear.disabled = !query;
}

function currentProjectShareUrl(includeSearch) {
  const url = new URL(window.location.href);
  url.search = '';
  url.hash = 'projects';
  if (projectCategorySlugs.has(activeCategory)) url.searchParams.set('work', projectCategorySlugs.get(activeCategory));
  const query = (searchField?.value || '').trim().slice(0, 120);
  if (includeSearch && query && projectSearchTerms.length) url.searchParams.set('find', query);
  return url.href;
}

if (projectShareBtn && projectShareStatus && projectShareFallback && projectShareUrl) {
  projectShareStatus.hidden = false;
  const copyProjectLink = async (includeSearch) => {
    const version = ++projectShareVersion;
    const startingFocus = document.activeElement;
    const url = currentProjectShareUrl(includeSearch);
    const hasSearchText = new URL(url).searchParams.has('find');
    try {
      await navigator.clipboard.writeText(url);
      if (version !== projectShareVersion) return;
      projectShareFallback.hidden = true;
      projectShareStatus.textContent = hasSearchText ? 'Results link copied.' : 'Category link copied without search text.';
    } catch {
      if (version !== projectShareVersion) return;
      projectShareStatus.textContent = hasSearchText
        ? 'Copy the results link below.'
        : 'Copy the category link below. It leaves out search text.';
      if (projectShareUrlLabel) {
        projectShareUrlLabel.textContent = hasSearchText ? 'Results link to copy' : 'Category-only link to copy';
      }
      projectShareUrl.value = url;
      projectShareFallback.hidden = false;
      if (document.activeElement === startingFocus) {
        projectShareUrl.focus();
        projectShareUrl.select();
      }
    }
  };
  projectShareBtn.addEventListener('click', () => copyProjectLink(true));
  projectShareCategory?.addEventListener('click', () => copyProjectLink(false));
}

// Exact names take precedence over words that happen to appear in a description.
const projectTitlesByName = new Map();
for (const card of [...featuredCards, ...additionalCards]) {
  const name = normalizeProjectSearch(card.querySelector('.project-title')?.textContent || '');
  if (!name) continue;
  if (!projectTitlesByName.has(name)) projectTitlesByName.set(name, new Set());
  projectTitlesByName.get(name).add(card);
}

// Index what a project does, not repeated buttons and preview labels.
const projectSearchText = new Map([...featuredCards, ...additionalCards].map(card => {
  const info = card.querySelectorAll([
    '.project-title', '.project-kicker', '.project-badge-pill', '.project-outcome',
    '.project-desc', '.project-facts', '.case-role h4', '.case-role h4 + p',
    '.case-access-note',
  ].join(','));
  const terms = [...info].map(part => part.textContent.trim());
  terms.push(card.dataset.searchAliases || '');
  return [card, normalizeProjectSearch(terms.join(' '))];
}));

function projectMatchesQuery(card) {
  if (exactProjectTitles.size) return exactProjectTitles.has(card);
  return projectSearchTerms.every(word => (projectSearchText.get(card) || '').includes(word));
}

function projectMatches(card) {
  return (activeCategory === 'all' || card.dataset.category === activeCategory) && projectMatchesQuery(card);
}

const INITIAL_VISIBLE_COUNT = 6;

function updateFilterIndicator(btn) {
  if (!btn || !filterIndicator) return;
  filterIndicator.style.transform = `translateX(${btn.offsetLeft}px)`;
  filterIndicator.style.width = `${btn.offsetWidth}px`;
}

function updateVisibleProjectCount() {
  const status = document.getElementById('project-count');
  if (!status) return;
  const cards = [...featuredCards, ...additionalCards];
  const matches = cards.filter(projectMatches);
  const visible = matches.filter(card => card.style.display !== 'none').length;
  const hasSearch = projectSearchTerms.length > 0;
  const arabicQuery = hasSearch && projectSearchTerms.some(term => /[\u0621-\u064A]/.test(term));
  const singleSearchMatch = hasSearch && matches.length === 1 && visible === 1;
  const noun = matches.length === 1 ? 'project' : 'projects';
  const otherMatches = !matches.length && activeCategory !== 'all' && hasSearch
    ? cards.filter(projectMatchesQuery).length : 0;
  status.toggleAttribute('data-single-match', singleSearchMatch);
  status.textContent = singleSearchMatch ? '1 matching project'
    : matches.length ? `Showing ${visible} of ${matches.length} ${noun}`
    : otherMatches ? `No matches in this category; ${otherMatches} across all categories.` : 'No matching projects';
  if (projectNoResults) projectNoResults.hidden = matches.length !== 0;
  if (projectRecoveryHeading) projectRecoveryHeading.textContent = otherMatches
    ? 'No matches in this category.' : 'No projects match this search.';
  if (projectRecoveryAllCategories) projectRecoveryAllCategories.hidden = !otherMatches;
  if (projectRecoveryPrompt) projectRecoveryPrompt.textContent = otherMatches
    ? 'Search all categories to see the matching projects without changing what you typed.'
    : 'Start over or try one of these examples.';
  const showArabicRecovery = !matches.length && arabicQuery;
  if (projectRecoveryArabicActions) projectRecoveryArabicActions.hidden = !showArabicRecovery || !!otherMatches;
  if (projectRecoveryArabic) {
    projectRecoveryArabic.hidden = !showArabicRecovery;
    projectRecoveryArabic.textContent = !showArabicRecovery ? '' : otherMatches
      ? 'ما في نتائج بهالتصنيف. جرّب البحث بكل التصنيفات بدون ما تغيّر الكلمات.'
      : 'ما لقينا عمل مطابق. جرّب مثال قريب من شغلك أو افتح دليل الأمثلة بالعربي.';
  }
  const hasCategory = activeCategory !== 'all';
  if (projectResultJump) {
    const singleTitle = hasSearch && matches.length === 1
      ? matches[0].querySelector('.project-title')?.textContent?.trim() || '' : '';
    projectResultJump.hidden = !singleTitle;
    if (projectResultName) projectResultName.textContent = singleTitle;
  }
  if (projectResultArabic) {
    // A project name typed in English can still be read in Arabic.
    const arabicPath = hasSearch && matches.length === 1
      ? matches[0].querySelector('a.case-arabic-link[hreflang="ar"]')?.getAttribute('href') || '' : '';
    // Use only the card's existing local case route, never the search phrase.
    const hasArabicExample = /^ar\.html#example-[a-z0-9-]+$/i.test(arabicPath);
    projectResultArabic.hidden = !hasArabicExample;
    if (hasArabicExample) projectResultArabic.setAttribute('href', arabicPath);
    else projectResultArabic.removeAttribute('href');
  }
  const canShare = matches.length > 0 && (hasCategory || hasSearch);
  if (projectShareBtn) {
    projectShareBtn.hidden = !canShare;
    const copyLabel = !hasSearch && hasCategory ? 'Copy category link' : 'Copy results link';
    if (projectShareBtn.textContent !== copyLabel) projectShareBtn.textContent = copyLabel;
  }
  const shareCategoryOnly = canShare && hasCategory && hasSearch;
  if (projectShareCategory) projectShareCategory.hidden = !shareCategoryOnly;
  if (projectShareCategoryNote) projectShareCategoryNote.hidden = !shareCategoryOnly;
  if (projectShareScope) {
    projectShareScope.hidden = !canShare;
    projectShareScope.textContent = !canShare ? '' : hasSearch
      ? (hasCategory ? 'Copying the results link includes your search text and selected category.' : 'Copying the results link includes your search text.')
      : 'This link opens the selected category without search text.';
  }
  if (projectResetBtn) projectResetBtn.hidden = activeCategory === 'all' || !projectSearchTerms.length;
  // A clipboard permission prompt may settle after the visitor changes the results.
  // Ignore responses for old results or older copy attempts.
  projectShareVersion++;
  if (projectShareStatus) projectShareStatus.textContent = '';
  if (projectShareFallback) projectShareFallback.hidden = true;
  if (projectShareUrl) projectShareUrl.value = '';
}

function renderProjectsState() {
  // 1. Featured projects filter (always visible, filtered by category)
  featuredCards.forEach((card) => {
    const matches = projectMatches(card);
    card.style.display = matches ? '' : 'none';
  });

  const hasFeaturedMatches = featuredCards.some(projectMatches);
  if (featuredGrid) featuredGrid.hidden = !hasFeaturedMatches;

  // 2. Additional projects grid: filter + limit to 6 if collapsed
  if (!additionalCards.length) {
    updateVisibleProjectCount();
    return;
  }

  const matchingAdditional = additionalCards.filter(projectMatches);
  if (moreExamplesHead) moreExamplesHead.hidden = matchingAdditional.length === 0;
  const showQueryCopy = projectSearchTerms.length > 0;
  galleryBrowseCopy?.forEach(node => { node.hidden = showQueryCopy; });
  galleryQueryCopy?.forEach(node => { node.hidden = !showQueryCopy; });
  // The print summary is always the same four examples. Keep it available,
  // but let filtered results come first in both reading and keyboard order.
  const beforePrintPanel = showQueryCopy ? galleryExpandArea : featuredGrid;
  if (galleryPrintPanel && beforePrintPanel && beforePrintPanel.nextElementSibling !== galleryPrintPanel) {
    beforePrintPanel.after(galleryPrintPanel);
  }
  if (additionalGrid) {
    additionalGrid.hidden = matchingAdditional.length === 0;
    additionalGrid.classList.toggle('is-single-result', !hasFeaturedMatches && matchingAdditional.length === 1);
  }

  additionalCards.forEach((card) => {
    const matches = projectMatches(card);
    if (!matches) {
      card.style.display = 'none';
      card.classList.remove('is-collapsed');
    }
  });

  matchingAdditional.forEach((card, idx) => {
    if (!isProjectsExpanded && idx >= INITIAL_VISIBLE_COUNT) {
      card.classList.add('is-collapsed');
      card.style.display = 'none';
    } else {
      card.classList.remove('is-collapsed');
      card.style.display = '';
    }
  });

  // Both controls reflect the same open state and the currently selected filters.
  const remainingCount = matchingAdditional.length - INITIAL_VISIBLE_COUNT;
  if (projectResultsToggle) {
    projectResultsToggle.hidden = remainingCount <= 0;
    projectResultsToggle.setAttribute('aria-expanded', String(remainingCount > 0 && isProjectsExpanded));
    projectResultsToggle.textContent = isProjectsExpanded ? 'Show fewer results' : 'Show all results';
  }
  if (toggleProjectsBtn) {
    if (remainingCount <= 0) {
      toggleProjectsBtn.setAttribute('aria-expanded', 'false');
      toggleProjectsBtn.style.display = 'none';
    } else {
      toggleProjectsBtn.style.display = 'inline-flex';
      const textSpan = toggleProjectsBtn.querySelector('.toggle-btn-text');
      if (isProjectsExpanded) {
        toggleProjectsBtn.setAttribute('aria-expanded', 'true');
        if (textSpan) textSpan.textContent = 'Show fewer projects';
      } else {
        toggleProjectsBtn.setAttribute('aria-expanded', 'false');
        if (textSpan) {
          textSpan.textContent = `Show ${remainingCount} more projects`;
        }
      }
    }
  }
  updateVisibleProjectCount();
}

function revealProjectHeading(heading, container = heading) {
  if (!heading) return;
  heading.tabIndex = -1;
  heading.focus({ preventScroll: true });
  container.scrollIntoView({ behavior: reducedMotion.matches ? 'instant' : 'smooth', block: 'start' });
}

function revealSearchMatch(target, from) {
  const heading = target?.querySelector('.project-title');
  if (!heading) return;
  // A card can be taller than the screen. Align its title, not its image,
  // and correct a late browser scroll only while the title remains focused.
  heading.tabIndex = -1;
  heading.focus({ preventScroll: true });
  heading.scrollIntoView({ behavior: 'instant', block: 'center' });
  keepFocusedJumpVisible(heading, heading, location.hash, { trackLateScroll: true, from });
}

projectResultJump?.addEventListener('click', () => {
  if (projectResultJump.hidden) return;
  const target = [...featuredCards, ...additionalCards].find(card => card.style.display !== 'none');
  revealSearchMatch(target, projectResultJump);
});

projectResultsToggle?.addEventListener('click', () => {
  isProjectsExpanded = !isProjectsExpanded;
  renderProjectsState();
});

if (toggleProjectsBtn) {
  toggleProjectsBtn.addEventListener('click', () => {
    const nextCard = isProjectsExpanded ? null : additionalCards.find(card => card.classList.contains('is-collapsed'));
    isProjectsExpanded = !isProjectsExpanded;
    renderProjectsState();

    if (nextCard) {
      revealProjectHeading(nextCard.querySelector('.project-title'), nextCard);
    } else if (!isProjectsExpanded) {
      revealProjectHeading(moreExamplesHead?.querySelector('h3'), moreExamplesHead);
    }
  });
}

const exampleShortcuts = document.querySelector('.case-index-panel');
if (exampleShortcuts) {
  const compactShortcuts = window.matchMedia('(max-width: 600px)');
  const adaptShortcuts = () => {
    const active = document.activeElement;
    // Preserve a focused index control even when it sits outside the list.
    const focusInside = active !== exampleShortcuts.querySelector(':scope > summary') && exampleShortcuts.contains(active);
    exampleShortcuts.open = !compactShortcuts.matches || focusInside ||
      location.hash === '#project-shortcuts';
  };
  const openShortcutDestination = () => {
    if (location.hash === '#project-shortcuts') exampleShortcuts.open = true;
  };
  adaptShortcuts();
  compactShortcuts.addEventListener('change', adaptShortcuts);
  window.addEventListener('hashchange', openShortcutDestination);
  exampleShortcuts.addEventListener('focusin', event => {
    const link = event.target.closest('.case-index a');
    const dock = document.getElementById('mobile-dock');
    if (!link || !dock || !compactShortcuts.matches || !link.matches(':focus-visible')) return;
    requestAnimationFrame(() => {
      if (document.activeElement !== link || !dock.getClientRects().length) return;
      const dockTop = dock.getBoundingClientRect().top;
      const clearance = Math.ceil(link.getBoundingClientRect().bottom - dockTop + 8);
      if (clearance > 0) window.scrollBy({ top: clearance, behavior: 'instant' });
    });
  });
  document.querySelectorAll('.case-choose-again').forEach(link => {
    // Keep the native fragment and history behavior; reopen even when the
    // current fragment already matches and no hashchange will fire.
    link.addEventListener('click', event => {
      if (!event.metaKey && !event.ctrlKey && !event.altKey && !event.shiftKey && event.button === 0) {
        exampleShortcuts.open = true;
      }
    });
  });
}

// A scheduled case jump must not take focus back from a visitor who moved on.
function canFinishCaseFocus(target, previousFocus) {
  const current = document.activeElement;
  return current === target || current === document.body ||
    (current === previousFocus && !target.contains(current));
}

// A scripted history change does not reliably apply the native :target style.
let paintedTeamTarget = null;
let nextTeamReturn = null;
window.addEventListener('hashchange', event => {
  const pending = nextTeamReturn;
  if (!pending || event.newURL === pending.destination) return;
  nextTeamReturn = null;
  if (event.oldURL === pending.destination && event.newURL === pending.from) restoreTeamOrigin(pending.hash);
});
function holdTeamTargetPaint(target) {
  paintedTeamTarget?.classList.remove('is-team-jump-target');
  paintedTeamTarget = target?.closest('.additional-projects-grid') ? target : null;
  paintedTeamTarget?.classList.add('is-team-jump-target');
}
function clearOldTeamTargetPaint() {
  if (paintedTeamTarget && location.hash !== '#' + paintedTeamTarget.id) holdTeamTargetPaint(null);
}
window.addEventListener('hashchange', clearOldTeamTargetPaint);
window.addEventListener('popstate', clearOldTeamTargetPaint);

// Restore the heading when revisiting an explicit commerce comparison jump,
// rather than a stale pixel offset saved while the source link was focused.
const commerceCaseHashes = new Set(['#case-phone-sales', '#case-souqi-marketplace']);
window.addEventListener('popstate', event => {
  const hash = event.state?.portfolioCommerceCase;
  if (hash !== location.hash || !commerceCaseHashes.has(hash)) return;
  const target = document.getElementById(hash.slice(1));
  const heading = target?.querySelector('.project-title');
  if (!heading?.getClientRects().length) return;
  keepFocusedJumpVisible(target, heading, hash, {
    trackLateScroll: true, settleCommerce: true, from: document.activeElement
  });
});

// A direct example link must still work after a visitor selects a filter.
document.querySelectorAll('.service-proof-link, [data-case-jump]').forEach((link) => {
  link.addEventListener('click', (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || event.button > 0) return;
    const target = document.getElementById(link.hash.slice(1));
    const previousFocus = document.activeElement;
    const destinationCard = target?.closest('.project-card') ?? target;
    if (destinationCard?.style.display === 'none') {
      if (searchField && searchField.value) {
        searchField.value = '';
        searchField.dispatchEvent(new Event('input'));
      }
      if (destinationCard.style.display === 'none') {
        filterBar?.querySelector('[data-filter="all"]')?.click();
      }
    }
    // A direct demo action can be inside a card below the initial Show more cutoff.
    const projectTitleJump = link.hasAttribute('data-project-title-jump') && destinationCard === target;
    if ((target?.hasAttribute('data-gallery-deep-link') || projectTitleJump) &&
        destinationCard?.classList.contains('is-collapsed')) {
      isProjectsExpanded = true;
      renderProjectsState();
    }
    // Align immediately for paired examples and disclosure headings. In
    // WebKit a native fragment can leave the heading offscreen at large text.
    const summaryJump = link.hasAttribute('data-summary-jump');
    const stableHeadingJump = link.hasAttribute('data-stable-heading-jump');
    const quickAnswerReturn = link.classList.contains('quick-answers-return');
    const immediateJump = link.hasAttribute('data-paired-example') || summaryJump || stableHeadingJump;
    if (immediateJump && target?.getClientRects().length) {
      event.preventDefault();
      const commerceJump = link.hasAttribute('data-marketplace-jump') && commerceCaseHashes.has(link.hash);
      if (location.hash !== link.hash) {
        nextTeamReturn = null;
        const state = { ...history.state };
        if (commerceJump && commerceCaseHashes.has(location.hash)) {
          history.replaceState({ ...state, portfolioCommerceCase: location.hash }, '');
        }
        if (commerceJump) state.portfolioCommerceCase = link.hash;
        else delete state.portfolioCommerceCase;
        history.pushState(state, '', link.hash);
      }
      clearOldTeamTargetPaint();
      target.focus({ preventScroll: true });
      const exampleTitle = commerceJump || projectTitleJump ? target.querySelector('.project-title') : null;
      // A gallery reflow can race with WebKit's scroll. Anchor explicit
      // project-title shortcuts on the heading rather than the full card.
      if (exampleTitle) {
        exampleTitle.scrollIntoView({ behavior: 'instant', block: 'center' });
      } else {
        target.scrollIntoView({ behavior: 'instant', block: 'start' });
      }
      const websiteChoice = link.hasAttribute('data-website-choice-jump');
      const documentChoice = link.hasAttribute('data-document-example-jump');
      if (summaryJump || stableHeadingJump || websiteChoice || commerceJump || documentChoice || projectTitleJump) {
        keepFocusedJumpVisible(
          target, summaryJump || stableHeadingJump ? target : (exampleTitle || target.querySelector('.project-title')), link.hash,
          { trackLateScroll: websiteChoice || stableHeadingJump || commerceJump || documentChoice || projectTitleJump, settleCommerce: commerceJump || quickAnswerReturn, from: link }
        );
      }
      return;
    }
    // Clearing the category/query can still leave a later gallery card
    // behind Show more. Open the gallery before choosing the team route,
    // otherwise the native fallback never records the source to return to.
    const teamShortcut = link.hasAttribute('data-team-example');
    if (teamShortcut && target?.classList.contains('is-collapsed')) {
      isProjectsExpanded = true;
      renderProjectsState();
    }
    // Avoid competing with the browser's stale native fragment jump.
    if (teamShortcut && target?.getClientRects().length) {
      event.preventDefault();
      holdTeamTargetPaint(target);
      if (location.hash !== link.hash) {
        // The old scroll coordinate won't point to the same link after filters
        // expand the cards above it. Store the link in this history entry.
        const from = location.href;
        const state = { ...history.state };
        history.replaceState({ ...state, portfolioTeamReturn: link.hash }, '', from);
        delete state.portfolioTeamReturn;
        history.pushState(state, '', link.hash);
        // WebKit can return a null state for a native fragment history entry.
        // Keep only this exact next return in memory; it is not persisted.
        nextTeamReturn = { from, destination: location.href, hash: link.hash };
      }
      const adjustment = new AbortController();
      const stop = () => adjustment.abort();
      for (const event of ['wheel', 'touchstart', 'pointerdown', 'keydown', 'hashchange', 'popstate']) {
        window.addEventListener(event, stop, { signal: adjustment.signal, passive: true });
      }
      function keepTitleClear() {
        if (adjustment.signal.aborted || location.hash !== link.hash ||
            document.activeElement !== target) return;
        const bounds = target.querySelector('.project-title')?.getBoundingClientRect();
        if (!bounds?.height) return;
        const header = nav?.getBoundingClientRect().bottom ?? 0;
        const dock = document.getElementById('mobile-dock')?.getBoundingClientRect();
        const bottom = dock?.height ? dock.top : innerHeight;
        if (bounds.top < header + 12 || bounds.bottom > bottom - 12) {
          window.scrollTo({
            top: window.scrollY + bounds.top - (header + 24),
            behavior: 'instant'
          });
        }
      }
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (adjustment.signal.aborted || location.hash !== link.hash ||
            !canFinishCaseFocus(target, previousFocus)) return stop();
        target.focus({ preventScroll: true });
        target.scrollIntoView({ behavior: 'instant', block: 'start' });
        keepTitleClear();
        // Lazy card layout above the target can move it after the first paint.
        // Never change focus or chase it after the visitor begins interacting.
        for (const delay of [80, 220, 420]) setTimeout(keepTitleClear, delay);
        setTimeout(stop, 500);
      }));
      return;
    }
    // A native hash jump can use stale grid positions just after a filter clears.
    // Keep native history but align the visible card again after layout settles.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (!target?.getClientRects().length || window.location.hash !== link.hash ||
          !canFinishCaseFocus(target, previousFocus)) return;
      target.focus({ preventScroll: true });
      target.scrollIntoView({ behavior: 'instant', block: 'start' });
      const title = target.querySelector('.project-title');
      const box = title?.getBoundingClientRect();
      if (box && (box.bottom > window.innerHeight || box.top < 0)) {
        title.scrollIntoView({ behavior: 'instant', block: 'center' });
      }
    }));
  });
});

// Return to the source control instead of a stale pixel offset after a team jump.
window.addEventListener('popstate', event => {
  const pending = nextTeamReturn;
  nextTeamReturn = null;
  restoreTeamOrigin(event.state?.portfolioTeamReturn
    ?? (pending?.from === location.href ? pending.hash : null));
});

function restoreTeamOrigin(hash) {
  const origin = [...document.querySelectorAll('.service-proof-link[data-team-example]')]
    .find(link => hash && link.hash === hash);
  if (!origin) return;
  const entry = location.href;
  const departure = document.getElementById(origin.hash.slice(1));
  const nativeAnchor = origin.closest('section');
  const adjustment = new AbortController();
  const stop = () => adjustment.abort();
  for (const name of ['wheel', 'touchstart', 'pointerdown', 'keydown']) {
    window.addEventListener(name, stop, { signal: adjustment.signal, passive: true });
  }
  window.addEventListener('popstate', () => {
    if (location.href !== entry) stop();
  }, { signal: adjustment.signal });
  function restoreOrigin() {
    if (adjustment.signal.aborted || location.href !== entry || !origin.getClientRects().length) return;
    const current = document.activeElement;
    // Some browsers apply fragment focus after popstate. Accept only the
    // old destination, the returned section itself, or no particular control.
    if (![origin, departure, nativeAnchor, document.body, document.documentElement].includes(current)) return stop();
    origin.focus({ preventScroll: true });
    origin.scrollIntoView({ behavior: 'instant', block: 'center' });
  }
  requestAnimationFrame(() => requestAnimationFrame(restoreOrigin));
  for (const delay of [80, 220]) setTimeout(restoreOrigin, delay);
  setTimeout(stop, 300);
}

if (filterBar && filterButtons.length) {
  const initialActive = [...filterButtons].find(btn => btn.dataset.filter === sharedCategory)
    || filterBar.querySelector('.filter-btn.active') || filterButtons[0];
  applyProjectCategory(initialActive);
  requestAnimationFrame(() => updateFilterIndicator(initialActive));

  window.addEventListener('resize', () => {
    const currentActive = filterBar.querySelector('.filter-btn.active');
    if (currentActive) updateFilterIndicator(currentActive);
  }, { passive: true });

  filterButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.classList.contains('active')) return;

      applyProjectCategory(btn);
      renderProjectsState();
    });
  });
}

if (searchField && searchUI && searchClear) {
  searchUI.hidden = false;
  searchField.value = sharedQuery;
  applyProjectQuery();
  const searchPrivacy = document.getElementById('project-search-privacy');
  const revealSearchPrivacy = () => {
    if (searchPrivacy) searchPrivacy.hidden = false;
  };
  // Once shown, keep the hint in place while the visitor moves to the
  // category buttons; collapsing on blur can move the button mid-click.
  searchField.addEventListener('focus', revealSearchPrivacy, { once: true });
  if (document.activeElement === searchField) revealSearchPrivacy();
  document.querySelector('.gallery-search-route[href="#project-search"]')?.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.currentTarget;
    event.preventDefault();
    // Keep the query and Back history, without the browser's stale fragment scroll.
    if (location.hash !== link.hash) history.pushState(history.state, '', link.hash);
    searchField.focus({ preventScroll: true });
    keepFocusedJumpVisible(searchField, searchField, link.hash, { trackLateScroll: true, from: link });
  });
  searchField.addEventListener('input', () => {
    applyProjectQuery();
    isProjectsExpanded = false;
    renderProjectsState();
  });
  function clearProjectQuery() {
    searchField.value = '';
    searchField.dispatchEvent(new Event('input'));
    // A shared search should stay cleared on reload, while retaining its category.
    const url = new URL(location.href);
    if (url.searchParams.has('find')) {
      url.searchParams.delete('find');
      const category = projectCategorySlugs.get(activeCategory);
      if (category) url.searchParams.set('work', category);
      else url.searchParams.delete('work');
      history.replaceState(history.state, '', url.href);
    }
    searchField.focus();
  }
  // Escape clears only this field. Enter moves to the first match.
  searchField.addEventListener('keydown', (event) => {
    if (event.isComposing) return;
    if (event.key === 'Escape' && searchField.value) {
      event.preventDefault();
      clearProjectQuery();
      return;
    }
    if (event.key !== 'Enter' || !projectSearchTerms.length) return;
    event.preventDefault();
    const first = [...featuredCards, ...additionalCards]
      .find(card => card.style.display !== 'none');
    if (first) revealSearchMatch(first, searchField);
    else if (projectNoResults) revealProjectHeading(projectNoResults.querySelector('h3'), projectNoResults);
  });
  searchClear.addEventListener('click', clearProjectQuery);
  const searchStarters = document.querySelector('.project-search-starter-panel');
  if (searchStarters) searchStarters.hidden = false;
  searchStarters?.querySelectorAll('[data-project-search-starter]').forEach(button => {
    button.addEventListener('click', () => {
      const all = filterBar?.querySelector('[data-filter="all"]');
      if (all) applyProjectCategory(all);
      searchField.value = button.dataset.projectSearchStarter;
      searchField.dispatchEvent(new Event('input'));
      const url = new URL(location.href);
      if (url.searchParams.has('work') || url.searchParams.has('find')) {
        url.searchParams.delete('work');
        url.searchParams.delete('find');
        history.replaceState(history.state, '', url.href);
      }
      searchField.focus();
    });
  });
}

projectRecoveryAllCategories?.addEventListener('click', () => {
  const allButton = filterBar?.querySelector('[data-filter="all"]');
  if (!allButton || !searchField) return;
  applyProjectCategory(allButton);
  // On a shared search, don't bring the discarded category back on reload.
  // Keep a previously shared phrase only if it still matches the input;
  // a newly typed phrase belongs in the URL only when the visitor shares it.
  const url = new URL(location.href);
  if (url.searchParams.has('work')) {
    url.searchParams.delete('work');
    if (url.searchParams.get('find') !== searchField.value) url.searchParams.delete('find');
    history.replaceState(history.state, '', url.href);
  }
  renderProjectsState();
  searchField.focus();
});

projectResetBtn?.addEventListener('click', () => {
  const allButton = filterBar?.querySelector('[data-filter="all"]');
  if (!allButton || !searchField) return;
  applyProjectCategory(allButton);
  searchField.value = '';
  applyProjectQuery();
  isProjectsExpanded = false;
  // Clear the settings of an opened results link, retaining unrelated URL
  // parameters and the current section. Reload now keeps the default view.
  const url = new URL(location.href);
  if (url.searchParams.has('work') || url.searchParams.has('find')) {
    url.searchParams.delete('work');
    url.searchParams.delete('find');
    history.replaceState(history.state, '', url.href);
  }
  renderProjectsState();
  searchField.focus();
});

// A no-match state should offer examples, not leave the visitor stranded.
projectNoResults?.querySelectorAll('[data-project-recovery]').forEach(button => {
  button.addEventListener('click', () => {
    const allButton = filterBar?.querySelector('[data-filter="all"]');
    if (!searchField || !allButton) return;
    applyProjectCategory(allButton);
    searchField.value = button.dataset.projectRecovery;
    searchField.dispatchEvent(new Event('input'));
    const selected = searchField.value && [...featuredCards, ...additionalCards].find(card =>
      projectMatches(card) && card.style.display !== 'none'
    );
    if (selected) revealProjectHeading(selected.querySelector('.project-title'), selected);
    else searchField.focus();
  });
});

// Initial render of projects pagination & filter
renderProjectsState();
function resolveDirectProject() {
  const fragment = window.location.hash;
  const anchor = document.getElementById(fragment.slice(1));
  const directDemoLink = anchor?.hasAttribute('data-gallery-deep-link') ? anchor : null;
  const directProject = directDemoLink?.closest('.project-card') ??
    [...featuredCards, ...additionalCards].find(card => card.id && '#' + card.id === fragment);
  if (directProject?.style.display === 'none' ||
      (directDemoLink && directProject?.classList.contains('is-collapsed'))) {
    const previousFocus = document.activeElement;
    // A shared case is the destination; keep any filters that still let it show.
    if (searchField && !projectMatchesQuery(directProject)) {
      searchField.value = '';
      applyProjectQuery();
    }
    if (activeCategory !== 'all' && directProject.dataset.category !== activeCategory) {
      const allButton = filterBar?.querySelector('[data-filter="all"]');
      if (allButton) applyProjectCategory(allButton);
    }
    renderProjectsState();
    if (directProject.classList.contains('is-collapsed')) {
      isProjectsExpanded = true;
      renderProjectsState();
    }
    requestAnimationFrame(() => {
      const destination = directDemoLink ?? directProject;
      if (window.location.hash !== fragment ||
          !canFinishCaseFocus(destination, previousFocus)) return;
      // The browser could not focus the destination while filters kept it hidden.
      destination.focus({ preventScroll: true });
      destination.scrollIntoView({ behavior: 'instant', block: 'start' });
    });
  }
}

resolveDirectProject();
// Same-page fragment navigation should work as well as opening a share link in a fresh tab.
window.addEventListener('hashchange', resolveDirectProject);
if (filterBar && filterButtons.length) document.documentElement.classList.add('projects-enhanced');

// ---------------------------------------------------------------------------
// 7. Mobile bottom navigation follows the section in view.
// ---------------------------------------------------------------------------
const mobileDock = document.getElementById('mobile-dock');
if (mobileDock) {
  const destinations = Array.from(mobileDock.querySelectorAll('.mobile-dock-item'), (link) => ({
    link,
    target: document.getElementById(link.hash.slice(1)),
  })).filter(pair => pair.target);
  const pairs = destinations.filter(pair => pair.link.hasAttribute('data-section'));
  let pendingDockFrame = null;
  let clickedDock = null;

  function setDockCurrent(current) {
    for (const {link} of pairs) {
      const active = link === current?.link;
      link.classList.toggle('active', active);
      if (active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  }

  function updateMobileDock() {
    pendingDockFrame = null;
    const readingLine = Math.min(180, Math.max(100, window.innerHeight * .24));
    let current = null;
    for (const pair of pairs) {
      if (pair.target.getBoundingClientRect().top <= readingLine) current = pair;
    }
    const last = pairs.at(-1);
    const atPageEnd = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
    if (atPageEnd && last && last.target.getBoundingClientRect().top < window.innerHeight - 60) {
      current = last;
    }
    setDockCurrent(clickedDock?.link.hash === location.hash ? clickedDock : current);
  }

  function queueMobileDockUpdate() {
    if (pendingDockFrame === null) pendingDockFrame = requestAnimationFrame(updateMobileDock);
  }

  // Keep real links for no-script browsing, new tabs, and copying. An
  // ordinary activation places the heading after WebKit's layout pass, rather
  // than asking the browser to resolve the fragment and scroll mid-reflow.
  for (const pair of destinations) {
    pair.link.addEventListener('click', event => {
      if (event.defaultPrevented || (event.detail > 0 && event.button !== 0) ||
          event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      if (location.hash !== pair.link.hash) {
        nextTeamReturn = null;
        history.pushState(history.state, '', pair.link.hash);
      }
      clickedDock = pair;
      setDockCurrent(pair);
      const isTop = pair.link.hash === '#hero-title';
      const heading = pair.target.querySelector('h2') || pair.target;
      pair.target.focus({ preventScroll: true });
      function place(behavior, force = false) {
        if (clickedDock !== pair || location.hash !== pair.link.hash) return;
        if (isTop) {
          if (window.scrollY > 1) document.getElementById('hero')?.scrollIntoView({ block: 'start', behavior });
          return;
        }
        const box = heading.getBoundingClientRect();
        const top = document.getElementById('site-nav')?.getBoundingClientRect().bottom || 0;
        const y = Math.max(box.top + 8, top + 4);
        const x = (box.left + box.right) / 2;
        const visible = y < Math.min(box.bottom, mobileDock.getBoundingClientRect().top) &&
          heading.contains(document.elementFromPoint(x, y));
        if (force || !visible) heading.scrollIntoView({ block: 'center', behavior });
      }
      requestAnimationFrame(() => requestAnimationFrame(
        () => place(reducedMotion.matches ? 'instant' : 'smooth', true)
      ));
      // Ignore later callbacks as soon as the visitor starts navigating or scrolling.
      for (const delay of [450, 1050, 1850, 2450]) {
        setTimeout(() => place('instant'), delay);
      }
    });
  }
  function followReadingPosition() {
    clickedDock = null;
    queueMobileDockUpdate();
  }
  window.addEventListener('wheel', followReadingPosition, { passive: true });
  window.addEventListener('touchmove', followReadingPosition, { passive: true });
  document.addEventListener('pointerdown', event => {
    if (!mobileDock.contains(event.target)) followReadingPosition();
  });
  document.addEventListener('keydown', event => {
    if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', 'Tab', ' '].includes(event.key)) {
      followReadingPosition();
    }
  });
  window.addEventListener('scroll', queueMobileDockUpdate, { passive: true });
  window.addEventListener('resize', queueMobileDockUpdate, { passive: true });
  window.addEventListener('hashchange', () => {
    if (clickedDock?.link.hash !== location.hash) clickedDock = null;
    queueMobileDockUpdate();
  });
  window.addEventListener('load', queueMobileDockUpdate, { once: true });
  queueMobileDockUpdate();
}


// Copy the publicly displayed address without opening an email app.
const contactCopyBtn = document.getElementById('contact-copy-btn');
const contactEmailAddress = document.getElementById('contact-email-address');
const contactCopyStatus = document.getElementById('contact-copy-status');
const contactCopyManual = document.getElementById('contact-copy-manual');
const contactCopyField = document.getElementById('contact-copy-field');
let contactCopyVersion = 0;

function hidePreviousAddress() {
  contactCopyVersion += 1;
  if (contactCopyStatus) contactCopyStatus.textContent = '';
  if (contactCopyManual) contactCopyManual.hidden = true;
  if (contactCopyField) contactCopyField.value = '';
}

if (contactCopyBtn && contactEmailAddress && contactCopyStatus && contactCopyManual && contactCopyField) {
  contactCopyBtn.hidden = false;
  contactCopyBtn.addEventListener('click', async () => {
    hidePreviousDraft();
    const version = ++contactCopyVersion;
    const startingFocus = document.activeElement;
    const address = contactEmailAddress.textContent.trim();
    try {
      await navigator.clipboard.writeText(address);
      if (version !== contactCopyVersion) return;
      contactCopyStatus.textContent = 'Email address copied.';
      contactCopyManual.hidden = true;
    } catch {
      if (version !== contactCopyVersion) return;
      contactCopyStatus.textContent = 'Automatic copy wasn’t available.';
      contactCopyField.value = address;
      contactCopyManual.hidden = false;
      if (document.activeElement === startingFocus) {
        contactCopyField.focus();
        contactCopyField.select();
      }
    }
  });
}


// Keep a selected portfolio example attached to the visitor's mail draft.
const exampleNote = document.getElementById('contact-example');
const exampleName = document.getElementById('contact-example-name');
const exampleClear = document.getElementById('contact-example-clear');
const exampleReview = document.getElementById('contact-example-review');
const projectEmail = document.querySelector('.contact-primary-email');
const draftCopyButton = document.getElementById('contact-draft-btn');
const draftCopyStatus = document.getElementById('contact-draft-status');
const draftCopyFallback = document.getElementById('contact-draft-manual');
const draftCopyField = document.getElementById('contact-draft-field');
let draftCopyVersion = 0;

function hidePreviousDraft() {
  draftCopyVersion += 1;
  if (draftCopyStatus) draftCopyStatus.textContent = '';
  if (draftCopyFallback) draftCopyFallback.hidden = true;
  if (draftCopyField) draftCopyField.value = '';
}

if (projectEmail && draftCopyButton && draftCopyStatus && draftCopyFallback && draftCopyField) {
  draftCopyButton.hidden = false;
  draftCopyButton.addEventListener('click', async () => {
    hidePreviousAddress();
    const version = ++draftCopyVersion;
    const startingFocus = document.activeElement;
    const message = new URL(projectEmail.href).searchParams.get('body') || '';
    try {
      await navigator.clipboard.writeText(message);
      if (version !== draftCopyVersion) return;
      draftCopyStatus.textContent = 'Draft copied. Paste it into your email and edit it before sending.';
      draftCopyFallback.hidden = true;
    } catch {
      if (version !== draftCopyVersion) return;
      draftCopyStatus.textContent = 'Automatic copy wasn’t available.';
      draftCopyField.value = message;
      draftCopyFallback.hidden = false;
      if (document.activeElement === startingFocus) {
        draftCopyField.focus();
        draftCopyField.select();
        draftCopyField.scrollTop = 0;
      }
    }
  });
}

if (exampleNote && exampleName && exampleClear && projectEmail) {
  const originalEmail = projectEmail.getAttribute('href');
  function selectContactExample(name = '', caseId = '') {
    hidePreviousDraft();
    exampleName.textContent = name;
    exampleNote.hidden = !name;
    if (exampleReview) {
      exampleReview.hidden = !name || !caseId;
      if (name && caseId) exampleReview.href = '#' + caseId;
      else exampleReview.removeAttribute('href');
    }
    const mail = new URL(originalEmail);
    const body = mail.searchParams.get('body') || '';
    const separator = body.indexOf('Who will use it?');
    if (name && separator >= 0) {
      mail.searchParams.set('body', body.slice(0, separator) +
        'I saw ' + name + ' in your portfolio and would like to discuss a similar project.\r\n\r\n' +
        body.slice(separator));
      projectEmail.href = mail.href.replace(/\+/g, '%20');
    } else {
      projectEmail.setAttribute('href', originalEmail);
    }
  }

  document.querySelectorAll('[data-contact-example]').forEach(link => {
    link.addEventListener('click', event => {
      // Modifier clicks keep their native tab/window behavior and must not change this draft.
      if (event.defaultPrevented || event.button !== 0 ||
          event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      const card = link.closest('.project-card');
      const title = card?.querySelector('.project-title')?.textContent.trim();
      if (title) selectContactExample(title, card.id);
    });
  });
  lightboxEnquiry?.addEventListener('click', (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || !lightboxEnquiry.dataset.caseName) return;
    const title = lightboxEnquiry.dataset.caseName;
    closeLightbox();
    selectContactExample(title, lightboxEnquiry.dataset.caseId);
    requestAnimationFrame(() => projectEmail.focus({ preventScroll: true }));
  });
  exampleClear.addEventListener('click', () => {
    selectContactExample();
    projectEmail.focus();
  });
}


// Copy a stable link to the selected case, omitting any current filters.
document.querySelectorAll('.featured-project[id] .case-share-btn').forEach(button => {
  const card = button.closest('.featured-project');
  const feedback = card.querySelector('.case-share-feedback');
  const field = card.querySelector('.case-share-field');
  if (!feedback || !field) return;
  button.hidden = false;
  let revision = 0;
  button.addEventListener('click', async () => {
    const current = ++revision;
    const origin = window.location.href;
    const startingFocus = document.activeElement;
    const url = new URL(origin);
    url.search = '';
    url.hash = card.id;
    field.hidden = true;
    feedback.textContent = '';
    try {
      await navigator.clipboard.writeText(url.href);
      if (current !== revision || window.location.href !== origin) return;
      feedback.textContent = 'Case link copied.';
    } catch {
      if (current !== revision || window.location.href !== origin) return;
      field.value = url.href;
      field.hidden = false;
      if (document.activeElement === startingFocus) {
        field.focus();
        field.select();
        feedback.textContent = 'Copy the selected link manually.';
      } else {
        feedback.textContent = 'Automatic copy is unavailable. Copy the link from the field.';
      }
    }
  });
});

// Preserve the contact heading after entering from the other language or a
// shared #contact link. Lazy sections above it can move after fragment scroll.
if (location.hash === '#contact') {
  const contactSection = document.getElementById('contact');
  const contactHeading = document.getElementById('contact-start-en');
  if (contactSection && contactHeading && canFinishCaseFocus(contactSection, document.body)) {
    keepFocusedJumpVisible(contactSection, contactHeading, '#contact', { trackLateScroll: true, settleCommerce: true });
  }
}

const printSelectedWork = document.getElementById('print-selected-work');
if (printSelectedWork && typeof window.print === 'function') {
  printSelectedWork.hidden = false;
  const action = document.getElementById('gallery-print-summary');
  if (action) action.hidden = false;
  const entry = document.getElementById('gallery-print-entry');
  if (entry && action) entry.hidden = false;
  printSelectedWork.addEventListener('click', () => window.print());
}
