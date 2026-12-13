const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const main = fs.readFileSync(path.join(__dirname, '../js/main.js'), 'utf8');
const start = main.indexOf("const lightbox =");
const end = main.indexOf("if (lightbox) {", start);
const controller = main.slice(start, end);

test('a delayed preload cannot replace the current gallery image', () => {
  const image = { style: {} };
  const lightbox = {
    classList: new Set(),
    querySelector: () => null,
    setAttribute: () => {},
  };
  lightbox.classList.remove = lightbox.classList.delete;
  lightbox.classList.contains = lightbox.classList.has;
  const images = [];
  const bodyClasses = { add() {}, remove() {} };
  const context = vm.createContext({
    document: {
      getElementById: id => ({ 'project-lightbox': lightbox, 'lightbox-img': image })[id],
      body: { classList: bodyClasses },
    },
    Image: class { constructor() { images.push(this); } },
  });
  vm.runInContext(controller, context);
  vm.runInContext("openLightbox([{src: 'old.webp'}, {src: 'new.webp'}]); currentGalleryIndex = 1; updateLightboxImage();", context);
  images[1].onload();
  images[0].onload();
  assert.equal(image.src, 'new.webp');

  vm.runInContext("currentGalleryIndex = 0; updateLightboxImage(); closeLightbox();", context);
  images[2].onload();
  assert.equal(image.src, 'new.webp');
});
