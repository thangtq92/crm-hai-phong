'use strict';
/* Nhãn hạng khách. Dự án có hình, màu riêng thì thay hàm này */
App.nhanHang = h => h ? html`<span class="tt">${h}</span>` : '';
/* Trang Khách hàng: tìm, lọc, xếp, phân trang máy chủ, chọn nhiều để giao.
   Khung vẽ một lần; đổi bộ lọc chỉ tải lại phần bảng nên ô tìm không mất con trỏ. Mọi lựa chọn nằm trên đường dẫn:
   #khach?q&nhom&status&o_<ô hồ sơ>&source&owner&loc&kho&ky&tu&den&xep&trang (ky, tu, den = ngày thêm khách, trống là mọi ngày) */
(() => {
  const oRieng = () => App.meta.du_an.truong.filter(t => t.loc); // ô hồ sơ của dự án được phép lọc
  const VIEC = [['qua_han', 'Quá hạn'], ['hom_nay', 'Hôm nay'], ['khong_lich', 'Chưa có lịch'], ['su_co', 'Đang có sự cố']];
  /* Lối mở từ ô đếm ở màn khác: chỉ hiện trong hộp Lọc khi đang bật */
  const VIEC_O = [['trong_lich', 'Đã giao nhưng trống lịch'], ['tre_lien_he', 'Quá hạn chưa gọi'], ['tre_lau', 'Trễ hẹn gọi hơn 7 ngày']];
  const DE_SO = ['de_so', 'Để lại số, chưa mua'], viec = () => 'pancake' in (App.meta.ten_nguon || {}) ? [...VIEC, DE_SO] : VIEC;
  const XEP = [['', 'Mới cập nhật'], ['moi', 'Mới thêm'], ['viec', 'Việc gần nhất'], ['gia_tri', 'Mua nhiều nhất']];
  /* Hình và màu của từng nhóm trên đầu trang; nhóm lạ thì hình khách */
  const HINH_NHOM = [[/^tất cả/i, 'khach', 'xanh'], [/^mới/i, 'them', 'la'], [/tư vấn/i, 'chat', 'ngoc'], [/chờ nhận|giao/i, 'xe', 'vang'], [/đã mua/i, 'don', 'la'], [/cần xử lý/i, 'canh', 'do'], [/ngừng/i, 'khoa', 'tim'], [/khách cũ/i, 'dong_ho', 'vang'], [/để lại số/i, 'goi', 'ngoc']];
  const oHinh = ten => { const [, i, m] = HINH_NHOM.find(x => x[0].test(ten)) || [0, 'khach', 'xanh']; return [m === 'vang' ? 'cam' : m, html`<i class="o-icon" aria-hidden="true">${icon(i)}</i>`]; };
  const oNhomDau = (ten, n, tong, thuoc) => html`<button type="button" class="tm-${oHinh(ten)[0]}" ${thuoc}>${oHinh(ten)[1]}<span><small>${ten}</small><b class="so">${fmt.so(n)}</b></span><i class="khach-ty" aria-hidden="true"><i style="width:${BD.phan(n, tong).toFixed(1)}%"></i></i></button>`;
  const KHONG_CAN_LICH = ['Sai số', 'Không nhu cầu'];

  /* Khách đang chọn: giữ khi sang trang, bỏ khi đổi bộ lọc hoặc rời màn hình */
  let daChon = new Set(), boLoc = '';

  const duocGiao = () => App.meta.users.filter(u => u.active && (u.sale || u.role === 'quanly'));
  /* Giữ giá trị lạ trên đường dẫn để người dùng thấy đang lọc gì */
  const kem = (ds, gt) => !gt || ds.some(x => String(Array.isArray(x) ? x[0] : x) === String(gt)) ? ds : [...ds, gt];
  const tenLoc = (k, v) => k === 'kho' ? 'Khách cũ chưa chăm' : k.startsWith('o_') ? (t => t.kieu === 'co' ? t.ten + (v === '1' ? '' : ': không') : t.kieu === 'nhieu' ? t.lua_chon[v] || v : t.ten + ': ' + (t.kieu === 'ngay' ? fmt.ngay(v) : v))(hoSo.o(k.slice(2))) : k === 'owner' ? (v === '0' ? 'Chưa giao' : App.tenNV(maSale(v))) : k === 'loc' ? [DE_SO, ...VIEC_O].find(x => x[0] === v)?.[1] || 'Việc: ' + (VIEC.find(x => x[0] === v)?.[1].toLowerCase() || v) : v;

  const oNhom = c => {
    const t = hoSo.nhan(hoSo.oNhom(), hoSo.gt(c, hoSo.oNhom().khoa));
    return t.length ? html`<div class="cat" title="${t.join(', ')}">${t.map(x => x.split(' / ')[0]).join(', ')}</div>` : html`<span class="mo">Chưa hỏi</span>`;
  };
  const oViec = c => c.next_due
    ? html`<div class="khach-hen ${c.next_due < homNay() ? 'tre' : c.next_due === homNay() ? 'nay' : ''}" title="${fmt.ngay(c.next_due)}">${icon(c.next_due < homNay() ? 'canh' : 'lich')}${hanChu(c.next_due)}</div><small class="cat" title="${c.next_title}">${c.next_title}</small>`
    : c.tam_dung ? html`<span class="mo">Tạm dừng</span>` : c.dnc || KHONG_CAN_LICH.includes(c.status) ? html`<span class="mo">–</span>` : c.trong_kho ? html`<span class="mo">Khách cũ, chưa chăm</span>` : html`<span class="khach-thieu">Chưa có lịch</span>`;

  const dong = (c, het, giao, max) => html`<tr data-id="${c.id}" tabindex="0">
    ${giao ? html`<td class="khach-o-chon"><label><input type="checkbox" data-chon="${c.id}" aria-label="Chọn ${c.name}"></label></td>` : ''}
    <td class="khach-o-ten"><div class="co-dd">${ddKhach(c)}<div>${tenGoi(html`<b class="cat" title="${[c.name, c.source && 'Nguồn: ' + c.source, 'Thêm ngày ' + fmt.ngay(c.created)].filter(Boolean).join('\n')}">${c.name}</b>`, c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}
      <small class="so cat"><span class="khach-sdt">${soMang(c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}</span> ${App.tyLeHoan(c.ty_le_hoan)} <span class="khach-chi-dd so-mang">${[c.gia_tri && BD.tienGon(c.gia_tri), het && (c.owner_name || 'Chưa giao')].filter(Boolean).join(' · ')}</span></small></div></div></td>
    <td class="khach-o-nguon">${c.source ? html`<div class="cat" title="${c.source}">${c.source}</div>` : html`<span class="mo">Chưa rõ</span>`}<small class="so">Thêm ${fmt.ngay(c.created)}</small></td>
    <td class="khach-o-tt">${nhanTT(c.status)}${c.de_so_luc ? html`<small class="khach-de-so so">Để lại số ${fmt.ngayNgan(c.de_so_luc)}</small>` : ''}</td>
    ${hoSo.oNhom() ? html`<td class="khach-o-nhom">${oNhom(c)}</td>` : ''}
    <td class="khach-o-viec">${oViec(c)}</td>
    ${het ? html`<td class="khach-o-nv">${c.owner_id ? html`<div class="khach-nv">${ddNV(c.owner_id)}<span class="cat ten-nguoi" title="${c.owner_name}">${c.owner_name}</span></div>` : html`<span class="khach-thieu">${icon('nguoi')}Chưa giao</span>`}</td>` : ''}
    <td class="khach-o-tien so">${c.so_don ? html`<b>${fmt.tien(c.gia_tri)}</b><small>${c.so_don} đơn</small><span class="khach-vach" aria-hidden="true"><i style="width:${BD.phan(c.gia_tri, max).toFixed(1)}%"></i></span>` : html`<span class="mo">–</span>`}</td></tr>`;

  App.page('khach', {
    ten: 'Khách hàng', icon: 'khach',
    async render(el, q0) {
      const het = App.co('xem_het'), giao = App.co('khach_giao'), nhap = App.co('khach_nhap'), xuat = App.co('khach_xuat');
      const O_LOC = ['status', ...oRieng().map(t => 'o_' + t.khoa), 'source', 'owner', 'ky', 'loc', 'kho']; // nằm trong hộp Lọc, riêng 'kho' là một nút ở hàng nhóm
      let S, d = null, luot = 0, tat = false; // tat: điện thoại đang ở chế độ chọn khách

      S = { q: q0.q || '', nhom: q0.nhom || '', xep: XEP.some(x => x[0] === q0.xep) ? q0.xep : '', trang: Math.max(1, parseInt(q0.trang, 10) || 1), moi: soDong() };
      for (const k of O_LOC) S[k] = k === 'owner' && !het || k === 'loc' && ![...viec(), ...VIEC_O].some(x => x[0] === q0.loc) ? '' : q0[k] || '';
      [S.ky, S.tu, S.den] = ky.doc(q0, ''); // không chọn kỳ = mọi ngày

      const dangLoc = () => O_LOC.filter(k => S[k]);
      const loc = () => ({ q: S.q, nhom: S.nhom, ...Object.fromEntries(O_LOC.filter(k => k !== 'ky').map(k => [k, k === 'kho' ? S[k] || (d?.kho ? '0' : '') : S[k]])), ...khoang() });
      const khoang = () => { const [tu, den] = S.ky === 'chon' ? [S.tu, S.den] : S.ky ? ky.khoang(S.ky) : ['', '']; return { tu, den }; };
      const tenNut = k => k === 'ky' ? 'Thêm: ' + (S.ky === 'chon' ? ky.chu(S.tu, S.den) : ky.DS.find(x => x[0] === S.ky)[1].toLowerCase()) : k === 'owner' && S.owner !== '0' ? tenNV(S.owner) : tenLoc(k, S[k]);
      const tenNV = id => { if (id === 'ql') return 'Quản lý'; const u = App.meta.users.find(x => x.id === +id); return u ? App.tenRo(u, d?.nv ? d.nv[u.id] || 0 : null) : 'Không rõ'; };
      const giuChon = () => { const k = App.me.id + JSON.stringify(loc()); if (k !== boLoc) { daChon = new Set(); boLoc = k; } };
      if (App.hien !== 'khach') boLoc = '';
      giuChon();

      ve(el, html`
        <div class="dau"><h1>Khách hàng</h1><div class="nhom-nut khach-nut">
          ${xuat ? html`<a class="nut" download data-xuat>${icon('tai')}Xuất Excel</a>` : ''}
          ${nhap ? html`<button type="button" class="nut" data-nhap>${icon('len')}Nhập khách</button>` : ''}
          ${App.co('ghi') ? html`<button type="button" class="nut chinh" data-khach-moi>${icon('them')}Thêm khách</button>` : ''}</div></div>
        <div class="khach-tab" role="group" aria-label="Nhóm khách" data-nhom-host></div>
        <div class="khach-cong-cu">
          <div class="khach-tim">${icon('tim')}<input type="search" name="q" value="${S.q}" placeholder="Tìm trong danh sách" aria-label="Tìm trong danh sách" autocomplete="off" enterkeyhint="search" maxlength="100"></div>
          <button type="button" class="nut" data-loc aria-haspopup="dialog">${icon('loc')}<span class="khach-chu-loc">Lọc</span><em class="so" data-so-loc hidden></em></button>
          <div class="cho-pt" data-cho-pt></div><label class="khach-xep"><span>Xếp theo</span>${chon('xep', XEP, S.xep, { nhan: 'Sắp xếp' })}</label>
          ${giao || nhap || xuat ? html`<button type="button" class="nut khach-chi-dd khach-them" data-them aria-label="Thao tác khác" aria-haspopup="menu">${icon('ba_cham')}</button>` : ''}
        </div>
        <div class="khach-chip" data-chip hidden></div>
        <div data-bang></div>
        ${giao ? html`<div class="khach-thanh" role="region" aria-label="Khách đang chọn" hidden>
          <b class="so" data-so-chon aria-live="polite"></b><button type="button" class="nut phu be" data-chon-loc hidden></button>
          <button type="button" class="nut phu be" data-bo-chon>Bỏ chọn</button><button type="button" class="nut chinh" data-giao>Giao khách</button></div>` : ''}`);
      const bang = $('[data-bang]', el), oQ = $('[name=q]', el);

      /* ---------- Tải và vẽ ---------- */
      const nap = async () => {
        const goi = () => api.get('/api/khach', { ...loc(), xep: S.xep, trang: S.trang, moi_trang: S.moi, dem: 1 });
        let kq = await goi();
        const cuoi = Math.max(1, Math.ceil(kq.tong / S.moi));
        if (S.trang > cuoi) { S.trang = cuoi; kq = await goi(); }
        return kq;
      };

      const veDau = () => {
        const nhom = S.nhom || d.nhom.find(n => n.status.includes(S.status))?.khoa || '';
        ve($('[data-nhom-host]', el), [{ khoa: '', ten: 'Tất cả', tong: d.tat_ca, status: [] }, ...d.nhom].map(n => oNhomDau(n.ten, n.tong, d.tat_ca, html`data-nhom="${n.khoa}" title="${n.status.join(', ')}" aria-pressed="${String(n.khoa === nhom && !((S.kho || S.loc === DE_SO[0]) && !nhom))}"`))
          .concat(d.kho || S.kho ? oNhomDau('Khách cũ chưa chăm', d.kho, 0, html`data-kho title="Khách từ phần mềm cũ, chưa có lịch. Giao khách, thêm việc hoặc ghi kết quả là đem ra chăm" aria-pressed="${String(!!S.kho)}"`) : [])
          .concat(d.de_so || S.loc === DE_SO[0] ? oNhomDau(DE_SO[1], d.de_so, 0, html`data-de-so title="Có số điện thoại ở POS Cake nhưng chưa lên món lần nào, gồm cả khách cũ. Lọc ra để gọi hoặc giao" aria-pressed="${String(S.loc === DE_SO[0])}"`) : []));
        const ds = dangLoc(), so = $('[data-so-loc]', el), chip = $('[data-chip]', el);
        so.hidden = !ds.length; so.textContent = `(${ds.length})`;
        $('[data-loc]', el).setAttribute('aria-label', ds.length ? `Lọc, đang bật ${ds.length}` : 'Lọc');
        chip.hidden = !ds.length;
        ve(chip, ds.length ? html`${ds.map(k => html`<button type="button" data-go="${k}" aria-label="Bỏ lọc ${tenNut(k)}">${tenNut(k)}${icon('dong')}</button>`)}<button type="button" class="khach-xoa-loc" data-xoa-loc>Xóa lọc</button>` : '');
        $('[name=xep]', el).value = S.xep;
        const x = $('[data-xuat]', el);
        if (x) {
          const p = new URLSearchParams(Object.entries(loc()).filter(([, v]) => v));
          x.href = '/api/xuat/khach' + (p.size ? '?' + p : ''); x.title = `Xuất ${fmt.so(d.tong)} khách${S.q || S.nhom || dangLoc().length ? ' đang lọc' : ''}`;
        }
      };

      const cotXep = (k, ten, lop) => html`<th class="${lop}" aria-sort="${S.xep === k ? (k === 'viec' ? 'ascending' : 'descending') : 'none'}"><button type="button" data-xep-cot="${k}">${ten}<i aria-hidden="true">${S.xep === k ? (k === 'viec' ? '▲' : '▼') : ''}</i></button></th>`;
      const trongBang = () => S.q || S.nhom || dangLoc().length
        ? trong('Không có khách nào khớp', S.q ? 'Thử gõ ít chữ hơn hoặc bỏ bớt bộ lọc.' : '', html`<button type="button" class="nut" data-xem-het>Xem tất cả khách</button>`)
        : trong(het ? 'Chưa có khách nào' : 'Bạn chưa có khách nào', App.co('ghi') ? 'Bấm Thêm khách ở góc trên để bắt đầu.' : '', nhap ? html`<button type="button" class="nut" data-nhap>Nhập từ Excel</button>` : '');
      const veBang = () => {
        const max = Math.max(1, ...d.ds.map(c => c.gia_tri || 0));
        ve(bang, d.ds.length ? html`<div class="bang the khach-bang"><table>
          <thead><tr>${giao ? html`<th class="khach-o-chon"><label><input type="checkbox" data-chon-het aria-label="Chọn cả trang này"></label></th>` : ''}
            <th class="khach-o-ten">Khách</th><th class="khach-o-nguon">Nguồn</th><th class="khach-o-tt">Trạng thái</th>${hoSo.oNhom() ? html`<th class="khach-o-nhom">${App.meta.du_an.nhom_khach.ten || hoSo.oNhom().ten}</th>` : ''}${cotXep('viec', 'Việc tiếp theo', 'khach-o-viec')}
            ${het ? html`<th class="khach-o-nv">Phụ trách</th>` : ''}${cotXep('gia_tri', 'Giá trị mua', 'khach-o-tien')}</tr></thead>
          <tbody>${d.ds.map(c => dong(c, het, giao, max))}</tbody></table></div>` : html`<div class="khoi">${trongBang()}</div>`);
        ve($('[data-cho-pt]', el), d.ds.length ? phanTrang({ tong: d.tong, trang: S.trang, moi: S.moi }) : '');
        capNhat();
      };

      /* them: phần thay đổi; day = thêm một bước vào lịch sử để bấm Lùi được */
      const doi = async (them, day = true) => {
        Object.assign(S, 'trang' in them ? {} : { trang: 1 }, them);
        giuChon();
        const n = ++luot;
        bang.setAttribute('aria-busy', 'true');
        let kq, loi;
        try { kq = await nap(); } catch (e) { loi = e; }
        if (n !== luot || !el.isConnected) return;
        const p = new URLSearchParams(Object.entries({ ...loc(), kho: S.kho, ...ky.q(S.ky, S.tu, S.den), xep: S.xep, trang: S.trang > 1 ? S.trang : '' }).filter(([, v]) => v));
        const h = '#khach' + (p.size ? '?' + p : '');
        if (h !== location.hash) history[day ? 'pushState' : 'replaceState'](null, '', h);
        bang.removeAttribute('aria-busy');
        if (loi) return ve(bang, html`<div class="khoi">${trong('Chưa tải được danh sách', loi.message, html`<button type="button" class="nut" data-thu-lai>Thử lại</button>`)}</div>`);
        d = kq; veDau(); veBang();
      };

      /* ---------- Chọn nhiều ---------- */
      const thanh = $('.khach-thanh', el);
      let truoc = -1;
      const oChon = () => $$('[data-chon]', bang);
      const capNhat = () => {
        if (!giao) return;
        const ds = oChon(), hetO = $('[data-chon-het]', bang); let n = 0;
        for (const i of ds) { i.checked = daChon.has(+i.dataset.chon); n += i.checked; i.closest('tr').classList.toggle('khach-duoc-chon', i.checked); }
        if (hetO) { hetO.checked = n > 0 && n === ds.length; hetO.indeterminate = n > 0 && n < ds.length; }
        thanh.hidden = !daChon.size && !tat;
        el.classList.toggle('khach-dang-chon', tat);
        $('[data-so-chon]', thanh).textContent = daChon.size ? `Đã chọn ${fmt.so(daChon.size)}` : 'Chạm để chọn khách';
        $('[data-giao]', thanh).disabled = !daChon.size;
        $('[data-bo-chon]', thanh).textContent = tat ? 'Hủy' : 'Bỏ chọn';
        const them = $('[data-chon-loc]', thanh), ca = Math.min(d.tong, 2000);
        them.hidden = !ds.length || n < ds.length || daChon.size >= ca;
        them.textContent = `Chọn cả ${fmt.so(ca)}`;
      };
      const dat = (i, co) => daChon[co ? 'add' : 'delete'](+i.dataset.chon);
      const thoiChon = () => { daChon.clear(); truoc = -1; tat = false; capNhat(); };

      const hopGiao = () => {
        const n = daChon.size, nv = duocGiao();
        App.modal({
          tieuDe: `Giao ${fmt.so(n)} khách`, rong: 'nho', nut: 'Giao khách',
          than: html`<div class="khach-chia" role="group" aria-label="Người nhận khách">${nv.map(u => html`<label class="the-chon"><input type="checkbox" name="nguoi" value="${u.id}" data-ds>${ddNV(u.id)}<span class="cat">${tenNV(u.id)}</span></label>`)}</div><p class="mo khach-chia-y" data-y aria-live="polite"></p>`,
          mo: dlg => {
            const tinh = () => {
              const k = $$('[name=nguoi]:checked', dlg).length;
              $('[data-y]', dlg).textContent = k > 1 ? `Chia cho ${k} người, ai đang ít khách hơn thì nhận nhiều hơn` : k ? 'Người này nhận hết' : 'Chọn một hoặc nhiều người';
              $('footer .chinh', dlg).disabled = !k;
            };
            on(dlg, 'change', '[name=nguoi]', tinh); tinh();
          },
          luu: async f => {
            const ai = f.nguoi.map(Number);
            if (!ai.length) throw new Error('Chọn người nhận khách');
            const kq = await api.post('/api/khach/giao', { ids: [...daChon], ...(ai.length > 1 ? { chia_deu: ai } : { owner_id: ai[0] }) });
            thoiChon();
            App.toast(`Đã giao ${fmt.so(kq.so)} khách cho ${ai.length > 1 ? ai.length + ' người' : App.tenNV(ai[0])}`);
            doi({ trang: S.trang }, false); App.demViec();
          },
        });
      };

      /* ---------- Hộp lọc ---------- */
      const hopLoc = () => {
        const nv = [...App.meta.users.filter(u => !u.ql && (!u.active || u.sale) || String(u.id) === S.owner).map(u => [u.id, tenNV(u.id)]), ...(App.meta.users.some(u => u.ql) ? [['ql', 'Quản lý']] : [])];
        const dlg = App.modal({
          tieuDe: 'Lọc khách', rong: 'nho khach-hop-loc', nut: 'Xem khách',
          than: html`<div class="luoi mot">
            <div class="o" role="radiogroup" aria-label="Việc tiếp theo"><span>Việc tiếp theo</span><div class="cac-chon">${[['', 'Tất cả'], ...viec(), ...VIEC_O.filter(v => v[0] === S.loc)].map(([k, t]) => html`<label class="the-chon"><input type="radio" name="loc" class="an-chu" value="${k}" ${S.loc === k ? 'checked' : ''}>${t}</label>`)}</div></div>
            ${o('Trạng thái', html`<select name="status"><option value="">Tất cả trạng thái</option>${d.nhom.map(n => html`<optgroup label="${n.ten} (${fmt.so(n.tong)})">${n.status.map(s => html`<option value="${s}" ${s === S.status ? 'selected' : ''}>${s} (${fmt.so(d.tt[s])})</option>`)}</optgroup>`)}</select>`)}
            ${oRieng().map(t => { const k = 'o_' + t.khoa, v = S[k]; return o(t.ten, t.kieu === 'co' ? chon(k, [['1', 'Có'], ['0', 'Không']], v, { rong: 'Tất cả' }) : t.lua_chon ? chon(k, kem(hoSo.luaChon(t), v), v, { rong: 'Tất cả' }) : t.kieu === 'ngay' ? oNgay(k, v) : html`<input name="${k}" value="${v}" maxlength="100" autocomplete="off" ${t.kieu === 'so' ? 'type="number"' : ''}>`); })}
            ${het ? o('Người phụ trách', chon('owner', [['0', 'Chưa giao cho ai'], ...nv], S.owner, { rong: 'Tất cả nhân viên' })) : ''}
            ${o('Nguồn', chon('source', kem(App.meta.nguon, S.source), S.source, { rong: 'Tất cả nguồn' }))}
            <div class="o"><span>Ngày thêm khách</span>${thanhKy(S.ky || 'het', ...(S.ky ? Object.values(khoang()) : ['', '']), { het: true })}</div>
            <div class="khach-xep-dd">${o('Xếp theo', chon('xep', XEP, S.xep))}</div></div>`,
          luu: async f => {
            const n = $('.thanh-ky', dlg).dataset; Object.assign(f, ky.q(n.k === 'het' ? '' : n.k, n.tu, n.den));
            doi({ ...f, nhom: f.status ? '' : S.nhom });
          },
        });
        ganKy(dlg, r => datKy(dlg, r.ky, r.tu, r.den));
        dlg.thuDong = async () => dlg.dong(); // bộ lọc chưa áp dụng thì đóng luôn, không hỏi lại
        const huy = $('footer [data-dong]', dlg);
        delete huy.dataset.dong; huy.textContent = 'Xóa lọc'; huy.disabled = !dangLoc().length;
        huy.addEventListener('click', () => { dlg.dong(); xoaLoc(); });
      };
      const xoaLoc = () => doi(Object.fromEntries(O_LOC.map(k => [k, ''])));

      /* ---------- Sự kiện ---------- */
      const boDeSo = () => S.loc === DE_SO[0] ? { loc: '' } : {};
      const timNgay = () => { const v = oQ.value.trim(); if (v !== S.q) doi({ q: v }, false); };
      oQ.addEventListener('input', tre(timNgay, 300));
      oQ.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); timNgay(); if (matchMedia('(max-width: 860px)').matches) oQ.blur(); } });
      on(el, 'click', '[data-kho]', () => doi({ kho: S.kho ? '' : '1', nhom: '', status: '', ...boDeSo() }));
      on(el, 'click', '[data-de-so]', () => doi({ loc: S.loc === DE_SO[0] ? '' : DE_SO[0], kho: '', nhom: '', status: '' }));
      on(el, 'click', '[data-nhom]', b => doi({ nhom: b.dataset.nhom, status: '', ...(b.dataset.nhom ? {} : { kho: '', ...boDeSo() }) }).then(() => $(`[data-nhom="${S.nhom}"]`, el)?.focus({ preventScroll: true })));
      on(el, 'click', '[data-loc]', hopLoc);
      on(el, 'click', '[data-go]', b => doi({ [b.dataset.go]: '' }));
      on(el, 'click', '[data-xoa-loc]', xoaLoc);
      on(el, 'click', '[data-xem-het]', () => { oQ.value = ''; doi({ q: '', nhom: '', ...Object.fromEntries(O_LOC.map(k => [k, ''])) }); });
      on(el, 'click', '[data-thu-lai]', () => doi({ trang: S.trang }, false));
      on(el, 'change', '[name=xep]', s => doi({ xep: s.value }));
      on(el, 'click', '[data-xep-cot]', b => { const k = b.dataset.xepCot; doi({ xep: S.xep === k ? '' : k }).then(() => $(`[data-xep-cot=${k}]`, el)?.focus({ preventScroll: true })); });
      on(el, 'change', '.phan-trang [name=moi]', s => doi({ moi: +s.value }));
      on(el, 'click', '.phan-trang [data-trang]', b => doi({ trang: +b.dataset.trang }).then(() => { scrollTo(0, 0); $('tbody tr', bang)?.focus({ preventScroll: true }); }));
      on(el, 'click', '[data-nhap]', () => App.nhapKhach());
      on(el, 'click', '[data-khach-moi]', () => App.suaKhach());
      on(el, 'click', '[data-them]', b => App.menu(b, [
        giao && d.ds.length && { ten: 'Chọn để giao khách', icon: 'xong', lam: () => { tat = true; capNhat(); } },
        nhap && { ten: 'Nhập từ Excel', icon: 'len', lam: () => App.nhapKhach() },
        xuat && { ten: 'Xuất Excel', icon: 'tai', lam: () => $('[data-xuat]', el).click() }]));

      /* Mở hồ sơ; ở chế độ chọn trên điện thoại thì chạm là chọn */
      on(el, 'click', 'tbody tr[data-id]', (tr, e) => {
        if (e.target.closest('.khach-o-chon')) return;
        if (tat) { const i = $('[data-chon]', tr); dat(i, !i.checked); return capNhat(); }
        if (String(getSelection())) return; // đang bôi đen để chép số
        App.moKhach(+tr.dataset.id);
      });
      on(el, 'keydown', 'tbody tr[data-id]', (tr, e) => {
        if (e.target !== tr) return;
        if (e.key === 'Enter') { e.preventDefault(); App.moKhach(+tr.dataset.id); }
        const ke = e.key === 'ArrowDown' ? tr.nextElementSibling : e.key === 'ArrowUp' ? tr.previousElementSibling : null;
        if (ke) { e.preventDefault(); ke.focus(); ke.scrollIntoView({ block: 'nearest' }); }
      });
      if (giao) {
        on(el, 'click', '[data-chon]', (i, e) => {
          const ds = oChon(), nay = ds.indexOf(i), co = i.checked;
          if (e.shiftKey && truoc >= 0) ds.slice(Math.min(truoc, nay), Math.max(truoc, nay) + 1).forEach(x => dat(x, co)); else dat(i, co);
          truoc = nay; capNhat();
        });
        on(el, 'click', '[data-chon-het]', h => { const co = h.checked; oChon().forEach(i => dat(i, co)); capNhat(); });
        on(el, 'click', '[data-chon-loc]', b => App.lam(b, async () => { const n = luot, kq = await api.get('/api/khach', { ...loc(), xep: S.xep, chi_id: 1 }); if (n === luot) { daChon = new Set(kq.ids); capNhat(); } }));
        on(el, 'click', '[data-bo-chon]', thoiChon);
        on(el, 'click', '[data-giao]', hopGiao);
      }

      d = await nap();
      veDau(); veBang();
      if (q0.mo) { history.replaceState(null, '', '#khach'); App.moKhach(q0.mo); } // liên kết mở thẳng một khách
    },
  });
})();
