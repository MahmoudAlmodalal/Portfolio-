(() => {
  "use strict";

  // On a direct link, show the guide rather than only its collapsed title.
  // Leave ordinary browsing and native keyboard controls unchanged.
  const anchors = new Set([
    "#preview-guide-title", "#sample-preview-guide-title",
    "#event-publish-example-en", "#event-publish-example-ar",
  ]);
  let ruler = null;
  function openLinkedGuide() {
    ruler?.abort();
    ruler = null;
    if (!anchors.has(location.hash)) return;
    const summary = document.getElementById(location.hash.slice(1));
    const guide = summary?.parentElement;
    if (guide?.tagName !== "DETAILS") return;
    guide.open = true;
    if (!summary.id.startsWith("event-publish-example-")) return;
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
        summary.scrollIntoView({block: "start", behavior: "instant"});
      }
    }
    requestAnimationFrame(() => requestAnimationFrame(align));
    if (document.readyState !== "complete") window.addEventListener("load", align, {once: true, signal: alignment.signal});
    document.fonts?.ready.then(align);
  }
  openLinkedGuide();
  window.addEventListener("hashchange", openLinkedGuide);
})();
