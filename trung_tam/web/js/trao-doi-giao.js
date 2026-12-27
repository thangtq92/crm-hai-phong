'use strict';
/* Chat nội bộ: hộp Giao việc. Chỉ ghi việc, người, hạn là giao nhanh; điền thêm mục nào thì CRM mở luôn phiếu việc cho từng người (trao_doi_phieu.py) */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V;
  const moc = (ngay, gio) => `${ngay}T${gio}`, bayGio = (them = 0) => { const n = new Date(Date.now() + them * 60000); return moc(_iso(n), n.toTimeString().slice(0, 5)); };
  const dongMuc = () => html`<div class="cnb-dong-o"><input name="muc_o" maxlength="200" placeholder="Việc cần làm" aria-label="Việc cần làm" autocomplete="off" enterkeyhint="next"><button type="button" class="nut-icon" data-bo-dong aria-label="Bỏ dòng này">${icon('dong')}</button></div>`;
  const dongCon = ds => html`<div class="cnb-dong-o cnb-dong-con"><input name="con_o" maxlength="120" placeholder="Tên việc con" aria-label="Tên việc con" autocomplete="off" enterkeyhint="next">${ds.length ? html`<select name="con_ai" aria-label="Người làm việc con"><option value="">Người phụ trách chính</option>${ds.map(i => html`<option value="${i}">${V.ten(i)}${i === S.toi ? ' (tôi)' : ''}</option>`)}</select>` : ''}<button type="button" class="nut-icon" data-bo-dong aria-label="Bỏ việc con này">${icon('dong')}</button></div>`;
  const khoi = (ten, giai, than, sao = false) => html`<div class="cnb-khoi"><b class="cnb-nhan">${ten}${sao ? html`<b class="bat"> *</b>` : ''}</b>${giai ? html`<small class="mo">${giai}</small>` : ''}${than}</div>`;

  /* Gõ @ trong ô việc: chọn cả nhóm hoặc từng người, chọn xong chữ @ được lấy ra khỏi tên việc */
  const goTen = (t, ds, chonXong) => {
    const g = document.createElement('div'); g.className = 'cnb-goi cnb-goi-duoi'; g.hidden = true; g.setAttribute('role', 'listbox'); g.setAttribute('aria-label', 'Chọn người'); t.after(g);
    let tim = null; const dong = () => { tim = null; g.hidden = true; };
    const v = () => { g.hidden = false; ve(g, tim.ds.map(([i, n], k) => html`<button type="button" role="option" data-g="${k}" aria-selected="${String(k === tim.i)}">${i === 'all' ? html`<span class="dd be">${icon('khach')}</span>` : V.dd(i, 'be')}<b>${n}</b><small>${i === 'all' ? "Giao cho mọi người" : V.ng(i).phong || ''}</small></button>`)); };
    const xem = () => {
      const m = t.value.slice(0, t.selectionStart).match(/(?:^|[\s(])@([^\n@]{0,30})$/u); if (!m) return dong(); const q = V.boDau(m[1]);
      const co = ds.filter(([, n]) => V.boDau(n).split(' ').some((_, k, a) => a.slice(k).join(' ').startsWith(q))).slice(0, 7); if (!co.length) return dong(); tim = { ds: co, i: 0, tu: t.selectionStart - m[1].length - 1 }; v();
    };
    const lay = k => { const [i] = tim.ds[k]; t.setRangeText('', tim.tu, t.selectionStart, 'end'); dong(); chonXong(i); t.focus(); };
    t.addEventListener('input', xem); t.addEventListener('click', xem); t.addEventListener('blur', () => setTimeout(dong, 180)); g.addEventListener('pointerdown', e => e.preventDefault()); on(g, 'click', '[data-g]', b => lay(+b.dataset.g));
    t.addEventListener('keydown', e => {
      if (!tim || e.isComposing) return; if (['ArrowDown', 'ArrowUp'].includes(e.key)) { e.preventDefault(); tim.i = (tim.i + (e.key === 'ArrowDown' ? 1 : tim.ds.length - 1)) % tim.ds.length; v(); }
      else if (['Enter', 'Tab'].includes(e.key)) { e.preventDefault(); lay(tim.i); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); dong(); }
    });
  };

  NB.hopViec = async (p, nd = '', ai = [], xong) => {
    let quyen; try { [quyen] = await Promise.all([App.TB.goi('viec/giao').catch(() => ({ nguoi: [] })), App.viecChung()]); } catch (e) { return App.toast(e.message, 'loi'); }
    const nhom = p.kieu === 'nhom', trong_ = p.tv.map(v => v[0]).filter(i => !V.ng(i).nghi).sort((a, b) => (a === S.toi) - (b === S.toi) || V.ten(a).localeCompare(V.ten(b), 'vi'));
    const chon = new Set(ai.filter(i => trong_.includes(i)).map(String)), phoi = new Set(), kem = NB.khoaTheo(), mai = congNgay(homNay(), 1); if (!chon.size && !nhom) chon.add(String(V.kia(p)));
    const dsNg = trong_.map(i => ({ k: String(i), ten: V.ten(i) + (i === S.toi ? ' (tôi)' : ''), phu: V.ng(i).phong, hinh: V.dd(i, 'be'), toi: i === S.toi })), ca = nhom ? 'Cả nhóm' : '';
    /* Lời dài từ một tin: dòng đầu làm tên việc, đủ lời nằm ở Mô tả */
    const ngan = nd.length <= 300, ten = ngan ? nd : nd.split('\n')[0].slice(0, 120), nhanh = [['1 giờ nữa', bayGio(60)], ['17:00 hôm nay', moc(homNay(), '17:00')], ['9:00 ngày mai', moc(mai, '09:00')], ['17:00 ngày mai', moc(mai, '17:00')], ['Không hạn', '']].filter(([, h]) => !h || h > bayGio(5));
    const duoc = new Set(quyen.nguoi.map(n => n.id)), dsCon = trong_.filter(i => duoc.has(i)); /* việc con chỉ giao được cho người mình quản lý, hoặc để người phụ trách làm */
    let tep, oAi, oPhoi;
    const d = App.modal({
      tieuDe: 'Giao việc', nut: 'Giao việc', rong: 'cnb-hop-giao', than: html`<div class="cnb-khoi cnb-o-goi"><label class="cnb-nhan" for="cnb-viec-nd">Việc chính<b class="bat"> *</b></label><textarea id="cnb-viec-nd" name="nd" rows="2" maxlength="500" placeholder="${nhom ? 'Ghi việc, gõ @ để chọn cả nhóm hoặc từng người' : 'Ghi việc cần làm'}">${ten}</textarea></div>
        ${khoi('Người phụ trách chính', 'Chọn nhiều người thì mỗi người làm và báo xong riêng.', html`<div data-ai></div>`, true)}
        ${khoi('Hạn', '', html`<div class="cnb-han-chon"><label class="o"><input type="datetime-local" name="han" min="${bayGio()}" aria-label="Hạn"></label><div class="cnb-chon-nhanh">${nhanh.map(([t, h]) => html`<button type="button" data-han="${h}">${t}</button>`)}</div></div>`)}
        ${trong_.length > 1 ? khoi('Người phối hợp', 'Cùng làm với người phụ trách, tích việc và gửi tệp được, không phải báo xong.', html`<div data-phoi></div>`) : ''}
        ${khoi('Việc cần làm', 'Bấm Enter để thêm dòng, dán cả danh sách cũng được.', html`<div data-cac-muc>${dongMuc()}</div><button type="button" class="nut be" data-them-muc>${icon('them')}Thêm dòng</button>`)}
        ${khoi('Việc con', 'Phần lớn thì tách ra, mỗi việc một người và báo xong riêng.', html`<div data-cac-con></div><button type="button" class="nut be" data-them-con>${icon('them')}Thêm việc con</button>`)}
        <div class="cnb-khoi"><label class="cnb-nhan" for="cnb-viec-xk">Thế nào là xong<b class="bat" data-can hidden> *</b></label><textarea id="cnb-viec-xk" name="xong_khi" rows="2" maxlength="200" placeholder="Điều nhìn vào là biết xong hay chưa"></textarea></div>
        <div class="cnb-khoi"><label class="cnb-nhan" for="cnb-viec-mt">Mô tả, cách làm</label><textarea id="cnb-viec-mt" name="mo_ta" rows="3" maxlength="2000" placeholder="Không bắt buộc">${ngan ? '' : nd.slice(0, 2000)}</textarea></div>
        ${khoi('Ảnh, link đính kèm', '', html`<div data-tep></div>`)}
        <p class="mo cnb-goi-y" data-loi-nhac></p>`,
      luu: async f => {
        if (!f.nd) { $('[name=nd]', d).focus(); throw new Error('Ghi việc cần làm'); } if (!chon.size) throw new Error('Chọn người phụ trách, hoặc bấm Cả nhóm');
        const c = co(); if (c && !f.xong_khi) { $('[name=xong_khi]', d).focus(); throw new Error('Ghi thế nào là xong, để hai bên hiểu giống nhau'); } if (c && !f.han) { $('[name=han]', d).focus(); throw new Error('Việc có chi tiết thì cần hạn'); }
        const ct = c ? { xong_khi: f.xong_khi, mo_ta: f.mo_ta, muc: gom('muc_o'), con: $$('.cnb-dong-con', d).map(h => ({ ten: $('input', h).value.trim(), ...(+$('select', h)?.value ? { ai: +$('select', h).value } : {}) })).filter(c => c.ten), phoi: [...phoi].map(Number), ...await tep.lay() } : null;
        const r = await NB.goi('viec', kem({ p: p.id, nd: f.nd, ai: [...chon].map(Number), han: f.han, ...(ct ? { chi_tiet: ct } : {}) })); xong?.(); NB.nhanTin([r.tin]); NB.xuongCuoi?.(); App.toast(chon.size > 1 ? `Đã giao cho ${chon.size} người` : 'Đã giao việc');
      },
    });
    const gom = ten => $$(`[name=${ten}]`, d).map(i => i.value.trim()).filter(Boolean), co = () => !!(phoi.size || gom('muc_o').length || gom('con_o').length || ['xong_khi', 'mo_ta'].some(k => $(`[name=${k}]`, d).value.trim()) || tep.co());
    const nhac = () => { const c = co(); $('[data-can]', d).hidden = !c; $('[data-loi-nhac]', d).textContent = c ? `Có chi tiết nên CRM mở phiếu việc cho người phụ trách, cần ghi hạn và thế nào là xong. Quản lý của họ${nhom ? ' và cả nhóm' : ''} đọc được phiếu.` : 'CRM nhắc trước hạn 30 phút và khi tới hạn, ngay trong cuộc trò chuyện này.'; };
    App.VC.nutToan(d, 'giao-toan'); tep = App.VC.oTep($('[data-tep]', d));
    oAi = App.VC.chonNhieu($('[data-ai]', d), dsNg, { chon, nut: 'Chọn người', ca, doi: () => oPhoi?.ve() }); if ($('[data-phoi]', d)) oPhoi = App.VC.chonNhieu($('[data-phoi]', d), dsNg, { chon: phoi, nut: 'Thêm người phối hợp', ca, bo: () => [...chon], doi: nhac });
    if (nhom) goTen($('[name=nd]', d), [['all', 'Cả nhóm'], ...trong_.map(i => [i, V.ten(i)])], i => { (i === 'all' ? trong_.filter(n => n !== S.toi) : [i]).forEach(n => chon.add(String(n))); oAi.ve(true); });
    const them = (noi, dong, tran, chu, sau) => { const n = $(noi, d); if (n.childElementCount >= tran) return void App.toast(chu, 'loi'); const h = document.createElement('div'); ve(h, dong()); const c = h.firstElementChild; sau ? sau.after(c) : n.append(c); $('input', c).focus(); return c; };
    const themMuc = sau => them('[data-cac-muc]', dongMuc, 60, 'Mỗi lần giao tối đa 60 việc cần làm', sau), themCon = sau => them('[data-cac-con]', () => dongCon(dsCon), 10, 'Mỗi lần giao tối đa 10 việc con', sau);
    on(d, 'click', '[data-han]', b => { $('[name=han]', d).value = b.dataset.han; }); on(d, 'click', '[data-them-muc]', () => themMuc()); on(d, 'click', '[data-them-con]', () => themCon()); on(d, 'click', '[data-bo-dong]', b => { b.closest('.cnb-dong-o').remove(); nhac(); });
    d.addEventListener('keydown', e => { const i = e.target; if (e.isComposing || e.key !== 'Enter' || !['muc_o', 'con_o'].includes(i.name)) return; e.preventDefault(); if (i.value.trim()) (i.name === 'muc_o' ? themMuc : themCon)(i.closest('.cnb-dong-o')); });
    d.addEventListener('paste', e => { const i = e.target, ds = i.name === 'muc_o' && e.clipboardData?.getData('text').split(/\r?\n/).map(x => x.replace(/^\s*(?:[-*•]|\d+[.)])\s+/, '').trim()).filter(Boolean); if (!ds || ds.length < 2) return; e.preventDefault(); let h = i.closest('.cnb-dong-o'); i.value = (i.value + ds.shift()).slice(0, 200); for (const t of ds) { h = themMuc(h); if (!h) break; $('input', h).value = t.slice(0, 200); } nhac(); });
    d.addEventListener('input', nhac); d.addEventListener('doi-anh', nhac); nhac(); if (!camUng()) $('[name=nd]', d).focus();
  };
})();
