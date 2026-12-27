'use strict';
/* Màn Mục tiêu, giao việc: khung màn, các tab, và tab Mục tiêu. Hộp đặt mục tiêu ở mt-dat.js, việc ở giao-viec.js, viec-phieu.js, viec-bang.js, bộ mẫu ở viec-mau.js */
const MT = {
  MUC: { kip: ['Kịp nhịp', 'tot'], cham: ['Hơi chậm', 'chu-y'], nguy: ['Chậm nhiều', 'xau'], chua: ['Chưa có số', 'dung'], sau: ['Chưa bắt đầu', 'dung'] },
  quanLy: () => App.la('chu', 'lanh_dao') || !!App.me.ns.ql,
  datDuoc: () => App.la('chu', 'lanh_dao'),
  so: (v, dv) => v == null ? 'chưa có' : Number(v).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + (dv ? (dv === '%' ? '' : ' ') + dv : ''),
  chuQuy: q => `Quý ${q[5]}/${q.slice(0, 4)}`,
  congQuy: (q, n) => { const k = +q.slice(0, 4) * 4 + +q[5] - 1 + n; return `${Math.floor(k / 4)}-${k % 4 + 1}`; },
  nhan: m => html`<span class="tt ${MT.MUC[m][1]}">${MT.MUC[m][0]}</span>`,
  thanh: (p, muc, nhip) => html`<span class="mt-thanh ${muc}" role="img" aria-label="Đi được ${p ?? 0}% đường tới đích, thời gian đã qua ${nhip}%"><i style="width:${p ?? 0}%"></i>${nhip > 0 && nhip < 100 ? html`<s style="left:${nhip}%"></s>` : ''}</span>`,
  /* "Từ 18% xuống đích 12%" */
  tuDen: k => k.an ? 'Con số chỉ người của dự án thấy' : `Từ ${MT.so(k.dau, k.dv)} ${k.dich < k.dau ? 'xuống' : 'lên'} đích ${MT.so(k.dich, k.dv)}`,
  nguon: k => k.nguon ? `CRM tự lấy${k.du_an ? ', ' + k.du_an : ', mọi dự án'}` : 'Nhập tay',
  mat: n => n ? chuDau(n.ten, 'be', n) : '',
};
App.MT = MT; /* Chat nội bộ mở hộp giao việc, phiếu việc qua đây */
(() => {
  const TEN = { toi: 'Việc của tôi', 'muc-tieu': 'Mục tiêu', giao: 'Bảng việc', tong: 'Tổng hợp', 'phan-hoi': 'Phản hồi việc', mau: 'Mẫu làm theo' };
  const motKq = (k, D) => html`<li class="mt-kq" data-kq="${k.id}"><button type="button" class="mt-hang" data-mo-kq aria-expanded="false"><span class="mt-ten"><b>${k.ten}</b><small>${MT.tuDen(k)}. ${MT.nguon(k)}</small></span>
      ${MT.thanh(k.p, k.muc, D.nhip)}<span class="mt-nay"><b class="so">${k.an ? (k.p == null ? '–' : k.p + '%') : k.nay == null ? '' : MT.so(k.nay, k.dv)}</b>${MT.nhan(k.muc)}</span></button>
    <div class="mt-duoi">${MT.mat(k.ai)}<span>${k.ai?.ten || 'Chưa có ai đứng tên'}</span><small class="${k.viec.tre ? 'mt-tre' : 'mo'}">${k.viec.mo ? `${k.viec.mo} việc chưa xong${k.viec.tre ? `, ${k.viec.tre} trễ` : ''}` : k.viec.xong ? `${k.viec.xong} việc đã xong` : 'Chưa có việc nào'}</small>
      ${k.nhap && D.nhip > 0 ? html`<button type="button" class="nut be" data-nhap="${k.id}">${icon('sua')}Nhập số</button>` : ''}${MT.quanLy() ? html`<button type="button" class="nut be" data-giao-kq="${k.id}">${icon('them')}Giao việc</button>` : ''}</div>
    ${k.loi && k.muc !== 'sau' ? html`<p class="nho-chu mt-loi">${icon('canh')}${k.loi}</p>` : ''}<div class="mt-viec-kq" data-viec-kq hidden></div></li>`;
  const motMt = (m, D) => html`<section class="khoi mt-khoi"><header><div class="mt-vong ${m.muc}" style="--p:${m.p ?? 0}"><b class="so">${m.p == null ? '–' : m.p + '%'}</b></div><div><h2>${m.ten}</h2><p>${m.ai?.ten || ''} chịu trách nhiệm ${MT.nhan(m.muc)}${m.thieu && m.p != null ? html`<small class="mo">${m.thieu} kết quả chưa có số, chưa tính vào</small>` : ''}</p></div>
      ${D.sua ? html`<button type="button" class="nut-icon" data-sua-mt="${m.id}" aria-label="Sửa mục tiêu ${m.ten}">${icon('ba_cham')}</button>` : ''}</header><ul>${m.kq.map(k => motKq(k, D))}</ul></section>`;

  const TAB = {
    async 'muc-tieu'(el, q) {
      const D = await api.get('/tt/api/muc-tieu', q.quy ? { quy: q.quy } : {}), tim = id => D.ds.flatMap(m => m.kq).find(k => k.id === +id), truoc = D.quy < D.nay;
      const dai = soNgay(D.tu, D.den) + 1, con = Math.max(0, soNgay(homNay(), D.den));
      ve(el, html`<div class="loc mt-loc"><div class="ns-thang"><button type="button" class="nut-icon" data-quy="-1" aria-label="Quý trước">${icon('trai')}</button><b class="so">${MT.chuQuy(D.quy)}</b><button type="button" class="nut-icon" data-quy="1" aria-label="Quý sau">${icon('phai')}</button></div>
          <p class="mt-nhip">${D.quy > D.nay ? `Bắt đầu ${fmt.ngay(D.tu)}, dài ${dai} ngày` : truoc ? 'Quý đã xong' : html`Đã qua <b class="so">${D.nhip}%</b> quý, còn ${con} ngày. <span><i></i>Vạch đứng là nhịp thời gian</span>`}</p>
          ${D.sua && !truoc && D.ds.length && D.ds.length < 3 ? html`<button type="button" class="nut" data-dat>${icon('them')}Đặt mục tiêu</button>` : ''}</div>
        ${D.ds.length ? D.ds.map(m => motMt(m, D)) : html`<div class="khoi">${trong(`${MT.chuQuy(D.quy)} chưa có mục tiêu`, D.sua && !truoc ? 'Đặt tối đa 3 mục tiêu cho cả quý. Mỗi mục tiêu có 2 tới 4 kết quả đo bằng số.' : 'Giám đốc đặt xong thì mục tiêu hiện ở đây.', html`${D.sua && !truoc ? html`<button type="button" class="nut chinh" data-dat>${icon('them')}Đặt mục tiêu đầu tiên</button>` : ''} <button type="button" class="nut" data-xem-mau>Xem mẫu làm theo</button>`)}</div>`}`);
      on(el, 'click', '[data-quy]', b => App.diToi('muc-tieu', { tab: 'muc-tieu', quy: MT.congQuy(D.quy, +b.dataset.quy) }));
      on(el, 'click', '[data-dat]', () => MT.dat(D)); on(el, 'click', '[data-xem-mau]', () => App.diToi('muc-tieu', { tab: 'mau' }));
      on(el, 'click', '[data-nhap]', b => MT.nhapSo(tim(b.dataset.nhap)));
      on(el, 'click', '[data-giao-kq]', b => MT.giao({ kq_id: +b.dataset.giaoKq, ai: tim(b.dataset.giaoKq).ai?.id }));
      on(el, 'click', '[data-sua-mt]', b => { const m = D.ds.find(i => i.id === +b.dataset.suaMt); App.menu(b, [{ ten: 'Sửa mục tiêu', icon: 'sua', lam: () => MT.dat(D, m) }, { ten: 'Bỏ mục tiêu', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Bỏ mục tiêu "${m.ten}"?`, { nut: 'Bỏ mục tiêu', nguy: true, giaiThich: 'Việc đã giao vẫn còn trong danh sách của từng người.' }) && await App.lam(null, async () => { await api.post('/tt/api/muc-tieu/bo', { id: m.id }); return true; }, 'Đã bỏ mục tiêu')) App.lamMoi(); } }]); });
      /* Bấm một kết quả: việc đang làm cho nó, chỉ gồm việc người xem được thấy */
      on(el, 'click', '[data-mo-kq]', async b => {
        const li = b.closest('.mt-kq'), h = $('[data-viec-kq]', li), mo = h.hidden; b.setAttribute('aria-expanded', String(mo)); h.hidden = !mo; if (!mo || h.childElementCount) return;
        ve(h, html`<p class="mo nho-chu">Đang lấy việc…</p>`);
        try { const c = (await api.get('/tt/api/viec', { kq: li.dataset.kq })).cot, ds = c.flatMap(i => i.ds), k = tim(li.dataset.kq), khac = k.viec.mo + k.viec.xong - c.reduce((t, i) => t + i.tong, 0);
          ve(h, html`${ds.length ? html`<ul class="mt-con">${ds.map(MT.dongViec)}</ul>` : ''}${khac > 0 ? html`<p class="mo nho-chu">${ds.length ? 'Còn ' : ''}${khac} việc của người khác, chỉ quản lý của họ thấy.</p>` : ds.length ? '' : html`<p class="mo nho-chu">Chưa có việc nào cho kết quả này.</p>`}`); } catch (e) { ve(h, html`<p class="nho-chu">${e.message}</p>`); }
      });
      on(el, 'click', '[data-viec]', b => MT.moViec(+b.dataset.viec));
    },
    toi: (el, q) => MT.veToi(el, q), giao: (el, q) => MT.veBang(el, q), tong: (el, q) => MT.veTong(el, q), 'phan-hoi': (el, q) => MT.vePhanHoi(el, q), mau: el => MT.veMau(el),
  };

  App.page('muc-tieu', {
    ten: 'Mục tiêu và việc', icon: 'dich',
    async render(el, q) {
      const tabs = (QT ? ['muc-tieu', 'giao', 'tong', 'phan-hoi', 'toi', 'mau'] : ['toi', 'giao', 'muc-tieu', 'tong', 'phan-hoi', 'mau']).filter(k => k !== 'tong' || MT.quanLy()), tab = tabs.includes(q.tab) ? q.tab : tabs[0];
      ve(el, html`<div class="dau"><h1>Mục tiêu và việc</h1><button type="button" class="nut chinh" data-giao>${icon('them')}${MT.quanLy() ? 'Giao việc' : 'Thêm việc của tôi'}</button></div>
        <div class="tab gach">${tabs.map(k => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${TEN[k]}</button>`)}</div><div data-than></div>`);
      on(el, 'click', '[data-tab]', b => App.diToi('muc-tieu', { tab: b.dataset.tab }));
      on(el, 'click', '[data-giao]', () => MT.giao({ ai: MT.quanLy() ? +q.ai || 0 : App.me.id, phong_id: +q.phong || 0 }));
      await TAB[tab]($('[data-than]', el), q);
      /* Mở từ chuông, từ Văn phòng: bật đúng việc hoặc hộp giao việc, một lần */
      const mo = q.viec || q.tao || q.tuchat; if (mo && (mo !== MT._mo?.[0] || Date.now() - MT._mo[1] > 4000)) { MT._mo = [mo, Date.now()]; history.replaceState(history.state, '', '#muc-tieu?tab=' + tab); setTimeout(() => q.viec ? MT.moViec(+q.viec) : q.tuchat ? MT.tuChat(+q.tuchat, +q.nguoi || 0) : MT.giao({ ai: +q.tao || 0 })); }
    },
  });
})();
