// Keep the native fragment as fallback. On a narrow WebKit screen its
// scroll position can lag behind focus when jumping out of a long answer.
const quickAnswerHeading = document.getElementById('plan-quick-answers-title');
for (const link of document.querySelectorAll('.quick-answers-return')) {
  link.addEventListener('click', event => {
    if (!quickAnswerHeading || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(history.state, '', link.hash);
    quickAnswerHeading.focus({ preventScroll: true });
    quickAnswerHeading.scrollIntoView({ behavior: 'instant', block: 'start' });
    requestAnimationFrame(() => {
      if (document.activeElement !== quickAnswerHeading || location.hash !== link.hash) return;
      const heading = quickAnswerHeading.getBoundingClientRect();
      if (heading.top < 0 || heading.bottom > innerHeight) {
        quickAnswerHeading.scrollIntoView({ behavior: 'instant', block: 'center' });
      }
    });
  });
}
