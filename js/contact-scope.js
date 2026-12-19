// Open the exact answer before the native fragment jump; retain browser history.
for (const link of document.querySelectorAll('.contact-scope-link[href^="#"]')) {
  const summary = document.getElementById(link.hash.slice(1));
  const answer = summary?.parentElement;
  if (summary?.tagName !== 'SUMMARY' || answer?.tagName !== 'DETAILS') continue;
  link.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey ||
        event.ctrlKey || event.altKey || event.shiftKey) return;
    answer.open = true;
  });
}
