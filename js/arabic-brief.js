const brief = document.getElementById('brief-form');
const briefFallback = document.getElementById('brief-fallback');
const audience = document.getElementById('brief-audience');
const need = document.getElementById('brief-need');
const extra = document.getElementById('brief-extra');
const draft = document.getElementById('brief-draft');
const preview = document.getElementById('brief-preview');
const draftUpdateNote = document.getElementById('brief-update-note');
const draftSpace = document.getElementById('brief-draft-space');
const replaceConfirmation = document.getElementById('brief-replace-confirmation');
const keepDraft = document.getElementById('brief-keep-draft');
const replaceDraft = document.getElementById('brief-replace-draft');
const mail = document.getElementById('brief-email');
const directMail = document.getElementById('arabic-contact-email');
const briefCopy = document.getElementById('brief-copy');
const briefCopyStatus = document.getElementById('brief-copy-status');
const startOver = document.getElementById('brief-start-over');
const resetConfirmation = document.getElementById('brief-reset-confirmation');
const cancelReset = document.getElementById('brief-cancel-reset');
const confirmReset = document.getElementById('brief-confirm-reset');
const resetStatus = document.getElementById('brief-reset-status');
let briefCopyRevision = 0;
const demoFill = document.getElementById('brief-demo-fill');
const demoFormStatus = document.getElementById('brief-demo-form-status');
const demoExampleStatus = document.getElementById('brief-demo-example-status');
const briefExample = document.getElementById('brief-example');
const briefExampleTitle = document.getElementById('brief-example-title');
const briefExampleClear = document.getElementById('brief-example-clear');
const briefExampleReview = document.getElementById('brief-example-review');
let selectedExample = '';

if (brief && briefExample && briefExampleTitle && briefExampleClear) {
  document.querySelectorAll('[data-brief-example]').forEach(link => {
    link.addEventListener('click', (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button > 0) return;
      selectedExample = link.dataset.briefExample || '';
      const article = link.closest('#samples article[id]');
      if (briefExampleReview) {
        if (selectedExample && article) briefExampleReview.href = '#' + article.id;
        else briefExampleReview.removeAttribute('href');
        briefExampleReview.hidden = !briefExampleReview.hasAttribute('href');
      }
      briefExampleTitle.textContent = selectedExample;
      briefExample.hidden = !selectedExample;
      brief.dispatchEvent(new Event('brief-example-change'));
    });
  });
  briefExampleClear.addEventListener('click', () => {
    selectedExample = '';
    if (briefExampleReview) {
      briefExampleReview.hidden = true;
      briefExampleReview.removeAttribute('href');
    }
    briefExample.hidden = true;
    brief.dispatchEvent(new Event('brief-example-change'));
    document.getElementById('brief-audience')?.focus();
  });
}


if (brief && audience && need && draft && preview && mail && directMail) {
  const subject = 'استفسار عن مشروع';
  const base = directMail.getAttribute('href');
  let generatedFrom = null;
  let generatedText = null;
  const fields = [audience, need, extra].filter(Boolean);
  const snapshot = () => JSON.stringify([...fields.map(field => field.value.trim()), selectedExample]);

  function updateDraftNote() {
    if (!draftUpdateNote) return;
    const note = generatedFrom && generatedFrom !== snapshot()
      ? 'تغيّرت بيانات النموذج، ونص المسودة ما تغيّر. عدّل النص مباشرة أو اضغط «جهّز مسودة الرسالة» لاستبداله.'
      : '';
    if (draftUpdateNote.textContent !== note) draftUpdateNote.textContent = note;
  }

  fields.forEach(field => field.addEventListener('input', updateDraftNote));
  brief.addEventListener('brief-example-change', updateDraftNote);

  if (demoFill && demoFormStatus && demoExampleStatus) {
    demoFill.hidden = false;
    const safetyNote = document.getElementById("brief-demo-safety");
    if (safetyNote) safetyNote.hidden = false;
    demoFill.addEventListener('click', () => {
      demoExampleStatus.textContent = '';
      if (selectedExample || !preview.hidden || fields.some(field => field.value.length)) {
        demoExampleStatus.textContent = 'خلّينا محتوى النموذج مثل ما هو. المثال بعبّي الحقول بس إذا كانت فاضية.';
        return;
      }
      audience.value = 'زبائن محل الصيانة والموظفين';
      need.value = 'متابعة حالة الجهاز بدون اتصال، والموظف بحدّثها من مكان واحد';
      demoFormStatus.textContent = 'هاي بيانات مثال. عدّلها براحتك؛ ما جهّزنا مسودة ولا أرسلنا إشي.';
      audience.focus();
    });
    fields.forEach(field => field.addEventListener('input', () => {
      demoFormStatus.textContent = '';
      demoExampleStatus.textContent = '';
    }));
  }


  function refreshEmailLink() {
    briefCopyRevision += 1;
    if (briefCopyStatus) briefCopyStatus.textContent = '';
    if (briefCopy) briefCopy.disabled = !draft.value.trim();
    if (draftSpace) {
      const remaining = Math.max(0, draft.maxLength - draft.value.length);
      const arabicDigits = String(remaining).replace(/[0-9]/g, digit => '٠١٢٣٤٥٦٧٨٩'[Number(digit)]);
      draftSpace.textContent = remaining === 0
        ? 'وصلت للحد الأقصى. احذف من النص إذا بدك تضيف.'
        : 'المساحة المتبقية: ' + arabicDigits;
      draftSpace.classList.toggle('is-full', remaining === 0);
    }
    const body = draft.value.replace(/\r?\n/g, '\r\n');
    mail.href = base + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
  }

  function fieldsAreReady() {
    for (const field of [audience, need]) {
      if (field.value.trim()) continue;
      field.value = '';
      field.reportValidity();
      return false;
    }
    return true;
  }

  function generateDraft() {
    const optionalDetail = extra?.value.trim();
    draft.value = [
      'مرحباً محمود،', '',
      ...(selectedExample ? ['شفت مثال ' + selectedExample + ' وبدي أحكي عن مشروع مشابه.', ''] : []),
      'مين رح يستخدم المشروع؟ ' + audience.value.trim(),
      'شو المهمة اللي بدنا نسهّلها؟ ' + need.value.trim(), '',
      ...(optionalDetail ? ['موعد أو رابط مثال: ' + optionalDetail, ''] : []),
      'شكراً!'
    ].join('\n');
    generatedText = draft.value;
    generatedFrom = snapshot();
    if (replaceConfirmation) replaceConfirmation.hidden = true;
    if (resetConfirmation) resetConfirmation.hidden = true;
    if (resetStatus) resetStatus.textContent = '';
    refreshEmailLink();
    preview.hidden = false;
    updateDraftNote();
    draft.focus();
    draft.setSelectionRange(0, 0);
    draft.scrollTop = 0;
  }

  brief.addEventListener('submit', (event) => {
    event.preventDefault();
    if (resetConfirmation) resetConfirmation.hidden = true;
    if (!fieldsAreReady()) return;
    if (generatedText !== null && draft.value !== generatedText && replaceConfirmation && keepDraft && replaceDraft) {
      replaceConfirmation.hidden = false;
      keepDraft.focus();
      return;
    }
    generateDraft();
  });
  keepDraft?.addEventListener('click', () => {
    replaceConfirmation.hidden = true;
    draft.focus();
  });
  replaceDraft?.addEventListener('click', () => {
    if (fieldsAreReady()) generateDraft();
  });
  if (startOver && resetConfirmation && cancelReset && confirmReset && resetStatus) {
    startOver.addEventListener('click', () => {
      if (replaceConfirmation) replaceConfirmation.hidden = true;
      resetConfirmation.hidden = false;
      cancelReset.focus();
    });
    cancelReset.addEventListener('click', () => {
      resetConfirmation.hidden = true;
      startOver.focus();
    });
    confirmReset.addEventListener('click', () => {
      if (resetConfirmation.hidden) return;
      brief.reset();
      selectedExample = '';
      if (briefExample) briefExample.hidden = true;
      if (briefExampleTitle) briefExampleTitle.textContent = '';
      generatedText = null;
      generatedFrom = null;
      refreshEmailLink();
      mail.href = base;
      resetConfirmation.hidden = true;
      if (replaceConfirmation) replaceConfirmation.hidden = true;
      preview.hidden = true;
      updateDraftNote();
      audience.focus();
      resetStatus.textContent = 'انمسحت المسودة من هالصفحة. بتقدر تبدأ من جديد.';
    });
  }
  draft.addEventListener('input', refreshEmailLink);
  if (briefCopy && briefCopyStatus) {
    briefCopy.addEventListener('click', async () => {
      const revision = ++briefCopyRevision;
      try {
        await navigator.clipboard.writeText(draft.value);
        if (revision !== briefCopyRevision) return;
        briefCopyStatus.textContent = 'تم نسخ النص. الصقه في بريدك وعدّله قبل الإرسال.';
      } catch {
        if (revision !== briefCopyRevision) return;
        draft.focus();
        draft.select();
        draft.scrollTop = 0;
        briefCopyStatus.textContent = 'حدّدنا النص عشان تنسخه يدويًا.';
      }
    });
  }
  brief.hidden = false;
  if (briefFallback) briefFallback.hidden = true;
}

const copyAddress = document.getElementById('arabic-copy-email');
const copyAddressStatus = document.getElementById('arabic-copy-email-status');
const copyAddressManual = document.getElementById('arabic-copy-email-manual');
const copyAddressField = document.getElementById('arabic-copy-email-field');
if (directMail && copyAddress && copyAddressStatus && copyAddressManual && copyAddressField) {
  const address = new URL(directMail.href).pathname;
  copyAddress.hidden = false;
  let revision = 0;
  copyAddress.addEventListener('click', async () => {
    const current = ++revision;
    try {
      await navigator.clipboard.writeText(address);
      if (revision !== current) return;
      copyAddressManual.hidden = true;
      copyAddressStatus.textContent = 'تم نسخ عنوان البريد.';
    } catch {
      if (revision !== current) return;
      copyAddressField.value = address;
      copyAddressManual.hidden = false;
      copyAddressField.focus();
      copyAddressField.select();
      copyAddressStatus.textContent = 'حدّدنا عنوان البريد عشان تنسخه يدويًا.';
    }
  });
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


// A shared example points to its card, not the visitor's current scroll or query.
document.querySelectorAll('[data-sample-share]').forEach(button => {
  const card = button.closest('article[id]');
  if (!card) return;
  const status = card.querySelector('[data-sample-share-status]');
  const fallback = card.querySelector('[data-sample-share-manual]');
  const field = fallback?.querySelector('input');
  if (!status || !fallback || !field) return;
  button.hidden = false;
  let revision = 0;
  button.addEventListener('click', async () => {
    const current = ++revision;
    const origin = window.location.href;
    const startingFocus = document.activeElement;
    const link = new URL(origin);
    link.search = '';
    link.hash = card.id;
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(link.href);
      if (current !== revision || window.location.href !== origin) return;
      status.textContent = 'تم نسخ رابط المثال.';
      fallback.hidden = true;
    } catch {
      if (current !== revision || window.location.href !== origin) return;
      field.value = link.href;
      fallback.hidden = false;
      if (document.activeElement === startingFocus) {
        field.focus();
        field.select();
        status.textContent = 'النسخ التلقائي غير متاح. الرابط محدّد للنسخ.';
      } else {
        status.textContent = 'النسخ التلقائي غير متاح. بتقدر تنسخ الرابط من الحقل.';
      }
    }
  });
});

// A failed screenshot shouldn't leave a broken-looking card or link.
document.querySelectorAll('[data-sample-image]').forEach(img => {
  const caption = img.closest('figure')?.querySelector('figcaption');
  const label = caption?.querySelector('[data-sample-caption]');
  const original = caption?.querySelector('[data-sample-original]');
  if (!label) return;

  function showImageFallback() {
    const focusWasOnImageLink = original && document.activeElement === original;
    const card = img.closest('article');
    const site = card?.querySelector('.sample-site[href]');
    img.hidden = true;
    label.textContent = 'الصورة مش متاحة الآن. بتقدر تقرأ المثال من نفس البطاقة.';
    if (site) {
      const action = site.cloneNode(true);
      action.querySelectorAll('[aria-hidden="true"], [hidden], .sample-site-arrow, .sample-site-tab')
        .forEach(el => el.remove());
      const next = action.textContent.trim();
      if (next) {
        const name = document.createElement('strong');
        name.dir = 'auto';
        name.textContent = next;
        label.append(' أو اختَر «', name, '».');
      }
    }
    caption.classList.add('sample-image-unavailable');
    if (original) original.hidden = true;
    if (focusWasOnImageLink) {
      // Recover keyboard focus only if the disappearing image link held it.
      // Keep going through the card, without visiting any external site.
      const links = card?.querySelectorAll(
        '.sample-site[href], .sample-language-link[href], .sample-enquiry[href]'
      );
      const next = [...(links || [])].find(link => link.getClientRects().length);
      next?.focus();
    }
  }

  function recoverImage() {
    // If the responsive thumbnail is missing, try the original once.
    if (img.hasAttribute('srcset') && img.currentSrc !== img.src) {
      // Ignore any remaining error event from the small candidate; the
      // original's decode determines whether we still need the text fallback.
      img.removeEventListener('error', recoverImage);
      img.removeAttribute('srcset');
      img.removeAttribute('sizes');
      img.src = img.src;
      img.decode().catch(showImageFallback);
      return;
    }
    showImageFallback();
  }

  img.addEventListener('error', recoverImage);
  if (img.complete && img.naturalWidth === 0) recoverImage();
});

const printArabicWork = document.getElementById('print-arabic-work');
if (printArabicWork && typeof window.print === 'function') {
  printArabicWork.hidden = false;
  const printAction = document.getElementById('gallery-print-action');
  if (printAction) printAction.hidden = false;
  printArabicWork.addEventListener('click', () => window.print());
}

// Use the full-size saved image in place, but preserve the native link for
// no-script visitors, new-tab shortcuts and browsers without modal support.
const sampleDialog = document.getElementById('sample-zoom-dialog');
const zoomImage = document.getElementById('sample-zoom-image');
const zoomTitle = document.getElementById('sample-zoom-title');
const zoomCaption = document.getElementById('sample-zoom-caption');
const zoomStatus = document.getElementById('sample-zoom-status');
const zoomOriginal = document.getElementById('sample-zoom-original');
const zoomRetry = document.getElementById('sample-zoom-retry');
const bookingVisualChooser = document.getElementById('booking-visual-chooser');
const bookingVisualCurrent = document.getElementById('booking-visual-current');
const bookingVisualButtons = [...(bookingVisualChooser?.querySelectorAll('[data-booking-visual-choice]') ?? [])];
const bookingCenterVisual = {
  source: 'images/illustrations/car-care-queue-ar.svg',
  caption: 'رسم توضيحي لمتابعة المركز للموعد، مش لقطة من لوحة حجوزات حيّة.',
  alt: 'الموعد قادم، ثم قيد الخدمة، ثم مكتمل.'
};
if (sampleDialog?.showModal && zoomImage && zoomTitle && zoomCaption && zoomStatus && zoomOriginal && zoomRetry) {
  let zoomTrigger = null;
  let retryingZoom = false;
  let bookingCustomerVisual = null;
  let bookingVisualIndex = 0;
  function setZoomVisual({ source, caption, alt }) {
    zoomCaption.textContent = caption;
    retryingZoom = false;
    zoomImage.hidden = true;
    zoomRetry.hidden = true;
    zoomStatus.textContent = 'جاري تحميل الصورة…';
    zoomOriginal.href = source;
    zoomImage.alt = alt;
    if (alt) zoomImage.removeAttribute('aria-hidden');
    else zoomImage.setAttribute('aria-hidden', 'true');
    if (zoomImage.src !== zoomOriginal.href || !zoomImage.complete || !zoomImage.naturalWidth) {
      zoomImage.src = source;
    } else {
      zoomImage.hidden = false;
      zoomStatus.textContent = '';
    }
  }
  bookingVisualButtons.forEach((button, index) => {
    button.addEventListener('click', () => {
      if (!sampleDialog.open || !bookingCustomerVisual || index === bookingVisualIndex) return;
      bookingVisualIndex = index;
      bookingVisualButtons.forEach((option, position) => {
        option.setAttribute('aria-pressed', String(position === index));
      });
      setZoomVisual(index ? bookingCenterVisual : bookingCustomerVisual);
      if (bookingVisualCurrent) bookingVisualCurrent.textContent = index ? 'الصورة ٢ من ٢: رسم رحلة المركز' : 'الصورة ١ من ٢: لقطة العميل';
    });
  });
  zoomImage.addEventListener('error', () => {
    if (!sampleDialog.open) return;
    retryingZoom = false;
    zoomImage.hidden = true;
    zoomRetry.hidden = false;
    zoomStatus.textContent = 'ما قدرنا نعرض الصورة. جرّب تحميلها مرة ثانية أو افتح الملف الأصلي.';
  });
  zoomImage.addEventListener('load', () => {
    if (!sampleDialog.open) return;
    retryingZoom = false;
    zoomImage.hidden = false;
    if (document.activeElement === zoomRetry) sampleDialog.querySelector('form button')?.focus({ preventScroll: true });
    zoomRetry.hidden = true;
    zoomStatus.textContent = '';
  });
  zoomRetry.addEventListener('click', () => {
    if (!sampleDialog.open || retryingZoom) return;
    retryingZoom = true;
    zoomStatus.textContent = 'جاري إعادة تحميل الصورة…';
    const source = zoomOriginal.href;
    zoomImage.removeAttribute('src');
    requestAnimationFrame(() => {
      if (sampleDialog.open && retryingZoom && zoomOriginal.href === source) zoomImage.src = source;
    });
  });
  sampleDialog.addEventListener('close', () => {
    if (sampleDialog.open) return;
    const trigger = zoomTrigger;
    zoomTrigger = null;
    bookingCustomerVisual = null;
    if (bookingVisualChooser) bookingVisualChooser.hidden = true;
    if (bookingVisualCurrent) bookingVisualCurrent.textContent = '';
    retryingZoom = false;
    zoomRetry.hidden = true;
    zoomImage.hidden = true;
    zoomImage.removeAttribute('src');
    if (trigger?.isConnected && !trigger.hidden &&
        (document.activeElement === document.body || sampleDialog.contains(document.activeElement))) {
      trigger.focus({ preventScroll: true });
    }
  });
  for (const link of document.querySelectorAll('.sample-grid [data-sample-original]')) {
    const source = link.getAttribute('href');
    if (!source?.startsWith('images/live/')) continue;
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey ||
          event.ctrlKey || event.shiftKey || event.altKey || sampleDialog.open) return;
      const figure = link.closest('figure');
      const name = link.closest('article')?.querySelector('h3')?.textContent.trim();
      zoomTitle.textContent = name ? 'معاينة: ' + name : 'معاينة الصورة';
      const snapshot = {
        source: link.href,
        caption: figure?.querySelector('[data-sample-caption]')?.textContent.trim() || '',
        alt: figure?.querySelector('img')?.alt || ''
      };
      bookingCustomerVisual = link.hasAttribute('data-booking-visual') ? snapshot : null;
      bookingVisualIndex = 0;
      if (bookingVisualChooser) bookingVisualChooser.hidden = !bookingCustomerVisual;
      if (bookingVisualCurrent) bookingVisualCurrent.textContent = bookingCustomerVisual ? 'الصورة ١ من ٢: لقطة العميل' : '';
      bookingVisualButtons.forEach((button, index) => button.setAttribute('aria-pressed', String(index === 0)));
      zoomCaption.textContent = snapshot.caption;
      try {
        sampleDialog.showModal();
      } catch {
        return;
      }
      event.preventDefault();
      zoomTrigger = link;
      setZoomVisual(snapshot);
    });
  }
}
