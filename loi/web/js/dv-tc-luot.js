'use strict';
/* Trợ lý chuyên môn, tab Đang chạy và lịch sử: danh sách lượt, bấm một lượt thì mở sơ đồ luồng (dv-tc-mot.js) ngay trong tab.
   Tc.mini(l) sơ đồ thu nhỏ của một lượt, dùng chung với tab Chờ duyệt. */
(() => {
  const L = { tt: '', skill: '', cua: 'toi', q: '', trang: 1, moi_trang: 20 }; let E, d, luot = 0;
  /* Các bước theo thứ tự, hai người kiểm đứng chồng nhau vì chạy cùng lúc */
  Tc.mini = l => {
    const cot = []; for (const b of l.buoc || []) { if (b.k === 'may') continue; const s = String(b.k).startsWith('soi'), c = cot.at(-1); if (s && c?.s) c.ds.push(b); else cot.push({ s, ds: [b] }); }
    const xong = (l.buoc || []).filter(b => Tc.ttBuoc(b.tt) === 'xong').length;
    return html`<span class="tc-dai" role="img" aria-label="Xong ${xong} trên ${(l.buoc || []).length} bước">${cot.map(c => html`<span>${c.ds.map(b => html`<i class="${Tc.ttBuoc(b.tt)}" title="${Tc.buoc(b.k)[0]}"></i>`)}</span>`)}</span>`;
  };
  const dangO = l => { const b = (l.buoc || []).filter(x => Tc.ttBuoc(x.tt) === 'dang').map(x => Tc.buoc(x.k)[0]); return b.length ? `${b.join(', ')} đang làm` : l.tt === 'cho_ai' ? 'Chờ tới lượt' : ''; };
  const dong = l => html`<article class="tc-dong" data-id="${l.id}"><button type="button" data-luot="${l.id}"><span class="tc-dong-ten"><b>${l.de || l.ten_skill}</b><small>${[l.ten_skill, l.vong > 1 && `vòng ${l.vong}`, l.ten_nguoi, fmt.gio(l.tao)].filter(Boolean).join(', ')}</small></span>
    <span class="tc-dong-luong">${Tc.mini(l)}<small>${dangO(l)}</small></span><span class="tc-dong-diem">${Tc.diem(l.diem, { nang: l.loi_nang })}${l.loi_nang ? Tc.chip(`${l.loi_nang} lỗi nặng`, 'do') : ''}${l.lech && so1(l.lech) ? Tc.chip('Kiểm lệch nhau', 'cam') : ''}</span><span class="tc-dong-tt">${Tc.nhanTt(l)}<small class="so">${l.usd ? Tc.usd(l.usd) : ''}</small></span></button></article>`;
  const so1 = x => Array.isArray(x) ? x.length : !!x;
  const dangLoc = () => L.tt || L.skill || L.q;
  const veDs = noi => veEm(noi, html`${phanTrang({ tong: d.tong, trang: d.trang || L.trang, moi: d.moi_trang || L.moi_trang })}${d.ds.length ? d.ds.map(dong) : dangLoc() ? trong('Không có lượt nào khớp', 'Bỏ bớt bộ lọc để thấy thêm.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`) : trong('Chưa có lượt nào', 'Chọn một skill, viết việc cần làm rồi bấm Chạy. Kết quả đã kiểm chéo hiện ở đây.', html`<button type="button" class="nut chinh" data-sang="dung">Dùng skill</button>`)}`);
  const tai = async (ngam = false) => {
    const l = ++luot, noi = $('[data-ds]', E);
    try { const r = await (ngam ? Tc.get('/luot', L) : Tc.taiCham(noi, () => App.nap(noi, () => Tc.get('/luot', L)), Tc.cho('dong', 6))); if (l !== luot) return; d = r; veDs(noi); }
    catch (e) { if (l === luot && !ngam) ve(noi, Tc.loi(e)); }
  };
  const locTt = () => html`${[['', 'Tất cả'], ['dang', 'Đang chạy'], ['cho_duyet', 'Chờ duyệt'], ['dat', 'Đạt'], ['tra_lai', 'Trả lại'], ['hong', 'Bị hỏng']].map(([k, t]) => html`<button type="button" data-tt="${k}" aria-pressed="${String(L.tt === k)}">${t}</button>`)}`;

  Tc.TAB.luot = {
    ten: 'Đang chạy, lịch sử', L,
    async dung(el, q) {
      E = el; if (q.tt != null) L.tt = Tc.TT[q.tt] ? q.tt : '';
      const het = App.co('xem_het') || Tc.duyet(); if (!het) L.cua = 'toi'; else if (q.cua === 'het' || q.cua === 'toi') L.cua = q.cua;
      ve(el, html`<div data-ds-luot><div class="loc dv-loc" data-khong-gom><input type="search" name="q" placeholder="Tìm trong lượt đã chạy" aria-label="Tìm" enterkeyhint="search" value="${L.q}">${chon('skill', Tc.d().skill.map(s => [s.ma, s.ten]), L.skill, { rong: 'Mọi skill', nhan: 'Skill' })}${het ? chon('cua', [['toi', 'Của tôi'], ['het', 'Cả dự án']], L.cua, { nhan: 'Của ai' }) : ''}</div><div class="tab tc-tt" role="group" aria-label="Tình trạng">${locTt()}</div><div class="tc-ds" data-ds></div></div><div data-mot hidden></div>`);
      const dat = o2 => { Object.assign(L, { trang: 1 }, o2); $$('[data-tt]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tt === L.tt))); return tai(); };
      on(el, 'input', '.loc [name=q]', tre(i => dat({ q: i.value.trim() }))); on(el, 'change', '.loc select', s => dat({ [s.name]: s.value }));
      on(el, 'click', '[data-tt]', b => dat({ tt: b.dataset.tt })); on(el, 'click', '[data-ds] .phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); }); on(el, 'change', '.phan-trang [name=moi]', s => dat({ moi_trang: +s.value }));
      on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; $('[name=skill]', el).value = ''; dat({ q: '', skill: '', tt: '' }); });
      on(el, 'click', '[data-ds] [data-luot]', b => Tc.moLuot(+b.dataset.luot)); on(el, 'click', '[data-ds] [data-tc-lai]', () => tai()); on(el, 'click', '[data-ds] [data-sang]', b => Tc.sangTab(b.dataset.sang));
      const hoi = setInterval(() => { if (!el.isConnected) return clearInterval(hoi); if (!document.hidden && !el.hidden && !$('[data-ds-luot]', el).hidden && d?.ds.some(Tc.dangChay)) tai(true); }, 4000);
      if (q.luot) await Tc.TAB.luot.hien(q); else await tai();
    },
    /* Quay lại tab, hoặc vừa mở, vừa đóng một lượt */
    async hien(q = {}) {
      const mot = $('[data-mot]', E), ds = $('[data-ds-luot]', E); ds.hidden = !!q.luot; mot.hidden = !q.luot;
      if (q.luot) return Tc.veLuot(mot, +q.luot); Tc.dongLuot?.(); ve(mot, ''); await tai(!!d);
    },
  };
})();
