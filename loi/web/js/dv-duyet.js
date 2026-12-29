'use strict';
/* Chờ duyệt: hai hàng chờ, Hải Phong và khách, cái chờ lâu nhất ở trên. Thẻ thứ ba là lịch sử duyệt, ở dv-ls-duyet.js */
(() => {
  App.page('cho-duyet', {
    ten: 'Chờ duyệt', icon: 'xong',
    async render(el, q) {
      const veThe = so => ve($('[data-tab]', el), html`${[['', 'Hải Phong duyệt', so?.hp], ['khach', `${Dv.khach()} duyệt`, so?.khach], ['lich-su', 'Lịch sử duyệt']].map(([k, t, n]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === (q.tab || ''))}">${t} ${n == null ? '' : dem(n)}</button>`)}`);
      on(el, 'click', '[data-phan]', b => App.diToi('cho-duyet', b.dataset.phan ? { tab: b.dataset.phan } : {}));
      if (q.tab === 'lich-su') {
        ve(el, html`<div class="dau"><h1>Chờ duyệt</h1></div><div class="tab gach" role="group" aria-label="Chờ ai duyệt" data-tab></div><div data-lich-su></div>`); veThe();
        Dv.gan(el, () => null);
        api.get('/api/dv/hm', { tt: 1, moi_trang: 1 }).then(r => el.isConnected && veThe(r.so)).catch(() => { });
        return DvLsDuyet.gan($('[data-lich-su]', el), q);
      }
      const khach = q.tab === 'khach'; let trang = 1, moi = soDong(), d, tg = DvKy.doc('cho-duyet', q);
      ve(el, html`<div class="dau"><h1>Chờ duyệt</h1></div><div class="tab gach" role="group" aria-label="Chờ ai duyệt" data-tab></div><div class="loc dv-loc">${DvKy.o('cho-duyet', tg)}</div>${DvKy.dong('cho-duyet')}<div data-ds></div>`);
      const noi = $('[data-ds]', el), cho = h => { const tu = khach ? h.duyet_luc : h.gui_luc, n = tu ? soNgay(tu.slice(0, 10), homNay()) : 0; return n > 0 ? `Đã chờ ${n} ngày` : 'Mới gửi hôm nay'; };
      if (App.duocVao('lich-noi-dung')) api.get('/api/dv/bai', { tt: 3, moi_trang: 1 }).then(r => { if (r.tong) { const p = document.createElement('p'); p.className = 'nhac'; ve(p, html`${icon('lich')}<span>Có <b>${r.tong} bài nội dung</b> chờ duyệt. <a href="#lich-noi-dung?tt=3">Mở Lịch nội dung</a></span>`); noi.before(p); } }).catch(() => { });
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/hm', { tt: khach ? 2 : 1, xep: 'cho', ...(tg ? { tg, tg_cot: 'gui' } : {}), trang, moi_trang: moi }));
        DvKy.cap(el, 'cho-duyet', tg, khach ? 'ngày gửi khách duyệt' : 'ngày gửi duyệt');
        veThe(d.so);
        ve(noi, html`${phanTrang(d)}${d.ds.length ? html`<div class="dv-cho">${d.ds.map(h => html`<article class="tm-the" data-dv-mo="${h.id}"><header><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${[h.gd, h.nhom].filter(Boolean).join(' · ')}</small></div><span class="dv-cho-lau">${cho(h)}</span></header>
          <p class="dv-cho-ai">${Dv.lam(h)}${h.han ? html`<span>Hạn ${Dv.han(h)}</span>` : ''}${h.lan > 1 ? html`<span class="mo">Gửi lần ${h.lan}</span>` : ''}${khach ? Dv.hanKhach(h) : DvKq.choCap(h)}${h.khach_lan ? html`<span class="mo">Khách đã yêu cầu sửa ${h.khach_lan} lần</span>` : ''}</p>
          <footer>${h.link ? html`<a class="nut" href="${h.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở kết quả</a>` : html`<button type="button" class="nut">Xem chi tiết</button>`}${Dv.nutViec(h)}</footer>
          ${!h.nut.some(v => ['duyet', 'khach_duyet'].includes(v)) ? html`<small class="mo">${khach ? 'Người có quyền ghi kết quả khách duyệt sẽ cập nhật.' : DvCung.la(h, App.me.id) ? 'Phần của bạn, người khác sẽ duyệt.' : h.so_cap > 1 ? 'Chưa tới lượt bạn duyệt.' : 'Chờ người có quyền duyệt.'}</small>` : ''}</article>`)}</div>`
          : tg ? trong('Không có gì gửi duyệt trong kỳ này mà còn chờ', 'Đổi kỳ hoặc bấm Xem mọi lúc.') : trong(khach ? `Không có gì chờ ${Dv.khach()} duyệt` : 'Không có gì chờ Hải Phong duyệt', khach ? 'Hải Phong duyệt xong, hạng mục cần khách duyệt sẽ sang đây.' : 'Người làm bấm Gửi duyệt là hạng mục hiện ở đây.')}`);
      };
      Dv.gan(el, id => d.ds.find(h => h.id === id));
      on(el, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; tai(); });
      on(el, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; tai(); });
      on(el, 'change', '[name=tg]', s => { tg = s.value; trang = 1; tai(); });
      await tai();
    },
  });
})();
