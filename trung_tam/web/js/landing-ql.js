'use strict';
/* Màn Landing quảng cáo: danh sách năm trang, mở từng trang xem hồ sơ. Mảnh dựng ở landing-the.js. ?ma=<mã trang> */
(() => {
  const G = '/tt/api/landing', di = ma => App.diToi('landing', ma ? { ma } : {});
  const sua = (t, d) => App.modal({ tieuDe: `Thông tin chạy: ${t.ten}`, than: html`<div class="luoi mot">${o('Trạng thái', chon('tt', Object.entries(d.tt), t.tt))}${o('Link chạy quảng cáo', html`<input name="link" type="url" maxlength="300" value="${t.link}" placeholder="https://">`, { goi: 'Địa chỉ công khai, không kèm phần sau dấu hỏi.' })}
      ${o('Nơi nhận khách', chon('form_id', d.form.map(f => [f.id, f.bat ? f.ten : `${f.ten} (đang tắt)`]), t.form_id || '', { rong: 'Chưa nối' }), { goi: 'Tạo ở màn Khách từ landing, tab Nơi nhận.' })}${o('Ghi chú', html`<textarea name="ghi_chu" rows="3" maxlength="1000">${t.ghi_chu}</textarea>`)}</div>`,
    luu: async f => {
      const thieu = f.tt === 'chay' && t.tt !== 'chay' ? [...t.chuan_bi, ...d.chuan_bi_chung].filter(v => !v.xong && !['link', 'form'].includes(v.khoa)).map(v => v.ten) : [];
      if (thieu.length && !await App.hoi(`Còn ${thieu.length} việc chưa xong, vẫn chạy?`, { nut: 'Vẫn chạy', giaiThich: thieu.join('. ') + '.' })) throw new Error('Chưa lưu. Làm xong việc còn thiếu rồi chuyển sang Đang chạy.');
      await api.post(G, { ma: t.ma, sua: t.sua, tt: f.tt, link: f.link, form_id: +f.form_id || null, ghi_chu: f.ghi_chu }); App.toast('Đã lưu'); App.lamMoi(); } });
  const ghi = async (t, d) => { const { ds } = await api.get(G + '/chi', { ma: t.ma }), so = (n, ten) => o(ten, html`<input name="${n}" type="number" min="0" step="1" inputmode="numeric" value="${(ds.find(r => r.ngay === d.hom_nay) || {})[n] || 0}" required>`);
    App.modal({ tieuDe: `Ghi số chạy: ${t.ten}`, mo: h => on(h, 'change', '[name=ngay]', b => { const r = ds.find(x => x.ngay === b.value) || {}; for (const k of ['chi', 'xem', 'bam']) h.querySelector(`[name=${k}]`).value = r[k] || 0; }), than: html`<div class="luoi mot">${o('Ngày', oNgay('ngay', d.hom_nay, { min: '2027-01-01', max: d.hom_nay }))}${so('chi', 'Tiền chi, đồng')}${so('xem', 'Lượt hiện')}${so('bam', 'Lượt bấm')}<p class="mo">Ngày đã ghi thì hiện sẵn số cũ để sửa. Để cả ba ô bằng 0 thì bỏ ngày đó.</p>
      ${ds.length ? html`<div class="bang"><table><thead><tr><th>Ngày</th><th class="so">Chi</th><th class="so">Hiện</th><th class="so">Bấm</th></tr></thead><tbody>${ds.slice(0, 60).map(r => html`<tr><td>${fmt.ngay(r.ngay)}</td><td class="so">${fmt.tien(r.chi)}</td><td class="so">${fmt.so(r.xem)}</td><td class="so">${fmt.so(r.bam)}</td></tr>`)}</tbody></table></div>` : ''}</div>`,
      luu: async f => { await api.post(G + '/chi', { ma: t.ma, ngay: f.ngay, chi: +f.chi, xem: +f.xem, bam: +f.bam }); App.toast('Đã ghi'); App.lamMoi(); } }); };
  const chan = d => html`<section class="lqc-chan" aria-label="Việc chặn trước khi chạy"><h2>Chưa nên chi tiền quảng cáo</h2><ul>${d.chung.chan.map(c => html`<li><b>${c.ten}</b><span>${c.vi_sao}</span></li>`)}</ul></section>`;
  const mot = (t, d) => html`<div class="dau lqc-dau-man"><div><button type="button" class="nut phu be" data-ld-ve>${icon('trai')}<span>Năm trang</span></button><h1>${t.ten}</h1></div><nav class="tab" aria-label="Chuyển trang">${d.trang.map(x => html`<button type="button" data-ld-mo="${x.ma}" aria-pressed="${String(x.ma === t.ma)}">${x.ten}</button>`)}</nav></div>
    <section class="lqc-mat"><div class="lqc-man">${ld.anh(t)}<span class="lqc-may">${ld.anh(t, true)}</span></div><div class="lqc-gt">${ld.dai(t)}<p class="lqc-pc"><b>${t.phong_cach.ten}</b></p><p>${t.phong_cach.mo_ta}</p>
      <dl class="lqc-dl"><div><dt>Trạng thái</dt><dd><span class="tt ${ld.MAU[t.tt]}">${d.tt[t.tt]}</span></dd></div><div><dt>Phiên bản</dt><dd>${[...t.phien_ban].reverse().map(p => html`<span class="lqc-pb"><b>${p.so}</b>, ${fmt.ngay(p.ngay)}. ${p.doi}</span>`)}</dd></div><div><dt>Chữ</dt><dd>${t.phong_cach.chu}</dd></div><div><dt>Link chạy</dt><dd>${t.link ? ld.link(t.link, t.link, 'lqc-dai') : html`<span class="mo">Chưa có</span>`}</dd></div>${t.ghi_chu ? html`<div><dt>Ghi chú</dt><dd class="lqc-gc">${t.ghi_chu}</dd></div>` : ''}</dl>
      <p class="lqc-nut"><a class="nut chinh" href="${t.xem_thu}" target="_blank" rel="noopener">Xem trang</a>${ld.link(t.xem_thu + '?v=b', 'Bản B')}${ld.video(t).map(v => ld.link(v.link, 'Xem video'))}<button type="button" class="nut" data-ld-sua>${icon('sua')}<span>Sửa thông tin chạy</span></button></p></div></section>
    <div class="lqc-hai">${ld.khach(t)}${ld.key(t)}</div>${ld.giai(t)}${ld.cbi(t, d)}${ld.chay(t, d)}${ld.phim(t)}${ld.bai(t)}${ld.so(t)}`;
  const het = d => { const tb = d.chuan_bi_chung; return html`<div class="dau"><h1>Landing quảng cáo</h1></div>${chan(d)}<div class="lqc-ds">${d.trang.map(t => ld.dong(t, d))}</div>
    <section class="khoi"><div class="khoi-dau"><h2>Tài khoản quảng cáo, dùng chung cho năm trang</h2>${ld.thanh(tb)}</div>${ld.viec(tb, '')}</section>`; };
  App.page('landing', {
    ten: 'Landing quảng cáo', icon: 'dich',
    async render(el, q) {
      const d = await api.get(G), t = d.trang.find(x => x.ma === q.ma);
      ve(el, html`<div class="lqc">${t ? mot(t, d) : het(d)}</div>`);
      on(el, 'click', '[data-ld-mo]', b => di(b.dataset.ldMo)); on(el, 'click', '[data-ld-ve]', () => di());
      on(el, 'change', '[data-ld-cbi]', async b => { b.disabled = true; const xong = b.checked; if (await App.lam(null, () => api.post(G + '/chuan-bi', { ma: b.dataset.ma, khoa: b.dataset.ldCbi, xong }))) App.lamMoi(); else { b.checked = !xong; b.disabled = false; } });
      if (!t) return;
      on(el, 'click', '[data-ld-sua]', () => sua(t, d)); on(el, 'click', '[data-ld-ghi]', b => App.lam(b, () => ghi(t, d)));
      on(el, 'click', '[data-ld-chep]', b => App.chep(b.dataset.ldChep, 'Đã chép tên chiến dịch')); on(el, 'click', '[data-ld-bai]', b => { const x = t.bai[+b.dataset.ldBai]; App.chep(`${x.tieu}\n\n${x.nd}`, 'Đã chép bài'); });
    },
  });
})();
