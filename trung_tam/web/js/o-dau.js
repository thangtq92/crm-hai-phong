'use strict';
/* RAM và ổ đĩa đang nằm ở đâu (khối riêng, và khung hiện khi chạm đồng hồ RAM, Ổ đĩa), cùng bốn dòng trước, sau của nút Tăng tốc. Số lấy ở may_o_dau.py */
window.ODau = (() => {
  const mb = n => fmt.so(Math.round(n)) + ' MB', byte = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? mb(n / 2 ** 20) : fmt.so(Math.ceil(n / 1024)) + ' KB', pt = (a, b) => a && a < b / 100 ? 'dưới 1%' : `${Math.round(a / b * 100)}%`;
  /* Mỗi nhóm một màu, giống nhau ở thanh và ở danh sách */
  const MAU = { crm: 0, demo: 2, khach: 3, anh: 2, sao: 4, sao_may: 4, quay_lai: 3, ma: 5, trao: 1 }, mau = k => k in MAU ? BD.MAU[MAU[k]] || BD.XAM : k === 'dem' ? '#bcd7f5' : k === 'trong' ? '#e7edf5' : '#8d9bb0';
  const thanh = (ds, viet) => html`<i class="od-thanh" aria-hidden="true">${ds.filter(r => r.n > 0).map(r => html`<u style="flex:${r.n};background:${mau(r.k)}" title="${r.ten}, ${viet(r.n)}"></u>`)}</i>`;
  const dong = (r, tong, viet) => html`<li><i style="background:${mau(r.k)}"></i><span>${r.ten}</span><b class="so">${viet(r.n)}</b><small class="so">${pt(r.n, tong)}</small></li>`;
  const ds = (o, tong, viet, it = 6) => o.length ? html`<ul class="od-ds">${o.slice(0, it).map(r => dong(r, tong, viet))}</ul>${o.length > it ? html`<details class="od-them"><summary>Còn ${o.length - it} phần nhỏ, tổng ${viet(o.slice(it).reduce((a, r) => a + r.n, 0))}</summary><ul class="od-ds">${o.slice(it).map(r => dong(r, tong, viet))}</ul></details>` : ''}` : '';
  /* RAM: phần đang dùng tách theo nơi, rồi tới bộ đệm và phần trống */
  const ram = (r, gon) => {
    const o = r.o.map(x => ({ ...x, n: x.mb })), cho = r.dem == null ? r.tong - r.dung : r.dem + r.trong;
    return html`<p class="od-cau"><b class="so">${mb(r.dung)}</b> đang dùng trong ${mb(r.tong)}. Còn dùng được <b class="so">${mb(cho)}</b>${r.dem == null ? '' : html`: ${mb(r.trong)} trống và ${mb(r.dem)} bộ đệm`}.</p>
      ${thanh([...(o.length ? o : [{ k: 'crm', ten: 'Đang dùng', n: r.dung }]), ...(r.dem == null ? [{ k: 'trong', ten: 'Còn dùng được', n: cho }] : [{ k: 'dem', ten: 'Bộ đệm', n: r.dem }, { k: 'trong', ten: 'Trống', n: r.trong }])], mb)}
      ${ds(o, r.tong, mb, gon ? 5 : 6)}<p class="mo od-chu">${r.dem == null ? '' : 'Bộ đệm là chỗ máy giữ tạm tệp vừa đọc cho nhanh, cần là lấy lại ngay. '}Dùng quá ${r.nguong}% thì CRM tự báo.${r.trao > 200 ? ` ${mb(r.trao)} đang nằm tạm trên ổ đĩa.` : ''}</p>`;
  };
  const dia = (r, gon) => {
    const o = r.o.map(x => ({ ...x, n: x.byte }));
    return html`<p class="od-cau"><b class="so">${byte(r.dung)}</b> đang dùng trong ${byte(r.tong)}. Còn trống <b class="so">${byte(r.trong)}</b>.</p>
      ${o.length ? thanh(o, byte) : thanh([{ k: 'crm', ten: 'Đang dùng', n: r.dung }, { k: 'trong', ten: 'Còn trống', n: r.trong }], byte)}
      ${ds(o, r.dung, byte, gon ? 5 : 6)}<p class="mo od-chu">${o.length ? `Phần trăm tính trên chỗ đã dùng. Đo lúc ${r.luc.slice(11, 16)} ${fmt.ngayNgan(r.luc.slice(0, 10))}, mỗi ngày một lần.` : 'Chưa đo từng phần. CRM tự đo mỗi đêm, hoặc bấm Kiểm lại.'}</p>`;
  };
  const lay = () => api.get('/tt/api/suc-khoe/o-dau');
  return {
    async khoi(el) {
      let d; try { d = await lay(); } catch (e) { return ve(el, html`<section class="khoi"><h2>Máy chủ đang giữ gì</h2><p class="mo">Chưa lấy được số. ${e.message}</p></section>`); }
      if (el.isConnected) ve(el, html`<div class="sk-hai od"><section class="khoi" data-sk-noi="ram"><div class="khoi-dau"><h2>RAM đang nằm ở đâu</h2><small class="mo">Số ngay lúc này</small></div>${ram(d.ram)}</section><section class="khoi"><div class="khoi-dau"><h2>Ổ đĩa đang nằm ở đâu</h2></div>${dia(d.dia)}</section></div>`);
    },
    /* Chạm đồng hồ RAM hay Ổ đĩa trên sa bàn */
    async moRa(loai) {
      const la = loai === 'ram', m = App.modal({ tieuDe: la ? 'RAM của máy chủ' : 'Ổ đĩa của máy chủ', huongDan: 'suc-khoe', rong: 'nho', than: html`<div class="od-ra"><p class="mo">Đang đo</p></div>` });
      try { const d = await lay(); ve($('.od-ra', m), la ? ram(d.ram, true) : dia(d.dia, true)); } catch (e) { ve($('.od-ra', m), html`<p class="qua-han">${e.message}</p>`); }
    },
    /* Bốn dòng của nút Tăng tốc, số trước và sau */
    bon: ds => html`<ul class="od-bon">${ds.map(r => html`<li class="${r.giam ? 'tot' : 'yen'}"><i>${icon({ thoi_gian: 'dong_ho', ram: 'may', dia: 'kho', truyen: 'lap' }[r.k])}</i><b>${r.ten}</b><p class="so">${r.sau ? html`${r.truoc && r.truoc !== r.sau ? html`<span class="mo">${r.truoc}</span> → ` : ''}<b>${r.sau}</b>` : html`<span class="mo">Chưa đo được</span>`}</p><small>${r.ct}</small></li>`)}</ul>`,
  };
})();
