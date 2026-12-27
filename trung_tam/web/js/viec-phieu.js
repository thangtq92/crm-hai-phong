'use strict';
/* Phiếu một việc (xem, tích bước, việc con, trao đổi) và hộp Giao việc. Dữ liệu: giao_viec.py, viec_them.py */
(() => {
  const { U, TT, BUOC, lam, hanGon, nutCua, guiBuoc } = MT.V;
  /* Chữ có đường dẫn thì bấm được, mở tab mới */
  const coLink = t => String(t).split(/(https?:\/\/[^\s<>"']+)/).map((x, i) => i % 2 ? html`<a href="${x}" target="_blank" rel="noopener noreferrer nofollow">${x.length > 60 ? x.slice(0, 57) + '…' : x}</a>` : x);
  const luc = s => `${s.slice(11, 16)} ${s.slice(0, 10) === homNay() ? 'hôm nay' : fmt.ngayNgan(s)}`;
  const LOI = ['loi', 'hoi', 'dap'];

  MT.moViec = async id => {
    let D; try { D = await api.get(U + '/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    let doi = false; const d = App.modal({ tieuDe: `Việc V${id}`, keo: true, rong: 'mt-phieu', huongDan: 'viec-duoc-giao', than: '' }), T = $('.than', d);
    const tai = async () => { D = await api.get(U + '/mot', { id }); doi = true; v(); };
    /* Gửi xong mà tải lại hỏng thì vẫn là đã gửi, đừng để người dùng gửi lần nữa */
    const goi = (nut, duong, than) => App.lam(nut, async () => { await api.post(U + duong, { id, ...than }); doi = true; try { await tai(); } catch { App.toast('Đã lưu. Mạng chậm nên phiếu chưa cập nhật, đóng rồi mở lại để xem', 'loi'); } return true; });
    const conDong = c => html`<li class="${c.tt === 3 ? 'xong' : ''}"><span class="mt-cham ${TT[c.tt][1]}"></span><button type="button" data-viec="${c.id}"><b>${c.ten}</b><small>${c.ai?.ten || ''}, ${hanGon(c).toLowerCase()}</small></button><span class="tt ${TT[c.tt][1]}">${TT[c.tt][0]}</span></li>`;
    const v = () => {
      const w = D.viec, phu = (D.nhanh?.lam || []).filter(k => /^(hoi|lui)/.test(k)), loi = D.buoc.filter(b => LOI.includes(b.viec)).reverse(), qua = D.buoc.filter(b => !LOI.includes(b.viec)), dang = document.activeElement, cho = T.contains(dang) && ['loi', 'buoc'].includes(dang.name) ? [dang.name, dang.selectionStart, dang.selectionEnd] : null, giu = $('[name=loi]', T)?.value || '', giuBuoc = $('[name=buoc]', T)?.value || '', mo = $('.mt-lich-su', T)?.open;
      ve(T, html`${w.cha ? html`<button type="button" class="mt-len" data-viec="${w.cha.id}">${icon('trai')}<span>Thuộc việc: <b>${w.cha.ten}</b></span></button>` : ''}
        <h3 class="mt-p-ten">${w.ten}</h3>
        <p class="mt-d-tt"><span class="tt ${TT[w.tt][1]}">${TT[w.tt][0]}</span>${w.uu ? html`<span class="tt chu-y">Ưu tiên</span>` : ''}<span class="${w.tre ? 'mt-tre' : ''}">${hanGon(w)}${w.tt < 2 ? `, ${fmt.ngay(w.han)}` : ''}</span></p>
        ${w.pt == null ? '' : html`<div class="mt-p-td"><i class="mt-td" role="img" aria-label="Đã xong ${w.pt}%"><s style="width:${w.pt}%"></s></i><b class="so">${w.pt}%</b></div>`}
        ${w.tra && w.tt < 2 ? html`<p class="mt-tra"><b>Cần sửa:</b> ${w.tra}</p>` : ''}
        ${w.lam.length ? html`<div class="mt-d-nut">${w.lam.map((k, i) => k === 'sua' ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : k === 'bo' ? html`<button type="button" class="nut" data-bo>Hủy việc</button>` : html`<button type="button" class="nut ${i ? '' : 'chinh'}" data-b="${k}">${nutCua(w, k)}</button>`)}</div>` : ''}
        <div class="mt-p-nguoi"><div>${MT.mat(w.ai)}<span><small>Người làm</small><b>${w.ai?.ten || ''}</b></span></div><div>${MT.mat(w.giao)}<span><small>${w.giao?.id === w.ai?.id ? 'Tự đề xuất' : 'Người giao'}</small><b>${w.giao?.ten || ''}</b></span></div></div>
        <dl class="mt-dl"><dt>Xong khi</dt><dd>${w.xong_khi || (w.cha ? 'Theo việc cha' : '')}</dd><dt>Giúp kết quả</dt><dd>${w.kq_ten ? html`${w.kq_ten}` : 'Việc thường ngày, không gắn mục tiêu'}</dd>${w.phong ? html`<dt>Nhóm chat</dt><dd><button type="button" class="nut-chu" data-phong>${w.phong.ten}</button> <small class="mo">Cả nhóm xem được phiếu này</small></dd>` : ''}</dl>
        ${D.mo_ta ? html`<section><h3>Mô tả</h3><p class="mt-mo-ta">${coLink(D.mo_ta)}</p></section>` : ''}
        ${D.muc.length || D.doi_muc ? html`<section><h3>Các bước ${D.muc.length ? html`<small class="so">${D.muc.filter(m => m.xong).length}/${D.muc.length}</small>` : ''}</h3><ul class="mt-muc">${D.muc.map(m => html`<li class="${m.xong ? 'xong' : ''}"><label><input type="checkbox" data-muc="${m.id}" ${m.xong ? 'checked' : ''} ${D.doi_muc ? '' : 'disabled'}><span>${m.nd}</span></label>${D.doi_muc ? html`<button type="button" class="nut-icon" data-bo-muc="${m.id}" aria-label="Xóa bước ${m.nd}">${icon('dong')}</button>` : ''}</li>`)}</ul>
          ${D.doi_muc ? html`<div class="mt-them-dong"><input name="buoc" maxlength="200" value="${giuBuoc}" placeholder="Thêm một bước, bấm Enter" aria-label="Thêm một bước" autocomplete="off" enterkeyhint="done"><button type="button" class="nut be" data-them-muc>Thêm</button></div>` : ''}</section>` : ''}
        ${w.cha ? '' : D.con.length || D.con_khac || D.them_con ? html`<section><h3>Việc con ${w.con ? html`<small class="so">${w.con.xong}/${w.con.tong} xong</small>` : ''}${D.them_con ? html`<button type="button" class="nut be" data-them-con>${icon('them')}Thêm việc con</button>` : ''}</h3>${D.con.length ? html`<ul class="mt-ds-con">${D.con.map(conDong)}</ul>` : ''}${D.con_khac ? html`<p class="mo nho-chu">${D.con.length ? 'Còn ' : ''}${D.con_khac} việc con của người khác.</p>` : ''}${D.con.length || D.con_khac ? '' : html`<p class="mo nho-chu">Việc lớn thì chia cho từng người, mỗi người một phần có hạn riêng.</p>`}</section>` : ''}
        <section><h3>Trao đổi ${w.loi ? html`<small class="so">${w.loi}</small>` : ''}</h3>${w.loi > loi.length ? html`<p class="mo nho-chu">Chỉ hiện ${loi.length} lời gần nhất.</p>` : ''}${loi.length ? html`<ul class="mt-loi-ds">${loi.map(b => html`<li><p><b>${b.ai}</b><time class="so">${luc(b.luc)}</time></p><div>${coLink(b.nd)}</div></li>`)}</ul>` : ''}
          <div class="mt-them-dong"><textarea name="loi" rows="1" maxlength="1000" placeholder="Hỏi lại, báo tiến độ, dán link file" aria-label="Viết trao đổi">${giu}</textarea><button type="button" class="nut be chinh" data-gui-loi>Gửi</button></div>
          ${D.nhanh?.lui ? html`<p class="mt-tra"><b>Xin lùi tới ${fmt.ngay(D.nhanh.lui.han)}:</b> ${D.nhanh.lui.nd}</p>` : ''}${phu.filter(k => k !== 'hoi').length ? html`<div class="mt-d-nut">${phu.filter(k => k !== 'hoi').map(k => html`<button type="button" class="nut be" data-phu="${k}">${App.TB.LAM[k]}</button>`)}</div>` : ''}</section>
        <details class="mt-lich-su" ${mo ? 'open' : ''}><summary>Đã qua ${qua.length} lần đổi</summary><ul class="mt-qua">${qua.map(b => html`<li><time class="so">${b.luc.slice(11, 16)} ${fmt.ngayNgan(b.luc)}</time><span><b>${b.ai}</b> ${BUOC[b.viec] || b.viec}${b.nd ? html`<small>${b.nd}</small>` : ''}</span></li>`)}</ul></details>`);
      if (cho) { const i = $(`[name=${cho[0]}]`, T); i?.focus(); i?.setSelectionRange(cho[1], cho[2]); }
    };
    v();
    /* Đang gõ dở trao đổi hay một bước mà đóng, chuyển phiếu thì hỏi lại */
    const coChu = () => ['loi', 'buoc'].some(n => $(`[name=${n}]`, T)?.value.trim()), boDuoc = async () => !coChu() || App.hoi('Bỏ nội dung đang viết?', { nut: 'Bỏ, không gửi', huy: 'Viết tiếp', nguy: true, giaiThich: 'Lời bạn vừa viết chưa được gửi.' });
    let hoi = false; d.dangBan = coChu; d.thuDong = async () => { if (hoi) return; hoi = true; const duoc = await boDuoc(); hoi = false; if (duoc) d.dong(); };
    d.addEventListener('close', () => { if (doi) { App.demViec(); App.lamMoi(); } });
    const sang = async lam_ => { if (!await boDuoc()) return; doi = false; d.dong(); lam_(); };
    on(d, 'click', '[data-viec]', b => sang(() => MT.moViec(+b.dataset.viec)));
    on(d, 'click', '[data-b]', b => sang(() => lam(null, D.viec, b.dataset.b)));
    on(d, 'click', '[data-phu]', b => sang(() => App.TB.xuLy(null, b.dataset.phu, { v: D.nhanh }, () => App.lamMoi())));
    on(d, 'click', '[data-sua]', () => sang(() => MT.giao({}, { ...D.viec, mo_ta: D.mo_ta })));
    on(d, 'click', '[data-phong]', () => sang(() => App.diToi('chat-nb', { p: D.viec.phong.id, ...(D.tin ? { tin: D.tin } : {}) })));
    on(d, 'click', '[data-them-con]', () => sang(() => MT.giao({ ai: D.viec.ai?.id, cha: D.viec })));
    on(d, 'click', '[data-bo]', async () => {
      const w = D.viec, n = w.con ? w.con.tong - w.con.xong : 0;
      if (await App.hoi('Hủy việc này?', { nut: 'Hủy việc', nguy: true, giaiThich: `Việc${n ? ` cùng ${n} việc con chưa xong` : ''} sẽ biến khỏi danh sách${w.ai?.id === App.me.id && !n ? '.' : ', người làm nhận được chuông.'}` }) && await guiBuoc(null, w.id, 'bo')) d.dong();
    });
    on(d, 'change', '[data-muc]', i => goi(i, '/muc', { viec: 'tich', muc: +i.dataset.muc, xong: i.checked }).then(ok => { if (!ok) i.checked = !i.checked; }));
    on(d, 'click', '[data-bo-muc]', b => goi(b, '/muc', { viec: 'xoa', muc: +b.dataset.boMuc }));
    const themMuc = () => { const i = $('[name=buoc]', T), nd = i.value.trim(); if (!nd) return i.focus(); i.value = ''; goi($('[data-them-muc]', T), '/muc', { viec: 'them', nd }).then(ok => { const m = $('[name=buoc]', T); if (!ok && m) m.value = nd; m?.focus(); }); };
    on(d, 'click', '[data-them-muc]', themMuc);
    const guiLoi = b => { const i = $('[name=loi]', T), nd = i.value.trim(); if (!nd) return i.focus(); i.value = ''; goi(b, '/loi', { nd }).then(ok => { if (!ok) $('[name=loi]', T).value = nd; }); };
    on(d, 'click', '[data-gui-loi]', guiLoi);
    d.addEventListener('keydown', e => { if (e.key !== 'Enter' || e.isComposing) return; if (e.target.name === 'buoc') { e.preventDefault(); themMuc(); } if (e.target.name === 'loi' && !e.shiftKey && !camUng()) { e.preventDefault(); guiLoi($('[data-gui-loi]', T)); } });
  };

  /* ---------- Hộp Giao việc ----------
     tu: { ai, kq_id, phong_id, cha: việc cha, tin: tin trong chat, mau: việc mẫu, ten, mo_ta, han }. v: việc đang sửa */
  MT.giao = async (tu = {}, v) => {
    let D; try { D = await api.get(U + '/giao'); } catch (e) { return App.toast(e.message, 'loi'); }
    const { ai = 0, kq_id = 0, cha, tin, mau, phong_id } = tu, minh = App.me.id; let ng = D.nguoi;
    if (tin && !ng.some(n => n.id === ai)) ng = [...ng, { ...tu.nguoi, uu: {} }]; /* việc đã giao trong chat cho người mình không quản lý */
    const nhieu = ng.length > 1, quy = [...new Set(D.kq.map(k => k.quy))], thu2 = n => congNgay(n, -((new Date(n + 'T00:00').getDay() + 6) % 7)), tenNg = n => n.id === minh ? `${n.ten} (tôi)` : n.ten + (n.chuc ? `, ${n.chuc}` : '');
    const t6 = congNgay(thu2(D.nay), 4); let han0 = v?.han || (tu.han >= D.nay ? tu.han : '') || (mau ? congNgay(D.nay, mau.ngay) : t6 > D.nay ? t6 : congNgay(D.nay, 3)); /* mặc định thứ Sáu tuần này */
    const tran = cha && (cha.han > D.nay ? cha.han : D.nay); if (cha && han0 > tran) han0 = tran;
    const chonKq = html`<select name="kq_id"><option value="">Việc thường ngày, không gắn mục tiêu</option>${v?.kq_id && !D.kq.some(k => k.id === v.kq_id) ? html`<option value="${v.kq_id}" selected>${v.kq_ten}</option>` : ''}${quy.flatMap(q => [...new Set(D.kq.filter(k => k.quy === q).map(k => k.mt_ten))].map(t => html`<optgroup label="${quy.length > 1 ? MT.chuQuy(q) + ': ' : ''}${t}">${D.kq.filter(k => k.quy === q && k.mt_ten === t).map(k => html`<option value="${k.id}" ${k.id === (v ? v.kq_id : kq_id) ? 'selected' : ''}>${k.ten}</option>`)}</optgroup>`))}</select>`;
    const dongCon = (c = {}) => html`<div class="mt-con-o"><input name="con_ten" maxlength="120" value="${c.ten || ''}" placeholder="Tên việc con" aria-label="Tên việc con" autocomplete="off">${nhieu ? chon('con_ai', ng.map(n => [n.id, tenNg(n)]), '', { rong: c.vi_tri ? `Người làm chung (mẫu: ${c.vi_tri})` : 'Cùng người làm', nhan: 'Người làm việc con' }) : ''}<button type="button" class="nut-icon" data-bo-con aria-label="Bỏ việc con này">${icon('dong')}</button></div>`;
    const dau = v || mau || tu;
    const d = App.modal({
      tieuDe: v ? 'Sửa việc' : cha ? 'Thêm việc con' : tin ? 'Mở phiếu chi tiết' : nhieu ? 'Giao việc' : 'Thêm việc của tôi', nut: v ? 'Lưu' : tin ? 'Tạo phiếu' : nhieu && !cha ? 'Giao việc' : 'Thêm việc', huongDan: 'giao-viec-theo-muc-tieu',
      than: html`${cha ? html`<p class="mt-len tinh">${icon('phai')}<span>Thuộc việc: <b>${cha.ten}</b>, hạn ${fmt.ngay(cha.han)}</span></p>` : ''}${phong_id ? html`<p class="mt-len tinh">${icon('chat')}<span>Việc của nhóm chat: cả nhóm xem được, trong nhóm có tin báo</span></p>` : ''}${tin ? html`<p class="mt-tra mt-nhac">Lời trong chat được chép vào phiếu. Quản lý của người làm, Giám đốc và Chủ hệ thống đọc được phiếu này${tu.nhom ? ', cả nhóm chat cũng vậy' : ', dù đây là tin nhắn riêng'}.</p>` : ''}
        <div class="luoi">${o('Việc cần làm', html`<input name="ten" maxlength="120" autocomplete="off" value="${dau.ten || ''}" placeholder="Ví dụ: Gọi lại 40 khách mua cách đây 60 ngày">`, { ca: true, bat: true })}
        ${v || !nhieu ? '' : o(mau?.vi_tri ? `Giao cho (mẫu: ${mau.vi_tri})` : 'Giao cho', chon('ai', (tin ? ng.filter(n => n.id === ai) : ng).map(n => [n.id, tenNg(n)]), ng.some(n => n.id === ai) ? ai : '', { rong: tin ? null : 'Chọn người' }), { bat: true })}${o('Hạn', oNgay('han', han0, { min: v && v.han < D.nay ? v.han : D.nay, max: tran || undefined }), { bat: true, ca: !!v || !nhieu })}
        ${o('Thế nào là xong', html`<textarea name="xong_khi" maxlength="200" rows="2" placeholder="Điều nhìn vào là biết xong hay chưa">${dau.xong_khi || ''}</textarea>`, { ca: true, bat: true })}
        ${o('Mô tả, cách làm, link file', html`<textarea name="mo_ta" maxlength="2000" rows="3" placeholder="Không bắt buộc">${dau.mo_ta || ''}</textarea>`, { ca: true })}
        ${v ? '' : o('Các bước, mỗi dòng một bước', html`<textarea name="muc" rows="${Math.max(3, Math.min(6, mau?.muc.length || 0))}" placeholder="Người làm tích từng bước, bạn nhìn tiến độ là biết tới đâu">${(mau?.muc || []).join('\n')}</textarea>`, { ca: true })}
        ${v || cha ? '' : html`<div class="ca mt-con-khoi"><span class="mt-con-dau">Việc con</span><small class="mo">Việc lớn thì chia cho từng người. Việc cha chỉ báo xong được khi mọi việc con đã xong.</small><div data-cac-con>${(mau?.con || []).map(dongCon)}</div><button type="button" class="nut be" data-them-con>${icon('them')}Thêm việc con</button></div>`}
        ${cha ? '' : D.kq.length || v?.kq_id ? o('Giúp kết quả nào của mục tiêu', chonKq, { ca: true }) : ''}
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="uu" ${dau.uu ? 'checked' : ''}><span>Ưu tiên của tuần<small class="mo" data-uu></small></span></label>
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="duyet" ${v ? v.duyet ? 'checked' : '' : 'checked'}><span data-duyet>Xong thì chờ duyệt<small class="mo"></small></span></label></div>`,
      luu: async f => {
        const lam_ = v ? v.ai.id : nhieu ? +f.ai : minh; if (!lam_) throw new Error('Chọn người làm');
        const con = $$('.mt-con-o', d).map(h => ({ ten: $('[name=con_ten]', h).value.trim(), ai: +$('[name=con_ai]', h)?.value || lam_ })).filter(c => c.ten);
        const r = await api.post(U, { ...(v ? { id: v.id } : { ai: lam_, muc: (f.muc || '').split('\n').map(i => i.trim()).filter(Boolean), con, ...(cha ? { cha_id: cha.id } : tin ? { tin } : phong_id ? { phong_id } : {}) }), ten: f.ten, xong_khi: f.xong_khi, mo_ta: f.mo_ta, han: f.han, uu: f.uu, duyet: f.duyet, kq_id: f.kq_id ? +f.kq_id : null });
        App.toast(v ? 'Đã lưu việc' : lam_ === minh ? 'Đã thêm vào việc của bạn' : 'Đã giao, người làm nhận được chuông', 'ok', { lau: 5000, nut: v || cha ? [] : [['Mở phiếu', () => MT.moViec(r.id)]] }); App.demViec(); App.lamMoi(); if (cha) setTimeout(() => MT.moViec(cha.id), 60);
      },
    });
    on(d, 'click', '[data-them-con]', () => { if ($$('.mt-con-o', d).length >= 10) return App.toast('Mỗi lần thêm tối đa 10 việc con', 'loi'); const h = document.createElement('div'); ve(h, dongCon()); const c = h.firstElementChild; $('[data-cac-con]', d).append(c); $('input', c).focus(); });
    on(d, 'click', '[data-bo-con]', b => b.closest('.mt-con-o').remove());
    const nhac = () => {
      const f = $('form', d), i = v ? v.ai.id : nhieu ? +f.ai.value : minh, n = ng.find(x => x.id === i), g = $('[data-uu]', d), t = f.han.value && thu2(f.han.value), co = (n?.uu?.[t] || 0) - (v?.uu && t === thu2(v.han < D.nay ? D.nay : v.han) ? 1 : 0), du = co >= D.uu_tien;
      g.textContent = !n || !t ? `Mỗi người tối đa ${D.uu_tien} việc ưu tiên mỗi tuần` : du ? `Tuần đó ${i === minh ? 'bạn' : n.ten} đã đủ ${D.uu_tien} việc ưu tiên` : `Tuần đó ${i === minh ? 'bạn' : n.ten} đang có ${co}/${D.uu_tien} việc ưu tiên`; g.classList.toggle('mt-tre', du); f.uu.disabled = du && !f.uu.checked;
      const cungCha = cha ? i === cha.ai?.id : v?.cha && !v.duyet, tuLam = i === minh && !App.la('chu'); $('[data-duyet]', d).parentElement.hidden = tuLam || cungCha; /* việc của chính mình thì luôn chờ duyệt; việc con của người làm việc cha thì duyệt cùng việc cha */
      $('[data-duyet] small', d).textContent = !f.duyet.checked ? 'Tắt: người làm tự đánh dấu xong' : 'Người giao xem kết quả rồi duyệt hoặc trả lại';
    };
    d.addEventListener('change', nhac); d.addEventListener('input', nhac); nhac();
  };

  /* Từ một việc trong Chat nội bộ: có phiếu rồi thì mở, chưa có thì điền sẵn để tạo */
  MT.tuChat = async (tin, nguoi) => {
    let r; try { r = await api.get(U + '/tu-chat', { tin, ...(nguoi ? { nguoi } : {}) }); } catch (e) { return App.toast(e.message, 'loi'); }
    if (r.viec_id) return MT.moViec(r.viec_id); if (r.xong) return App.toast('Việc này trong chat đã xong');
    MT.giao({ tin, ai: r.ai.id, nguoi: r.ai, ten: r.ten, mo_ta: r.mo_ta, han: r.han, nhom: r.nhom });
  };
})();
