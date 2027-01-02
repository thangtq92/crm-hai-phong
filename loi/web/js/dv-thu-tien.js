'use strict';
/* Phần thêm của màn Hợp đồng: tiến độ thu tiền, sổ nhắc đối tác, việc vượt phạm vi, kết quả để mời gia hạn. dv-hop-dong.js gọi vào.
   Tin nhắc chỉ để người chép gửi, CRM không tự gửi. */
const HdThu = (() => {
  const CACH = { zalo: 'Zalo', goi: 'Gọi điện', mail: 'Email', gap: 'Gặp trực tiếp', khac: 'Cách khác' };
  const QUYET = { nhan: ['Nhận làm thêm', 'la'], bao_phi: ['Báo phí', 'cam'], tu_choi: ['Từ chối', 'xam'] };
  const HIEN = 5; /* số hợp đồng hiện ở tấm tiến độ, còn lại bấm mới mở */

  const dongTd = (h, dang) => { const pt = h.tong ? Math.floor(h.thu / h.tong * 100) : 0;
    return html`<li><button type="button" data-thu="${h.id}" ${h.tt ? '' : 'data-nhap'} aria-pressed="${String(String(h.id) === String(dang))}" title="Chỉ xem đợt của hợp đồng này"><span class="thu-ten"><b>${h.so || h.ten}</b><small class="mo">${h.tt ? '' : 'Bản nháp. '}${h.dot ? `${h.xong}/${h.dot} đợt đã trả` : 'Chưa chia đợt'}${h.trong ? `, ${h.trong} đợt chưa nhập số tiền` : ''}</small></span>
      <span class="thu-vach">${Mk.thanh(pt, h.qua ? 'do' : 'xanh')}<b class="so">${pt}%</b></span><span class="thu-so so">${fmt.tien(h.thu)}<small class="mo">trên ${fmt.tien(h.tong)}</small></span><span class="thu-qua">${h.qua ? html`<span class="qua-han">${h.qua} đợt quá hạn</span>${h.tien_qua ? html`<small class="so">${fmt.tien(h.tien_qua)}</small>` : ''}` : ''}</span></button></li>`; };
  const tienDo = (td, dang) => !td.ds.length ? '' : html`<section class="tm-the thu-the"><h3>Đã thu theo hợp đồng</h3><ul class="thu-ds">${td.ds.slice(0, HIEN).map(h => dongTd(h, dang))}</ul>${td.ds.length > HIEN ? html`<details ${td.ds.slice(HIEN).some(h => String(h.id) === String(dang)) ? 'open' : ''}><summary>Xem thêm ${td.ds.length - HIEN} hợp đồng</summary><ul class="thu-ds">${td.ds.slice(HIEN).map(h => dongTd(h, dang))}</ul></details>` : ''}${td.tong > td.ds.length ? html`<p class="mo">Còn ${td.tong - td.ds.length} hợp đồng nợ ít hơn chưa hiện ở đây.</p>` : ''}</section>`;

  /* Dòng nhỏ dưới hạn của một đợt: đã nhắc mấy lần, đối tác hẹn ngày nào */
  const lanNhac = r => { const n = r.nhac; if (!n) return r.tre ? html`<small class="hd-canh">Chưa nhắc lần nào</small>` : '';
    return html`<button type="button" class="thu-lan" data-nhac="${r.id}">Đã nhắc ${n.so} lần, gần nhất ${Mk.ngay(n.ngay)}</button>${n.hen && !r.xong ? html`<small class="${r.lo_hen ? 'qua-han' : 'mo'}">${r.lo_hen ? 'Lỡ hẹn trả' : 'Hẹn trả'} ${Mk.ngay(n.hen)}</small>` : ''}`; };

  const nhac = async id => {
    let r; try { r = await api.get('/api/dv/dot/nhac', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const ghi = App.co('ghi') && !r.xong, ma = Dv.maMoi();
    const dong = n => html`<li><div><b>${fmt.ngay(n.ngay)}, ${CACH[n.cach]}</b><small class="mo">${App.tenNV(n.boi)} nhắc${n.dt_ten ? ` ${n.dt_ten}` : ''}, ghi lúc ${fmt.gio(n.luc)}</small>${n.ghi_chu ? html`<small>${n.ghi_chu}</small>` : ''}</div><span>${n.hen ? html`<span class="so">Hẹn ${Mk.ngay(n.hen)}</span>` : html`<span class="mo">Chưa hẹn</span>`}${App.co('ghi') && (n.boi === App.me.id || App.co('hd_sua')) ? html`<button type="button" class="nut-icon" data-bo-nhac="${n.id}" aria-label="Bỏ lần nhắc này" title="Ghi nhầm thì bỏ">${icon('xoa')}</button>` : ''}</span></li>`;
    const d = App.modal({ tieuDe: `Nhắc trả tiền: ${r.ten}`, ...(ghi ? { nut: 'Ghi đã nhắc' } : {}), than: html`<div class="luoi hd-l2 thu-nhac"><p class="ca"><b>${r.hd_so || r.hd_ten}</b> <span class="so">${r.tien == null ? 'Chưa nhập số tiền' : fmt.tien(r.tien)}</span> ${r.xong ? html`<span class="hd-tra">Đã trả ${fmt.ngay(r.xong)}</span>` : r.han ? html`<span class="${r.con < 0 ? 'qua-han' : 'mo'}">${hanChu(r.han)}</span>` : html`<span class="mo">Chưa có hạn</span>`}</p>
      ${r.cho_nt ? html`<p class="nhac vang ca">${icon('canh')}<span>Còn ${r.cho_nt} kỳ chưa nghiệm thu xong. Chốt nghiệm thu trước, đối tác hay dựa vào đó để giữ tiền.</span></p>` : ''}
      ${r.xong ? '' : html`${o('Tin nhắc soạn sẵn', html`<textarea data-tin rows="8" spellcheck="false">${r.tin}</textarea>`, { ca: true, goi: 'Đọc lại, sửa nếu cần, rồi chép và tự gửi. CRM không gửi thay' })}<div class="ca"><button type="button" class="nut" data-chep-tin>${icon('chep')}Chép tin</button></div>`}
      ${ghi ? html`<h3 class="ca">Đã nhắc xong thì ghi lại</h3>${o('Nhắc bằng cách nào', chon('cach', Object.entries(CACH), 'zalo'))}${o('Ngày nhắc', oNgay('ngay', homNay(), { max: homNay() }))}${o('Nhắc ai', chon('dt_id', r.dt.map(t => [t.id, t.ten]), '', { rong: 'Chưa chọn' }))}${o('Đối tác hẹn trả ngày', oNgay('hen', ''))}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="1000"></textarea>`, { ca: true })}` : ''}
      <h3 class="ca">Các lần đã nhắc <small class="mo so">${r.ds.length}</small></h3>${r.ds.length ? html`<ul class="dv-gon ca thu-so-nhac">${r.ds.map(dong)}</ul>` : html`<p class="mo ca">Chưa nhắc lần nào.</p>`}</div>`,
      ...(ghi ? { luu: async f => { await api.post('/api/dv/dot/nhac', { ...f, id, ma_gui: ma }); App.toast('Đã ghi lần nhắc'); await App.lamMoi(); } } : {}) });
    on(d, 'click', '[data-chep-tin]', () => App.chep($('[data-tin]', d).value, 'Đã chép tin nhắc'));
    on(d, 'click', '[data-bo-nhac]', async b => { if (await App.hoi('Bỏ lần nhắc này?', { nut: 'Bỏ', nguy: true, giaiThich: 'Chỉ bỏ khi ghi nhầm.' })) await App.lam(b, async () => { await api.post('/api/dv/dot/nhac/bo', { id: +b.dataset.boNhac }); d.dong(); await App.lamMoi(); }, 'Đã bỏ'); });
  };

  /* ---------- Việc vượt phạm vi ---------- */
  const veVuot = async (noi, L, gl, veO) => {
    const khung = $('[data-ds]', noi) || (ve(noi, html`<p class="hd-ghi mo">Mỗi việc cần một quyết định: nhận làm thêm, từ chối, hay báo phí. CRM chỉ ghi lại, không tự bỏ việc hay báo giá.</p><div class="bang the" data-ds></div>`), $('[data-ds]', noi));
    const d = noi._d = await App.nap(khung, () => api.get('/api/dv/vuot', gl())), s = d.so;
    veO([{ khoa: 'cho', ten: 'Chưa quyết', so: s.cho, icon: 'canh', mau: s.cho ? 'cam' : 'xam' }, { khoa: 'nhan', ten: 'Nhận làm thêm', so: s.nhan, icon: 'xong', mau: 'la' }, { khoa: 'bao_phi', ten: 'Báo phí', so: s.bao_phi, icon: 'tien', mau: 'xanh' }, { khoa: 'tu_choi', ten: 'Từ chối', so: s.tu_choi, icon: 'khoa', mau: 'xam' }]);
    const loai = L.loai ? html`<div class="dv-viec"><button type="button" class="nut" data-moi-loai>${L.loai === 'hm' ? 'Chỉ hạng mục' : 'Chỉ cam kết'}${icon('dong')}</button></div>` : '';
    veEm(khung, html`${loai}${d.ds.length ? html`${phanTrang(d)}<table class="dv-bang thu-vuot"><thead><tr><th>Việc</th><th>Vì sao</th><th>Người giữ</th><th>Quyết định</th><th><span class="an-chu">Quyết</span></th></tr></thead><tbody>${d.ds.map((v, i) => html`<tr><td class="dau-the"><button type="button" class="dv-ten" ${v.loai === 'ky' ? html`data-o-ky="${v.ma}|${v.ky}"` : html`data-hm="${v.doi_id}"`}>${v.ten}</button><small class="mo">${v.loai === 'ky' ? 'Cam kết hợp đồng' : `Hạng mục${v.han ? `, hạn ${Mk.ngay(v.han)}` : ''}`}</small></td><td data-nhan="Vì sao" class="ca-dong">${v.chu}</td><td data-nhan="Người giữ">${Mk.nguoi(v.lam_id, 'Chưa có')}</td>
      <td data-nhan="Quyết định" class="ca-dong ${v.quyet ? '' : 'bo-dd'}">${v.quyet ? html`<span class="mk-tt ${QUYET[v.quyet][1]}">${QUYET[v.quyet][0]}</span><small>${v.ly_do}</small><small class="mo">${App.tenNV(v.boi)}, ${fmt.gio(v.luc)}</small>` : html`<span class="mo">Chưa có</span>`}</td><td class="dv-nut goc-the"><div>${d.sua ? html`<button type="button" class="nut" data-quyet="${i}">${v.quyet ? 'Đổi' : 'Quyết'}</button>` : ''}</div></td></tr>`)}</tbody></table>`
      : trong(L.tt === 'cho' ? 'Không có việc nào vượt phạm vi mà chưa quyết' : 'Không có việc nào ở mục này', L.tt === 'cho' ? 'Khi giao nhiều hơn cam kết, hoặc có hạng mục không gắn điều khoản còn hiệu lực, việc đó hiện ở đây.' : 'Bấm ô khác ở trên để xem.')}`);
  };
  const quyet = v => App.modal({ tieuDe: `Quyết: ${v.ten}`, rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><p class="mo">${v.chu}</p>${o('Quyết định', chon('quyet', [['nhan', 'Nhận làm thêm, không tính phí'], ['bao_phi', 'Báo phí hoặc làm phụ lục'], ['tu_choi', 'Từ chối, không làm'], ...(v.quyet ? [['', 'Bỏ quyết định, xem lại sau']] : [])], v.quyet || 'bao_phi'))}${o('Lý do, đã báo khách thế nào', html`<textarea name="ly_do" rows="3" maxlength="500">${v.ly_do}</textarea>`, { goi: v.loai === 'hm' ? 'Việc đúng ra thuộc hợp đồng thì mở hạng mục và gắn điều khoản, không cần quyết ở đây' : '' })}</div>`,
    luu: async f => { await api.post('/api/dv/vuot', { loai: v.loai, doi_id: v.doi_id, ky: v.ky, luc: v.luc, so: v.so, ...f }); App.toast('Đã lưu'); await App.lamMoi(); } });

  /* ---------- Mời gia hạn, trong ngăn hợp đồng ---------- */
  const giaHan = g => !g ? '' : html`<section class="hd-ra thu-gh"><h3 class="hd-h3">${g.con < 0 ? `Đã hết hạn ${-g.con} ngày` : `Còn ${g.con} ngày là hết hợp đồng`}<span><button type="button" class="nut mk-nho" data-chep-gh>${icon('chep')}Chép tin mời gia hạn</button></span></h3><p>${g.con < 0 ? 'Gia hạn hoặc thanh lý, đừng làm tiếp khi chưa có căn cứ.' : `Nên bàn với đối tác trước ngày ${fmt.ngay(g.bao)}. Mang theo kết quả đã giao:`}</p>
    ${g.ds.length ? html`<ul class="dv-gon">${g.ds.map(r => html`<li><div>${r.ten}${r.trong ? html`<small class="hd-canh">${r.trong} kỳ chưa ghi số đã giao</small>` : ''}</div><span class="so">Giao ${fmt.so(r.giao)}/${fmt.so(r.cam)}, nghiệm thu ${fmt.so(r.nhan)}</span></li>`)}</ul>` : html`<p class="mo">Chưa kỳ nào ghi số đã giao, chưa có kết quả để đưa ra.</p>`}</section>`;
  return { tienDo, lanNhac, nhac, veVuot, quyet, giaHan };
})();
