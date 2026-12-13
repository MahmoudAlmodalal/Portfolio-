(() => {
  const button = document.querySelector('[data-print-cv]');
  const note = document.getElementById('cv-print-note');
  if (!button || !note || typeof window.print !== 'function') return;
  button.addEventListener('click', () => window.print());
  note.textContent = 'Choose Save as PDF in the print window to keep a copy.';
  button.hidden = false;
})();
