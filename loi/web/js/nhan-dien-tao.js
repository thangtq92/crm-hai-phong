'use strict';
/* Hộp tạo, sửa bộ nhận diện riêng: tải logo, đọc bảng màu từ ảnh, PDF, mã dán vào, chọn màu Chính, Nhấn, Phụ và kiểu dáng */
(() => {
  const VAI = [['chinh', 'Màu chính', 'Nút, đường dẫn, thanh bên'], ['nhan', 'Màu nhấn', 'Vạch, biểu tượng đang chọn'], ['phu', 'Màu phụ', 'Biểu đồ']];
  const KIEU = [['bo', 'Bo góc'], ['ben', 'Thanh bên'], ['phong', 'Kiểu chữ'], ['nen', 'Nền'], ['be_mat', 'Khối']];
  const hex = v => '#' + v.map(x => Math.round(x).toString(16).padStart(2, '0')).join('');
  /* Chỉ nhận ảnh điểm: svg chạy được mã nên không nhận. Đọc loại từ mấy byte đầu, không tin tên tệp */
  const loaiTep = async t => { const b = new Uint8Array(await t.slice(0, 12).arrayBuffer()), c = String.fromCharCode(...b); return c.startsWith('%PDF') ? 'pdf' : c.startsWith('\x89PNG') || c.startsWith('\xff\xd8\xff') || (c.startsWith('RIFF') && c.slice(8) === 'WEBP') ? 'anh' : ''; };
  const veAnh = async (t, lon, min) => {
    let a; try { a = await createImageBitmap(t); } catch { throw new Error('Không mở được ảnh này. Thử tệp khác'); }
    const k = Math.min(1, lon / Math.max(a.width, a.height)), c = document.createElement('canvas'); c.width = Math.max(1, Math.round(a.width * k)); c.height = Math.max(1, Math.round(a.height * k));
    const g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingEnabled = min; g.imageSmoothingQuality = 'high'; g.drawImage(a, 0, 0, c.width, c.height); a.close(); return [c, g];
  };
  /* Đếm màu trong ảnh, gộp màu gần nhau, bỏ trắng, đen, xám trừ khi ảnh chỉ có thế */
  const mauAnh = async t => {
    const [c, g] = await veAnh(t, 260, false), p = g.getImageData(0, 0, c.width, c.height).data, dem = new Map(); let tong = 0;
    for (let i = 0; i < p.length; i += 4) { if (p[i + 3] < 200) continue; tong++; const k = p[i] >> 4 << 8 | p[i + 1] >> 4 << 4 | p[i + 2] >> 4, m = dem.get(k) || [0, 0, 0, 0]; m[0]++; m[1] += p[i]; m[2] += p[i + 1]; m[3] += p[i + 2]; dem.set(k, m); }
    const xam = m => Math.max(...m.v) - Math.min(...m.v) < 20;
    let ds = [...dem.values()].filter(m => m[0] > tong * .005).map(m => ({ n: m[0], v: [m[1] / m[0], m[2] / m[0], m[3] / m[0]] })).sort((a, b) => b.n - a.n);
    ds = ds.some(m => !xam(m)) ? ds.filter(m => !xam(m)) : ds.filter(m => Math.min(...m.v) < 240);
    const ra = []; for (const m of ds) if (ra.length < 12 && ra.every(x => Math.hypot(...x.v.map((y, i) => y - m.v[i])) > 38)) ra.push(m);
    return ra.map(m => hex(m.v));
  };
  /* Thêm màu mới vào dãy, bỏ màu gần trùng với màu đã có */
  const themMau = (co, moi) => { const ra = [], v = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); for (const m of [...co, ...moi]) if (ra.length < 18 && ra.every(x => Math.hypot(...v(x).map((y, i) => y - v(m)[i])) > 14)) ra.push(m); return ra; };
  const docTep = async t => {
    const l = await loaiTep(t);
    if (!l) throw new Error('Chỉ nhận PDF hoặc ảnh PNG, JPG, WebP');
    if (t.size > 11.5e6) throw new Error('Tệp quá lớn, tối đa 11 MB. Chụp riêng trang bảng màu rồi tải ảnh lên');
    return l === 'pdf' ? (await api.tep('/api/nhan_dien/doc', t)).mau : mauAnh(t);
  };
  const gonLogo = async t => { const [c] = await veAnh(t, 420, true); const ra = k => new Promise(x => c.toBlob(x, k, .9)); const a = await ra('image/png'); return a.size < 140000 ? a : ra('image/webp'); };

  /* d: câu trả lời GET /api/nhan_dien. b: bộ làm gốc, có ma là sửa. do_: phần đang nhập dở khi quay lại từ xem thử */
  App.ND.tao = (d, b, do_) => {
    const S = do_ || { ma: b?.ma || '', ten: b?.ten || '', logo: b?.logo || '', logoSrc: b ? App.ND.anhLogo(b) : '', tep: null, mau: [], ...Object.fromEntries([...VAI, ...KIEU].map(([k]) => [k, b?.[k] || d.co_san[0][k]])) };
    let chon = 'chinh', kq = null, lan = 0;
    const goi = () => Object.fromEntries([...VAI, ...KIEU].map(([k]) => [k, S[k]]));
    const h = App.modal({
      tieuDe: S.ma ? 'Sửa bộ nhận diện' : 'Tạo bộ nhận diện riêng', rong: 'rong', nut: 'Lưu bộ này', huongDan: 'cai-dat.nhan-dien',
      than: html`<div class="bnd-tao"><div>
        <section><h3>1. Logo</h3><div class="bnd-tep"><span data-logo-xem></span><label class="nut">${icon('len')}<span data-logo-chu>Tải logo</span><input type="file" data-logo accept="image/png,image/jpeg,image/webp" aria-label="Tải logo"></label><button type="button" class="nut phu" data-bo-logo>Bỏ logo</button></div><p class="mo nho-chu">PNG, JPG hoặc WebP. Nên dùng bản nền trong suốt.</p></section>
        <section><h3>2. Màu</h3><div class="bnd-tep"><label class="nut">${icon('len')}<span>Tải bảng màu (ảnh hoặc PDF)</span><input type="file" data-bang accept="image/png,image/jpeg,image/webp,application/pdf" aria-label="Tải bảng màu"></label></div>
          <div class="bnd-dan"><input type="text" data-dan maxlength="2000" placeholder="Hoặc dán mã: #1b3a6b, rgb(201, 169, 97)" aria-label="Dán mã màu"><button type="button" class="nut" data-doc>Đọc mã</button></div>
          <div data-mau></div><div class="bnd-vai">${VAI.map(([k, t, mo]) => html`<div data-vai="${k}"><button type="button" title="${mo}">${t}</button><span><input type="color" data-c="${k}" aria-label="${t}, bảng chọn"><input type="text" data-h="${k}" maxlength="7" autocomplete="off" spellcheck="false" aria-label="${t}, mã màu"></span></div>`)}</div></section>
        <section><h3>3. Kiểu dáng</h3><div class="luoi">${KIEU.map(([k, t]) => o(t, html`<select name="${k}">${d.kieu[k].map(([m, ten]) => html`<option value="${m}" ${S[k] === m ? 'selected' : ''}>${ten}</option>`)}</select>`))}${o('Tên bộ', html`<input name="ten" maxlength="40" value="${S.ten}" placeholder="Ví dụ: Nhận diện 2027">`)}</div></section></div>
        <aside class="bnd-xem"><div data-hinh></div><div data-noi role="status"></div><button type="button" class="nut" data-thu>Xem thử trên màn thật</button></aside></div>`,
      luu: async f => {
        if (!f.ten.trim()) { $('[name=ten]', h).focus(); throw new Error('Đặt tên cho bộ nhận diện'); }
        if (S.tep) { S.logo = (await api.tep('/api/anh', S.tep)).ma; S.tep = null; }
        const r = await api.post('/api/nhan_dien/luu', { ...goi(), ma: S.ma, ten: f.ten, logo: S.logo });
        App.toast(r.ma === d.dang ? 'Đã lưu. Tải lại trang để thấy màu mới' : 'Đã lưu. Bấm Dùng để áp dụng cho dự án'); App.lamMoi();
      },
    });
    const veMau = () => {
      ve($('[data-mau]', h), S.mau.length ? html`<p class="mo nho-chu" style="margin-top:10px">Bấm một màu để đặt làm <b>${VAI.find(v => v[0] === chon)[1]}</b></p><div class="bnd-o">${S.mau.map(m => html`<button type="button" data-lay="${m}" style="background:${m}" title="${m}" aria-label="Lấy màu ${m}"></button>`)}</div>` : '');
      for (const v of $$('[data-vai]', h)) { v.classList.toggle('chon', v.dataset.vai === chon); $('button', v).setAttribute('aria-pressed', v.dataset.vai === chon); }
    };
    const veLogo = () => { ve($('[data-logo-xem]', h), S.logoSrc ? html`<img src="${S.logoSrc}" alt="Logo đang chọn">` : ''); $('[data-bo-logo]', h).hidden = !S.logoSrc; $('[data-logo-chu]', h).textContent = S.logoSrc ? 'Đổi logo' : 'Tải logo'; };
    const tinh = async () => {
      const l = ++lan; if (l > 1 || do_) h.dispatchEvent(new Event('doi-anh')); /* đóng hộp thì hỏi trước */
      for (const [k] of VAI) { $(`[data-c=${k}]`, h).value = S[k]; const i = $(`[data-h=${k}]`, h); if (i !== document.activeElement) i.value = S[k]; }
      try { const r = await api.post('/api/nhan_dien/tinh', goi()); if (l !== lan || !h.isConnected) return; kq = r; }
      catch (e) { if (l === lan) ve($('[data-noi]', h), html`<p class="nhac do">${e.message}</p>`); return; }
      ve($('[data-hinh]', h), App.ND.hinh(kq.bien, { logo: S.logoSrc, chan: S.phong === 'co-chan' }));
      ve($('[data-noi]', h), html`${kq.canh.map(t => html`<p class="nhac vang">${icon('canh')}<span>${t}</span></p>`)}${kq.noi.map(t => html`<p class="nhac">${t}</p>`)}`);
    };
    const tinhTre = tre(tinh, 180), nhanMau = ds => {
      S.mau = themMau(ds, S.mau);
      VAI.forEach(([k], i) => { if (ds[i]) S[k] = ds[i]; }); chon = 'chinh'; veMau(); tinh();
      App.toast(`Tìm thấy ${ds.length} màu, đã đặt thử ba màu đầu`);
    };
    const tuTep = async (i, viec) => { const t = i.files[0]; i.value = ''; if (!t) return; const n = i.closest('label'); n.classList.add('dang-gui'); try { await viec(t); } catch (e) { App.toast(e.message, 'loi'); } finally { n.classList.remove('dang-gui'); } };
    on(h, 'change', '[data-logo]', i => tuTep(i, async t => {
      if (await loaiTep(t) !== 'anh') throw new Error('Logo chỉ nhận ảnh PNG, JPG hoặc WebP. Tệp SVG hãy lưu lại thành PNG');
      if (t.size > 11.5e6) throw new Error('Ảnh quá lớn, tối đa 11 MB');
      S.tep = await gonLogo(t); S.logoSrc = URL.createObjectURL(S.tep); veLogo();
      const ds = await mauAnh(t); if (S.mau.length || S.ma) { S.mau = themMau(S.mau, ds); veMau(); tinh(); } else if (ds.length) nhanMau(ds); else tinh();
    }));
    on(h, 'change', '[data-bang]', i => tuTep(i, async t => { const ds = await docTep(t); if (!ds.length) throw new Error('Không thấy màu nào rõ trong ảnh. Dán mã màu vào ô bên dưới'); nhanMau(ds); }));
    on(h, 'click', '[data-bo-logo]', () => { S.logo = S.logoSrc = ''; S.tep = null; veLogo(); tinh(); });
    const doc = () => { const i = $('[data-dan]', h); if (i.value.trim()) App.lam($('[data-doc]', h), async () => nhanMau((await api.tep('/api/nhan_dien/doc', new Blob([i.value]))).mau)); };
    on(h, 'click', '[data-doc]', doc); on(h, 'keydown', '[data-dan]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); doc(); } });
    on(h, 'click', '[data-lay]', n => { S[chon] = n.dataset.lay; chon = VAI[(VAI.findIndex(v => v[0] === chon) + 1) % 3][0]; veMau(); tinh(); });
    on(h, 'click', '[data-vai] button', n => { chon = n.closest('[data-vai]').dataset.vai; veMau(); });
    on(h, 'input', '[data-c]', i => { S[i.dataset.c] = i.value; tinhTre(); });
    on(h, 'input', '[data-h]', i => { const v = i.value.trim().toLowerCase(); if (/^#[0-9a-f]{6}$/.test(v)) { S[i.dataset.h] = v; tinhTre(); } });
    on(h, 'change', '[data-h]', i => { i.value = S[i.dataset.h]; });
    on(h, 'change', 'select', i => { S[i.name] = i.value; tinh(); }); on(h, 'input', '[name=ten]', i => { S.ten = i.value; });
    on(h, 'click', '[data-thu]', () => { if (!kq) return; h.dong(); App.ND.thu({ ten: S.ten || 'bộ đang tạo', css: kq.css, logoSrc: S.logoSrc }, () => App.ND.tao(d, null, S)); });
    veLogo(); veMau(); tinh();
  };
})();
