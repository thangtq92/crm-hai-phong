'use strict';
/* Hộp Giao việc: việc chính, người phụ trách, người phối hợp, việc cần làm, việc con, ảnh và link; mở phiếu từ một việc trong Chat nội bộ. Dữ liệu: giao_viec.py, viec_nguoi.py */
(() => {
  const { U } = MT.V, thu2 = n => congNgay(n, -((new Date(n + 'T00:00').getDay() + 6) % 7));

  /* tu: { ai, kq_id, kq_ten, phong_id, cha: việc cha, tin: tin trong chat, mau: việc mẫu, ten, mo_ta, xong_khi, han, uu, sau: hàm nhận số phiếu vừa tạo, khi có thì màn gọi tự vẽ lại }. v: việc đang sửa */
  MT.giao = async (tu = {}, v) => {
    let D; try { [D] = await Promise.all([api.get(U + '/giao'), App.viecChung()]); } catch (e) { return App.toast(e.message, 'loi'); }
    const { ai = 0, kq_id = 0, cha, tin, mau, phong_id } = tu, minh = App.me.id; let ng = D.nguoi, tep;
    if (tin && !ng.some(n => n.id === ai)) ng = [...ng, { ...tu.nguoi, uu: {} }]; /* việc đã giao trong chat cho người mình không quản lý */
    const nhieu = ng.length > 1, quy = [...new Set(D.kq.map(k => k.quy))], tenNg = n => n.id === minh ? `${n.ten} (tôi)` : n.ten + (n.chuc ? `, ${n.chuc}` : '');
    const phoi = new Set((v?.phoi || []).map(n => String(n.id))), dsPhoi = [...ng.filter(n => n.id !== minh || phoi.has(String(n.id))), ...(v?.phoi || []).filter(n => !ng.some(i => i.id === n.id))].map(n => ({ k: String(n.id), ten: n.id === minh ? `${n.ten} (tôi)` : n.ten, phu: n.chuc, hinh: MT.mat(n) })), coPhoi = nhieu && dsPhoi.length > 0;
    const t6 = congNgay(thu2(D.nay), 4); let han0 = v?.han || (tu.han >= D.nay ? tu.han : '') || (mau ? congNgay(D.nay, mau.ngay) : t6 > D.nay ? t6 : congNgay(D.nay, 3)); /* mặc định thứ Sáu tuần này */
    const tran = cha && (cha.han > D.nay ? cha.han : D.nay); if (cha && han0 > tran) han0 = tran;
    const kqNgoai = [v, tu].find(i => i?.kq_id && !D.kq.some(k => k.id === i.kq_id)); /* kết quả của cả năm hay quý khác không nằm trong danh sách chọn, vẫn phải giữ */
    const chonKq = html`<select name="kq_id"><option value="">Việc thường ngày, không gắn mục tiêu</option>${kqNgoai ? html`<option value="${kqNgoai.kq_id}" selected>${kqNgoai.kq_ten}</option>` : ''}${quy.flatMap(q => [...new Set(D.kq.filter(k => k.quy === q).map(k => k.mt_ten))].map(t => html`<optgroup label="${quy.length > 1 ? MT.chuQuy(q) + ': ' : ''}${t}">${D.kq.filter(k => k.quy === q && k.mt_ten === t).map(k => html`<option value="${k.id}" ${k.id === (v ? v.kq_id : kq_id) ? 'selected' : ''}>${k.ten}</option>`)}</optgroup>`))}</select>`;
    const dongMuc = (nd = '') => html`<div class="mt-con-o mt-muc-o"><i aria-hidden="true"></i><input name="muc_o" maxlength="200" value="${nd}" placeholder="Việc cần làm" aria-label="Việc cần làm" autocomplete="off" enterkeyhint="next"><button type="button" class="nut-icon" data-bo-con aria-label="Bỏ dòng này">${icon('dong')}</button></div>`;
    const dongCon = (c = {}) => html`<div class="mt-con-o mt-viec-con"><input name="con_ten" maxlength="120" value="${c.ten || ''}" placeholder="Tên việc con" aria-label="Tên việc con" autocomplete="off">${nhieu ? chon('con_ai', ng.map(n => [n.id, tenNg(n)]), '', { rong: c.vi_tri ? `Người phụ trách chính (mẫu: ${c.vi_tri})` : 'Người phụ trách chính', nhan: 'Người làm việc con' }) : ''}<button type="button" class="nut-icon" data-bo-con aria-label="Bỏ việc con này">${icon('dong')}</button></div>`;
    const dau = v || mau || tu, muc0 = mau?.muc || [];
    const d = App.modal({
      tieuDe: v ? 'Sửa việc' : cha ? 'Thêm việc con' : tin ? 'Mở phiếu chi tiết' : nhieu ? 'Giao việc' : 'Thêm việc của tôi', rong: 'mt-hop-giao', nut: v ? 'Lưu' : tin ? 'Tạo phiếu' : nhieu && !cha ? 'Giao việc' : 'Thêm việc', huongDan: 'giao-viec-theo-muc-tieu',
      than: html`${cha ? html`<p class="mt-len tinh">${icon('phai')}<span>Thuộc việc: <b>${cha.ten}</b>, hạn ${fmt.ngay(cha.han)}</span></p>` : ''}${phong_id ? html`<p class="mt-len tinh">${icon('chat')}<span>Việc của nhóm chat: cả nhóm xem được, trong nhóm có tin báo</span></p>` : ''}${tin ? html`<p class="mt-tra mt-nhac">Lời trong chat được chép vào phiếu. Quản lý của người làm, Giám đốc và Chủ hệ thống đọc được phiếu này${tu.nhom ? ', cả nhóm chat cũng vậy' : ', dù đây là tin nhắn riêng'}.</p>` : ''}
        <div class="luoi">${o('Việc chính', html`<input name="ten" maxlength="120" autocomplete="off" value="${dau.ten || ''}" placeholder="Ví dụ: Gọi lại 40 khách mua cách đây 60 ngày">`, { ca: true, bat: true })}
        ${v || !nhieu ? '' : o(mau?.vi_tri ? `Phụ trách chính (mẫu: ${mau.vi_tri})` : 'Người phụ trách chính', chon('ai', (tin ? ng.filter(n => n.id === ai) : ng).map(n => [n.id, tenNg(n)]), ng.some(n => n.id === ai) ? ai : '', { rong: tin ? null : 'Chọn người' }), { bat: true })}${o('Hạn', oNgay('han', han0, { min: v && v.han < D.nay ? v.han : D.nay, max: tran || undefined }), { bat: true, ca: !!v || !nhieu })}
        ${coPhoi ? html`<div class="ca mt-con-khoi"><span class="mt-con-dau">Người phối hợp</span><small class="mo">Xem, bình luận, tích việc cần làm và gửi tệp được. Người phụ trách chính nhận việc và báo xong.</small><div data-phoi></div></div>` : ''}
        ${v ? '' : html`<div class="ca mt-con-khoi"><span class="mt-con-dau">Việc cần làm</span><small class="mo">Bấm Enter để thêm dòng. Người làm tích từng dòng, bạn nhìn tiến độ là biết tới đâu.</small><div data-cac-muc>${(muc0.length ? muc0 : ['']).map(dongMuc)}</div><button type="button" class="nut be" data-them-muc>${icon('them')}Thêm dòng</button></div>`}
        ${v || cha ? '' : html`<div class="ca mt-con-khoi"><span class="mt-con-dau">Việc con</span><small class="mo">Phần lớn thì tách thành việc con, mỗi việc một người và báo xong riêng.</small><div data-cac-con>${(mau?.con || []).map(dongCon)}</div><button type="button" class="nut be" data-them-con>${icon('them')}Thêm việc con</button></div>`}
        ${o('Thế nào là xong', html`<textarea name="xong_khi" maxlength="200" rows="2" placeholder="Điều nhìn vào là biết xong hay chưa">${dau.xong_khi || ''}</textarea>`, { ca: true, bat: true })}
        ${o('Mô tả, cách làm', html`<textarea name="mo_ta" maxlength="2000" rows="3" placeholder="Không bắt buộc">${dau.mo_ta || ''}</textarea>`, { ca: true })}
        ${v ? '' : html`<div class="ca mt-con-khoi"><span class="mt-con-dau mt-cach">Ảnh, link đính kèm</span><div data-tep></div></div>`}
        ${cha ? '' : D.kq.length || kqNgoai ? o('Giúp kết quả nào của mục tiêu', chonKq, { ca: true }) : ''}
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="uu" ${dau.uu ? 'checked' : ''}><span>Ưu tiên của tuần<small class="mo" data-uu></small></span></label>
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="duyet" ${v ? v.duyet ? 'checked' : '' : 'checked'}><span data-duyet>Xong thì chờ duyệt<small class="mo"></small></span></label></div>`,
      luu: async f => {
        const lam_ = v ? v.ai.id : nhieu ? +f.ai : minh; if (!f.ten) throw new Error('Ghi việc chính'); if (!lam_) throw new Error('Chọn người phụ trách chính');
        const con = $$('.mt-viec-con', d).map(h => ({ ten: $('[name=con_ten]', h).value.trim(), ai: +$('[name=con_ai]', h)?.value || lam_ })).filter(c => c.ten), muc = $$('[name=muc_o]', d).map(i => i.value.trim()).filter(Boolean);
        const r = await api.post(U, { ...(v ? { id: v.id } : { ai: lam_, muc, con, ...await tep.lay(), ...(cha ? { cha_id: cha.id } : tin ? { tin } : phong_id ? { phong_id } : {}) }), ...(coPhoi ? { phoi: [...phoi].map(Number) } : {}), ten: f.ten, xong_khi: f.xong_khi, mo_ta: f.mo_ta, han: f.han, uu: f.uu, duyet: f.duyet, kq_id: f.kq_id ? +f.kq_id : null });
        App.toast(v ? 'Đã lưu việc' : lam_ === minh ? 'Đã thêm vào việc của bạn' : 'Đã giao, người làm nhận được chuông', 'ok', { lau: 5000, nut: v || cha ? [] : [['Mở phiếu', () => MT.moViec(r.id)]] }); if (tu.sau) { App.demViec(); try { await tu.sau(r.id); } catch { App.toast('Đã giao việc, nhưng chưa nối được vào mục này', 'loi'); } return; } MT.moi(); if (cha) setTimeout(() => MT.moViec(cha.id), 60);
      },
    });
    App.VC.nutToan(d, 'giao-toan'); if (!v) tep = App.VC.oTep($('[data-tep]', d));
    const oPhoi = coPhoi && App.VC.chonNhieu($('[data-phoi]', d), dsPhoi, { chon: phoi, nut: 'Thêm người phối hợp', tim: 'Tìm tên', bo: () => v ? v.ai.id : nhieu ? $('[name=ai]', d).value : minh });
    const them = (noi, dong, tran, chu, sau) => { if ($(noi, d).childElementCount >= tran) return App.toast(chu, 'loi'); const h = document.createElement('div'); ve(h, dong()); const c = h.firstElementChild; sau ? sau.after(c) : $(noi, d).append(c); $('input', c).focus(); return c; };
    const themMuc = (nd = '', sau) => them('[data-cac-muc]', () => dongMuc(nd), 30, 'Mỗi lần giao tối đa 30 việc cần làm', sau);
    on(d, 'click', '[data-them-muc]', () => themMuc()); on(d, 'click', '[data-them-con]', () => them('[data-cac-con]', dongCon, 10, 'Mỗi lần thêm tối đa 10 việc con'));
    on(d, 'click', '[data-bo-con]', b => b.closest('.mt-con-o').remove());
    d.addEventListener('keydown', e => {
      const i = e.target; if (e.isComposing || !['muc_o', 'con_ten'].includes(i.name)) return;
      if (e.key === 'Enter') { e.preventDefault(); if (i.name === 'con_ten') return i.value.trim() && $('[data-them-con]', d).click(); if (i.value.trim()) themMuc('', i.closest('.mt-con-o')); }
      if (e.key === 'Backspace' && !i.value && i.name === 'muc_o' && $$('[name=muc_o]', d).length > 1) { e.preventDefault(); const h = i.closest('.mt-con-o'), k = h.previousElementSibling || h.nextElementSibling; h.remove(); $('input', k).focus(); }
    });
    /* Dán một danh sách nhiều dòng: mỗi dòng thành một việc */
    d.addEventListener('paste', e => { const i = e.target, ds = i.name === 'muc_o' && e.clipboardData?.getData('text').split(/\r?\n/).map(x => x.replace(/^\s*(?:[-*•]|\d+[.)])\s+/, '').trim()).filter(Boolean); if (!ds || ds.length < 2) return; e.preventDefault(); let h = i.closest('.mt-con-o'); i.value = (i.value + ds.shift()).slice(0, 200); for (const t of ds) { h = themMuc(t.slice(0, 200), h); if (!h) break; } });
    const nhac = e => {
      const f = $('form', d), i = v ? v.ai.id : nhieu ? +f.ai.value : minh, n = ng.find(x => x.id === i), g = $('[data-uu]', d), t = f.han.value && thu2(f.han.value), co = (n?.uu?.[t] || 0) - (v?.uu && t === thu2(v.han < D.nay ? D.nay : v.han) ? 1 : 0), du = co >= D.uu_tien;
      if (e?.target.name === 'ai' && oPhoi) oPhoi.ve();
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
