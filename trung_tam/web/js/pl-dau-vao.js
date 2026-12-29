'use strict';
/* Đầu vào của Phòng Lập Trình: việc chưa xong từ Sổ yêu cầu, Lộ trình, Cấu trúc mã, kèm đội máy đề xuất (pl_dau_vao.py) */
const PLD = '/tt/api/phong-lap-trinh/dau-vao', PLD_NGAN = { san: ['viec', 'la'], duyet: ['dong_ho', 'cam'], ma: ['may', 'tim'], dang: ['len', 'troi'], sau: ['kho', 'xanh'], chep: ['chep', 'do'] };
const PLD_TT = { hang: 'tot', moi: 'chu-y', cho_ban: 'chu-y', vuong: 'xau', gui: 'dang', dang: 'dang', cho_len: 'moi' };
const pldDoi = (v, vai) => html`<span class="pld-doi">${v.doi.vai.map(m => plMat({ ma: m, buoc: vai[m].buoc }, `${vai[m].so}. ${vai[m].ten}`))}</span>`;
const pldPham = (v, doc) => v.pv ? html`${v.pv.cn.length ? html`${v.pv.cn.map((c, i) => html`${i ? ', ' : ''}${c.vung === 'loi' ? c.ten : html`<a href="#cau-truc?ma=${c.vung}&cn=${c.id}">${c.ten}</a>`}`)}<br>` : ''}<small class="mo">${fmt.so(v.pv.tep)} tệp${v.pv.goc ? `, ${v.pv.goc} tệp nhiều nơi dựa vào` : ''}</small>` : html`<small class="mo">${doc ? 'Câu chưa nhắc tên chức năng nào' : 'Đang đọc mã'}</small>`;
const veDauVao = async (el, q) => {
  const trang = +q.trang || 1, d = await api.get(PLD, { ngan: q.ngan, mang: q.mang, trang, moi: soDong() }), g = await gdTai();
  if (!d.ds.length && d.tong && trang > 1) return App.diToi('phong-lap-trinh', { the: 'dau-vao' });
  const di = o => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ the: 'dau-vao', ngan: q.ngan, mang: q.mang, ...o }).filter(([, v]) => v)));
  const chon_ = new Set(), giaoDuoc = d.ds.filter(v => v.ngan === 'san' && v.id), sanSang = d.ngan.find(n => n.k === 'san').so;
  const nut = (v, i) => v.ngan === 'san' && v.id ? html`<label class="pld-tick"><input type="checkbox" data-chon="${v.id}">Chọn giao</label>` : v.tt === 'moi' && v.id && !v.nv ? html`<button type="button" class="nut" data-duyet="${v.id}">Duyệt</button>` : html`<a class="nut" href="${v.dich}">${v.ngan === 'ma' ? 'Xem kế hoạch' : v.ngan === 'duyet' ? 'Mở để quyết' : 'Mở'}</a>`;
  ve(el, html`${plThe('phong-lap-trinh', 'dau-vao')}<div class="dau"><div><h1>Đầu vào cho đội</h1><p>Việc chưa xong từ ba thẻ bên cạnh, đội do máy gợi ý</p></div>
      <a class="nut" href="#so-yeu-cau?tab=duyet">${icon('them')}<span>Thêm yêu cầu</span></a>${sanSang ? html`<button type="button" class="nut" data-chep-lenh>${icon('chep')}<span>Chép lệnh</span></button>${gdNut(g, Math.min(sanSang, 30))}` : html`<button type="button" class="nut chinh" disabled>${icon('len')}<span>Chưa có việc đã duyệt</span></button>`}</div>
    ${Tam.nhom({ thuoc: 'data-ngan', dang: q.ngan || '', nhan: 'Ngăn', ds: d.ngan.map(n => ({ khoa: n.k, ten: n.ten, icon: PLD_NGAN[n.k][0], mau: PLD_NGAN[n.k][1], so: n.so })) })}
    ${d.mang.length ? html`<div class="loc">${chon('mang', d.mang.map(m => [m.k, `${m.ten} (${m.so})`]), q.mang, { rong: 'Mọi mảng', nhan: 'Mảng tính năng' })}${q.ngan || q.mang ? html`<button type="button" class="nut" data-bo>Bỏ lọc</button>` : ''}</div>` : ''}
    ${d.doc_ma ? '' : html`<p class="nhac">${icon('dong_ho')}<span>Máy đang đọc mã lần đầu, chừng nửa phút nữa mới có phạm vi mã.</span></p>`}
    ${d.ds.length ? html`<div class="bang the pld-bang">${phanTrang(d)}<table><thead><tr><th>Việc</th><th>Đội đề xuất</th><th>Phần mã liên quan</th><th><span class="an-chu">Việc cần làm</span></th></tr></thead><tbody>${d.ds.map((v, i) => html`<tr>
      <td class="dau-the"><a class="pld-ten" href="${v.dich}"><b class="yc-gon">${v.chu}</b></a><small class="pld-phu"><span class="tt ${v.ngan === 'chep' ? 'chu-y' : PLD_TT[v.tt] || ''}">${v.ten_tt}</span>${v.phien ? gdLink(v.phien) : ''}<span class="mo">${v.id ? v.ma + ', ' : ''}${v.ten_mang}</span></small></td>
      <td data-nhan="Đội đề xuất" class="ca-dong">${pldDoi(v, d.vai)}<small class="mo">Cỡ ${v.doi.ten_co.toLowerCase()}. ${v.doi.vi.join('. ')}.</small>${v.doi.hoi ? html`<small class="pld-hoi">Phải hỏi bạn trước khi đưa lên</small>` : ''}</td>
      <td data-nhan="Phần mã liên quan">${pldPham(v, d.doc_ma)}</td><td class="pld-nut">${nut(v, i)}</td></tr>`)}</tbody></table></div>` : trong('Không có việc nào ở đây', q.ngan || q.mang ? 'Bấm Bỏ lọc để xem mọi việc.' : 'Thêm yêu cầu ở Sổ yêu cầu để đội có việc.')}`);
  if (!d.doc_ma) setTimeout(() => { if (el.isConnected && !chon_.size && !document.hidden && !document.querySelector('dialog[open]')) App.lamMoi(); }, 8000);
  const nutGiao = $('[data-giao-doi] span', el), chuGiao = nutGiao?.textContent;
  on(el, 'click', '[data-ngan]', b => di({ ngan: b.dataset.ngan === q.ngan ? '' : b.dataset.ngan, mang: '' })); on(el, 'change', '[name=mang]', s => di({ mang: s.value })); on(el, 'click', '[data-bo]', () => di({ ngan: '', mang: '' }));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'change', '[data-chon]', o => { chon_[o.checked ? 'add' : 'delete'](+o.dataset.chon); if (nutGiao) nutGiao.textContent = chon_.size ? `Giao ${Math.min(chon_.size, 30)} việc đã chọn` : chuGiao; });
  on(el, 'click', '[data-duyet]', b => App.lam(b, async () => { await api.post('/tt/api/so-yeu-cau/duyet', { viec: 'dat', ids: [+b.dataset.duyet], tt: 'hang', ly: '', lan: {} }); App.toast('Đã duyệt, việc chuyển sang Sẵn sàng giao'); App.lamMoi(); }));
  const lay = async () => chon_.size ? [...chon_].slice(0, 30) : (q.ngan === 'san' && !q.mang && trang === 1 && giaoDuoc.length >= sanSang ? giaoDuoc : (await api.get(PLD, { ngan: 'san', moi: 30 })).ds).map(v => v.id).filter(Boolean).slice(0, 30);
  on(el, 'click', '[data-giao-doi]', b => App.lam(b, async () => { gdGiao(await lay(), () => App.lamMoi()); }));
  /* Cách phụ: tự dán lệnh. CRM không biết đã dán chưa nên việc nằm riêng ở Đã chép lệnh */
  on(el, 'click', '[data-chep-lenh]', b => App.lam(b, async () => {
    const ids = await lay();
    App.modal({ tieuDe: 'Chép lệnh để tự dán', huongDan: 'phong-lap-trinh', rong: 'nho', nut: 'Chép lệnh', than: html`<p>Chép lệnh của <b>${ids.length} việc</b> rồi dán vào phiên Claude Code. Lệnh kèm đội đề xuất và phần mã liên quan của từng việc.</p><p>Các việc này chuyển sang Đã chép lệnh. Ảnh đi kèm thì tải ở <a href="#so-yeu-cau?tab=duyet&ngan=hang">Duyệt việc</a> trước khi chép.</p>`,
      luu: async () => { const r = await api.post(PLD, { ids }); await App.chep(r.chu, `Đã chép lệnh ${r.so} việc, dán vào Claude Code`); App.lamMoi(); } });
  }));
};
