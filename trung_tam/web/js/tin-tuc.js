'use strict';
/* Khối Tin tức ngoài giờ ở Trang của tôi. Máy chủ quyết định có hiện không (tin_tuc.py): trong giờ làm, chưa bật, chưa có tin thì khối này trống hẳn */
(() => {
  const anh = (t, lon) => t.anh ? html`<img src="/tt/api/tin-tuc/anh?ma=${t.anh}" alt="" loading="lazy" ${lon ? html`width="640" height="360"` : html`width="120" height="80"`}>` : html`<i class="tin-khong">${icon('loa')}</i>`;
  const ngayTruoc = (s, n) => { const d = new Date(s + 'T12:00'); d.setDate(d.getDate() - n); return d.toLocaleDateString('sv'); };
  const luc = s => { const n = s.slice(0, 10), g = s.slice(11, 16), nay = homNay(); return n === nay ? `${g} hôm nay` : n === ngayTruoc(nay, 1) ? `${g} hôm qua` : `${g}, ${fmt.ngayNgan(s)}`; };
  const the = (t, i, dau) => html`<button type="button" class="tin-the ${dau ? 'dau' : ''}" data-tin="${i}">${anh(t, dau)}<span class="tin-chu"><em>${t.chu_de}</em><b>${t.tieu}</b>${t.tom ? html`<span class="tin-tom">${t.tom}</span>` : ''}<small>${t.bao}, ${luc(t.luc)}</small></span></button>`;

  const xem = t => App.modal({ tieuDe: t.chu_de, rong: 'tin-xem', than: html`${t.anh ? anh(t, true) : ''}<h3>${t.tieu}</h3><p class="mo">${t.bao}, đăng lúc ${fmt.gio(t.luc)}</p>${t.tom ? html`<p>${t.tom}</p>` : ''}<p class="mo tin-nguon">Tiêu đề, tóm tắt và ảnh của ${t.bao}.</p>` });

  const nhom = (ten, k, ds, co, goiY = []) => html`<fieldset class="tin-chon"><legend>${ten}</legend>${ds.map(([m, t]) => html`<label class="the-chon"><input type="checkbox" data-k="${k}" value="${m}" ${co.includes(m) ? 'checked' : ''}><span>${t}</span>${goiY.includes(m) ? html`<small class="mo">Gợi ý</small>` : ''}</label>`)}</fieldset>`;
  const chonTin = (D, xong) => App.modal({ tieuDe: 'Chọn tin bạn muốn xem', nut: 'Lưu lựa chọn',
    than: html`<p class="mo">Từ lần sau, tin chỉ lấy theo các chủ đề và báo bạn chọn. Đổi lại lúc nào cũng được.</p>${nhom('Chủ đề', 'chu_de', D.chu_de, D.chon?.chu_de || D.goi_y, D.goi_y)}${nhom('Trang báo', 'bao', D.bao, D.chon?.bao || D.bao.map(b => b[0]))}`,
    luu: async (_, d) => { const lay = k => $$(`[data-k=${k}]:checked`, d).map(i => i.value); await api.post('/tt/api/tin-tuc/chon', { chu_de: lay('chu_de'), bao: lay('bao') }); App.toast('Đã lưu lựa chọn'); xong(); } });

  /* Ảnh nặng: máy của Chủ hệ thống thu nhỏ giúp một lần, từ đó mọi người tải nhẹ */
  const thuGon = async ds => {
    if (!App.la('chu') || navigator.connection?.saveData) return;
    for (const t of ds.filter(t => t.anh)) {
      try { const r = await fetch('/tt/api/tin-tuc/anh?ma=' + t.anh), goc = await r.blob(); if (!r.ok || goc.size < 2e5) continue; const n = await thuNho(goc, 800); if (n.size < goc.size) await api.tep('/tt/api/tin-tuc/anh?ma=' + t.anh, n); } catch { return; }
    }
  };

  const veKhoi = (el, S) => {
    const { D, ds } = S, [dau, ...con] = ds, o = (a, b) => con.slice(a, b).map((t, i) => the(t, a + i + 1));
    ve(el, html`<section class="tin-khoi" aria-label="Tin tức ngoài giờ"><div class="tto-dau"><h2>${icon('loa')}Tin tức ngoài giờ</h2>${D.chon ? html`<button type="button" class="nut be" data-chon-tin>${icon('caidat')}Chọn chủ đề, báo</button>` : ''}</div>
      ${D.chon ? '' : html`<p class="tin-moi"><span>Đang hiện các chủ đề gợi ý. Chọn chủ đề và báo bạn thích để lần sau tin hợp với bạn hơn.</span><button type="button" class="nut be" data-chon-tin>Chọn chủ đề, báo</button></p>`}
      ${dau ? html`<div class="tin-luoi">${the(dau, 0, true)}<div class="tin-ds">${o(0, 6)}</div></div>${con.length > 6 ? html`<div class="tin-ds ba">${o(6)}</div>` : ''}` : html`<p class="mo tin-trong">Chưa có tin nào theo lựa chọn của bạn. Chọn thêm chủ đề hoặc báo để có tin.</p>`}
      ${ds.length < D.tong ? html`<button type="button" class="nut tin-them" data-them-tin>Xem thêm tin</button>` : ''}</section>`);
    $$('img', el).forEach(i => i.addEventListener('error', () => { i.outerHTML = String(html`<i class="tin-khong">${icon('loa')}</i>`); }, { once: true }));
  };
  const themTin = async (el, S) => {
    const T = await api.get('/tt/api/tin-tuc', { trang: S.trang + 1 }); if (!T.hien) return App.tinTuc(el);
    const co = new Set(S.ds.map(t => t.ma)); S.trang++; S.ds = [...S.ds, ...T.ds.filter(t => !co.has(t.ma))]; if (!T.ds.length) S.D.tong = S.ds.length;
    veKhoi(el, S); thuGon(T.ds);
  };

  App.tinTuc = async (el, giu) => {
    let D; try { D = await api.get('/tt/api/tin-tuc'); } catch { if (!giu) el.replaceChildren(); return; } /* không có mạng, máy chủ bận: ẩn, không báo lỗi */
    clearTimeout(el._hen);
    /* Tới giờ vào ca thì khối tự ẩn, tan ca thì tự hiện, không cần tải lại trang */
    if (D.doi) el._hen = setTimeout(() => el.isConnected && App.tinTuc(el), D.doi * 6e4 + 5e3);
    if (!D.hien) return el.replaceChildren();
    const lanDau = !el._tin; el._tin = { D, ds: D.ds, trang: 1 };
    veKhoi(el, el._tin); thuGon(D.ds);
    if (!lanDau) return;
    on(el, 'click', '[data-tin]', b => xem(el._tin.ds[+b.dataset.tin]));
    on(el, 'click', '[data-chon-tin]', () => chonTin(el._tin.D, () => App.tinTuc(el, true)));
    on(el, 'click', '[data-them-tin]', b => App.lam(b, () => themTin(el, el._tin)));
  };
})();
