'use strict';
/* Kho tri thức: tài liệu, sổ số liệu (số nào được dùng), câu cấm và ô soi chữ trước khi gửi khách */
(() => {
  const MUC = { tl: ['Tài liệu', 'tài liệu'], kt: ['Tài liệu kỹ thuật', 'tài liệu kỹ thuật'], so: ['Sổ số liệu', 'số liệu'], cam: ['Câu cấm', 'câu cấm'], bh: ['Bài học', 'bài học'] };
  const tab = (dang, so) => Object.entries(MUC).map(([k, [t]]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === dang)}">${t} ${dem(so[k] || 0)}</button>`);
  const TT = { dung: ['Được dùng', 't3'], cho: ['Cần bằng chứng', 't1'], lech: ['Lệch, chờ khách chốt', 'do'] };
  App.page('tri-thuc', {
    ten: 'Kho tri thức', icon: 'hop',
    async render(el, q) {
      if (q.tab === 'bh') return DvBh.man(el, q, tab);
      if (q.tab === 'kt') return DvKt.man(el, q, tab);
      const loai = MUC[q.tab] ? q.tab : 'tl'; let L = { q: '', tt: '', tg: DvKy.doc('tri-' + loai, q), trang: 1 }, moi = soDong(), d;
      ve(el, html`<div class="dau"><h1>Kho tri thức</h1><div class="nhom-nut">${loai === 'tl' && App.duocVao('san-xuat') ? html`<a class="nut" href="#san-xuat?loai=tu_lieu">${icon('kho')}Tư liệu dự án</a>` : ''}${App.co('tri_sua') ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm ${MUC[loai][1]}</button>` : ''}</div></div>
        <div class="tab gach" role="group" aria-label="Phần" data-tab></div>
        ${loai === 'cam' ? html`<form class="tm-the dv-soi" data-soi><h3>${icon('tim')}<span>Soi trước khi gửi khách</span></h3><textarea name="nd" rows="4" maxlength="20000" placeholder="Dán bài viết, kịch bản, email vào đây" aria-label="Đoạn chữ cần soi"></textarea><div><button class="nut chinh">Soi câu cấm</button><span data-kq role="status"></span></div></form>` : ''}
        <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm trong ${MUC[loai][0].toLowerCase()}" aria-label="Tìm" enterkeyhint="search">${DvKy.o('tri-' + loai, L.tg)}${loai === 'so' ? chon('tt', Object.entries(TT).map(([k, v]) => [k, v[0]]), '', { rong: 'Tất cả tình trạng', nhan: 'Tình trạng' }) : ''}</div>${DvKy.dong('tri-' + loai)}<div class="bang the" data-bang></div>`);
      const bang = $('[data-bang]', el), sua1 = r => d.sua ? html`<td class="goc-the phai-chu"><button type="button" class="nut-icon" data-viec="${r.id}" aria-label="Thao tác với ${r.ten}">${icon('ba_cham')}</button></td>` : '';
      const HANG = {
        tl: [['Tài liệu', 'Ghi chú', 'Cập nhật'], r => html`<td class="dau-the"><a href="${r.nguon}" target="_blank" rel="noopener noreferrer"><b>${r.ten}</b></a></td><td data-nhan="Ghi chú" class="xuong">${r.nd || html`<span class="mo">Không có</span>`}</td>`],
        so: [['Số liệu', 'Giá trị', 'Nguồn', 'Tình trạng', 'Cập nhật'], r => html`<td class="dau-the"><b>${r.ten}</b></td><td data-nhan="Giá trị" class="xuong">${r.nd}</td><td data-nhan="Nguồn">${/^https?:\/\/\S+$/.test(r.nguon) ? html`<a href="${r.nguon}" target="_blank" rel="noopener noreferrer">Mở nguồn</a>` : r.nguon || html`<span class="mo">Chưa có</span>`}</td><td data-nhan="Tình trạng"><span class="dv-tt ${TT[r.tt][1]}">${TT[r.tt][0]}</span></td>`],
        cam: [['Không được viết', 'Viết thay bằng', 'Cập nhật'], r => html`<td class="dau-the"><b>${r.ten}</b></td><td data-nhan="Viết thay bằng" class="xuong">${r.nd || html`<span class="mo">Chưa gợi ý</span>`}</td>`],
      }[loai];
      const tai = async () => {
        d = await App.nap(bang, () => api.get('/api/dv/tri', { loai, ...L, moi_trang: moi })); DvKy.cap(el, 'tri-' + loai, L.tg, 'ngày cập nhật');
        ve($('[data-tab]', el), html`${tab(loai, d.so)}`);
        veEm(bang, html`${phanTrang(d)}${d.ds.length ? html`<table><thead><tr>${HANG[0].map(t => html`<th>${t}</th>`)}${d.sua ? html`<th><span class="an-chu">Thao tác</span></th>` : ''}</tr></thead><tbody>${d.ds.map(r => html`<tr>${HANG[1](r)}<td data-nhan="Cập nhật">${fmt.ngay(r.updated)}</td>${sua1(r)}</tr>`)}</tbody></table>`
          : trong(L.q || L.tt || L.tg ? 'Không có mục nào khớp' : `Chưa có ${MUC[loai][1]} nào`, L.q || L.tt || L.tg ? '' : { tl: 'Gắn link tài liệu gốc để cả đội dùng chung một bản.', so: 'Ghi số được phép dùng và nguồn, để không ai viết sai số của khách.', cam: 'Ghi những câu khách không cho viết. Ô soi ở trên dùng danh sách này.' }[loai])}`);
      };
      on(el, 'click', '[data-phan]', b => App.diToi('tri-thuc', { tab: b.dataset.phan }));
      on(el, 'input', '[name=q]', tre(() => { L.q = $('[name=q]', el).value.trim(); L.trang = 1; tai(); }));
      on(el, 'change', '[name=tg]', s => { L.tg = s.value; L.trang = 1; tai(); });
      on(el, 'change', '[name=tt]', s => { L.tt = s.value; L.trang = 1; tai(); });
      on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
      on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; L.trang = 1; tai(); });
      on(el, 'click', '[data-them]', () => sua(loai));
      on(el, 'click', '[data-viec]', b => { const r = d.ds.find(x => x.id === +b.dataset.viec); App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => sua(loai, r) }, { ten: 'Bỏ', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Bỏ "${r.ten}"?`, { nut: 'Bỏ', nguy: true, giaiThich: 'Mục này không còn hiện trong kho.' })) await App.lam(null, async () => { await api.post('/api/dv/tri/bo', { id: r.id }); await App.lamMoi(); }, 'Đã bỏ'); } }]); });
      on(el, 'submit', '[data-soi]', (f, e) => { e.preventDefault(); App.lam($('button', f), async () => {
        const kq = await api.post('/api/dv/tri/soi', { nd: App.form(f).nd });
        ve($('[data-kq]', f), !kq.so_cau ? html`<span class="mo">Chưa có câu cấm nào để so.</span>` : kq.thay.length ? html`<span class="qua-han">Có ${kq.thay.length} câu cấm: ${kq.thay.map((c, i) => html`${i ? ', ' : ''}<b>${c}</b>`)}</span>` : html`<span class="dv-sach">Không thấy câu cấm nào trong ${kq.so_cau} câu. Người duyệt vẫn cần đọc lại.</span>`);
      }); });
      await tai();
    },
  });

  function sua(loai, r) {
    const chu = (ten, name, dai, gt, them) => o(ten, html`<input name="${name}" maxlength="${dai}" autocomplete="off" value="${gt || ''}">`, them), dai = (ten, them) => o(ten, html`<textarea name="nd" rows="3" maxlength="4000">${r?.nd || ''}</textarea>`, them);
    const than = { tl: () => html`${chu('Tên tài liệu', 'ten', 160, r?.ten, { bat: true })}${chu('Link', 'nguon', 500, r?.nguon, { bat: true, goi: 'Link tài liệu gốc, bắt đầu bằng https://' })}${dai('Ghi chú')}`,
      so: () => html`${chu('Tên số liệu', 'ten', 160, r?.ten, { bat: true })}${dai('Giá trị', { bat: true })}${chu('Nguồn', 'nguon', 500, r?.nguon, { goi: 'Link hoặc tên tài liệu có số này' })}${o('Tình trạng', chon('tt', Object.entries(TT).map(([k, v]) => [k, v[0]]), r?.tt || 'cho'))}`,
      cam: () => html`${chu('Câu không được viết', 'ten', 160, r?.ten, { bat: true })}${dai('Viết thay bằng')}` }[loai];
    App.modal({ tieuDe: `${r ? 'Sửa' : 'Thêm'} ${MUC[loai][1]}`, rong: 'nho', than: html`<div class="luoi mot">${than()}</div>`, luu: async f => { await Dv.khiLech(api.post('/api/dv/tri', { ...f, loai, ...(r ? { id: r.id, updated: r.updated } : {}) })); App.toast('Đã lưu'); await App.lamMoi(); } });
  }
})();
