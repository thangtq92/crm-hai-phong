'use strict';
/* Cảnh nền cổng đăng nhập: cảng Hải Phong lúc bình minh. Chín tia nắng và mặt sóng trong logo thành các luồng sáng chạy ra khơi.
   Phần đứng yên (trời, phố, cầu, cần cẩu) vẽ một lần vào ảnh đệm, mỗi khung hình chỉ vẽ phần chuyển động. Tự dừng khi canvas bị gỡ hoặc thẻ bị ẩn. */
window.canhCang = cv => {
  const c = cv.getContext('2d'), dem = document.createElement('canvas'), yen = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const VANG = '255,205,112', XANH = '92,200,255', NGA = '255,246,224', TAU = Math.PI * 2;
  let W, H, hep, X, Y, R, cau, tau, luoi, truoc = 0;
  const BAC = [VANG, XANH].map(m => Array.from({ length: 21 }, (_, i) => `rgba(${m},${i / 20})`)); // màu điểm sóng tính sẵn, khỏi ghép chuỗi hàng nghìn lần mỗi khung
  let thua = 1, nang_ = 0; // máy yếu: tự thưa điểm sóng
  /* Số ngẫu nhiên cố định, lần nào mở cũng ra đúng một thành phố */
  const gieo = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
  const doc = (g, y0, y1, ...m) => { const k = g.createLinearGradient(0, y0, 0, y1); m.forEach(([p, s]) => k.addColorStop(p, s)); return k; };
  const tron = (g, x, y, r, ...m) => { const k = g.createRadialGradient(x, y, 0, x, y, r); m.forEach(([p, s]) => k.addColorStop(p, s)); return k; };

  const pho = (g, r, tu, den, cao, mau, mat) => { // một dãy nhà, càng xa mặt trời càng cao
    for (let x = tu; x < den;) {
      const w = W * (hep ? .03 : .013) * (.7 + r() * 1.3), xa = Math.min(1, Math.abs(x + w / 2 - X) / (W * .42)), h = cao * (.16 + xa * .84) * (.4 + r() * .6), y = Y - h;
      g.fillStyle = mau; g.fillRect(x, y, w + 1, h + 1);
      if (r() > .72) g.fillRect(x + w * .46, y - h * .22, Math.max(1, w * .07), h * .22);
      if (mat) for (let j = y + 5; j < Y - 5; j += 6) for (let i = x + 3; i < x + w - 3; i += 5) if (r() > .62) { g.fillStyle = `rgba(${r() > .3 ? VANG : XANH},${.25 + r() * .6})`; g.fillRect(i, j, 2, 2.6); }
      x += w + (r() > .8 ? w * .5 : 0);
    }
  };
  const canCau = (g, x, k, huong) => { // cần cẩu giàn ở bến
    const u = v => v * k; g.save(); g.translate(x, Y); g.scale(huong, 1); g.strokeStyle = '#06182f'; g.lineCap = 'round';
    const duong = (w, ...p) => { g.lineWidth = Math.max(1, u(w)); g.beginPath(); p.forEach(([a, b], i) => g[i ? 'lineTo' : 'moveTo'](u(a), -u(b))); g.stroke(); };
    duong(3.4, [-16, 0], [-12, 62], [-8, 100]); duong(3.4, [18, 0], [14, 62], [-8, 100]); duong(2.4, [-14, 30], [16, 30]); duong(4.6, [-46, 62], [92, 62]); duong(1.5, [-8, 100], [54, 63]); duong(1.5, [-8, 100], [90, 63]); duong(1.5, [-8, 100], [-44, 63]);
    duong(1.3, [46, 62], [46, 36]); g.fillStyle = '#e0922f'; g.fillRect(u(38), -u(36), u(17), u(8)); g.fillStyle = '#0a2340'; g.fillRect(-u(44), -u(72), u(22), u(11));
    g.fillStyle = '#ff6b4a'; for (const [a, b] of [[-8, 102], [92, 65]]) { g.beginPath(); g.arc(u(a), -u(b), Math.max(1.4, u(2)), 0, TAU); g.fill(); }
    g.restore();
  };
  const nen = () => {
    const g = dem.getContext('2d'), r = gieo(20261227), cao = Math.min(H * .2, W * .2);
    g.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0);
    g.fillStyle = doc(g, 0, Y, [0, '#040d20'], [.38, '#0a2450'], [.72, '#17539a'], [.92, '#4a8fc9'], [1, '#f2b765']); g.fillRect(0, 0, W, Y + 1);
    g.fillStyle = doc(g, Y, H, [0, '#1b5c9c'], [.14, '#0e3c74'], [.5, '#08244c'], [1, '#040f24']); g.fillRect(0, Y, W, H - Y);
    g.fillStyle = tron(g, X, Y, Math.max(W * .42, H * .5), [0, 'rgba(255,196,96,.85)'], [.18, 'rgba(255,158,76,.42)'], [.5, 'rgba(255,140,90,.1)'], [1, 'rgba(255,140,90,0)']); g.fillRect(0, 0, W, H);
    for (let i = 0; i < (hep ? 40 : 110); i++) { g.fillStyle = `rgba(255,255,255,${r() * .55})`; const s = .6 + r() * 1.1; g.fillRect(r() * W, r() * r() * Y * .6, s, s); }
    g.fillStyle = tron(g, X, Y, R * 1.02, [0, '#fffaf0'], [.6, '#ffe9b4'], [.97, '#ffc766'], [1, 'rgba(255,199,102,0)']); g.beginPath(); g.arc(X, Y, R, Math.PI, 0); g.fill();
    pho(g, r, 0, W, cao * .8, 'rgba(22,70,124,.75)');
    pho(g, r, 0, X - cau.nua * 1.1, cao, '#0a2648', 1); pho(g, r, X + cau.nua * 1.1, W, cao, '#0a2648', 1);
    /* Cầu dây văng vắt ngang mặt trời */
    g.strokeStyle = '#0a2140'; g.lineCap = 'butt'; g.lineWidth = Math.max(2.5, cau.cao * .045); g.beginPath(); g.moveTo(X - cau.nua * 1.5, cau.y); g.lineTo(X + cau.nua * 1.5, cau.y); g.stroke();
    for (const s of [-1, 1]) {
      const tx = X + s * cau.nua * .52, dinh = Y - cau.cao; g.lineWidth = Math.max(2.5, cau.cao * .05); g.beginPath(); g.moveTo(tx - 4, Y); g.lineTo(tx, dinh); g.lineTo(tx + 4, Y); g.stroke();
      g.lineWidth = 1; for (let i = 1; i <= 8; i++) for (const h of [-1, 1]) { g.beginPath(); g.moveTo(tx, dinh + i * cau.cao * .035); g.lineTo(tx + h * i * cau.nua * .062, cau.y); g.stroke(); }
    }
    const k = Math.min(H / 640, W / 760) * (hep ? .8 : .95); for (const [x, s, h] of hep ? [[.13, .9, 1], [.88, .8, -1]] : [[.045, 1.25, 1], [.125, 1.1, 1], [.2, .92, 1], [.72, .85, -1]]) canCau(g, W * x, k * s, h);
    g.fillStyle = 'rgba(255,226,170,.55)'; g.fillRect(0, Y - .5, W, 1.2);
  };

  const co = () => {
    const b = cv.getBoundingClientRect(); if (!b.width || !b.height) return false;
    const d = Math.min(devicePixelRatio || 1, 1.5); W = b.width; H = b.height; hep = W < 700;
    cv.width = dem.width = Math.round(W * d); cv.height = dem.height = Math.round(H * d);
    X = W * (hep ? .5 : .49); Y = H * .6; R = H < 420 ? H * .14 : Math.min(W * .085, H * .13);
    cau = { nua: R * 2.5, cao: R * 1.12, y: Y - R * .2 }; tau = W * .3;
    luoi = Array.from({ length: hep ? 16 : 30 }, (_, i, n = hep ? 16 : 30) => 13 ** (1 - i / (n - 1))); // độ xa từng hàng điểm sóng, 13 = chân trời
    nen(); return true;
  };
  /* Điểm trên mặt nước: làn ngang k, độ xa z */
  const cham = (k, z, t) => [X + k * W * .062 / z * (1 + (13 - z) * .012), Y + (H - Y) * 1.04 / z + Math.sin(k * .55 + t * 1.1 + z) * Math.cos(z * 1.7 - t * .9) * H * .013 / z ** .8];

  const ve = t => {
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'source-over'; c.drawImage(dem, 0, 0); c.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0);
    c.globalCompositeOperation = 'lighter'; c.lineCap = 'round';
    /* Chín tia nắng: vệt sáng bắn ra không ngừng */
    const xa = Math.hypot(W, H) * .62;
    for (let i = 0; i < 9; i++) {
      const g = Math.PI * (.045 + i * .11375), a = Math.cos(g), b = -Math.sin(g), mo = H < 420 ? .8 : i > 4 ? .3 : 1, /* bên trái có khẩu hiệu: tia dịu lại cho dễ đọc; cảnh nằm trên: tia dừng trước logo */
        dai = H < 420 ? Math.min(xa * .8, (Y - 88) / Math.max(.01, -b)) : xa * (i % 2 ? .78 : 1), k = c.createLinearGradient(X + a * R * 1.2, Y + b * R * 1.2, X + a * dai, Y + b * dai);
      k.addColorStop(0, `rgba(${VANG},${.5 * mo})`); k.addColorStop(.5, `rgba(${VANG},${.14 * mo})`); k.addColorStop(1, `rgba(${VANG},0)`);
      const h = .02, p = (r, s) => [X + r * Math.cos(g + s), Y - r * Math.sin(g + s)]; c.fillStyle = k; c.beginPath(); c.moveTo(...p(R * 1.25, -h * .5)); c.lineTo(...p(dai, -h)); c.lineTo(...p(dai, h)); c.lineTo(...p(R * 1.25, h * .5)); c.fill();
      for (let j = 0; j < 4; j++) {
        const u = (t * (.1 + (i * 7 % 5) * .012) + j / 4 + i * .137) % 1, r1 = R * 1.3 + (dai - R) * u, r0 = Math.max(R * 1.3, r1 - dai * .11), m = Math.sin(u * Math.PI) * .95 * mo, mau = (i + j) % 3 ? VANG : NGA;
        c.strokeStyle = `rgba(${mau},${m})`; c.lineWidth = 1.2 + u * 2; c.beginPath(); c.moveTo(X + a * r0, Y + b * r0); c.lineTo(X + a * r1, Y + b * r1); c.stroke();
      }
    }
    /* Mặt biển bằng điểm sáng */
    for (const z of luoi) {
      const n = Math.ceil(z * (hep ? 9 : 9)), s = Math.max(1, 2.5 / z ** .5), mo = Math.min(1, .2 + 1.5 / z);
      for (let k = -n; k <= n; k += thua) {
        const [x, y] = cham(k * (hep ? 1.6 : 1), z, t); if (x < -4 || x > W + 4 || y > H) continue;
        const nang = Math.max(0, 1 - Math.abs(x - X) / (R * 1.5 + (y - Y) * .35)), nhay = .55 + .45 * Math.sin(k * .55 + t * 1.1 + z);
        c.fillStyle = nang > .02 ? BAC[0][Math.round(mo * (.3 + nang * .7) * nhay * 20)] : BAC[1][Math.round(mo * .62 * nhay * 20)]; c.fillRect(x - s / 2, y - s / 2, s, s);
      }
    }
    /* Luồng hàng, luồng tin từ chân trời tỏa ra và ngược về */
    for (let i = -5; i <= 5; i++) {
      const lan = i * (hep ? 1.5 : 1.75) + .4, mau = i % 2 ? XANH : VANG; c.lineWidth = 1; c.strokeStyle = `rgba(${mau},.2)`; c.beginPath();
      for (let q = 0; q <= 22; q++) { const [x, y] = cham(lan, 13 ** (1 - q / 22), t); c[q ? 'lineTo' : 'moveTo'](x, y); } c.stroke();
      for (let j = 0; j < 3; j++) {
        let u = (t * (.12 + (Math.abs(i) * 3 % 4) * .016) + j / 3 + i * .211 + 5) % 1; const ve_ = i % 2 ? 1 - u : u, chieu = i % 2 ? 1 : -1;
        for (let q = 0; q < 9; q++) {
          const v = ve_ + chieu * q * .011, w = v + chieu * .012; if (v < 0 || v > 1.02 || w < 0) continue;
          const z = 13 ** (1 - v), [x, y] = cham(lan, z, t), [x2, y2] = cham(lan, 13 ** (1 - w), t); c.strokeStyle = `rgba(${q ? mau : NGA},${(1 - q / 9) * Math.min(1, u * 6, (1 - u) * 6)})`; c.lineWidth = Math.max(1, 4.4 / z ** .75) * (1 - q / 14); c.beginPath(); c.moveTo(x, y); c.lineTo(x2, y2); c.stroke();
        }
      }
    }
    /* Xe chạy trên cầu, đèn phố nhấp nháy */
    for (let i = 0; i < 12; i++) { const s = i % 2 ? 1 : -1, u = (t * (.05 + i % 3 * .012) + i / 12) % 1, x = X + s * (u * 2 - 1) * cau.nua * 1.5; c.fillStyle = s > 0 ? `rgba(${NGA},.95)` : 'rgba(255,112,72,.95)'; c.fillRect(x, cau.y - 3.4 + (s > 0 ? 0 : 1.6), 5, 1.6); }
    c.globalCompositeOperation = 'source-over';
    /* Tàu hàng rời cảng */
    const k = Math.min(H / 700, 1.3) * (hep ? .5 : 1), tx = (tau + t * 5) % (W + 300 * k) - 150 * k, ty = Y + H * (hep ? .05 : .045) + Math.sin(t * .8) * 1.2; c.save(); c.translate(tx, ty); c.scale(k, k);
    c.fillStyle = 'rgba(3,14,32,.35)'; c.beginPath(); c.ellipse(0, 9, 96, 4, 0, 0, TAU); c.fill();
    const MAU = ['#e0922f', '#2f7fc4', '#c9d6e6', '#c4553a', '#1f8f8a']; for (let i = 0; i < 11; i++) for (let j = 0; j < 2 + (i * 5 % 3); j++) { c.fillStyle = MAU[(i * 3 + j * 2) % 5]; c.fillRect(-62 + i * 12, -14 - j * 7, 11.2, 6.2); }
    c.fillStyle = '#dfe8f3'; c.fillRect(-82, -38, 15, 31); c.fillStyle = '#ffd98c'; c.fillRect(-80, -34, 11, 3); c.fillStyle = '#071a34'; c.beginPath(); c.moveTo(-92, -8); c.lineTo(88, -8); c.lineTo(78, 9); c.lineTo(-86, 9); c.fill(); c.fillStyle = '#b8452f'; c.fillRect(-86, 6, 165, 3); c.restore();
  };
  if (!co()) return;
  const vong = luc => {
    if (!cv.isConnected) return ro.disconnect();
    if (luc - truoc >= 24 && !document.hidden) { truoc = luc; const d = performance.now(); ve(luc / 1000); nang_ = nang_ * .9 + (performance.now() - d) * .1; if (nang_ > 14 && thua < 3) { thua++; nang_ = 0; } }
    requestAnimationFrame(vong);
  };
  const ro = new ResizeObserver(() => { const b = cv.getBoundingClientRect(); if (Math.abs(b.width - W) > 1 || Math.abs(b.height - H) > 1) { co(); ve(performance.now() / 1000); } }); ro.observe(cv);
  ve(performance.now() / 1000); if (!yen) requestAnimationFrame(vong);
};
