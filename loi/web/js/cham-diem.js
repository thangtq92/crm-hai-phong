'use strict';
/* Chấm điểm cuộc gọi. Có quyền diem_cham thì chấm; người khác chỉ xem điểm và góp ý (của mình, hoặc cả đội nếu có xem_het) */
(() => {
  const CHUA = 'Chưa chấm đủ', KEM = 70; // dưới 70% là mức "Chưa đạt" thì tô vàng
  /* 10 tiêu chí của sổ tay gộp thành ba chặng của cuộc gọi */
  const NHOM = [['Khai thác', [0, 1, 2, 3]], ['Tư vấn', [4, 5, 6]], ['Chốt đơn', [7, 8, 9]]];
  const XL = { 'Xuất sắc': ['tim_yeu', 'la'], 'Tốt': ['xong', 'ngoc'], 'Đạt': ['diem', 'xanh'], 'Chưa đạt': ['lap', 'cam'], 'Không đạt': ['canh', 'do'], [CHUA]: ['sua', 'xam'] };
  const MAU_NHOM = ['var(--m1)', '#1f8f7a', '#7d68c4'];
  const MUC = [['Không làm', 0], ['Yếu', .25], ['Tạm', .5], ['Khá', .75], ['Đủ', 1]];
  const tieuChi = () => App.meta.kich_ban.cham_diem || [];
  const max1 = i => Number(tieuChi()[i].toi_da), maxNhom = ds => ds.reduce((t, i) => t + max1(i), 0);
  const toiDa = () => maxNhom(tieuChi().map((_, i) => i));
  const daCham = v => v !== undefined && v !== null && v !== '';
  const diem1 = v => fmt.so(Math.round(v * 10) / 10);
  const nhan = r => html`<span class="tt ${{ 'Xuất sắc': 'tot', 'Tốt': 'tot', 'Đạt': 'dang', 'Chưa đạt': 'chu-y', 'Không đạt': 'xau' }[r] || ''}">${r}</span>`;
  const viPham = html`<span class="cd-vipham">${icon('canh')}Vi phạm</span>`;

  /* Thanh theo nhóm tiêu chí: [{ten, pt, ghi}] */
  const thanh = pt => html`<span class="cd-thanh" aria-hidden="true"><i class="${pt < KEM ? 'kem' : ''}" style="width:${Math.max(0, Math.min(100, pt)).toFixed(0)}%"></i></span>`;
  const baNhom = (ds, gon) => html`<div class="cd-ba ${gon ? 'gon' : ''}">${ds.map(n => html`<div title="${n.ten}: ${n.ghi}"><span>${n.ten}</span><b class="so">${gon ? n.ngan : n.ghi}</b>${thanh(n.pt)}</div>`)}</div>`;
  const nhomPhieu = p => NHOM.map(([ten, ds]) => { const d = ds.reduce((t, i) => t + (Number(p?.[i]) || 0), 0), m = maxNhom(ds); return { ten, pt: d / m * 100, ghi: `${d}/${m}`, ngan: `${d}/${m}` }; });

  /* Cùng quy tắc với máy chủ, chỉ để hiện ngay khi đang chấm */
  const tinh = (points, violation) => {
    const con = tieuChi().filter((_, i) => !daCham(points[i])).length;
    const tong = tieuChi().reduce((t, _, i) => t + (daCham(points[i]) ? Number(points[i]) : 0), 0);
    const loai = con || !['Có', 'Không'].includes(violation) ? CHUA : violation === 'Có' ? 'Không đạt'
      : tong >= 90 ? 'Xuất sắc' : tong >= 85 ? 'Tốt' : tong >= 70 ? 'Đạt' : 'Chưa đạt';
    return { con, tong, loai };
  };
  const hanhDong = loai => {
    const ds = App.meta.kich_ban.xep_loai || [], k = loai.toLowerCase(), ten = x => String(x.ten || '').trim().toLowerCase();
    return loai === CHUA ? '' : (ds.find(x => ten(x) === k) || ds.find(x => ten(x).startsWith(k)))?.hanh_dong || '';
  };
  const conThieu = s => { const { con } = tinh(s.points || {}, s.violation); return con ? `Còn ${con} tiêu chí` : 'Chưa xác nhận vi phạm'; };

  /* Nút "Chuẩn chấm": hiện câu mô tả từng tiêu chí, nhớ lựa chọn trên máy này */
  const nutChuan = html`<button type="button" class="nut phu be cd-nut-chuan" data-chuan>Chuẩn chấm</button>`;
  const ganChuan = d => {
    const dat = b => { d.classList.toggle('cd-co-chuan', b); $('[data-chuan]', d).setAttribute('aria-pressed', b); };
    dat(nho.lay('cd-chuan') === '1');
    on(d, 'click', '[data-chuan]', () => { const b = !d.classList.contains('cd-co-chuan'); nho.dat('cd-chuan', b ? '1' : '0'); dat(b); });
  };

  /* ---------- Xem phiếu ---------- */
  const xemPhieu = s => {
    const p = s.points || {}, c = s.comments || {}, cham = App.co('diem_cham');
    const muc = (ten, v) => v ? html`<div><h3>${ten}</h3><p class="xuong">${v}</p></div>` : '';
    const d = App.modal({
      tieuDe: `${s.user_name}, gọi ${fmt.ngay(s.call_date)}`, rong: 'cd-hop',
      than: html`<div class="cd-tong"><strong class="so">${s.total}<small>/${toiDa()}</small></strong><div class="cd-kq">${nhan(s.rank)}${s.violation === 'Có' ? viPham : ''}<span>${s.rank === CHUA ? conThieu(s) : hanhDong(s.rank)}</span></div>${nutChuan}</div>
        ${s.strength || s.improve || s.commitment || s.ngay_kem ? html`<div class="cd-nhanxet doc">${muc('Cần cải thiện', s.improve)}${muc('Điểm mạnh', s.strength)}${muc('Cam kết', s.commitment)}${muc('Kèm lại', s.ngay_kem && thuNgay(s.ngay_kem))}</div>` : ''}
        ${NHOM.map(([ten, ds], k) => { const n = nhomPhieu(p)[k]; return html`<section class="cd-nhom"><header><h3>${ten}</h3>${thanh(n.pt)}<b class="so">${n.ghi}</b></header>
          <ul>${ds.map(i => html`<li class="cd-doc"><div>${tieuChi()[i].ten}<p class="cd-chuan">${tieuChi()[i].chuan}</p>${c[i] ? html`<p class="cd-gopy xuong">${icon('chat')}<span>${c[i]}</span></p>` : ''}</div><span class="so ${daCham(p[i]) && p[i] / max1(i) * 100 < KEM ? 'cd-kem' : ''}">${daCham(p[i]) ? html`<b>${p[i]}</b>/${max1(i)}` : 'Chưa chấm'}</span></li>`)}</ul></section>`; })}
        <p class="mo nho-chu cd-chan">${[s.call_code && 'Cuộc gọi ' + s.call_code, s.reviewer_name && s.reviewer_name + ' chấm'].filter(Boolean).join(' · ')}</p>`,
    });
    ganChuan(d);
    if (cham) {
      const f = document.createElement('footer');
      ve(f, html`<button type="button" class="nut" data-dong>Đóng</button><button type="button" class="nut chinh">${icon('sua')}Sửa phiếu</button>`);
      $('form', d).append(f);
      $('.chinh', f).addEventListener('click', () => { d.dong(); chamPhieu(s); });
    }
  };

  /* ---------- Chấm ---------- */
  const chamPhieu = (s, nvSan) => {
    s ||= {};
    const p0 = s.points || {}, c0 = s.comments || {}, vp = s.violation || 'Chưa xác nhận';
    let daSua = false;
    const oDiem = i => {
      const t = tieuChi()[i];
      return html`<li class="cd-dong" data-tc="${i}"><div class="cd-ten">${t.ten}<p class="cd-chuan">${t.chuan}</p></div>
        <div class="cd-muc" role="group" aria-label="${t.ten}">${MUC.map(([ten, k]) => { const v = Math.round(t.toi_da * k); return html`<button type="button" class="so" data-diem="${v}" aria-pressed="false" title="${ten}" aria-label="${ten}, ${v} điểm">${v}</button>`; })}</div>
        <label class="cd-le"><input class="so" data-o="${i}" inputmode="numeric" maxlength="3" autocomplete="off" value="${p0[i]}" aria-label="Điểm lẻ, ${t.ten}, tối đa ${t.toi_da}"><span class="mo so">/${t.toi_da}</span></label>
        <button type="button" class="nut-icon cd-mo-gopy" data-mo-gopy title="Góp ý" aria-label="Góp ý cho ${t.ten}" aria-expanded="${String(!!c0[i])}">${icon('chat')}</button>
        <textarea rows="1" data-gopy="${i}" placeholder="Góp ý" aria-label="Góp ý ${t.ten}" ${c0[i] ? '' : 'hidden'}>${c0[i]}</textarea></li>`;
    };

    const d = App.modal({
      tieuDe: s.id ? 'Sửa phiếu chấm' : 'Chấm cuộc gọi', rong: 'cd-hop', nut: 'Lưu dở',
      than: html`<div class="cd-tong"><strong class="so"><span data-tong></span><small>/${toiDa()}</small></strong>
          <div class="cd-kq"><span data-loai role="status"></span><button type="button" class="nut phu be" data-con></button></div>${nutChuan}<p class="cd-loi" data-loi role="alert" hidden></p></div>
        <div class="cd-dau">
          ${o('Nhân viên', chon('user_id', dsSale(s.user_id || nvSan, { gom: false }), s.user_id || nvSan, { rong: 'Chọn nhân viên' }), { bat: true })}
          ${o('Ngày gọi', oNgay('call_date', s.call_date || homNay(), { max: homNay() }), { bat: true })}
          ${o('Mã cuộc gọi', html`<input name="call_code" value="${s.call_code}" autocomplete="off">`)}</div>
        ${NHOM.map(([ten, ds], k) => html`<section class="cd-nhom cham" data-nhom="${k}"><header><h3>${ten}</h3><span class="cd-chu-muc" aria-hidden="true">${MUC.map(m => html`<i>${m[0]}</i>`)}</span><b class="so" data-cong></b></header><ul>${ds.map(oDiem)}</ul></section>`)}
        <fieldset class="cd-vp"><legend>Vi phạm nghiêm trọng?</legend><p class="mo nho-chu">Cam kết điều trị, sai thông tin, tự ý ưu đãi, ép khách</p>
          <div class="cac-chon">${['Không', 'Có', 'Chưa xác nhận'].map(v => html`<label class="the-chon"><input type="radio" name="violation" value="${v}" ${v === vp ? 'checked' : ''}>${v}</label>`)}</div></fieldset>
        <div class="cd-nhanxet">
          ${o('Điểm mạnh', html`<textarea name="strength">${s.strength}</textarea>`)}
          ${o('Cần cải thiện', html`<textarea name="improve">${s.improve}</textarea>`)}
          ${o('Cam kết', html`<textarea name="commitment">${s.commitment}</textarea>`)}
          ${o('Ngày kèm lại', oNgay('ngay_kem', s.ngay_kem), { goi: 'Đến ngày sẽ nhắc ở đầu màn này' })}</div>`,
      luu: async f => {
        const loi = (m, el) => { baoLoi(m); el?.focus(); throw new Error(m); };
        const sai = $('[data-o][aria-invalid]', d);
        if (!f.user_id) loi('Chọn nhân viên được chấm', $('[name=user_id]', d));
        if (!f.call_date) loi('Chọn ngày gọi', $('[name=call_date]', d));
        if (f.call_date > homNay()) loi('Ngày gọi không được sau hôm nay', $('[name=call_date]', d));
        if (f.ngay_kem && f.ngay_kem < f.call_date) loi('Ngày kèm lại phải từ ngày gọi trở đi', $('[name=ngay_kem]', d));
        if (sai) loi(`"${tieuChi()[sai.dataset.o].ten}" vượt quá ${max1(sai.dataset.o)} điểm`, sai);
        const comments = {};
        $$('[data-gopy]', d).forEach(t => { if (t.value.trim()) comments[t.dataset.gopy] = t.value.trim(); });
        let kq;
        try { kq = await api.post('/api/diem/luu', { ...f, ...(s.id ? { id: s.id } : {}), user_id: Number(f.user_id), points: docDiem(), comments }); }
        catch (e) { baoLoi(e.message); throw e; }
        App.toast(kq.rank === CHUA ? 'Đã lưu dở, mở lại để chấm tiếp' : `Đã lưu: ${kq.total} điểm, ${kq.rank}`);
        App.lamMoi();
      },
    });

    const baoLoi = m => { const e = $('[data-loi]', d); e.textContent = m; e.hidden = !m; };
    /* Ô trống không có khóa: chưa chấm khác với 0 điểm */
    const docDiem = () => {
      const p = {};
      $$('[data-o]', d).forEach(i => { if (i.value !== '' && !i.hasAttribute('aria-invalid')) p[i.dataset.o] = Number(i.value); });
      return p;
    };
    const capNhat = () => {
      $$('[data-tc]', d).forEach(li => {
        const i = $('[data-o]', li), qua = i.value !== '' && Number(i.value) > max1(li.dataset.tc);
        if (qua) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid');
        li.classList.toggle('xong', i.value !== '' && !qua);
        $$('[data-diem]', li).forEach(b => b.setAttribute('aria-pressed', i.value !== '' && Number(i.value) === Number(b.dataset.diem)));
      });
      const p = docDiem(), nut = $('[data-con]', d), { con, tong, loai } = tinh(p, $('[name=violation]:checked', d)?.value);
      nhomPhieu(p).forEach((n, k) => { $(`[data-nhom="${k}"] [data-cong]`, d).textContent = n.ghi; });
      $('[data-tong]', d).textContent = tong;
      ve($('[data-loai]', d), loai === CHUA ? '' : nhan(loai));
      nut.hidden = loai !== CHUA;
      nut.textContent = con ? `Còn ${con} tiêu chí` : 'Còn mục vi phạm';
      $('footer .chinh', d).textContent = loai === CHUA ? 'Lưu dở' : 'Lưu phiếu';
    };
    const oTrong = () => $$('[data-o]', d).find(i => i.value === '' || i.hasAttribute('aria-invalid'));

    on(d, 'click', '[data-diem]', b => {
      const i = $('[data-o]', b.closest('[data-tc]'));
      i.value = b.getAttribute('aria-pressed') === 'true' ? '' : b.dataset.diem; /* bấm lại để bỏ chấm */
      daSua = true; baoLoi(''); capNhat();
    });
    on(d, 'click', '[data-mo-gopy]', b => {
      const t = $('textarea', b.closest('[data-tc]'));
      t.hidden = !t.hidden && !t.value.trim(); /* đang có chữ thì không giấu đi */
      b.setAttribute('aria-expanded', !t.hidden); if (!t.hidden) t.focus();
    });
    on(d, 'click', '[data-con]', () => {
      const e = oTrong(), khoi = e ? e.closest('.cd-dong') : $('.cd-vp', d);
      khoi.scrollIntoView({ block: 'center' }); (e ? $('[data-diem]', khoi) : $('[name=violation]', khoi)).focus({ preventScroll: true });
    });
    d.addEventListener('input', e => {
      if (e.target.matches('[data-o]')) e.target.value = e.target.value.replace(/\D/g, '');
      daSua = true; baoLoi(''); capNhat();
    });
    /* Enter ở ô điểm sang tiêu chí kế tiếp, không lưu nhầm */
    d.addEventListener('keydown', e => {
      if (e.key !== 'Enter' || !e.target.matches('input')) return;
      e.preventDefault();
      if (e.target.matches('[data-o]')) ($(`[data-o="${+e.target.dataset.o + 1}"]`, d) || $('[name=violation]:checked', d))?.focus();
    });

    /* App.modal chỉ biết ô có name, không biết nút điểm và góp ý, nên phiếu này tự hỏi khi đóng dở */
    let dangHoi = false;
    d.dangBan = () => daSua;
    d.thuDong = async () => {
      if (dangHoi) return;
      dangHoi = true;
      const bo = !daSua || await App.hoi('Bỏ phần chưa lưu?', { nut: 'Bỏ, không lưu', huy: 'Chấm tiếp', nguy: true, giaiThich: 'Muốn chấm tiếp sau, hãy bấm Lưu dở.' });
      dangHoi = false;
      if (bo) d.dong();
    };

    if (s.id) {
      const x = document.createElement('button');
      x.type = 'button'; x.className = 'nut phu cd-xoa'; x.textContent = 'Xóa phiếu';
      $('footer', d).prepend(x);
      x.addEventListener('click', async () => {
        if (!await App.hoi('Xóa phiếu chấm này?', { nut: 'Xóa phiếu', nguy: true, giaiThich: `${s.user_name}, ngày ${fmt.ngay(s.call_date)}. Xóa rồi không lấy lại được.` })) return;
        await App.lam(x, async () => {
          try { await api.post('/api/diem/xoa', { id: s.id }); } catch (e) { baoLoi(e.message); throw e; }
          d.dong(); App.lamMoi();
        }, 'Đã xóa phiếu');
      });
    }
    ganChuan(d); capNhat();
    const nv = $('[name=user_id]', d);
    if (nv.value) $('.cd-muc button', d).focus({ preventScroll: true }); else nv.focus({ preventScroll: true });
  };

  /* ---------- Trang ---------- */
  App.page('cham-diem', {
    ten: 'Chấm điểm', icon: 'diem',
    async render(el, q) {
      const cham = App.co('diem_cham'), caDoi = App.co('diem_cham', 'xem_het');
      /* Đường dẫn cũ ghi ?thang=2026-11 hoặc chỉ có tu, den */
      const cuoiThang = t => { const c = congNgay(congNgay(t + '-01', 31).slice(0, 8) + '01', -1); return c > homNay() ? homNay() : c; };
      const [k0, tu0, den0] = ky.doc(q.ky ? q : /^\d{4}-\d\d$/.test(q.thang) ? { ky: 'chon', tu: q.thang + '-01', den: cuoiThang(q.thang) } : q.tu || q.den ? { ...q, ky: 'chon' } : q);
      const loc = { nv: caDoi ? q.nv || '' : '', ky: k0, tu: tu0, den: den0, loai: XL[q.loai] ? q.loai : '', trang: +q.trang || 1, moi: soDong() };
      const moiXem = new Set(); /* máy chủ đánh dấu đã xem ngay khi tải, nên nhớ lại để nhãn Mới không mất khi đổi bộ lọc */
      let d = null, luot = 0;
      ve(el, html`<div class="dau"><h1>Chấm điểm cuộc gọi</h1><button type="button" class="nut" data-bai-luyen>Bài luyện tuần này</button>${App.co('tin-nhan') && App.co('xem_het') ? html`<button type="button" class="nut" data-cau-chot>Câu hay đi cùng đơn chốt</button>` : ''}${cham ? html`<button class="nut chinh cd-nut-cham" data-cham>${icon('them')}Chấm cuộc gọi</button>` : ''}</div>
        ${thanhKy(loc.ky, loc.tu, loc.den, { them: caDoi ? chon('nv', dsSale(loc.nv, { gom: false }), loc.nv, { rong: 'Cả đội', nhan: 'Nhân viên' }) : '' })}
        <div data-than></div>`);
      const than = $('[data-than]', el);

      const goi = () => loc.tu !== loc.den ? 'Kỳ này' : loc.tu === homNay() ? 'Hôm nay' : loc.tu === congNgay(homNay(), -1) ? 'Hôm qua' : 'Ngày này';
      /* Ô xếp loại, bấm để lọc danh sách phiếu. Chỉ hiện loại đang có, và khi có từ hai loại */
      const oLoai = () => {
        const x = d.xep_loai || {}, co = Object.keys(XL).filter(k => x[k] || k === loc.loai), tong = Object.values(x).reduce((a, b) => a + b, 0);
        return co.length > 1 || loc.loai ? Tam.nhom({ thuoc: 'data-xep', dang: loc.loai, nhan: 'Xếp loại', ds: [{ khoa: '', ten: 'Tất cả phiếu', so: tong, icon: 'viec', mau: 'xanh', phu: goi() }, ...co.map(k => ({ khoa: k, ten: k, so: x[k] || 0, icon: XL[k][0], mau: XL[k][1], phu: k === CHUA ? 'Cần chấm tiếp' : `${fmt.pt(x[k] || 0, tong)} số phiếu` }))] }) : '';
      };
      /* Kỳ này chưa có phiếu chấm đủ thì tấm xanh lấy tháng gần nhất có điểm, ghi rõ tháng nào */
      const tamDiem = () => {
        const c = d.chung, tt = d.theo_thang, cuoi = tt.at(-1), ten = t => `${t.slice(5)}/${t.slice(0, 4)}`, i = ['thang', 'truoc'].includes(loc.ky) ? tt.findIndex(t => t.thang === loc.tu.slice(0, 7)) : 0, cu = c.so && i > 0 ? tt[i - 1] : null, hon = cu ? Math.round(c.diem_tb - cu.diem_tb) : 0;
        return Tam.tien({ icon: 'diem', ten: !caDoi ? 'Điểm của tôi' : loc.nv ? `Điểm của ${App.tenNV(+loc.nv)}` : 'Điểm cả đội', so: diem1(c.so ? c.diem_tb : cuoi.diem_tb),
          phu: c.so ? `trên ${toiDa()}${hon ? `, ${hon > 0 ? 'tăng' : 'giảm'} ${Math.abs(hon)} so với tháng trước` : ''}` : `trên ${toiDa()}, tháng ${ten(cuoi.thang)}. ${goi()} chưa có phiếu`,
          cot: tt.length > 1 ? tt.map(t => ({ nhan: ten(t.thang), so: t.diem_tb, chu: `${diem1(t.diem_tb)} điểm, ${t.so} phiếu` })) : [], duoi: c.so ? [[fmt.so(c.so), 'phiếu đã chấm'], [fmt.so(c.vi_pham), 'vi phạm'], [fmt.so(c.do_dang), 'đang chấm dở']] : [[fmt.so(cuoi.so), 'phiếu đã chấm tháng đó']] });
      };
      /* Từng tiêu chí đạt bao nhiêu phần trăm: màu theo chặng của cuộc gọi, dưới mức Đạt thì cam */
      const tamTieuChi = () => {
        const tc = d.chung.tc, yeu = tc.indexOf(Math.min(...tc)), nutDoi = caDoi && loc.nv ? html`<button type="button" data-ca-doi>${icon('trai')}Cả đội</button>` : '';
        return tc.length ? Tam.the({ icon: 'dich', ten: 'Mạnh, yếu ở đâu', phu: 'Phần trăm điểm đạt được', nut: nutDoi }, html`<div class="cd-tc">${NHOM.map(([ten, ds], k) => html`<h4 style="--cd:${MAU_NHOM[k]}">${ten}<b class="so">${Math.round(ds.reduce((t, i) => t + tc[i] * max1(i), 0) / maxNhom(ds))}%</b></h4>${ds.map(i => html`<div class="${i === yeu ? 'yeu' : ''}" title="${tieuChi()[i].chuan}"><span>${tieuChi()[i].ten}</span>${i === yeu ? html`<em>Cần luyện</em>` : ''}<i style="--cd:${tc[i] < KEM ? '#e2852a' : MAU_NHOM[k]}"><u style="width:${tc[i].toFixed(0)}%"></u></i><b class="so">${Math.round(tc[i])}%</b></div>`)}`)}</div>`) : '';
      };
      const tamNV = () => d.tb.some(t => !laQL(t.user_id)) ? Tam.hang({ icon: 'khach', ten: 'Từng nhân viên', phu: 'Bấm để xem riêng', thuoc: 'data-xem-nv', het: true, ds: d.tb.filter(t => !laQL(t.user_id)).map(t => ({ khoa: t.user_id, ten: t.name, hinh: ddNV(t.user_id) || chuDau(t.name, 'be'), hang: diem1(t.diem_tb), giai: `Cần luyện: ${tieuChi()[t.yeu].ten}`,
        phu: html`${t.so} phiếu${t.vi_pham ? html`, <b class="cd-do">${t.vi_pham} vi phạm</b>` : t.tien_bo ? `, ${t.tien_bo > 0 ? 'tăng' : 'giảm'} ${Math.abs(t.tien_bo)} điểm` : ''}` })) }) : '';
      const bangPhieu = () => html`<table><thead><tr><th>${caDoi ? 'Nhân viên' : 'Ngày gọi'}</th><th>Theo nhóm tiêu chí</th><th>Xếp loại</th><th>Cần cải thiện</th><th class="phai-chu">Điểm</th></tr></thead><tbody>${d.ds.map(s => {
        const moi = moiXem.has(s.id) ? html` <span class="tt moi">Mới</span>` : '';
        return html`<tr data-id="${s.id}" tabindex="0"><td class="dau-the">${caDoi ? html`<div class="co-dd">${ddNV(s.user_id) || chuDau(s.user_name, 'be')}<div><b>${s.user_name}</b><small>${[fmt.ngay(s.call_date), s.call_code].filter(Boolean).join(' · ')}</small></div></div>`
          : html`<b>${fmt.ngay(s.call_date)}</b>${moi}<small>${s.call_code}</small>`}</td>
          <td class="ca-dong">${baNhom(nhomPhieu(s.points), true)}</td><td class="ca-dong"><span class="cd-loai">${nhan(s.rank)}${s.violation === 'Có' ? viPham : ''}${s.rank === CHUA ? html`<small>${conThieu(s)}</small>` : ''}</span></td>
          <td class="ca-dong cd-cai">${s.improve || s.ngay_kem ? html`<span class="cd-cat">${s.improve}</span>${s.ngay_kem ? html`<small>Kèm lại ${fmt.ngay(s.ngay_kem)}</small>` : ''}` : ''}</td>
          <td class="goc-the phai-chu"><b class="cd-so so ${s.rank === CHUA ? 'mo' : ''}">${s.total}</b></td></tr>`; })}</tbody></table>`;

      const veThan = () => {
        const doi = caDoi && !loc.nv, nm = d.moi_ngoai, nutThang = loc.ky === 'thang' ? '' : html`<button type="button" class="nut" data-sang-thang>Xem tháng này</button>`;
        if (!d.thang.length) return ve(than, html`<section class="khoi">${trong('Chưa có phiếu chấm nào', cham ? 'Nghe lại một cuộc gọi rồi chấm theo 10 tiêu chí. Bấm Chấm cuộc gọi ở góc trên để bắt đầu.' : 'Khi cuộc gọi của bạn được chấm, điểm và góp ý sẽ hiện ở đây.')}</section>`);
        ve(than, html`${nm ? html`<div class="nhac cd-nhac cd-moi">${icon('chuong')}<span>Có ${fmt.so(nm.so)} phiếu chấm mới của cuộc gọi ngày khác.</span><button type="button" data-moi-ngoai>Xem ngay</button></div>` : ''}${d.kem.length ? html`<div class="nhac vang cd-nhac">${icon('lich')}<span><b>Đến ngày kèm lại:</b> ${d.kem.slice(0, 6).map((s, i) => html`${i ? ', ' : ''}<button type="button" data-kem="${s.id}">${caDoi ? s.user_name : 'phiếu ' + fmt.ngay(s.call_date)} (${fmt.ngayNgan(s.ngay_kem)})</button>`)}${d.kem.length > 6 ? ` và ${d.kem.length - 6} người nữa` : ''}</span></div>` : ''}
          ${oLoai()}${d.theo_thang.length ? html`<div class="cd-tren">${Tam.luoi([tamDiem(), tamTieuChi(), doi ? tamNV() : ''])}</div>` : ''}
          <div class="bang the cd-ds" data-ds>${d.tong ? html`${phanTrang({ tong: d.tong, trang: loc.trang, moi: loc.moi })}${bangPhieu()}` : trong(`${goi()} chưa có phiếu chấm nào${loc.loai ? ` xếp loại ${loc.loai}` : ''}${loc.nv ? ' của ' + App.tenNV(+loc.nv) : ''}`, '', nutThang)}</div>`);
      };
      const tai = async () => {
        const l = ++luot, k = await App.nap(than, () => api.get('/api/diem', { user_id: loc.nv, loai: loc.loai, tu: loc.tu, den: loc.den, trang: loc.trang, moi_trang: loc.moi }));
        if (l !== luot) return;
        d = k; loc.trang = k.trang;
        if (!caDoi) { const m = k.ds.filter(s => !s.seen_at); m.forEach(s => moiXem.add(s.id)); if (m.length && App.dem?.diem_moi) App.demViec(); }
        veThan();
      };
      /* Nhớ bộ lọc trên địa chỉ mà không vẽ lại cả trang */
      const danhDau = () => {
        datKy(el, loc.ky, loc.tu, loc.den);
        const nv = $('[name=nv]', el); if (nv) { nv.value = loc.nv; nv.classList.toggle('dang-loc', !!loc.nv); }
      };
      const doi = async (moi = {}) => {
        const cu = { ...loc }, l = luot + 1; Object.assign(loc, { trang: 1, ...('nv' in moi || 'ky' in moi ? { loai: '' } : {}) }, moi); danhDau();
        const dia = () => history.replaceState(null, '', '#cham-diem?' + new URLSearchParams(Object.entries({ nv: loc.nv, loai: loc.loai, ...ky.q(loc.ky, loc.tu, loc.den), trang: loc.trang > 1 ? loc.trang : '' }).filter(([, v]) => v)));
        dia();
        try { await tai(); } catch (e) { if (l !== luot) return; Object.assign(loc, cu); danhDau(); dia(); App.toast(e.message, 'loi'); }
      };

      ganKy(el, r => doi(r));
      on(el, 'change', '.thanh-ky [name=nv]', i => doi({ nv: i.value }));
      on(el, 'click', '[data-sang-thang]', () => { const [tu, den] = ky.khoang('thang'); doi({ ky: 'thang', tu, den }); });
      on(el, 'click', '[data-moi-ngoai]', () => { const { tu, den } = d.moi_ngoai, som = congNgay(den, -364); doi({ ky: 'chon', tu: tu > som ? tu : som, den }); });
      on(than, 'click', '[data-ds] [data-trang]', async b => { await doi({ trang: +b.dataset.trang }); $('[data-ds]', than)?.scrollIntoView({ block: 'start' }); });
      on(than, 'change', '[data-ds] [name=moi]', s => doi({ moi: +s.value }));
      on(than, 'click', '[data-ca-doi]', () => doi({ nv: '' }));
      on(than, 'click', '[data-xem-nv]', b => doi({ nv: b.dataset.xemNv }));
      on(than, 'click', '[data-xep]', b => doi({ loai: b.dataset.xep }).then(() => $(`[data-xep="${loc.loai}"]`, than)?.focus({ preventScroll: true })));
      /* Phiếu đang chấm dở mở thẳng ra để chấm tiếp */
      const moPhieu = s => { if (s) (cham && s.rank === CHUA ? chamPhieu : xemPhieu)(s); };
      const mo = tr => moPhieu(d.ds.find(x => x.id === +tr.dataset.id));
      on(than, 'click', '[data-kem]', b => moPhieu(d.kem.find(x => x.id === +b.dataset.kem)));
      on(than, 'click', 'tr[data-id]', mo);
      on(than, 'keydown', 'tr[data-id]', (tr, e) => { if (e.key === 'Enter') { e.preventDefault(); mo(tr); } });
      on(el, 'click', '[data-bai-luyen]', () => App.baiLuyen(loc.nv)); on(el, 'click', '[data-cau-chot]', () => App.cauChot());
      on(el, 'click', '[data-cham]', () => chamPhieu(null, +loc.nv || ''));
      await tai(); danhDau();
    },
  });
})();
