'use strict';
/* Phiếu một việc: người, mô tả, tệp, việc con, kết quả; ba tab Bình luận, Việc cần làm, Lịch sử; chia sẻ, chép link, toàn màn hình. Hộp Giao việc ở viec-giao.js.
   Dữ liệu: giao_viec.py, viec_them.py, viec_nguoi.py */
(() => {
  const { U, TT, BUOC, lam, hanGon, nutCua, guiBuoc, hanPh } = MT.V;
  /* Chữ có đường dẫn thì bấm được, mở tab mới */
  const coLink = t => String(t).split(/(https?:\/\/[^\s<>"']+)/).map((x, i) => i % 2 ? html`<a href="${x}" target="_blank" rel="noopener noreferrer nofollow">${x.length > 60 ? x.slice(0, 57) + '…' : x}</a>` : x);
  const luc = s => `${s.slice(11, 16)} ${s.slice(0, 10) === homNay() ? 'hôm nay' : fmt.ngayNgan(s)}`;
  const LOI = ['loi', 'hoi', 'dap'], TAB = { bl: 'Bình luận', muc: 'Việc cần làm', ls: 'Lịch sử' }, CHUNG = 'Việc cần làm';
  const link = id => `${location.origin}/toi/muc-tieu?viec=${id}`;
  const chep = id => App.chep(link(id), 'Đã chép link việc. Người mở link vẫn phải có quyền xem');

  /* ---------- Chia sẻ ---------- */
  const chiaSe = async (D, xong) => {
    const w = D.viec, C = new Set(); let N; try { N = await api.get(U + '/chia'); } catch (e) { return App.toast(e.message, 'loi'); }
    const ds = [...N.nhom.map(n => ({ k: 'p' + n.id, ten: n.ten, phu: `Nhóm chat, ${n.so} người`, hinh: html`<span class="vc-nhom">${icon('khach')}</span>` })), ...N.nguoi.map(n => ({ k: String(n.id), ten: n.ten, phu: n.chuc, hinh: MT.mat(n) }))];
    const d = App.modal({
      tieuDe: 'Chia sẻ việc', nut: 'Gửi', rong: 'vc-kq', than: html`<p class="vc-kq-ten"><b>${w.ten}</b><small>V${w.id}, hạn ${fmt.ngay(w.han)}</small></p><div class="mt-link"><input readonly value="${link(w.id)}" aria-label="Link việc"><button type="button" class="nut" data-chep>${icon('chep')}Chép link</button></div>
        <h3 class="mt-chia-dau">Gửi vào Chat nội bộ</h3><div data-noi></div>${o('Lời nhắn kèm theo', html`<textarea name="kem" rows="2" maxlength="1000" placeholder="Không bắt buộc"></textarea>`)}<p class="mo nho-chu vc-nhac">Người được chia sẻ xem và bình luận được phiếu này, không đổi được hạn hay người làm.</p>
        ${D.chia.length ? html`<h3 class="mt-chia-dau">Đang chia sẻ với</h3><ul class="mt-chia-ds">${D.chia.map(c => html`<li><span>${c.ten}</span><button type="button" class="nut be" data-bo-chia="${c.loai}:${c.ma}">Thôi chia sẻ</button></li>`)}</ul>` : ''}`,
      mo: h => App.VC.chonNhieu($('[data-noi]', h), ds, { chon: C, nut: 'Chọn người, nhóm', tim: 'Tìm người hoặc nhóm', mo: true }),
      luu: async f => {
        if (!C.size) throw new Error('Chọn người hoặc nhóm để gửi'); const k = [...C];
        const r = await api.post(U + '/chia', { id: w.id, phong: k.filter(i => i[0] === 'p').map(i => +i.slice(1)), nguoi: k.filter(i => i[0] !== 'p').map(Number), kem: f.kem }); App.toast(`Đã gửi việc tới ${r.so} nơi`); xong();
      },
    });
    on(d, 'click', '[data-chep]', () => chep(w.id));
    on(d, 'click', '[data-bo-chia]', b => { const [loai, ma] = b.dataset.boChia.split(':'); App.lam(b, async () => { await api.post(U + '/chia/bo', { id: w.id, loai, ma: +ma }); b.closest('li').remove(); xong(); }, 'Đã thôi chia sẻ'); });
  };

  /* ---------- Vẽ ---------- */
  const conDong = c => html`<li class="${c.tt === 3 ? 'xong' : ''}"><span class="mt-cham ${TT[c.tt][1]}"></span><button type="button" data-viec="${c.id}"><b>${c.ten}</b><small>${c.ai?.ten || ''}, ${hanGon(c).toLowerCase()}</small></button><span class="tt ${TT[c.tt][1]}">${TT[c.tt][0]}</span></li>`;
  const nguoi = w => html`<div class="mt-p-nguoi"><div>${MT.mat(w.ai)}<span><small>Phụ trách chính</small><b>${w.ai?.ten || ''}</b></span></div><div>${MT.mat(w.giao)}<span><small>${w.giao?.id === w.ai?.id ? 'Tự đề xuất' : 'Người giao'}</small><b>${w.giao?.ten || ''}</b></span></div>
    ${w.phoi.length ? html`<div class="mt-p-phoi"><small>Phối hợp</small><span>${w.phoi.map(n => html`<span class="mt-ng-the">${MT.mat(n)}${n.ten}</span>`)}</span></div>` : ''}</div>`;
  const phanTrai = D => {
    const w = D.viec, kq = D.ket_qua, xoaTep = t => D.gui_tep && (D.xoa_tep || t.ai === App.me.id);
    return html`${w.cha ? html`<button type="button" class="mt-len" data-viec="${w.cha.id}">${icon('trai')}<span>Thuộc việc: <b>${w.cha.ten}</b></span></button>` : ''}
      <h3 class="mt-p-ten">${w.ten}</h3>
      <p class="mt-d-tt"><span class="tt ${TT[w.tt][1]}">${TT[w.tt][0]}</span>${w.uu ? html`<span class="tt chu-y">Ưu tiên</span>` : ''}<span class="${w.tre ? 'mt-tre' : ''}">${hanGon(w)}${w.tt < 2 ? `, ${fmt.ngay(w.han)}` : ''}</span></p>
      ${w.ph && w.tt < 2 ? html`<p class="mt-ph ${hanPh(w.ph).qua ? 'qua' : ''}">${icon('hen_gio')}<span>${hanPh(w.ph).chu}. ${w.ai?.id === App.me.id ? 'Bấm Nhận việc, hoặc viết bình luận nếu cần hỏi lại.' : `Đang chờ ${w.ai?.ten || ''}.`}</span></p>` : ''}
      ${w.pt == null ? '' : html`<div class="mt-p-td"><i class="mt-td" role="img" aria-label="Đã xong ${w.pt}%"><s style="width:${w.pt}%"></s></i><b class="so">${w.pt}%</b></div>`}
      ${w.tra && w.tt < 2 ? html`<p class="mt-tra"><b>Cần sửa:</b> ${w.tra}</p>` : ''}
      ${D.khen ? html`<div class="mt-d-nut"><button type="button" class="nut" data-khen>${icon('xong')}Khen</button></div>` : ''}
      ${w.lam.length ? html`<div class="mt-d-nut">${w.lam.map((k, i) => k === 'sua' ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : k === 'bo' ? html`<button type="button" class="nut" data-bo>Hủy việc</button>` : html`<button type="button" class="nut ${i ? '' : 'chinh'}" data-b="${k}">${nutCua(w, k)}</button>`)}</div>` : ''}
      ${w.da ? html`<p class="mt-len">${icon('cot')}<span>Hạng mục của dự án <b>${w.da.ten}</b>. Đổi hạn, người làm thì sửa ở dự án.</span><a class="nut be" href="/${w.da.ma}/#ke-hoach?hm=${w.da.hm}">Mở hạng mục</a></p>` : ''}
      ${nguoi(w)}
      ${kq && w.tt > 1 ? html`<section class="mt-kq-khoi"><h3>${icon('xong')}Kết quả</h3>${kq.nd ? html`<p class="mt-mo-ta">${coLink(kq.nd)}</p>` : ''}${App.VC.veTep(kq.tep)}<small class="mo">${kq.ai}, ${luc(kq.luc)}</small></section>` : ''}
      ${!kq && w.tt === 2 && w.da ? html`<p class="mo nho-chu">Ngày nộp: Chưa có số. Việc đã gửi duyệt ở dự án trước khi có phiếu này nên không tính đúng hạn hay trễ.</p>` : ''}
      <dl class="mt-dl"><dt>Xong khi</dt><dd>${w.xong_khi || (w.cha ? 'Theo việc cha' : '')}</dd><dt>Giúp kết quả</dt><dd>${w.kq_ten ? html`${w.kq_ten}` : 'Việc thường ngày, không gắn mục tiêu'}</dd>${w.phong ? html`<dt>Nhóm chat</dt><dd><button type="button" class="nut-chu" data-phong>${w.phong.ten}</button> <small class="mo">Cả nhóm xem được phiếu này</small></dd>` : ''}${D.chia.length ? html`<dt>Chia sẻ với</dt><dd>${D.chia.map(c => c.ten).join(', ')}</dd>` : ''}</dl>
      ${D.mo_ta ? html`<section><h3>Mô tả</h3><p class="mt-mo-ta">${coLink(D.mo_ta)}</p></section>` : ''}
      ${D.tep.length || D.gui_tep ? html`<section><h3>Ảnh, link đính kèm ${D.tep.length ? html`<small class="so">${D.tep.length}</small>` : ''}${D.gui_tep ? html`<button type="button" class="nut be" data-them-tep>${icon('them')}Thêm</button>` : ''}</h3>${App.VC.veTep(D.tep, xoaTep)}</section>` : ''}
      ${w.cha ? '' : D.con.length || D.con_khac || D.them_con ? html`<section><h3>Việc con ${w.con ? html`<small class="so">${w.con.xong}/${w.con.tong} xong</small>` : ''}${D.them_con ? html`<button type="button" class="nut be" data-them-con>${icon('them')}Thêm việc con</button>` : ''}</h3>${D.con.length ? html`<ul class="mt-ds-con">${D.con.map(conDong)}</ul>` : ''}${D.con_khac ? html`<p class="mo nho-chu">${D.con.length ? 'Còn ' : ''}${D.con_khac} việc con của người khác.</p>` : ''}</section>` : ''}`;
  };
  const tabBl = D => {
    const w = D.viec, loi = D.buoc.filter(b => LOI.includes(b.viec)).reverse(), phu = (D.nhanh?.lam || []).filter(k => /^lui/.test(k));
    return html`${D.roi ? html`<p class="mo nho-chu">Bạn đã rời nhóm chat của việc này nên có thể không thấy bình luận viết sau lúc rời.${D.khuat ? ' Mô tả và việc cần làm cũng không hiện nữa.' : ''}${w.ai?.id === App.me.id && w.giao?.id !== App.me.id ? ' Cần hỏi thì bấm Hỏi lại trên tin báo việc ở chuông, người giao trả lời riêng cho bạn.' : ''}</p>` : w.loi > loi.length ? html`<p class="mo nho-chu">Chỉ hiện ${loi.length} lời gần nhất.</p>` : ''}${loi.length ? html`<ul class="mt-loi-ds">${loi.map(b => html`<li><p><b>${b.ai}</b><time class="so">${luc(b.luc)}</time></p><div>${coLink(b.nd)}</div></li>`)}</ul>` : html`<p class="mo mt-p-trong">Chưa có bình luận nào. Hỏi lại, báo tiến độ hay dán link file đều viết ở đây.</p>`}
      ${D.nhanh?.lui ? html`<p class="mt-tra"><b>Xin lùi tới ${fmt.ngay(D.nhanh.lui.han)}:</b> ${D.nhanh.lui.nd}</p>` : ''}${phu.length ? html`<div class="mt-d-nut">${phu.map(k => html`<button type="button" class="nut be" data-phu="${k}">${App.TB.LAM[k]}</button>`)}</div>` : ''}
      <div class="mt-them-dong"><textarea name="loi" data-giu="loi" rows="1" maxlength="1000" placeholder="Viết bình luận" aria-label="Viết bình luận"></textarea><button type="button" class="nut be chinh" data-gui-loi>Gửi</button></div>`;
  };
  const tabMuc = D => {
    const nhom = new Map([['', []]]); for (const m of D.muc) nhom.set(m.ds, [...(nhom.get(m.ds) || []), m]); if (!nhom.get('').length && (nhom.size > 1 || !D.doi_muc)) nhom.delete('');
    return html`${[...nhom].map(([ds, m]) => html`<div class="mt-nhom-muc"><h4>${ds || CHUNG}${m.length ? html`<small class="so">${m.filter(i => i.xong).length}/${m.length}</small>` : ''}</h4><ul class="mt-muc">${m.map(i => html`<li class="${i.xong ? 'xong' : ''}"><label><input type="checkbox" data-muc="${i.id}" ${i.xong ? 'checked' : ''} ${D.doi_muc ? '' : 'disabled'}><span>${i.nd}</span></label>${D.doi_muc ? html`<button type="button" class="nut-icon" data-bo-muc="${i.id}" aria-label="Xóa ${i.nd}">${icon('dong')}</button>` : ''}</li>`)}</ul>
        ${D.doi_muc ? html`<div class="mt-them-dong"><input data-giu="muc:${ds}" data-ds="${ds}" maxlength="200" placeholder="Thêm việc cần làm, bấm Enter" aria-label="Thêm vào ${ds || CHUNG}" autocomplete="off" enterkeyhint="done"><button type="button" class="nut be" data-them-muc>Thêm</button></div>` : ''}</div>`)}
      ${D.doi_muc ? html`<button type="button" class="nut-chu" data-ds-moi>+ Thêm danh sách việc cần làm</button>` : D.muc.length ? '' : html`<p class="mo mt-p-trong">Phiếu này chưa có việc cần làm nào.</p>`}`;
  };
  const tabLs = D => html`<ul class="mt-qua">${D.buoc.filter(b => !LOI.includes(b.viec)).map(b => html`<li><time class="so">${b.luc.slice(11, 16)} ${fmt.ngayNgan(b.luc)}</time><span><b>${b.ai}</b> ${BUOC[b.viec] || b.viec}${b.nd ? html`<small>${b.nd}</small>` : ''}</span></li>`)}</ul>`;

  MT.moViec = async id => {
    let D; try { [D] = await Promise.all([api.get(U + '/mot', { id }), App.viecChung()]); } catch (e) { return App.toast(e.message, 'loi'); }
    let doi = false, tab = D.muc.some(m => !m.xong) ? 'muc' : 'bl'; const d = App.modal({ tieuDe: `Việc V${id}`, keo: true, rong: 'mt-phieu', huongDan: 'viec-duoc-giao', than: html`<div class="mt-p-khung"><div class="mt-p-trai"></div><div class="mt-p-phai"><div class="tab gach" role="tablist"></div><div data-tab-than></div></div></div>` }), T = $('.than', d);
    if (D.chia_duoc) App.VC.nutDau(d, [{ ten: 'Chia sẻ việc này', icon: 'chia', lam: () => chiaSe(D, () => { doi = true; tai(); }) }]);
    App.VC.nutDau(d, [{ ten: 'Chép link việc', icon: 'link', lam: () => chep(id) }]); App.VC.nutToan(d, 'phieu-toan');
    const tai = async () => { D = await api.get(U + '/mot', { id }); doi = true; v(); };
    const taiLai = () => tai().catch(() => App.toast('Đã lưu. Mạng chậm nên phiếu chưa cập nhật, đóng rồi mở lại để xem', 'loi'));
    /* Gửi xong mà tải lại hỏng thì vẫn là đã gửi, đừng để người dùng gửi lần nữa */
    const goi = (nut, duong, than) => App.lam(nut, async () => { await api.post(U + duong, { id, ...than }); doi = true; await taiLai(); return true; });
    const NHAP = new Map(), giu = () => $$('[data-giu]', T).forEach(i => NHAP.set(i.dataset.giu, i.value));
    const v = () => {
      giu(); const dang = document.activeElement, cho = T.contains(dang) && dang.dataset.giu != null ? [dang.dataset.giu, dang.selectionStart, dang.selectionEnd] : null, so = { bl: D.viec.loi, muc: D.muc.length };
      ve($('.mt-p-trai', T), phanTrai(D)); ve($('[role=tablist]', T), Object.entries(TAB).map(([k, t]) => html`<button type="button" role="tab" data-tab="${k}" aria-selected="${String(k === tab)}" aria-pressed="${String(k === tab)}">${t}${so[k] ? html` <small class="so">${so[k]}</small>` : ''}</button>`));
      ve($('[data-tab-than]', T), { bl: tabBl, muc: tabMuc, ls: tabLs }[tab](D));
      $$('[data-giu]', T).forEach(i => { i.value = NHAP.get(i.dataset.giu) || ''; }); if (cho) { const i = $$('[data-giu]', T).find(x => x.dataset.giu === cho[0]); i?.focus(); i?.setSelectionRange(cho[1], cho[2]); }
    };
    v();
    /* Đang gõ dở mà đóng, chuyển phiếu thì hỏi lại */
    const coChu = () => { giu(); return [...NHAP.values()].some(x => x.trim()); }, boDuoc = async () => !coChu() || App.hoi('Bỏ nội dung đang viết?', { nut: 'Bỏ, không gửi', huy: 'Viết tiếp', nguy: true, giaiThich: 'Lời bạn vừa viết chưa được gửi.' });
    let hoi = false; d.dangBan = coChu; d.thuDong = async () => { if (hoi) return; hoi = true; const duoc = await boDuoc(); hoi = false; if (duoc) d.dong(); };
    d.addEventListener('close', () => { if (doi) MT.moi(); });
    const sang = async lam_ => { if (!await boDuoc()) return; doi = false; d.dong(); lam_(); };
    on(d, 'click', '[data-khen]', b => App.lam(b, async () => { await taiJs('/tt/js/loi-khen.js'); await App.moKhen({ viec: id }, [D.viec.ai], () => { D.khen = false; v(); }); }));
    on(d, 'click', '[data-tab]', b => { giu(); tab = b.dataset.tab; v(); });
    on(d, 'click', '[data-viec]', b => sang(() => MT.moViec(+b.dataset.viec)));
    on(d, 'click', '[data-b]', b => sang(() => lam(null, D.viec, b.dataset.b)));
    on(d, 'click', '[data-phu]', b => sang(() => App.TB.xuLy(null, b.dataset.phu, { v: D.nhanh }, () => MT.moi())));
    on(d, 'click', '[data-sua]', () => sang(() => MT.giao({}, { ...D.viec, mo_ta: D.mo_ta })));
    on(d, 'click', '[data-phong]', () => sang(() => App.diToi('chat-nb', { p: D.viec.phong.id, ...(D.tin ? { tin: D.tin } : {}) })));
    on(d, 'click', '[data-them-con]', () => sang(() => MT.giao({ ai: D.viec.ai?.id, cha: D.viec })));
    on(d, 'click', '[data-bo]', async () => {
      const w = D.viec, n = w.con ? w.con.tong - w.con.xong : 0;
      if (await App.hoi('Hủy việc này?', { nut: 'Hủy việc', nguy: true, giaiThich: `Việc${n ? ` cùng ${n} việc con chưa xong` : ''} sẽ biến khỏi danh sách${w.ai?.id === App.me.id && !n ? '.' : ', người làm nhận được chuông.'}` }) && await guiBuoc(null, w.id, 'bo')) d.dong();
    });
    on(d, 'click', '[data-xem-anh]', b => { const ds = [...b.closest('.vc-anh').querySelectorAll('[data-xem-anh]')], cac = [...D.tep, ...(D.ket_qua?.tep || [])]; App.VC.xemAnh(ds.map(x => cac.find(t => t.id === +x.dataset.xemAnh).nd), ds.indexOf(b)); });
    on(d, 'click', '[data-xoa-tep]', async b => { if (await App.hoi('Xóa tệp đính kèm này?', { nut: 'Xóa', nguy: true })) goi(b, '/tep', { viec: 'xoa', tep: +b.dataset.xoaTep }); });
    on(d, 'click', '[data-them-tep]', () => {
      const so = k => D.tep.filter(t => t.kieu === k).length; let o_; if (so('anh') >= 5 && so('link') >= 20) return App.toast('Việc này đã đủ 5 ảnh và 20 link', 'loi');
      App.modal({ tieuDe: 'Thêm ảnh, link', nut: 'Đính kèm', rong: 'vc-kq', than: html`<div data-tep></div>`, mo: h => { o_ = App.VC.oTep($('[data-tep]', h), { anh: 5 - so('anh'), link: 20 - so('link') }); }, luu: async () => { if (!o_.co()) throw new Error('Chọn ảnh hoặc dán link'); await api.post(U + '/tep', { id, viec: 'them', ...await o_.lay() }); await taiLai(); } });
    });
    on(d, 'change', '[data-muc]', i => goi(i, '/muc', { viec: 'tich', muc: +i.dataset.muc, xong: i.checked }).then(ok => { if (!ok) i.checked = !i.checked; }));
    on(d, 'click', '[data-bo-muc]', b => goi(b, '/muc', { viec: 'xoa', muc: +b.dataset.boMuc }));
    const themMuc = i => { const nd = i.value.trim(), k = i.dataset.giu, lai = () => $$('[data-giu]', T).find(x => x.dataset.giu === k); if (!nd) return i.focus(); i.value = ''; goi(i.nextElementSibling, '/muc', { viec: 'them', nd, ds: i.dataset.ds }).then(ok => { const m = lai(); if (!ok && m) m.value = nd; m?.focus(); }); };
    on(d, 'click', '[data-them-muc]', b => themMuc(b.previousElementSibling));
    on(d, 'click', '[data-ds-moi]', () => App.modal({ tieuDe: 'Thêm danh sách việc cần làm', nut: 'Thêm', rong: 'nho', than: html`${o('Tên danh sách', html`<input name="ds" maxlength="80" placeholder="Ví dụ: Chuẩn bị trước khi chạy" autocomplete="off">`, { bat: true })}${o('Việc cần làm, mỗi dòng một việc', html`<textarea name="nd" rows="5" maxlength="6000"></textarea>`, { bat: true })}`, luu: async f => { const nd = f.nd.split('\n').map(x => x.trim()).filter(Boolean); if (!f.ds) throw new Error('Ghi tên danh sách'); if (!nd.length) throw new Error('Ghi ít nhất một việc cần làm'); await api.post(U + '/muc', { id, viec: 'them', ds: f.ds, nd }); await taiLai(); } }));
    const guiLoi = b => { const i = $('[name=loi]', T), nd = i.value.trim(); if (!nd) return i.focus(); i.value = ''; goi(b, '/loi', { nd }).then(ok => { const m = $('[name=loi]', T); if (!ok && m) m.value = nd; }); };
    on(d, 'click', '[data-gui-loi]', guiLoi);
    d.addEventListener('keydown', e => { if (e.key !== 'Enter' || e.isComposing) return; if (e.target.dataset?.ds != null) { e.preventDefault(); themMuc(e.target); } if (e.target.name === 'loi' && !e.shiftKey && !camUng()) { e.preventDefault(); guiLoi($('[data-gui-loi]', T)); } });
  };
})();
