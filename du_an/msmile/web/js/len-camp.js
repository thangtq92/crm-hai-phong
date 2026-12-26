'use strict';
/* Lên camp ngày mai: mã nên lên, bảng camp sửa ngay trên dòng, duyệt, đánh dấu đã lên */
(() => {
  const LOAI = ['CBO', 'ABO', 'Postwin'], MUC_TIEU = 'Tin nhắn mua hàng', NGAN_SACH = 250000;
  const TT = { de_xuat: ['Đề xuất', 'chu-y'], duyet: ['Đã duyệt', 'dang'], da_len: ['Đã lên', 'tot'] };
  const KIEU = { nb: 'Nhân bản', moi: 'Làm mới' };
  /* [cột, tên, danh sách gợi ý] */
  const O = [['ma', 'Mã', 'ma'], ['tk', 'Tài khoản', 'tk'], ['page', 'Page', 'page'], ['loai', 'Loại'], ['muc_tieu', 'Mục tiêu', 'muc'], ['ngan_sach', 'Ngân sách/ngày'], ['camp_goc', 'Camp gốc', 'camp'], ['ten_camp', 'Tên camp']];
  const thapPhan = (n, le = 1) => n == null ? '–' : Number(n).toLocaleString('vi-VN', { minimumFractionDigits: le, maximumFractionDigits: le });
  const gon = n => n == null ? '–' : App.bieuDo.tienGon(n, Math.abs(n));
  /* Một mục có thể là chữ, hoặc một dòng chấm điểm {khoa, ten, roas3} */
  const tenCua = x => x == null ? '' : typeof x !== 'object' ? String(x) : String(x.ten || (Array.isArray(x.khoa) ? x.khoa[0] : x.khoa) || x.camp || x.page || x.tk || '');
  const mang = x => x == null || x === '' ? [] : Array.isArray(x) ? x : [x];
  const mauHoan = pt => pt == null ? '' : pt >= 15 ? 'lc-hoan-do' : pt >= 10 ? 'lc-hoan-cam' : pt >= 5 ? 'lc-hoan-vang' : '';
  const tenKem = (t, chu, r) => html`<span class="lc-ten" title="${t}">${t || '–'}</span>${t && r != null ? html`<small>${chu} ${thapPhan(r)}</small>` : ''}`;
  const soTien = s => Number(String(s).replace(/\D/g, '') || 0);
  const hienO = (r, k) => k === 'ngan_sach' ? fmt.so(r.ngan_sach) : r[k] ?? '';

  const oSua = (r, [k, ten, goi]) => {
    const nhan = `${ten}, dòng ${r.stt}`;
    if (k === 'loai') return html`<select data-o="loai" aria-label="${nhan}">${(LOAI.includes(r.loai) ? LOAI : [...LOAI, r.loai]).map(l => html`<option ${l === r.loai ? 'selected' : ''}>${l}</option>`)}</select>`;
    return html`<input data-o="${k}" class="${k === 'ngan_sach' ? 'o-tien so' : ''}" ${k === 'ngan_sach' ? html`inputmode="numeric"` : ''} ${goi ? html`list="lc-ds-${goi}"` : ''} value="${hienO(r, k)}" title="${hienO(r, k)}" maxlength="300" autocomplete="off" aria-label="${nhan}">`;
  };
  const kieuChu = r => (KIEU[r.kieu] || r.kieu) + (r.du_phong ? ', dự phòng' : '');
  const nutDong = r => r.tt === 'da_len' ? html`<button type="button" class="nut be phu" data-tt="duyet">Bỏ đã lên</button>`
    : r.tt === 'duyet' ? html`<button type="button" class="nut be" data-tt="da_len">Đã lên</button><button type="button" class="nut be phu" data-tt="de_xuat">Bỏ duyệt</button>`
      : html`<button type="button" class="nut be" data-tt="duyet">Duyệt</button>`;
  /* Camp đã lên chỉ sửa tên (đặt khác trên Facebook thì sửa cho khớp để đo được kết quả) và ngân sách */
  const suaDuoc = (r, k) => r.tt !== 'da_len' || ['ten_camp', 'ngan_sach'].includes(k);
  const vet = r => [r.id, r.stt, r.tt, r.du_phong].join('|');
  const dong = r => html`<tr data-dong="${r.id}" data-vet="${vet(r)}" class="${r.du_phong ? 'lc-du-phong' : ''}">
    <td class="so lc-stt">${r.stt}</td>
    ${O.map(c => html`<td class="lc-c-${c[0]} ${c[0] === 'ngan_sach' ? 'phai-chu' : ''}">${c[0] === 'ma' ? html`<span data-anh>${anhSP(r.ma, 'be')}</span>` : ''}${suaDuoc(r, c[0]) ? oSua(r, c) : html`<span class="lc-ten" title="${hienO(r, c[0])}">${hienO(r, c[0]) || '–'}</span>`}${c[0] === 'ten_camp' && r.ly_do ? html`<small class="lc-ly-do" title="${r.ly_do}">${r.ly_do}</small>` : ''}</td>`)}
    <td class="lc-cuoi"><div class="lc-nut">${nutDong(r)}${r.tt === 'da_len' ? '' : html`<button type="button" class="nut-icon" data-xoa title="Xóa dòng" aria-label="Xóa dòng ${r.stt}">${icon('dong')}</button>`}</div><div class="lc-tt"><span class="tt ${TT[r.tt]?.[1] || ''}">${TT[r.tt]?.[0] || r.tt}</span><span class="mo" data-kieu>${kieuChu(r)}</span></div></td></tr>`;

  const dongMa = m => html`<tr>
    <td class="lc-dinh dau-the">${MS.oMa(m.ma, html`<a href="#ma-win?chieu=ma&ma=${encodeURIComponent(m.ma)}"><b>${m.ma}</b></a><small>${m.vai === 'du_phong' ? 'Dự phòng' : 'Chọn chính'}</small>`)}</td>
    <td class="phai-chu so" data-nhan="Doanh số kỳ">${gon(m.dt_ky)}</td><td class="phai-chu so" data-nhan="ROAS kỳ">${thapPhan(m.roas_ky)}</td><td class="phai-chu so" data-nhan="ROAS 3 ngày"><b>${thapPhan(m.roas3)}</b></td>
    <td class="phai-chu so" data-nhan="Hoàn"><span class="${mauHoan(m.hoan)}">${m.hoan == null ? '–' : thapPhan(m.hoan) + '%'}</span>${m.mau_nho ? html`<small>Mẫu nhỏ</small>` : ''}</td>
    <td data-nhan="Page tốt">${tenKem(m.page_tot, 'ROAS kỳ', m.page_tot_roas)}</td><td data-nhan="Tài khoản tốt">${tenKem(m.tk_tot, 'ROAS kỳ', m.tk_tot_roas)}</td><td class="ca-dong" data-nhan="Camp nên nhân bản">${m.camp_win?.length ? m.camp_win.map(c => html`<div>${tenKem(tenCua(c), 'ROAS kỳ', c.roas_ky)}</div>`) : html`<span class="mo">Chưa có camp win</span>`}</td>
    <td class="lc-vi-sao ca-dong" data-nhan="Vì sao chọn">${m.ly_do || '–'}</td></tr>`;

  App.page('len-camp', {
    ten: 'Lên camp ngày mai', icon: 'loa', nhom: 'Quảng cáo', quyen: ['ms_camp'],
    async render(el, q) {
      const mai = congNgay(homNay(), 1), ngay = /^\d{4}-\d\d-\d\d$/.test(q.ngay || '') ? q.ngay : mai;
      const lay = () => api.get('/api/camp/ke_hoach', { ngay });
      let d = await lay(), dangLuu = 0, luot = 0;
      const ds = () => d.ds || [];
      /* Trần tính cho cả camp đang chạy lẫn camp mới; máy chủ tính sẵn */
      const vuot = () => !!d.vuot_tran && ds().length > 0;
      const choDuyet = () => ds().filter(r => r.tt === 'de_xuat' && !r.du_phong);

      ve(el, html`<div class="dau"><div><h1>${ngay === mai ? 'Lên camp ngày mai' : 'Kế hoạch lên camp'}</h1><p>${thuNgay(ngay)}</p></div>
          <label class="lc-ngay"><span>Ngày lên</span><input type="date" name="ngay" value="${ngay}"></label><div class="nhom-nut" data-v="nut"></div></div>${MS.moc(d.ngay_du)}
        <p class="nhac lc-nhac">${icon('loa')}<span>CRM chỉ đề xuất. Bạn tự tạo và bật camp trên Facebook, xong quay lại bấm "Đã lên".</span></p>
        <div data-v="tien"></div>
        <section class="lc-phan"><h2>Mã nên lên ${d.ma_chon?.length ? dem(d.ma_chon.length) : ''}</h2><div data-v="ma"></div></section>
        <section class="lc-phan"><div class="lc-dau-bang"><h2>Bảng lên camp</h2><span class="mo" data-v="dem"></span><button type="button" class="nut be" data-them>${icon('them')}Thêm dòng</button></div><div data-v="bang"></div></section>
        <section class="lc-phan" data-v="nguyen-tac"></section><div data-v="goi-y"></div>`);
      const vung = k => $(`[data-v="${k}"]`, el);

      const veTren = () => {
        const n = ds().length, cho = choDuyet().length, t = Object.keys(TT).map(k => [k, ds().filter(r => r.tt === k).length]);
        ve(vung('nut'), n ? html`<button type="button" class="nut" data-lap>Lập lại đề xuất</button><button type="button" class="nut" data-chep>${icon('chep')}Chép bảng</button>${cho ? html`<button type="button" class="nut chinh" data-duyet-het>Duyệt tất cả ${dem(cho)}</button>` : ''}` : '');
        vung('dem').textContent = n ? t.filter(([, s]) => s).map(([k, s]) => `${s} ${TT[k][0].toLowerCase()}`).join(', ') : '';
        const o1 = (ten, so, phu = '') => html`<div><span>${ten}</span><b class="so">${so}</b>${phu ? html`<small>${phu}</small>` : ''}</div>`;
        const con = d.con_lai || 0, ghi = (d.ghi_chu || []).filter(t => !(vuot() && t.includes('vượt mức')));
        ve(vung('tien'), html`<div class="lc-tien ${vuot() ? 'lc-vuot' : ''}">${o1('Camp mới trong bảng', fmt.tien(d.tong_ngan_sach), ds().some(r => r.du_phong) ? 'Chưa tính dòng dự phòng' : '')}
          ${o1('Camp đang chạy sẽ tiêu', fmt.tien(d.dang_chi), 'Nếu làm đúng việc nên làm')}
          ${o1('Trần cả ngày', d.tran_ngan_sach > 0 ? fmt.tien(d.tran_ngan_sach) : 'Chưa có số', 'Trung bình 3 ngày gần nhất, thêm 20%')}
          ${d.tran_ngan_sach > 0 ? o1(con < 0 ? 'Vượt trần' : 'Còn lại', fmt.tien(Math.abs(con))) : ''}</div>
          ${vuot() ? html`<p class="nhac do lc-nhac" role="alert">${icon('canh')}<span>Vượt trần ${fmt.tien(-con)}. Giảm ngân sách, bỏ bớt dòng, hoặc tắt bớt camp cũ trước khi lên.</span></p>` : ''}
          ${ghi.length ? html`<div class="nhac vang lc-nhac">${icon('canh')}<div>${ghi.map(t => html`<p>${t}</p>`)}</div></div>` : ''}`);
      };
      const veBang = () => {
        ve(vung('bang'), html`<div class="bang lc-bang">${ds().length ? html`<table><thead><tr><th>STT</th>${O.map(([k, t]) => html`<th class="${k === 'ngan_sach' ? 'phai-chu' : ''}">${t}</th>`)}<th class="lc-cuoi">Duyệt</th></tr></thead><tbody>${ds().map(dong)}</tbody></table>`
          : trong('Chưa có đề xuất cho ngày này', 'CRM chọn mã, tài khoản, Page tốt rồi lập sẵn 12–15 camp để bạn sửa và duyệt.', html`<button type="button" class="nut chinh" data-lap>Lập đề xuất</button>`)}</div>`);
      };
      const veHet = () => {
        veTren(); veBang();
        const chonMa = d.ma_chon || [], loai = d.ma_loai || [];
        ve(vung('ma'), html`<div class="bang the lc-bang-ma">${chonMa.length ? html`<table><thead><tr><th>Mã</th><th class="phai-chu">Doanh số kỳ</th><th class="phai-chu">ROAS kỳ</th><th class="phai-chu">ROAS 3 ngày</th><th class="phai-chu">Hoàn</th><th>Page tốt</th><th>Tài khoản tốt</th><th>Camp nên nhân bản</th><th>Vì sao chọn</th></tr></thead><tbody>${chonMa.map(dongMa)}</tbody></table>`
          : trong('Chưa có mã nào đạt', loai.length ? 'Xem lý do từng mã ở phần mã bị loại bên dưới.' : 'Nạp số quảng cáo và doanh số để CRM chọn mã.', MS.nutNap(undefined, 'nut'))}</div>
          ${loai.length ? html`<details class="lc-loai" ${chonMa.length ? '' : 'open'}><summary>Mã bị loại và lý do ${dem(loai.length)}</summary><ul>${loai.map(m => html`<li><b>${MS.oMa(m.ma)}</b><span>${m.ly_do}</span></li>`)}</ul></details>` : ''}`);
        ve(vung('nguyen-tac'), d.nguyen_tac?.length ? html`<h2>Nguyên tắc</h2><ul class="lc-nguyen-tac">${d.nguyen_tac.map(t => html`<li>${t}</li>`)}</ul>` : '');
        const gop = (...x) => [...new Set(x.flat().map(tenCua).filter(Boolean))];
        const goiY = { ma: gop(chonMa.map(m => m.ma)), tk: gop(d.tk || [], ds().map(r => r.tk)), page: gop(d.page || [], ds().map(r => r.page)), muc: gop(MUC_TIEU, ds().map(r => r.muc_tieu)), camp: gop(chonMa.flatMap(m => mang(m.camp_win)), ds().map(r => r.camp_goc)) };
        ve(vung('goi-y'), Object.entries(goiY).map(([k, v]) => html`<datalist id="lc-ds-${k}">${v.map(t => html`<option value="${t}"></option>`)}</datalist>`));
      };
      /* Lấy lại từ máy chủ. Còn ô đang lưu thì để lượt lưu cuối làm, tránh đè chữ vừa gõ */
      const dongBo = async () => {
        const l = ++luot, m = await lay();
        if (l !== luot || dangLuu) return;
        d = m; veTren();
        const tr = $$('tr[data-dong]', el), cu = document.activeElement;
        /* Chỉ khác chữ trong ô thì điền tại chỗ, không vẽ lại cả bảng để khỏi mất ô đang gõ hay nút đang bấm */
        if (tr.length && tr.length === ds().length && tr.every((t, i) => t.dataset.vet === vet(ds()[i]))) {
          tr.forEach((t, i) => {
            $$('[data-o]', t).forEach(o => { if (o !== cu && !o.classList.contains('lc-loi')) { o.value = hienO(ds()[i], o.dataset.o); o.title = o.value; } });
            ve($('[data-anh]', t), anhSP(ds()[i].ma, 'be'));
            $('[data-kieu]', t).textContent = kieuChu(ds()[i]);
          });
        } else {
          const loi = $$('.lc-loi', el).map(o => [o.closest('tr').dataset.dong, o.dataset.o, o.value]);
          veBang();
          loi.forEach(([id, k, v]) => { const o = $(`[data-dong="${id}"] [data-o="${k}"]`, el); if (o) { o.value = v; o.classList.add('lc-loi'); } });
        }
      };
      const lam = async (nut, fn, bao) => { if (await App.lam(nut, fn, bao)) await dongBo().catch(e => App.toast(e.message, 'loi')); };
      const cua = n => ds().find(r => r.id === +n.closest('[data-dong]').dataset.dong);
      veHet();

      on(el, 'change', '[name=ngay]', i => { if (i.value) App.diToi('len-camp', i.value === mai ? {} : { ngay: i.value }); });
      on(el, 'change', '[data-o]', async i => {
        const r = cua(i), k = i.dataset.o, gt = k === 'ngan_sach' ? soTien(i.value) : i.value.trim();
        if (gt === r[k] && !i.classList.contains('lc-loi')) return;
        dangLuu++; luot++;
        let xong = false;
        try {
          if (k === 'ma' && !gt) throw new Error('Mã không được để trống');
          if (k === 'ngan_sach' && !gt) throw new Error('Nhập ngân sách lớn hơn 0');
          await api.post('/api/camp/sua', { id: r.id, ngay, [k]: gt, ...(k === 'camp_goc' ? { kieu: gt ? 'nb' : 'moi' } : {}) });
          r[k] = gt; xong = true;
        } catch (e) { App.toast(`Dòng ${r.stt} chưa lưu: ${e.message}`, 'loi'); }
        finally { dangLuu--; }
        i.classList.toggle('lc-loi', !xong); i.setAttribute('aria-invalid', String(!xong)); i.title = i.value;
        if (!dangLuu) await dongBo().catch(e => App.toast(e.message, 'loi'));
      });
      on(el, 'keydown', '[data-o]', (i, e) => { if (e.key === 'Enter' && i.tagName === 'INPUT') { e.preventDefault(); i.blur(); } });

      const loiConLai = () => { const i = $('.lc-loi', el); if (i) { i.focus(); App.toast('Còn ô chưa lưu được, sửa ô viền đỏ trước', 'loi'); } return !!i; };
      on(el, 'click', '[data-tt]', b => {
        const r = cua(b), tt = b.dataset.tt;
        if ($('.lc-loi', b.closest('tr'))) return loiConLai();
        lam(b, () => api.post('/api/camp/duyet', { ids: [r.id], tt }), `Dòng ${r.stt}: ${TT[tt][0].toLowerCase()}`);
      });
      on(el, 'click', '[data-duyet-het]', async b => {
        if (loiConLai()) return;
        const ids = choDuyet().map(r => r.id);
        if (vuot() && !await App.hoi('Tổng ngân sách đang vượt trần', { nut: `Vẫn duyệt ${ids.length} dòng`, nguy: true, giaiThich: `Camp mới ${fmt.tien(d.tong_ngan_sach)}, camp đang chạy ${fmt.tien(d.dang_chi)}, trần cả ngày ${fmt.tien(d.tran_ngan_sach)}.` })) return;
        lam(b, () => api.post('/api/camp/duyet', { ids, tt: 'duyet' }), `Đã duyệt ${ids.length} dòng`);
      });
      on(el, 'click', '[data-xoa]', async b => {
        const r = cua(b);
        if (await App.hoi(`Xóa dòng ${r.stt}?`, { nut: 'Xóa dòng', nguy: true, giaiThich: [r.ma, r.ten_camp].filter(Boolean).join(', ') })) lam(b, () => api.post('/api/camp/xoa', { id: r.id }), 'Đã xóa dòng');
      });
      on(el, 'click', '[data-lap]', async b => {
        const lai = ds().length > 0;
        if (lai && !await App.hoi('Lập lại đề xuất?', { nut: 'Lập lại', giaiThich: 'Dòng đã duyệt và đã lên giữ nguyên. Mọi dòng chưa duyệt sẽ bị thay, kể cả dòng bạn tự thêm hoặc vừa sửa. Muốn giữ dòng nào thì duyệt dòng đó trước.' })) return;
        if (await App.lam(b, () => api.post('/api/camp/lap', { ngay, lam_lai: lai }), lai ? 'Đã lập lại đề xuất' : 'Đã lập đề xuất')) App.lamMoi();
      });
      on(el, 'click', '[data-chep]', b => { if (!loiConLai()) App.lam(b, async () => App.chep((await api.get('/api/camp/chep', { ngay })).chu)); });
      on(el, 'click', '[data-them]', () => App.modal({
        tieuDe: 'Thêm dòng lên camp', nut: 'Thêm dòng',
        than: html`<div class="luoi">${O.map(([k, t, goi]) => o(t, k === 'loai' ? chon('loai', LOAI, 'CBO')
          : html`<input name="${k}" class="${k === 'ngan_sach' ? 'o-tien' : ''}" ${k === 'ngan_sach' ? html`inputmode="numeric"` : ''} ${goi ? html`list="lc-ds-${goi}"` : ''} value="${k === 'muc_tieu' ? MUC_TIEU : k === 'ngan_sach' ? fmt.so(NGAN_SACH) : ''}" maxlength="300" autocomplete="off">`,
        { bat: ['ma', 'tk', 'page', 'ngan_sach'].includes(k), goi: k === 'camp_goc' ? 'Để trống nếu làm mới' : k === 'ten_camp' ? 'Để trống thì CRM tự đặt' : '' }))}</div>`,
        luu: async dl => {
          if (!dl.ma) throw new Error('Nhập mã');
          if (!dl.ngan_sach) throw new Error('Nhập ngân sách');
          await api.post('/api/camp/sua', { id: null, ngay, ...dl, kieu: dl.camp_goc ? 'nb' : 'moi' });
          App.toast('Đã thêm dòng'); dongBo().catch(e => App.toast(e.message, 'loi'));
        },
      }));
    },
  });
})();
