'use strict';
/* Hộp chi tiết một đơn của màn Đối chiếu POS: lệch ở đâu, vì sao, nên làm gì, hai bên đặt cạnh nhau, ai đang xử lý. PDC.moDon(khoa, {tu, den, doi}); doi() chạy khi đóng hộp mà đơn đã đổi */
(() => {
  const LAU = () => ({ signal: AbortSignal.timeout(90000) });
  const VIEC = { thay: 'Phát hiện lệch', dang: 'nhận xử lý', tra_lai: 'trả lại, chưa xử lý', nhan: 'chấp nhận lệch', khop: 'So lại thấy đã khớp', mo_lai: 'Mở lại' };

  const hien = (o, v) => v == null ? html`<span class="mo">Không rõ</span>` : o.tien ? fmt.tien(v) : o.k === 'sl_mon' ? fmt.so(v) : o.k === 'ngay_tao' ? fmt.ngay(v) : o.k === 'tt' ? PDC.tt(v) : v || html`<span class="mo">Để trống</span>`;
  const o2 = (o, v) => o.tt === 'lech' ? html`<mark>${hien(o, v)}</mark>` : hien(o, v);
  const bangO = ds => html`<table class="pdc-hai"><thead><tr><th>Mục</th><th>POS Cake</th><th>CRM</th></tr></thead><tbody>${ds.map(o => html`<tr class="${o.tt}"><th scope="row">${o.ten}${o.tt === 'luat' ? html`<small>khác nhưng đúng luật</small>` : o.tt === 'cho' ? html`<small>đang chờ đồng bộ</small>` : o.tt === 'khong' ? html`<small>chưa so được</small>` : ''}</th><td class="so">${o2(o, o.pos)}</td><td class="so">${o2(o, o.crm)}</td></tr>`)}</tbody></table>`;
  const mon1 = (m, b, kia) => !b ? html`<span class="pdc-khong">Không có</span>` : html`${m.khac.includes('phan_loai') ? html`<mark>${b.loai || 'Không ghi loại'}</mark><br>` : ''}${m.khac.includes('sl') || !kia ? html`<mark>${fmt.so(b.sl)}</mark>` : fmt.so(b.sl)} x ${m.khac.includes('gia') ? html`<mark>${fmt.tien(b.gia)}</mark>` : fmt.tien(b.gia)}${b.tang ? ' (tặng)' : ''}${b.tra ? html`<small>khách trả ${fmt.so(b.tra)}</small>` : ''}`;
  const bangMon = ds => html`<table class="pdc-hai"><thead><tr><th>Món</th><th>POS Cake</th><th>CRM</th></tr></thead><tbody>${ds.map(m => html`<tr class="${m.khac.length ? 'lech' : ''}"><th scope="row">${m.ma || m.ten}<small>${[m.ma ? m.ten : '', m.khac.includes('phan_loai') ? '' : (m.pos || m.crm).loai].filter(Boolean).join(', ')}${m.ghi ? `. ${m.ghi}` : ''}</small></th><td class="so">${mon1(m, m.pos, m.crm)}</td><td class="so">${mon1(m, m.crm, m.pos)}</td></tr>`)}</tbody></table>`;

  PDC.moDon = (khoa, { tu, den, doi }) => {
    let r = null, daDoi = false;
    const dlg = App.modal({ tieuDe: 'Chi tiết đơn', rong: 'rong pdc-hop', than: html`<div data-t><p class="mo" role="status">Đang mở đơn...</p></div>` }), t = $('[data-t]', dlg), chan = document.createElement('footer');
    $('form', dlg).append(chan); chan.hidden = true;
    dlg.addEventListener('close', () => { if (daDoi) doi?.(); });

    /* Nút của từng bước: chỉ hiện khi người này bấm được */
    const NUT = {
      lay: () => App.co('cd_du_lieu') && App.co('ghi') && r.id && ['Lấy lại từ POS', 'tai'], gui_lai: () => App.co('don_tao') && App.co('ghi') && r.id && r.viec_tt !== 'xong' && r.viec_tt !== 'dang' && ['Gửi lại sang POS', 'len'],
      so: () => App.soPos && App.duocVao('don') && r.id && r.ma_pos && ['So hai bên', 'hai_ben'], mo_crm: () => r.id && App.duocVao('don') && ['Mở đơn ở CRM', 'don'], chep: () => r.ma_pos && ['Chép mã đơn POS', 'chep'],
      lay7: () => App.co('cd_du_lieu') && App.co('ghi') && ['Lấy đơn thiếu về', 'tai'], ghep: () => App.duocVao('ket-noi') && ['Mở phần ghép món', 'hop'], nv: () => App.duocVao('ket-noi') && ['Mở phần Nhân viên', 'nguoi'], can: () => App.duocVao('ket-noi') && ['Mở Cần xử lý', 'canh'], dong_bo: () => App.duocVao('dong-bo') && ['Mở Đồng bộ', 'lap'],
    };
    const nut = k => { const n = k && NUT[k]?.(); return n ? html`<button type="button" class="nut be" data-nut="${k}">${icon(n[1])}${n[0]}</button>` : ''; };

    const veDon = () => {
      const x = r.xl, lech = r.o.filter(o => o.tt !== 'khop' && o.tt !== 'khong'), con = r.o.filter(o => !lech.includes(o)), monL = r.mon.filter(m => m.khac.length || m.ghi), monK = r.mon.filter(m => !monL.includes(m));
      $('h2', dlg).textContent = r.id ? `Đơn #${r.id}${r.ma_pos ? `, POS ${r.ma_pos}` : ''}` : `Đơn POS ${r.ma_pos}`;
      ve(t, html`<p class="pdc-dau">${PDC.nhanLoai(r)}${PDC.nhanXl(x)}<span class="mo so">${fmt.ngay(r.ngay)}${x ? `, ${PDC.baoLau(x.lan_dau)}` : ''}${x?.tt === 'dang' && x.nguoi ? `, ${App.tenNV(x.nguoi)} đang xử lý` : ''}</span></p>
        ${x?.tt === 'nhan' ? html`<p class="nhac">${icon('khoa')}<span>${App.tenNV(x.nguoi)} chấp nhận lệch lúc ${fmt.gio(x.luc)}: ${x.ly_do}. Số đổi khác đi thì đơn tự mở lại.</span></p>` : ''}
        <dl class="pdc-giai"><div><dt>Lệch ở đâu</dt><dd><b>${PDC.cau(r.o_dau)}.</b></dd></div><div><dt>Vì sao</dt><dd>${PDC.cau(r.vi_sao)}. ${r.chac ? '' : html`<span class="tt chu-y">Phỏng đoán</span>`}</dd></div>
        <div><dt>Nên làm gì</dt><dd><ol>${r.buoc.map(b => html`<li><span>${PDC.cau(b.chu)}.</span>${nut(b.nut)}</li>`)}</ol></dd></div></dl>
        <div class="pdc-doi">${lech.length ? html`<section><h3>Chỗ khác nhau</h3>${bangO(lech)}</section>` : ''}${monL.length ? html`<section><h3>Món khác nhau</h3>${bangMon(monL)}</section>` : ''}</div>
        ${con.length || monK.length ? html`<details ${lech.length || monL.length ? '' : 'open'}><summary>Phần đã khớp: ${fmt.so(con.filter(o => o.tt === 'khop').length)} mục, ${fmt.so(monK.length)} món</summary><div class="pdc-doi">${con.length ? html`<section>${bangO(con)}</section>` : ''}${monK.length ? html`<section>${bangMon(monK)}</section>` : ''}</div></details>` : ''}
        ${r.bang_chung.length ? html`<details><summary>Căn cứ để nói vì sao</summary><dl class="pdc-can">${r.bang_chung.map(b => html`<div><dt>${b.ten}</dt><dd>${b.chu}</dd></div>`)}</dl></details>` : ''}
        ${r.lich_su.length ? html`<details><summary>Lịch sử xử lý</summary><ul class="pdc-ls">${r.lich_su.map(l => html`<li><span class="so mo">${fmt.gio(l.luc)}</span> ${l.nguoi ? App.tenNV(l.nguoi) + ' ' : ''}${VIEC[l.viec] || l.viec}${l.ghi ? `. ${l.ghi}` : ''}</li>`)}</ul></details>` : ''}`);
      const lam = x && App.co('ghi');
      chan.hidden = false;
      ve(chan, html`<button type="button" class="nut" data-kiem>${icon('lap')}Kiểm lại đơn này</button>${lam && x.tt !== 'nhan' ? html`<button type="button" class="nut" data-viec="nhan">Chấp nhận lệch</button>` : ''}${lam && (x.tt === 'nhan' || x.tt === 'dang') ? html`<button type="button" class="nut" data-viec="moi">${x.tt === 'nhan' ? 'Mở lại' : 'Trả lại'}</button>` : ''}${lam && !(x.tt === 'dang' && x.nguoi === App.me.id) && x.tt !== 'nhan' ? html`<button type="button" class="nut chinh" data-viec="dang">Nhận xử lý</button>` : ''}`);
    };
    const nap = async lai => { r = await api._layMoi(`${PDC.G}/don?` + new URLSearchParams({ khoa, tu, den, ...(lai ? { lai: 1 } : {}) })); if (khoa !== r.khoa) { khoa = r.khoa; daDoi = true; } if (dlg.open) veDon(); };
    const kiem = b => App.lam(b, async () => { await nap(true); daDoi = true; App.toast(r.loai.length ? 'Đã đọc lại, đơn vẫn còn khác' : 'Đã đọc lại, hai bên đã khớp'); });
    const gui = async (b, viec, them = {}) => {
      try { await api.post(`${PDC.G}/viec`, { khoa, viec, ...them }); }
      catch (e) { if (viec === 'dang' && !them.doi && /người khác xử lý/.test(e.message) && await App.hoi('Nhận thay người đang xử lý?', { nut: 'Nhận thay', giaiThich: e.message })) return gui(b, viec, { doi: true }); throw e; }
      daDoi = true; await nap(false);
    };
    on(dlg, 'click', '[data-kiem]', kiem);
    on(dlg, 'click', '[data-viec]', b => {
      const v = b.dataset.viec; if (v !== 'nhan') return App.lam(b, () => gui(b, v));
      App.modal({ tieuDe: 'Chấp nhận đơn này lệch', rong: 'nho', nut: 'Chấp nhận lệch', than: html`<label class="truong">Vì sao để lệch<textarea name="ly_do" rows="3" maxlength="300" required placeholder="Ví dụ: bớt phí giao cho khách, đã báo kế toán"></textarea></label><p class="mo">Không ghi tên, số điện thoại khách. Đơn không còn nhắc trên chuông. Số đổi khác đi thì đơn tự mở lại.</p>`,
        luu: async f => { if (f.ly_do.length < 3) throw new Error('Ghi lý do chấp nhận lệch'); await gui(null, 'nhan', { ly_do: f.ly_do, dau: r.xl.dau }); } });
    });
    const DI = { ghep: 'sp', nv: 'nv', can: 'can' };
    on(dlg, 'click', '[data-nut]', async b => {
      const k = b.dataset.nut;
      if (k === 'chep') return App.chep(r.ma_pos, 'Đã chép mã đơn POS Cake');
      if (k === 'so') return App.soPos([r.id], () => kiem(null));
      if (k === 'mo_crm') { dlg.dong(); return App.diToi('don', { ky: 'het', q: r.id }); }
      if (DI[k]) { dlg.dong(); return App.diToi('ket-noi', { tab: DI[k] }); }
      if (k === 'dong_bo') { dlg.dong(); return App.diToi('dong-bo', {}); }
      if (k === 'lay' && !await App.hoi(`Lấy lại đơn #${r.id} từ POS?`, { nut: 'Lấy lại từ POS', nguy: true, giaiThich: 'Đơn trong CRM sẽ đổi theo POS Cake: tiền, trạng thái, mã vận đơn, món, người nhận. Nội dung cũ trong CRM sẽ mất.' })) return;
      if (k === 'gui_lai' && !await App.hoi(`Gửi lại đơn #${r.id} sang POS Cake?`, { nut: 'Gửi lại', giaiThich: 'POS Cake sẽ nhận nội dung đang có trong CRM.' })) return;
      await App.lam(b, async () => {
        if (k === 'lay7') { await api.post('/api/nguon/pancake/ngay', { doi_chieu: true }); return App.toast('CRM đang đọc lại đơn 7 ngày. Chờ vài phút rồi bấm Kiểm lại đơn này'); }
        const kq = await api.post(k === 'lay' ? '/api/dong-bo/lay' : '/api/dong-bo/gui_lai', { ids: [r.id] }, LAU());
        if (kq.bo_qua?.length) throw new Error(`Chưa làm được: ${PDC.cau(kq.bo_qua[0].vi)}`);
        daDoi = true; if (k === 'lay') { await nap(true); App.toast(`Đã lấy lại đơn #${r.id} từ POS`); } else App.toast('Đang gửi sang POS Cake. Chờ vài phút rồi bấm Kiểm lại đơn này');
      });
    });
    nap(false).catch(e => { if (dlg.open) ve(t, trong('Chưa mở được đơn', e.message)); });
  };
})();
