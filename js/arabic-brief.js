const brief = document.getElementById('brief-form');
const audience = document.getElementById('brief-audience');
const need = document.getElementById('brief-need');
const draft = document.getElementById('brief-draft');
const preview = document.getElementById('brief-preview');
const mail = document.getElementById('brief-email');
const directMail = document.getElementById('arabic-contact-email');

if (brief && audience && need && draft && preview && mail && directMail) {
  const subject = 'استفسار عن مشروع';
  const base = directMail.getAttribute('href');

  function refreshEmailLink() {
    const body = draft.value.replace(/\r?\n/g, '\r\n');
    mail.href = base + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
  }

  brief.hidden = false;
  brief.addEventListener('submit', (event) => {
    event.preventDefault();
    for (const field of [audience, need]) {
      if (field.value.trim()) continue;
      field.value = '';
      field.reportValidity();
      return;
    }
    draft.value = [
      'مرحباً محمود،', '',
      'مين رح يستخدم المشروع؟ ' + audience.value.trim(),
      'شو المهمة اللي بدنا نسهّلها؟ ' + need.value.trim(), '',
      'الموعد أو مثال (اختياري):', '',
      'شكراً!'
    ].join('\n');
    refreshEmailLink();
    preview.hidden = false;
    draft.focus();
    draft.setSelectionRange(0, 0);
    draft.scrollTop = 0;
  });
  draft.addEventListener('input', refreshEmailLink);
}
