// Thử khung sáng của ảnh có số trên trình duyệt thật, mọi bài. Dùng: node thu-khung-sang.cjs <thư mục đã dựng>. kiem.py tự gọi.
// Thoát 0: đạt; 1: hỏng; 3: máy không có Playwright nên chưa thử. Ảnh không cần tải: khổ lấy từ width, height trong trang.
let chromium; try { ({ chromium } = require('playwright')); } catch { process.exit(3); }
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const D = path.resolve(process.argv[2]), bai = fs.readdirSync(D).filter(x => x.endsWith('.html') && fs.readFileSync(path.join(D, x), 'utf8').includes('class="khung-hinh"'));

// Chạy trong trang: trả về danh sách chỗ hỏng
const xet = () => {
  document.documentElement.style.scrollBehavior = 'auto';
  const hong = [], thay = li => { const r = li.getBoundingClientRect(); return r.bottom <= innerHeight + 1 && [r.top + 6, r.bottom - 6].every(y => li.contains(document.elementFromPoint(r.x + r.width / 2, y))); };
  document.querySelectorAll('.hinh').forEach(h => {
    const ten = h.querySelector('img').getAttribute('src'), khung = h.querySelector('.khung-hinh'), so = [...khung.querySelectorAll('i')], muc = [...h.querySelectorAll('.cham li')];
    so.forEach((s, j) => {
      s.scrollIntoView({ block: 'center' });
      const r = s.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
      document.elementFromPoint(x, y)?.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
      if (!muc[j].classList.contains('sang')) hong.push(`${ten}: bấm số ${j + 1} mà mục ${j + 1} không sáng`);
      document.querySelector('dialog')?.close(); document.body.click();
    });
    muc.forEach((li, j) => {
      const y0 = scrollY + li.getBoundingClientRect().top; let ro = false;
      for (let y = 70; y < innerHeight - 40 && !ro; y += 20) { scrollTo(0, y0 - y); ro = thay(li); }
      if (!ro) hong.push(`${ten}: mục ${j + 1} bị che, cuộn kiểu gì cũng không đọc được`);
    });
    if (getComputedStyle(khung).position === 'sticky') {
      scrollBy(0, muc[0].getBoundingClientRect().top - 110); so[0].click();
      if (!thay(muc[0])) hong.push(`${ten}: chạm số 1 mà mục 1 vẫn khuất sau ảnh`);
      document.body.click();
    }
  });
  return hong;
};

(async () => {
  let br; try { br = await chromium.launch(); } catch { process.exit(3); }
  const hong = [];
  const mo = async o => { const p = await (await br.newContext(o)).newPage(); p.on('pageerror', e => hong.push('lỗi console: ' + e.message)); await p.route('**/*.jpg', () => { }); return p; };
  const den = (p, b) => p.goto(pathToFileURL(path.join(D, b)).href, { waitUntil: 'domcontentloaded' });
  for (const [ten, o] of [['1300', { viewport: { width: 1300, height: 850 } }], ['390', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }]]) {
    const p = await mo(o);
    for (const b of bai) { await den(p, b); await p.evaluate(() => new Promise(x => requestAnimationFrame(() => requestAnimationFrame(x)))); hong.push(...(await p.evaluate(xet)).map(x => `${ten} ${x}`)); }
  }
  // Cửa sổ hẹp, ảnh đứng lại: Tab tới, lùi về mục nào cũng thấy mục đó
  const p = await mo({ viewport: { width: 700, height: 900 }, reducedMotion: 'reduce' }); await den(p, bai[0]);
  const n = await p.evaluate(() => { document.querySelector('.khung-hinh').focus(); return document.querySelector('.hinh').querySelectorAll('.cham li').length; });
  for (let k = 0; k < 2 * n - 1; k++) {
    await p.keyboard.press(k < n ? 'Tab' : 'Shift+Tab'); await p.waitForTimeout(60);
    if (!await p.evaluate(() => { const l = document.querySelector('.cham li.sang'), r = l?.getBoundingClientRect(); return l && l === document.activeElement && l.contains(document.elementFromPoint(r.x + r.width / 2, r.y + 8)); })) hong.push(`700 phím Tab lần ${k + 1}: mục đang chọn không thấy`);
  }
  // Mục không có số trên ảnh: không được lỗi
  await p.evaluate(() => { const h = document.querySelector('.hinh').cloneNode(true); h.querySelectorAll('i').forEach(x => x.remove()); h.querySelector('.lop-sang').remove(); document.querySelector('.hinh').replaceWith(h); });
  await p.addScriptTag({ path: path.join(D, fs.readdirSync(D).find(x => /^trang.*\.js$/.test(x))) });
  await p.evaluate(() => document.querySelector('.cham li').click());
  await br.close();
  if (!bai.length) hong.push('không thấy bài nào có ảnh');
  console.log(hong.length ? hong.length + ' chỗ hỏng: ' + hong.slice(0, 8).join('; ') : bai.length + ' bài đạt');
  process.exit(hong.length ? 1 : 0);
})();
