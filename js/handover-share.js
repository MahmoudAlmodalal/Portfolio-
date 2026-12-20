(() => {
  "use strict";
  const box = document.querySelector("[data-handover-copy]");
  if (!box) return;
  const link = box.querySelector("[data-checklist-link]");
  const copy = box.querySelector("[data-checklist-copy]");
  const status = box.querySelector("[data-checklist-status]");
  const fallback = box.querySelector("[data-checklist-fallback]");
  const field = fallback?.querySelector("input");
  if (!(link && copy && status && fallback && field)) return;

  // Recipients of the direct URL can read the checklist without opening a disclosure.
  // A same-page jump still uses the browser's native controls.
  const guide = box.closest("details");
  if (guide && location.hash === link.hash) guide.open = true;

  copy.hidden = false;
  link.hidden = true;
  copy.addEventListener("click", async () => {
    // Share only the stable checklist location, not any query on the current page.
    const url = new URL(link.getAttribute("href"), location.href);
    url.search = "";
    fallback.hidden = true;
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(url.href);
      status.textContent = box.dataset.copied;
    } catch {
      field.value = url.href;
      fallback.hidden = false;
      status.textContent = box.dataset.manual;
      if (document.activeElement === copy) {
        field.focus();
        field.select();
      }
    }
  });
})();
