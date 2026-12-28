'use strict';
/* CRM làm thay: số đo, mức, nút tắt từng việc và danh sách đề xuất. Khung ở crm/tu_lam, API ở api_tu_lam.py, cách gắn việc ở loi/TU-LAM.md */
const TL = {
  A: '/api/tu_lam',
  KQ: { cho: ['Chờ bấm', 'cho'], dang: ['Đang chạy', 'dang'], hong: ['Chạy hỏng', 'xau'], giu: ['Giữ nguyên', 'tot'], sua: ['Đã sửa rồi chạy', 'moi'], bo: ['Đã bỏ', ''], tu_chay: ['CRM tự chạy', 'tot'], het: ['Hết cần', ''] },
  NHOM: [['cho', 'Chờ bấm'], ['xong', 'Đã xong'], ['het', 'Hết cần']],
  pt: n => n == null ? 'Chưa có số' : String(n).replace('.', ',') + '%',

  dong(r, coViec) {
    const [ten, lop] = TL.KQ[r.kq], cho = r.kq === 'cho' || r.kq === 'hong', xong = ['giu', 'sua', 'tu_chay'].includes(r.kq);
    return html`<tr data-dx="${r.id}"><td class="dau-the tl-chu"><b>${r.ten}</b>${coViec ? html`<small>${r.viec_ten}</small>` : ''}</td>
      <td class="ca-dong tl-chu" data-nhan="Vì sao">${r.can_cu}</td>
      <td class="ca-dong tl-chu" data-nhan="Sẽ làm">${r.mo_ta}${r.chu ? html`<small>${r.chu}</small>` : ''}</td>
      <td data-nhan="Tình trạng"><span class="tt ${r.sai ? 'xau' : lop}">${r.sai ? (r.hoan ? 'Sai, đã hoàn lại' : 'Báo sai') : ten}</span><small>${[r.nguoi_ten || (cho && r.giao_ten ? 'Giao ' + r.giao_ten : ''), fmt.gio(r.luc || r.tao)].filter(Boolean).join(', ')}</small>${r.sai_ly_do || r.ly_do ? html`<small>${r.sai_ly_do || r.ly_do}</small>` : ''}</td>
      <td class="ca-dong"><div class="nhom-nut tl-nut">${r.duong && App.duocVao(r.duong.slice(1).split('?')[0]) ? html`<a class="nut be" href="${r.duong}">Mở xem</a>` : ''}
        ${cho && App.co('ghi') ? html`${r.chu != null ? html`<button type="button" class="nut be" data-tl-sua>Sửa</button>` : ''}<button type="button" class="nut be" data-tl-bo>Bỏ</button><button type="button" class="nut be chinh" data-tl-chay>${r.kq === 'hong' ? 'Chạy lại' : 'Chạy'}</button>` : ''}
        ${xong && !r.sai && App.co('ghi') ? html`<button type="button" class="nut be" data-tl-sai>Báo sai</button>` : ''}</div></td></tr>`;
  },

  viec(v, d) {
    const nang = v.dk.toi && d.la_chu && d.ghi, o1 = (ten, so, phu = '') => html`<div><span>${ten}</span><b class="so">${so}</b>${phu ? html`<small>${phu}</small>` : ''}</div>`;
    return html`<section class="khoi tl-viec" data-viec="${v.ma}"><div class="khoi-dau"><div><h2>${v.ten}</h2><small>${v.loai}</small></div>
        <div class="tl-bat"><span class="tt ${v.muc > 1 ? 'dang' : ''}">Mức ${v.muc}: ${d.ten_muc[v.muc]}</span>${d.tat_duoc ? html`<label class="cong-tac"><span>${v.tat ? 'Đang tắt' : 'Đang bật'}</span><input type="checkbox" role="switch" aria-label="Bật ${v.ten}" data-bat ${v.tat ? '' : 'checked'} ${v.tat && !d.la_chu ? 'disabled' : ''}></label>` : v.tat ? html`<span class="tt xau">Đang tắt</span>` : ''}</div></div>
      ${v.ha_luc ? html`<p class="nhac do">CRM đã tự về mức 1 lúc ${fmt.gio(v.ha_luc)} vì ${v.ha_ly_do}.</p>` : ''}
      <div class="tl-so">${o1('Đã đề xuất', fmt.so(v.de_xuat), v.tu_chay ? `${fmt.so(v.tu_chay)} lần tự chạy` : '')}${o1('Giữ nguyên', TL.pt(v.giu_pt), v.tra_loi ? `trên ${fmt.so(v.tra_loi)} lần trả lời` : '')}
        ${o1('Sai', TL.pt(v.sai_pt), v.chay ? `${fmt.so(v.sai)} trên ${fmt.so(v.chay)} lần chạy` : '')}${o1('Giờ đỡ được', v.gio == null ? 'Chưa đủ số' : fmt.so(v.gio) + ' giờ', v.gio == null ? `Đã đo ${v.do}/${v.do_du} lần làm tay` : '')}</div>
      ${v.dk.toi ? html`<details class="tl-dk" ${v.dk.dat ? 'open' : ''}><summary>Điều kiện lên mức ${v.dk.toi}: ${v.dk.dat ? 'đã đủ' : `đạt ${v.dk.ds.filter(x => x.dat).length}/${v.dk.ds.length}`}</summary><ul>${v.dk.ds.map(x => html`<li class="${x.dat ? 'dat' : ''}">${icon(x.dat ? 'xong' : 'dong_ho')}<span>${x.ten}</span><b>${x.nay}</b></li>`)}</ul></details>` : html`<p class="mo tl-het">Việc này dừng ở mức ${v.muc}, không lên thêm.</p>`}
      <div class="nhom-nut tl-nut">${d.ghi && v.gio == null ? (v.dang_do ? html`<button type="button" class="nut be" data-gio="bo">Bỏ lần đo</button><button type="button" class="nut be chinh" data-gio="xong">Làm tay xong</button>` : html`<button type="button" class="nut be" data-gio="bat_dau">Đo giờ làm tay</button>`) : ''}
        ${d.ghi && v.quet && !v.tat && !d.tat_ca ? html`<button type="button" class="nut be" data-quet>Soạn lại</button>` : ''}${d.tat_duoc && v.muc > 1 ? html`<button type="button" class="nut be" data-muc="1">Về mức 1</button>` : ''}
        ${nang ? html`<button type="button" class="nut be chinh" data-muc="${v.dk.toi}" ${v.dk.dat ? '' : 'disabled'}>Lên mức ${v.dk.toi}</button>` : ''}</div></section>`;
  },
};

/* Khối đề xuất, đặt được ở màn khác: khoiTuLam(khung, { ma: 'giao_khach', xong: () => ... }). Người dùng chỉ thấy dòng mình được làm. Gọi lại trên cùng khung thì tải lại */
async function khoiTuLam(host, { ma = '', xong } = {}) {
  const st = host._tl ||= { nhom: 'cho', trang: 1, d: null }; Object.assign(st, { ma, xong });
  const tai = () => App.nap(host, async () => {
    const d = await api.get(TL.A + '/dx', { ma: st.ma, nhom: st.nhom, trang: st.trang });
    if (!d.ds.length && st.trang > 1) { st.trang = 1; return tai(); }
    st.d = d;
    ve(host, html`<div class="tab tl-tab" role="group" aria-label="Loại đề xuất">${TL.NHOM.map(([k, t]) => html`<button type="button" data-tl-nhom="${k}" aria-pressed="${String(k === st.nhom)}">${t}${k === st.nhom ? html` ${dem(d.tong)}` : ''}</button>`)}</div>
      ${d.ds.length ? html`<div class="bang the tl-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi_trang, coTrang: [d.moi_trang] })}<table><thead><tr><th>Đề xuất</th><th>Vì sao</th><th>Sẽ làm</th><th>Tình trạng</th><th><span class="an-chu">Việc làm được</span></th></tr></thead><tbody>${d.ds.map(r => TL.dong(r, !st.ma))}</tbody></table></div>`
        : trong(st.nhom === 'cho' ? 'Không có đề xuất nào chờ bấm' : 'Chưa có đề xuất nào ở đây')}`);
  });
  await tai();
  if (st.gan) return; st.gan = true;
  const cua = b => st.d.ds.find(r => r.id === +b.closest('[data-dx]').dataset.dx), sau = async () => { await tai(); st.xong?.(); };
  const chay = async (r, chu) => {
    const kq = await api.post(TL.A + '/chay', { id: r.id, dau: r.dau, ...(chu == null ? {} : { chu }) });
    App.toast(kq.chay ? (kq.dang ? 'Đang gửi, lát nữa có kết quả' : 'Đã làm xong') : kq.ly_do, kq.chay ? 'ok' : 'loi'); await sau();
    if (kq.dang) setTimeout(() => { if (host.isConnected) sau(); }, 3000);
  };
  const hoiLyDo = (tieuDe, r, nut, luu, them = '') => App.modal({ tieuDe, rong: 'nho', nut, than: html`<p class="tl-hoi"><b>${r.ten}</b></p>${o('Lý do', html`<textarea name="ly_do" rows="3" maxlength="300"></textarea>`, { bat: true })}${them}`,
    luu: async f => { if (f.ly_do.trim().length < 3) throw new Error('Ghi lý do ngắn gọn'); await luu(f); await sau(); } });
  on(host, 'click', '[data-tl-nhom]', b => { Object.assign(st, { nhom: b.dataset.tlNhom, trang: 1 }); tai(); });
  on(host, 'click', '.phan-trang [data-trang]', b => { st.trang = +b.dataset.trang; tai(); });
  on(host, 'click', '[data-tl-chay]', b => App.lam(b, () => chay(cua(b))));
  on(host, 'click', '[data-tl-sua]', b => { const r = cua(b); App.modal({ tieuDe: 'Sửa rồi chạy', nut: 'Chạy', than: html`<p class="tl-hoi"><b>${r.ten}</b><br><span class="mo">${r.mo_ta}</span></p>${o('Nội dung', html`<textarea name="chu" rows="6" maxlength="2000">${r.chu}</textarea>`, { bat: true })}`, luu: async f => { if (!f.chu.trim()) throw new Error('Nội dung đang trống'); await chay(r, f.chu); } }); });
  on(host, 'click', '[data-tl-bo]', b => { const r = cua(b); hoiLyDo('Bỏ đề xuất này', r, 'Bỏ đề xuất', async f => { await api.post(TL.A + '/bo', { id: r.id, ly_do: f.ly_do }); App.toast('Đã bỏ'); }); });
  on(host, 'click', '[data-tl-sai]', b => {
    const r = cua(b);
    hoiLyDo('Việc này làm sai', r, 'Báo sai', async f => {
      const kq = await api.post(TL.A + '/sai', { id: r.id, ly_do: f.ly_do, hoan: !!f.hoan });
      App.toast(kq.hoan_loi || (kq.ha ? 'Đã ghi. Sai quá nhiều nên CRM đưa việc này về mức 1' : kq.hoan ? 'Đã ghi và hoàn lại' : 'Đã ghi là sai'), kq.hoan_loi ? 'loi' : 'ok');
    }, r.hoan_duoc ? html`<label class="cong-tac tl-hoan"><input type="checkbox" role="switch" name="hoan" checked><span>Hoàn lại việc đã làm</span></label>` : html`<p class="mo">Việc này CRM không hoàn lại được, cần sửa tay.</p>`);
  });
}

App.page('tu-lam', {
  ten: 'CRM làm thay', icon: 'may', nhom: 'Số liệu', quyen: ['xem_het'],
  async render(el) {
    let d = await api.get(TL.A);
    ve(el, html`<div class="tl"><div data-tren></div><div data-duoi></div></div>`);
    const tren = $('[data-tren]', el), duoi = $('[data-duoi]', el);
    const ve1 = () => ve(tren, html`<div class="dau"><div><h1>CRM làm thay</h1><p>CRM soạn sẵn, người xem rồi bấm mới chạy</p></div>
        ${d.tat_duoc && d.ds.length ? (d.tat_ca ? (d.la_chu ? html`<button type="button" class="nut chinh" data-tat="0">Bật lại tất cả</button>` : '') : html`<button type="button" class="nut nguy" data-tat="1">Tắt tất cả</button>`) : ''}</div>
      ${d.tat_ca ? html`<p class="nhac do tl-tat">Đang tắt tất cả. Không việc nào được chạy${d.la_chu ? '' : ', chỉ chủ dự án bật lại được'}.</p>` : ''}
      ${d.hong ? html`<p class="nhac vang tl-tat">Có ${fmt.so(d.hong)} phần việc chưa mở được, đã ghi vào Sổ lỗi.</p>` : ''}
      ${d.ds.length ? html`<div class="tl-luoi">${d.ds.map(v => TL.viec(v, d))}</div>` : html`<section class="khoi">${trong('Chưa có việc nào giao cho CRM', 'Việc được gắn vào sẽ hiện ở đây, luôn bắt đầu ở mức người bấm mới chạy.')}</section>`}`);
    const lai = async () => { const m = await api.get(TL.A); if (tren.isConnected) { d = m; ve1(); } };
    const viec = b => d.ds.find(v => v.ma === b.closest('[data-viec]').dataset.viec);
    ve1();
    if (d.ds.length) await khoiTuLam(duoi, { xong: lai });
    const tat = (ma, co) => api.post(TL.A + '/tat', { ma, tat: co });
    on(tren, 'click', '[data-tat]', async b => {
      const co = b.dataset.tat === '1';
      if (!co && !await App.hoi('Bật lại tất cả?', { nut: 'Bật lại', giaiThich: 'Việc ở mức 2, mức 3 sẽ tự chạy tiếp. Việc tắt riêng vẫn tắt.' })) return;
      if (await App.lam(b, () => tat('*', co), co ? 'Đã tắt tất cả' : 'Đã bật lại')) lai();
    });
    on(tren, 'change', '[data-bat]', async b => { const v = viec(b); await App.lam(b, () => tat(v.ma, !b.checked), b.checked ? 'Đã bật' : 'Đã tắt'); lai(); });
    on(tren, 'click', '[data-muc]', async b => {
      const v = viec(b), m = +b.dataset.muc, len = m > 1;
      if (!await App.hoi(len ? `Cho CRM lên mức ${m}?` : 'Đưa về mức 1?', { nut: len ? 'Lên mức ' + m : 'Về mức 1', giaiThich: !len ? 'Mọi lần chạy phải có người bấm. Số đo để lên mức tính lại từ đầu.' : m === 2 ? `${v.ten}: CRM tự chạy khi còn trong giới hạn, vượt thì hỏi.` : `${v.ten}: CRM tự chạy, không hỏi nữa.` })) return;
      if (await App.lam(b, () => api.post(TL.A + '/muc', { ma: v.ma, muc: m }), len ? `Đã lên mức ${m}` : 'Đã về mức 1')) lai();
    });
    on(tren, 'click', '[data-gio]', async b => { let r; if (await App.lam(b, async () => { r = await api.post(TL.A + '/gio', { ma: viec(b).ma, buoc: b.dataset.gio }); })) { App.toast(r.bo || (r.phut == null ? 'Bắt đầu đo. Làm tay một lần rồi bấm Làm tay xong' : 'Đã ghi một lần đo')); lai(); } });
    on(tren, 'click', '[data-quet]', async b => { if (await App.lam(b, () => api.post(TL.A + '/quet', { ma: viec(b).ma }), 'Đang soạn lại')) setTimeout(() => { if (duoi.isConnected) { khoiTuLam(duoi, { xong: lai }); lai(); } }, 2500); });
  },
});
