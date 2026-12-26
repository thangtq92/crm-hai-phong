/* Xuất ảnh động (GIF) đúng như màn đang xem: canvas WebGL cộng lớp chữ HTML đè lên. Không thư viện.
   const b = await AnhDong({ goc, cv, ve, ten, giay, hinhGiay, rong, bo, tien }); AnhDong.tai(b, ten) */
(() => {
  'use strict';
  const LOI = 'Trình duyệt này chưa xuất được ảnh động. Hãy mở bằng Chrome hoặc Edge trên máy tính';
  const NS = 'http://www.w3.org/2000/svg', nhuong = () => new Promise(r => setTimeout(r, 0));
  // Ký tự XML không nhận, nửa cặp thay thế lẻ: bỏ để khỏi hỏng cả ảnh
  const sach = s => s.replace(/[\0-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]|[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, '');

  /* ---------- Lớp chữ: DOM -> SVG foreignObject -> Image ---------- */
  // Ảnh, phông cùng nguồn đổi sang data: vì trong ảnh SVG không tải được gì. Nguồn ngoài thì bỏ
  const kho = new Map();
  const nhung = u => {
    if (/^(data:|#)/i.test(u)) return Promise.resolve(u);
    if (!kho.has(u)) kho.set(u, (async () => {
      try {
        const d = new URL(u, document.baseURI); if (d.origin !== location.origin && d.protocol !== 'blob:') return '';
        const r = await fetch(d.href); if (!r.ok) return ''; const b = await r.blob();
        return await new Promise((k, h) => { const f = new FileReader(); f.onload = () => k(f.result); f.onerror = h; f.readAsDataURL(b); });
      } catch { return ''; }
    })());
    return kho.get(u);
  };
  const URL_CSS = /url\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|([^)"']*))\s*\)/g;
  const nhungCss = async (css, nen) => {
    const m = new Map(); for (const [t, a, b, c] of css.matchAll(URL_CSS)) { const u = (a ?? b ?? c).trim(); if (!/^(data:|#)/i.test(u)) m.set(t, u); }
    for (const [t, u] of m) { let d = ''; try { d = await nhung(new URL(u, nen).href); } catch { } css = css.split(t).join(`url("${d || 'data:,'}")`); }
    return css;
  };

  // Gom CSS một lần. @media mở sẵn theo trang, vì khung ảnh rộng khác trang; vw, vh đổi ra px cũng vì vậy
  async function gomCss() {
    const vw = innerWidth / 100, vh = innerHeight / 100;
    const doi = s => s.replace(/(?<![\w#.-])(-?(?:\d+\.?\d*|\.\d+))[dsl]?(vw|vh)\b/g, (_, n, d) => +(n * (d === 'vw' ? vw : vh)).toFixed(3) + 'px');
    const mo = async (luat, nen) => {
      let ra = '';
      for (const r of luat) {
        if (r instanceof CSSMediaRule) { if (matchMedia(r.conditionText).matches) ra += await mo(r.cssRules, nen); }
        else if (r instanceof CSSImportRule) { if (matchMedia(r.media.mediaText || 'all').matches) ra += await to(r.styleSheet); }
        else if (r instanceof CSSStyleRule || r instanceof CSSKeyframesRule || !r.cssRules) ra += await nhungCss(doi(r.cssText), nen) + '\n';
        else { const t = r.cssText; ra += t.slice(0, t.indexOf('{')) + '{\n' + await mo(r.cssRules, nen) + '}\n'; } // @container, @supports, @layer
      }
      return ra;
    };
    const to = async s => { let l; try { l = s && !s.disabled && s.cssRules; } catch { } return l ? mo(l, s.href || document.baseURI) : ''; };
    let css = ''; for (const s of [...document.styleSheets, ...(document.adoptedStyleSheets || [])]) if (matchMedia(s.media.mediaText || 'all').matches) css += await to(s);
    return css;
  }

  // Vỏ SVG: dựng lại chuỗi phần tử cha rỗng để bộ chọn và thừa kế vẫn đúng, chừa chỗ cho goc
  async function dungVo(goc, W, H, rong, cao) {
    const svg = document.createElementNS(NS, 'svg'), html = document.documentElement, at = (e, o) => { for (const k in o) e.setAttribute(k, o[k]); };
    for (const a of html.attributes) if (!/^(xmlns|on)/.test(a.name)) svg.setAttribute(a.name, a.value); // :root trong ảnh là thẻ svg này
    at(svg, { width: rong, height: cao, viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none' });
    svg.style.cssText += `;display:block!important;position:static!important;margin:0!important;padding:0!important;border:0!important;background:none!important;transform:none!important;filter:none!important;opacity:1!important;width:${rong}px!important;height:${cao}px!important;font-size:${getComputedStyle(html).fontSize}!important;`;
    for (const k of html.style) if (k.startsWith('--')) svg.style.setProperty(k, html.style.getPropertyValue(k));
    const st = document.createElementNS(NS, 'style');
    st.textContent = sach(await gomCss() + `
*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important}
[data-anh-cha]{display:contents!important}[data-anh-cha]::before,[data-anh-cha]::after{display:none!important}
[data-anh-an],[data-anh-an] *{visibility:hidden!important}[data-anh-an]{opacity:0!important}
[data-anh-goc]{position:absolute!important;inset:0 auto auto 0!important;width:${W}px!important;height:${H}px!important;min-width:0!important;max-width:none!important;min-height:0!important;max-height:none!important;margin:0!important;box-sizing:border-box!important;transform:none!important;border-radius:0!important;box-shadow:none!important;outline:0!important;background:none!important}`);
    const fo = document.createElementNS(NS, 'foreignObject'); at(fo, { x: 0, y: 0, width: W, height: H }); svg.append(st, fo);
    const cha = []; for (let e = goc.parentElement; e; e = e.parentElement) cha.unshift(e);
    let o = document.createElement('div'); o.setAttribute('style', `position:relative;width:${W}px;height:${H}px`); fo.append(o);
    for (const e of cha) { const c = e.cloneNode(false); c.setAttribute('data-anh-cha', ''); o.append(c); o = c; }
    o.append(document.createComment('ANH-GOC'));
    return new XMLSerializer().serializeToString(svg).split('<!--ANH-GOC-->').map(encodeURIComponent);
  }

  // Chép DOM ngay sau ve(), phần này phải đồng bộ
  function chep(goc, cv, bo) {
    const ban = goc.cloneNode(true), that = goc.querySelectorAll('*'), gia = ban.querySelectorAll('*'), so = new Map(); that.forEach((e, i) => so.set(e, gia[i])); so.set(goc, ban);
    ban.setAttribute('data-anh-goc', '');
    // Đang chuyển động CSS dở thì giữ đúng giá trị lúc chụp
    for (const a of goc.getAnimations?.({ subtree: true }) || []) {
      const t = a.effect?.target, c = so.get(t); if (!c || a.effect.pseudoElement) continue; const cs = getComputedStyle(t);
      const ds = a.transitionProperty ? [a.transitionProperty] : [...new Set(a.effect.getKeyframes().flatMap(Object.keys))].filter(k => !/^(offset|computedOffset|easing|composite)$/.test(k)).map(k => k.startsWith('--') ? k : k.replace(/[A-Z]/g, x => '-' + x.toLowerCase()));
      for (const k of ds) c.style.setProperty(k, cs.getPropertyValue(k), 'important');
    }
    for (const b of bo) for (const e of goc.querySelectorAll(b)) so.get(e).setAttribute('data-anh-an', '');
    that.forEach((e, i) => {
      const c = gia[i], t = e.localName;
      if (t === 'canvas') {
        const cs = getComputedStyle(e), x = e === cv || !e.width || !e.height ? c : document.createElement('img');
        if (x !== c) { for (const a of c.attributes) if (!/^(width|height)$/.test(a.name)) x.setAttribute(a.name, a.value); try { x.src = e.toDataURL(); } catch { } }
        for (const k of ['position', 'left', 'top', 'right', 'bottom', 'margin', 'opacity', 'transform', 'z-index', 'border-radius', 'float', 'flex']) x.style.setProperty(k, cs.getPropertyValue(k), 'important');
        x.style.setProperty('display', cs.display === 'inline' ? 'inline-block' : cs.display, 'important'); if (cs.display !== 'none') { x.style.setProperty('width', cs.width, 'important'); x.style.setProperty('height', cs.height, 'important'); }
        if (x === c) x.style.setProperty('visibility', 'hidden', 'important'); else c.replaceWith(x);
      } else if (t === 'input') { c.setAttribute('value', e.value); c.toggleAttribute('checked', e.checked); }
      else if (t === 'textarea') c.textContent = e.value;
      else if (t === 'option') c.toggleAttribute('selected', e.selected);
      else if (t === 'script' || t === 'iframe' || t === 'video') c.setAttribute('data-anh-an', '');
      else if (t === 'use') { // biểu tượng dùng chung nằm ngoài goc
        const id = (e.getAttribute('href') || e.getAttribute('xlink:href') || '').slice(1), n = id && document.getElementById(id);
        if (n && !goc.contains(n) && !ban.querySelector('#' + CSS.escape(id))) { const s = document.createElementNS(NS, 'svg'); s.setAttribute('style', 'position:absolute!important;width:0!important;height:0!important'); s.append(n.cloneNode(true)); ban.append(s); }
      }
    });
    return ban;
  }

  async function chuoiAnh(ban, vo) {
    for (const e of ban.querySelectorAll('img,image')) {
      const k = e.localName === 'img' ? 'src' : e.hasAttribute('href') ? 'href' : 'xlink:href', u = e.getAttribute(k); e.removeAttribute('srcset'); e.removeAttribute('loading');
      if (u && !u.startsWith('data:')) { const d = await nhung(u); if (d) e.setAttribute(k, d); else e.removeAttribute(k); }
    }
    for (const e of [ban, ...ban.querySelectorAll('[style*="url("]')]) { const s = e.getAttribute('style'); if (s?.includes('url(')) e.setAttribute('style', await nhungCss(s, document.baseURI)); }
    return 'data:image/svg+xml;charset=utf-8,' + vo[0] + encodeURIComponent(sach(new XMLSerializer().serializeToString(ban))) + vo[1];
  }
  const napAnh = src => new Promise((k, h) => { const a = new Image(); a.onload = () => k(a); a.onerror = () => h(new Error(LOI)); a.src = src; });

  /* ---------- Bảng màu chung: cắt trung vị trên khối màu, chọn khối lệch nhiều nhất ---------- */
  // Tra 6 bit mỗi kênh (18 bit): 5 bit làm nền tối chuyển màu thành từng vòng thấy rõ
  const BIT = 6, LECH = 8 - BIT, SO = 1 << 3 * BIT;
  const oMau = (r, g, b) => r >> LECH << 2 * BIT | g >> LECH << BIT | b >> LECH;
  function demMau(tk, d, buoc) { for (let i = 0; i < d.length; i += 4 * buoc) { const j = 4 * oMau(d[i], d[i + 1], d[i + 2]); tk[j]++; tk[j + 1] += d[i]; tk[j + 2] += d[i + 1]; tk[j + 3] += d[i + 2]; } }
  function bangMau(tk, toiDa) {
    const ds = []; for (let i = 0; i < SO; i++) { const n = tk[4 * i]; if (n) ds.push([tk[4 * i + 1] / n, tk[4 * i + 2] / n, tk[4 * i + 3] / n, n ** .6]); } // căn bớt để màu nhấn ít điểm vẫn có chỗ
    const do_ = h => {
      let w = 0; const s = [0, 0, 0], q = [0, 0, 0]; for (const p of h.d) { w += p[3]; for (let k = 0; k < 3; k++) { s[k] += p[k] * p[3]; q[k] += p[k] * p[k] * p[3]; } }
      h.tb = s.map(x => x / w); const v = q.map((x, k) => x - s[k] * s[k] / w); h.k = v.indexOf(Math.max(...v)); h.e = h.d.length > 1 ? v[0] + v[1] + v[2] : -1; return h;
    };
    const hop = [do_({ d: ds })];
    while (hop.length < toiDa) {
      let m = 0; for (let i = 1; i < hop.length; i++) if (hop[i].e > hop[m].e) m = i; const h = hop[m]; if (h.e <= 0) break;
      const k = h.k, nho = [], lon = []; for (const p of h.d) (p[k] <= h.tb[k] ? nho : lon).push(p); if (!lon.length || !nho.length) { h.e = -1; continue; }
      hop[m] = do_({ d: nho }); hop.push(do_({ d: lon }));
    }
    return hop.map(h => h.tb.map(Math.round));
  }

  /* ---------- GIF89a ---------- */
  function ghi() { let b = new Uint8Array(1 << 20), n = 0; return { so(...x) { for (const v of x) this.b(v); }, b(v) { if (n === b.length) { const c = new Uint8Array(n * 2); c.set(b); b = c; } b[n++] = v; }, hai(v) { this.so(v & 255, v >> 8); }, het: () => b.subarray(0, n) }; }

  // LZW 8 bit, từ điển băm mở 16384 ô
  const KHOA = new Int32Array(16384), MA = new Uint16Array(16384);
  function lzw(ra, px, n) {
    const khoi = new Uint8Array(255); let kn = 0, dem = 0, nb = 0, rong = 9, sau = 258;
    const xa = () => { ra.b(kn); for (let i = 0; i < kn; i++) ra.b(khoi[i]); kn = 0; };
    const viet = m => { dem |= m << nb; nb += rong; while (nb >= 8) { khoi[kn++] = dem & 255; dem >>>= 8; nb -= 8; if (kn === 255) xa(); } };
    ra.b(8); KHOA.fill(-1); viet(256); let t = px[0];
    for (let i = 1; i < n; i++) {
      const c = px[i], k = t << 8 | c; let h = (k * 40503 >>> 4) & 16383; while (KHOA[h] !== k && KHOA[h] !== -1) h = h + 1 & 16383;
      if (KHOA[h] === k) { t = MA[h]; continue; }
      viet(t); t = c;
      if (sau === 4096) { viet(256); KHOA.fill(-1); rong = 9; sau = 258; } else { if (sau === 1 << rong) rong++; KHOA[h] = k; MA[h] = sau++; }
    }
    viet(t); if (sau === 1 << rong && rong < 12) rong++; viet(257); if (nb) khoi[kn++] = dem & 255; if (kn) xa(); ra.b(0);
  }

  async function maHoa(khung, W, H, hinhGiay, bang, bao) {
    const ra = ghi(), TRONG = 255, tra = new Int16Array(SO).fill(-1), px = new Uint8Array(W * H), hien = new Uint8Array(W * H), R = new Uint8Array(256), G = new Uint8Array(256), B = new Uint8Array(256);
    bang.forEach((m, i) => { [R[i], G[i], B[i]] = m; });
    const gan = (o, r, g, b) => { let t = 0, x = 1e9; for (let i = 0; i < bang.length; i++) { const a = R[i] - r, c = G[i] - g, e = B[i] - b, d = 3 * a * a + 6 * c * c + e * e; if (d < x) { x = d; t = i; } } return tra[o] = t; };
    for (const c of 'GIF89a') ra.b(c.charCodeAt(0)); ra.hai(W); ra.hai(H); ra.so(0xf7, 0, 0); for (let i = 0; i < 256; i++) ra.so(R[i], G[i], B[i]);
    ra.so(0x21, 0xff, 11); for (const c of 'NETSCAPE2.0') ra.b(c.charCodeAt(0)); ra.so(3, 1, 0, 0, 0);
    for (let f = 0; f < khung.length; f++) {
      const d = khung[f]; khung[f] = null; let x0 = W, x1 = -1, y0 = H, y1 = -1;
      for (let y = 0, i = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, i++, j += 4) {
        const r = d[j], g = d[j + 1], b = d[j + 2], h = hien[i];
        // So với màu ĐANG hiện trên ảnh, nên sai lệch không cộng dồn thành vệt
        if (f) { const u = R[h] - r, v = G[h] - g, w = B[h] - b; if (3 * u * u + 6 * v * v + w * w <= 160) { px[i] = TRONG; continue; } }
        const o = oMau(r, g, b), m = tra[o] < 0 ? gan(o, r, g, b) : tra[o];
        if (f && m === h) { px[i] = TRONG; continue; }
        px[i] = hien[i] = m; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; y1 = y;
      }
      if (x1 < 0) { x0 = x1 = y0 = y1 = 0; } // không đổi gì: một điểm trong suốt để giữ nhịp
      const w = x1 - x0 + 1, h = y1 - y0 + 1; for (let y = 0; y < h; y++) px.copyWithin(y * w, (y0 + y) * W + x0, (y0 + y) * W + x0 + w); // chỉ ghi vùng có đổi
      ra.so(0x21, 0xf9, 4, 4 | (f ? 1 : 0)); ra.hai(Math.round((f + 1) * 100 / hinhGiay) - Math.round(f * 100 / hinhGiay)); ra.so(TRONG, 0);
      ra.b(0x2c); ra.hai(x0); ra.hai(y0); ra.hai(w); ra.hai(h); ra.b(0); lzw(ra, px, w * h);
      bao(f + 1); await nhuong();
    }
    ra.b(0x3b); return ra.het();
  }

  /* ---------- Ghép lại ---------- */
  let ban = false;
  async function AnhDong({ goc, cv, ve, ten = 'anh-dong.gif', giay = 4, hinhGiay = 10, rong, bo = [], tien }) {
    if (ban) throw new Error('Đang tạo ảnh động, vui lòng chờ xong rồi bấm lại');
    ban = true;
    try {
      const W = goc.offsetWidth, H = goc.offsetHeight; if (!W || !H) throw new Error('Màn hình đang ẩn nên chưa tạo được ảnh động');
      rong = Math.round(rong || (W < 720 ? Math.min(720, W * 2) : Math.min(900, W))); const cao = Math.round(H * rong / W), n = Math.max(1, Math.round(giay * hinhGiay)), bao = i => tien?.(i, 2 * n);
      const hinh = document.createElement('canvas'); hinh.width = rong; hinh.height = cao; const g = hinh.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high';
      await document.fonts?.ready; const vo = await dungVo(goc, W, H, rong, cao), khung = [], tk = new Float64Array(4 * SO);
      for (let i = 0; i < n; i++) {
        if (goc.offsetWidth !== W || goc.offsetHeight !== H) throw new Error('Khung màn vừa đổi kích thước. Hãy bấm xuất lại');
        // Từ ve() tới chep() phải liền một mạch: sang tác vụ khác là canvas WebGL đã bị xóa
        ve(1000 / hinhGiay);
        const cs = getComputedStyle(goc), k = goc.getBoundingClientRect(), c = cv.getBoundingClientRect(), t = rong / k.width;
        g.globalAlpha = 1; g.fillStyle = '#fff'; g.fillRect(0, 0, rong, cao); g.fillStyle = cs.backgroundColor; g.fillRect(0, 0, rong, cao);
        g.globalAlpha = +getComputedStyle(cv).opacity; g.drawImage(cv, (c.left - k.left) * t, (c.top - k.top) * t, c.width * t, c.height * t); g.globalAlpha = 1;
        const lop = chep(goc, cv, bo), anh = await napAnh(await chuoiAnh(lop, vo));
        if (!i && goc.innerText.trim()) { // lớp chữ rỗng nghĩa là trình duyệt không vẽ được, thà báo lỗi
          const th = document.createElement('canvas'); th.width = rong; th.height = cao; const q = th.getContext('2d', { willReadFrequently: true }); q.drawImage(anh, 0, 0, rong, cao);
          const d = q.getImageData(0, 0, rong, cao).data; let co = false; for (let j = 3; j < d.length && !co; j += 4) co = d[j] > 0; if (!co) throw new Error(LOI);
        }
        g.drawImage(anh, 0, 0, rong, cao); const d = g.getImageData(0, 0, rong, cao).data; khung.push(d);
        if (i % Math.ceil(n / 8) === 0 || i === n - 1) demMau(tk, d, 3); // khung mẫu cho bảng màu
        bao(i + 1); await nhuong();
      }
      const gif = await maHoa(khung, rong, cao, hinhGiay, bangMau(tk, 255), i => bao(n + i));
      return new File([gif], ten, { type: 'image/gif' });
    } catch (e) { throw e.name === 'SecurityError' ? new Error(LOI) : e; } finally { ban = false; }
  }
  AnhDong.tai = (blob, ten = blob.name || 'anh-dong.gif') => {
    const u = URL.createObjectURL(blob), a = document.createElement('a'); a.href = u; a.download = /\.gif$/i.test(ten) ? ten : ten + '.gif'; a.hidden = true;
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 30000);
  };
  window.AnhDong = AnhDong;
})();
