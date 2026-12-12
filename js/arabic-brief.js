const brief = document.getElementById('brief-form');
const audience = document.getElementById('brief-audience');
const need = document.getElementById('brief-need');
const draft = document.getElementById('brief-draft');
const preview = document.getElementById('brief-preview');
const mail = document.getElementById('brief-email');
const directMail = document.getElementById('arabic-contact-email');
const briefExample = document.getElementById('brief-example');
const briefExampleTitle = document.getElementById('brief-example-title');
const briefExampleClear = document.getElementById('brief-example-clear');
let selectedExample = '';

if (brief && briefExample && briefExampleTitle && briefExampleClear) {
  document.querySelectorAll('[data-brief-example]').forEach(link => {
    link.addEventListener('click', () => {
      selectedExample = link.dataset.briefExample || '';
      briefExampleTitle.textContent = selectedExample;
      briefExample.hidden = !selectedExample;
    });
  });
  briefExampleClear.addEventListener('click', () => {
    selectedExample = '';
    briefExample.hidden = true;
    document.getElementById('brief-audience')?.focus();
  });
}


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
      ...(selectedExample ? ['شفت مثال ' + selectedExample + ' وبدي أحكي عن مشروع مشابه.', ''] : []),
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

const introShare = document.getElementById('intro-share-btn');
const introShareStatus = document.getElementById('intro-share-status');
const introShareManual = document.getElementById('intro-share-manual');
const introShareUrl = document.getElementById('intro-share-url');

if (introShare && introShareStatus && introShareManual && introShareUrl) {
  introShare.hidden = false;
  introShare.addEventListener('click', async () => {
    const link = new URL(window.location.href);
    link.hash = '';
    link.search = '';
    try {
      await navigator.clipboard.writeText(link.href);
      introShareStatus.textContent = 'تم نسخ رابط النبذة.';
      introShareManual.hidden = true;
    } catch {
      introShareStatus.textContent = 'النسخ التلقائي غير متاح.';
      introShareUrl.value = link.href;
      introShareManual.hidden = false;
      introShareUrl.focus();
      introShareUrl.select();
    }
  });
}
