(() => {
  "use strict";

  // On a direct link, show the guide rather than only its collapsed title.
  // Leave ordinary browsing and native keyboard controls unchanged.
  const anchors = new Set([
    "#preview-guide-title", "#sample-preview-guide-title",
    "#event-publish-example-en", "#event-publish-example-ar",
  ]);
  const bookingAnchors = new Set(["#booking-status-question", "#booking-status-ar-question"]);
  let ruler = null;
  let lastHash = null;
  let startupInput = false;
  function openLinkedGuide() {
    lastHash = location.hash;
    ruler?.abort();
    ruler = null;
    const booking = bookingAnchors.has(location.hash);
    if (!booking && !anchors.has(location.hash)) return;
    const summary = document.getElementById(location.hash.slice(1));
    const guide = summary?.parentElement;
    if (guide?.tagName !== "DETAILS") return;
    // The booking link should land on the question. Let the visitor open it.
    if (!booking) guide.open = true;
    if (!booking && !summary.id.startsWith("event-publish-example-")) return;
    const currentHash = location.hash;
    const alignment = new AbortController();
    ruler = alignment;
    for (const event of ["wheel", "touchstart", "pointerdown", "keydown"]) {
      window.addEventListener(event, () => alignment.abort(), { passive: true, signal: alignment.signal });
    }
    function align() {
      if (alignment.signal.aborted || location.hash !== currentHash || !summary.getClientRects().length) return;
      const bounds = summary.getBoundingClientRect();
      if (bounds.top < 80 || bounds.bottom > innerHeight - 80) {
        // Ask the browser to place the live element, rather than adding a
        // rectangle to a scroll offset while WebKit is updating both.
        summary.scrollIntoView({block: "center", inline: "nearest", behavior: "instant"});
      }
    }
    requestAnimationFrame(() => requestAnimationFrame(align));
    if (document.readyState !== "complete") window.addEventListener("load", align, {once: true, signal: alignment.signal});
    document.fonts?.ready.then(align);
    // A deferred gallery layout or a late native fragment scroll can move
    // the question after load. Recheck only until the visitor starts moving.
    let pending = false;
    const queue = () => {
      if (pending || alignment.signal.aborted) return;
      pending = true;
      requestAnimationFrame(() => {
        pending = false;
        align();
      });
    };
    window.addEventListener("scroll", queue, {passive: true, signal: alignment.signal});
    window.addEventListener("pageshow", queue, {once: true, signal: alignment.signal});
    document.addEventListener("load", queue, {capture: true, signal: alignment.signal});
    if (typeof ResizeObserver === "function") {
      const observer = new ResizeObserver(queue);
      observer.observe(document.body);
      alignment.signal.addEventListener("abort", () => observer.disconnect(), {once: true});
    }
    window.addEventListener("pagehide", () => alignment.abort(), {once: true, signal: alignment.signal});
    for (const delay of [100, 300, 700, 1250, 1950, 2550]) window.setTimeout(align, delay);
    window.setTimeout(() => alignment.abort(), 2900);
  }
  // Some browsers finish the initial fragment navigation after deferred
  // scripts run. Do not restart alignment for an already-handled target.
  const startup = new AbortController();
  for (const event of ["wheel", "touchstart", "pointerdown", "keydown"]) {
    window.addEventListener(event, () => {
      startupInput = true;
      startup.abort();
    }, {passive: true, signal: startup.signal});
  }
  function checkStartupFragment() {
    if (!startupInput && location.hash !== lastHash) openLinkedGuide();
  }
  window.addEventListener("load", checkStartupFragment, {once: true, signal: startup.signal});
  window.addEventListener("pageshow", () => {
    checkStartupFragment();
    startup.abort();
  }, {once: true, signal: startup.signal});
  openLinkedGuide();
  window.addEventListener("hashchange", openLinkedGuide);
})();
