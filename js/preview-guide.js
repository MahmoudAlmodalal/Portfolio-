(() => {
  "use strict";

  // On a direct link, show the guide rather than only its collapsed title.
  // Leave ordinary browsing and native keyboard controls unchanged.
  const anchors = new Set(["#preview-guide-title", "#sample-preview-guide-title"]);
  function openLinkedGuide() {
    if (!anchors.has(location.hash)) return;
    const summary = document.getElementById(location.hash.slice(1));
    const guide = summary?.parentElement;
    if (guide?.tagName === "DETAILS") guide.open = true;
  }
  openLinkedGuide();
  window.addEventListener("hashchange", openLinkedGuide);
})();
