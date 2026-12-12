/**
 * ===========================================================================
 * animations.js — Motion Design System
 * Mahmoud Hisham Almodalal Portfolio
 *
 * Rules & Architecture:
 * - GPU Composited: transform and opacity only (zero layout shifts).
 * - Fast & Subtle: 300-550ms durations, 180ms hover, 60-80ms staggers.
 * - Progressive Enhancement: 100% visible by default; .js-anim added only if
 *   prefers-reduced-motion is false.
 * - One-shot scroll reveals: unobserved once in view.
 * ===========================================================================
 */

(function () {
  'use strict';

  // 0. Progressive Enhancement & Accessibility Guard
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReducedMotion) {
    // Leave DOM completely untouched in its static, fully visible default state
    return;
  }

  // Add .js-anim class to enable motion safely
  document.documentElement.classList.add('js-anim');

  // ---------------------------------------------------------------------------
  // 2. Hero: Staggered Fade-Up of Headline, Subtitle, and Buttons on Load
  // ---------------------------------------------------------------------------
  function initHero() {
    const heroWords = document.querySelectorAll('.hero-word');
    const drawnUnderline = document.querySelector('.drawn-underline');
    const heroFadeUps = Array.from(document.querySelectorAll('.hero-fade-up'));

    // Compose the entrance with CSS transitions; no network dependency.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      heroWords.forEach((word, idx) => {
        setTimeout(() => word.classList.add('revealed'), idx * 35);
      });
      heroFadeUps.forEach((el, idx) => {
        setTimeout(() => el.classList.add('is-visible', 'revealed'), 120 + idx * 70);
      });
      setTimeout(() => {
        if (drawnUnderline) drawnUnderline.classList.add('active');
      }, heroWords.length * 35 + 60);
    }));
  }

  // ---------------------------------------------------------------------------
  // 3. Scroll Reveal: IntersectionObserver for Sections and Cards (One-shot)
  // ---------------------------------------------------------------------------
  function initScrollReveal() {
    const revealElements = document.querySelectorAll(
      '.scroll-reveal, .fade-in, .section-heading, .additional-projects-head, .expertise-row, .reference-row, .cert-item'
    );
    if (!revealElements.length) return;

    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible', 'visible');
              obs.unobserve(entry.target);
            }
          });
        },
        {
          root: null,
          rootMargin: '0px 0px -40px 0px',
          threshold: 0.08,
        }
      );

      revealElements.forEach((el) => observer.observe(el));
    } else {
      revealElements.forEach((el) => el.classList.add('is-visible', 'visible'));
    }
  }

  // ---------------------------------------------------------------------------
  // 4. Featured Work: Subtle Image Parallax on Desktop
  // ---------------------------------------------------------------------------
  function initFeaturedProjects() {
    if (!('IntersectionObserver' in window)) return;

    const visibleCards = new Set();
    let framePending = false;
    function updateParallax() {
      framePending = false;
      const viewport = window.innerHeight;
      const wide = window.innerWidth >= 800;
      for (const card of visibleCards) {
        const image = card.querySelector('.project-card-img img');
        if (!image) continue;
        if (!wide) {
          image.style.removeProperty('--parallax-y');
          continue;
        }
        const bounds = card.getBoundingClientRect();
        const progress = Math.max(0, Math.min(1, (viewport - bounds.top) / (viewport + bounds.height)));
        image.style.setProperty('--parallax-y', ((progress - .5) * 16).toFixed(1) + 'px');
      }
    }
    function scheduleParallax() {
      if (framePending || visibleCards.size === 0) return;
      framePending = true;
      requestAnimationFrame(updateParallax);
    }
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) visibleCards.add(entry.target);
        else {
          visibleCards.delete(entry.target);
          entry.target.querySelector('.project-card-img img')?.style.removeProperty('--parallax-y');
        }
      }
      scheduleParallax();
    });
    document.querySelectorAll('.featured-project').forEach(card => observer.observe(card));
    window.addEventListener('scroll', scheduleParallax, { passive: true });
    window.addEventListener('resize', scheduleParallax, { passive: true });
  }

  // ---------------------------------------------------------------------------
  // 5. Experience Timeline: Dynamic Spine & Vertical Draw with Dot Pulse
  // ---------------------------------------------------------------------------
  function initTimelineProgress() {
    const timeline = document.getElementById('experience-timeline');
    if (!timeline) return;

    const spine = timeline.querySelector('.tl-spine');
    const spineProgress = timeline.querySelector('.tl-spine-progress');
    const items = Array.from(timeline.querySelectorAll('.tl-item'));

    // Precision measurement: anchor spine top at center of dot 1, end at center of dot 5
    function updateSpineGeometry() {
      const dots = timeline.querySelectorAll('.tl-dot');
      if (dots.length < 2 || !spine) return;

      const firstDot = dots[0];
      const lastDot = dots[dots.length - 1];
      const timelineRect = timeline.getBoundingClientRect();
      const firstRect = firstDot.getBoundingClientRect();
      const lastRect = lastDot.getBoundingClientRect();

      const topOffset = firstRect.top - timelineRect.top + firstRect.height / 2;
      const spineHeight = lastRect.top - firstRect.top;

      spine.style.top = `${topOffset}px`;
      spine.style.height = `${spineHeight}px`;
    }

    updateSpineGeometry();
    window.addEventListener('resize', updateSpineGeometry, { passive: true });

    function onScrollTimeline() {
      const rect = timeline.getBoundingClientRect();
      const vh = window.innerHeight;

      // Scroll progress mapping
      const triggerStart = vh * 0.72;
      const triggerEnd = vh * 0.35;
      const timelineHeight = rect.height;

      if (spineProgress) {
        if (rect.top > triggerStart) {
          spineProgress.style.transform = 'scaleY(0)';
        } else if (rect.bottom < triggerEnd) {
          spineProgress.style.transform = 'scaleY(1)';
        } else {
          const progress = Math.min(
            1,
            Math.max(0, (triggerStart - rect.top) / (timelineHeight + (triggerStart - triggerEnd)))
          );
          spineProgress.style.transform = `scaleY(${progress.toFixed(3)})`;
        }
      }

      // Activate dot and pulse when each experience milestone enters view
      items.forEach((item) => {
        const itemRect = item.getBoundingClientRect();
        const dot = item.querySelector('.tl-dot');
        const isActive = itemRect.top < vh * 0.65;

        item.classList.toggle('tl-active', isActive);
        if (dot) dot.classList.toggle('is-active', isActive);
      });
    }

    window.addEventListener('scroll', onScrollTimeline, { passive: true });
    onScrollTimeline();
  }

  // ---------------------------------------------------------------------------
  // 6. Project Filter: Handled centrally in main.js for full a11y & reduced-motion
  // ---------------------------------------------------------------------------
  function initFilterTabs() {
    // Managed in main.js
  }

  // ---------------------------------------------------------------------------
  // INITIALIZATION: Run on DOMContentLoaded with immediate Hero entrance
  // ---------------------------------------------------------------------------
  function initMotionSuite() {
    initHero();
    initScrollReveal();
    initFeaturedProjects();
    initTimelineProgress();
    initFilterTabs();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMotionSuite);
  } else {
    initMotionSuite();
  }
})();
