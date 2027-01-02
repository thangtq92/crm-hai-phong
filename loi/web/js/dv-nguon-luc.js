'use strict';
/* Nguồn lực: khung kỹ năng dự án cần, mức của từng người hai bên, đơn vị thuê ngoài. Chỉ người có quyền nguon-luc; điểm không nối vào lương, không sang cổng đối tác */
(() => {
  const MUC = ['Chưa biết', 'Biết', 'Tự làm được', 'Làm tốt', 'Dạy được người khác'], HUONG = { tu_lam: 'Tự kèm trong lúc làm', dao_tao: 'Đào tạo', tuyen: 'Tuyển thêm', thue: 'Thuê ngoài' }, CHAN = { gio: 'Không đủ giờ', quyen: 'Thiếu quyền, tài khoản', cong_cu: 'Thiếu công cụ', brief: 'Đề bài không rõ' };
  const TT = { trong: ['Không ai đạt', 'do'], mot: ['Chỉ một người', 'cam'], chua: ['Chưa đánh giá', 'xam'], thue: ['Nhờ bên ngoài', 'tim'], du: ['Đủ người', 'la'] };
  const TAB = () => ({ da: 'Cả dự án', dt: `Đội ${Dv.khach()}`, u: 'Đội mình', ag: 'Đơn vị thuê ngoài' });
  /* Ô mức: 2/3 = đang ở mức 2, cần mức 3 */
  const mau = (muc, can) => muc == null ? 'rong' : muc >= can ? 'la' : can - muc > 1 ? 'do' : 'cam';
  const o1 = (muc, can, them = '') => html`<span class="nl-m ${mau(muc, can)}" title="${muc == null ? 'Chưa chấm' : `${MUC[muc]}, cần mức ${can}`}">${muc == null ? 'Chưa' : html`<b>${muc}</b>/${can}`}${them}</span>`;
  const dd = (loai, id, ten) => loai === 'u' ? ddNV(id) : chuDau(ten, 'be');
  const chip = (ten, m) => html`<span class="mk-tt ${m}">${ten}</span>`;

  App.page('nguon-luc', {
    ten: 'Nguồn lực', icon: 'khach',
    async render(el, q) {
      const tab = TAB()[q.tab] ? q.tab : 'da';
      ve(el, html`<div class="dau"><h1>Nguồn lực</h1><div class="nhom-nut" data-nut></div></div><div class="tab gach" role="group" aria-label="Phần">${Object.entries(TAB()).map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-noi></div>`);
      on(el, 'click', '[data-phan]', b => App.diToi('nguon-luc', { tab: b.dataset.phan }));
      on(el, 'click', '[data-khung]', () => suaKhung());
      on(el, 'click', '[data-nguoi]', b => moNguoi(b.dataset.nguoi));
      $('.tab [aria-pressed=true]', el)?.scrollIntoView({ inline: 'center', block: 'nearest' });
      await (tab === 'da' ? veDa : tab === 'ag' ? veAg : veBen)(el, $('[data-noi]', el), q, tab);
    },
  });
  const nutKhung = (el, sua) => ve($('[data-nut]', el), sua ? html`<button type="button" class="nut" data-khung>${icon('sua')}Khung kỹ năng</button>` : '');
  const chuaKhung = sua => trong('Chưa có khung kỹ năng', 'Chọn những việc dự án cần làm được, rồi mới chấm từng người theo khung đó.', sua ? html`<button type="button" class="nut chinh" data-khung>Lấy khung mẫu</button>` : '');

  /* ---------- Cả dự án ---------- */
  const veDa = async (el, noi, q) => {
    const d = await api.get('/api/dv/nl'); let loc = TT[q.tt] ? q.tt : '';
    nutKhung(el, d.sua && d.ds.length);
    if (!d.ds.length) return ve(noi, chuaKhung(d.sua));
    const ben = (b, can) => b.so ? html`<span class="nl-ben">${o1(b.cao, can)}<small>${b.lam ? `${b.lam} người làm được` : 'chưa ai làm được'}</small></span>` : html`<span class="mo">Chưa chấm</span>`;
    const ve1 = () => {
      const ds = d.ds.filter(k => !loc || k.tt === loc), O1 = (k, i, phu) => ({ khoa: k, ten: TT[k][0], so: d.so[k], icon: i, mau: d.so[k] ? { do: 'do', cam: 'vang', xam: 'xam', tim: 'tim', la: 'la' }[TT[k][1]] : 'xam', phu });
      veEm(noi, html`${Tam.nhom({ thuoc: 'data-loc-tt', dang: loc, nhan: 'Tình trạng kỹ năng', ds: [{ khoa: '', ten: 'Dự án cần', so: d.so.tat_ca, icon: 'viec', mau: 'xanh', phu: 'kỹ năng' }, O1('trong', 'canh', 'phải xử lý trước'), O1('mot', 'nguoi', 'nghỉ là dừng'), O1('chua', 'dong_ho', 'chưa ai chấm'), O1('thue', 'hai_ben', 'mình chưa có'), O1('du', 'xong', 'từ hai người')] })}${d.so.chua === d.so.tat_ca ? html`<p class="mo nl-chu">Đã có khung. Bước tiếp: mở tab của từng đội, bấm vào một người để chấm.</p>` : ''}
        <div class="bang the">${ds.length ? html`<table class="dv-bang nl-tong"><thead><tr><th>Kỹ năng</th><th>Tình trạng</th><th>Đội ${Dv.khach()}</th><th>Đội mình</th><th>Đang thuê</th><th>Hướng đã chọn</th></tr></thead><tbody>${ds.map(k => html`<tr data-kn="${k.ten}"><td class="dau-the"><button type="button" class="dv-ten">${k.ten}</button><small class="mo">${k.mang}, cần mức ${k.can}</small></td><td class="goc-the">${chip(...TT[k.tt])}</td><td data-nhan="Đội ${Dv.khach()}">${ben(k.dt, k.can)}</td><td data-nhan="Đội mình">${ben(k.u, k.can)}</td>
          <td data-nhan="Đang thuê" class="${k.thue.length ? 'nl-ca' : 'nl-an'}">${k.thue.length ? k.thue.join(', ') : html`<span class="mo">Không</span>`}</td><td data-nhan="Hướng đã chọn" class="${k.thieu ? 'nl-ca' : 'nl-an'}">${Object.keys(k.huong).length ? Object.entries(k.huong).map(([h, n], i) => `${i ? ', ' : ''}${i ? HUONG[h].toLowerCase() : HUONG[h]} (${n} người)`) : k.thieu ? html`<span class="dv-chua">Chưa chọn</span>` : html`<span class="mo">${k.dt.so || k.u.so ? 'Không cần' : 'Chưa có'}</span>`}</td></tr>`)}</tbody></table>` : trong('Không có kỹ năng nào ở nhóm này')}</div>`);
    };
    ve1();
    on(el, 'click', '[data-loc-tt]', b => { loc = b.dataset.locTt; ve1(); });
    on(el, 'click', '[data-kn]', r => moKyNang(r.dataset.kn));
  };
  const moKyNang = ten => Mk.ngan('/api/dv/nl/ky-nang', ten, k => html`<div class="dv-viec nl-dau">${chip(...TT[k.tt])}<span class="mo">${k.mang}, cần mức ${k.can} (${MUC[k.can].toLowerCase()})</span></div>
    ${k.nguoi.length ? html`<ul class="nl-ds">${k.nguoi.map(n => html`<li data-nguoi="${n.loai}-${n.ai}">${dd(n.loai, n.ai, n.ten)}<div><b>${n.ten}</b><small class="mo">${[n.loai === 'u' ? 'Đội mình' : `Đội ${Dv.khach()}`, n.huong && HUONG[n.huong], n.chan && CHAN[n.chan]].filter(Boolean).join(', ')}</small></div>${o1(n.muc, n.can)}</li>`)}</ul>` : html`<p class="mo">Chưa chấm ai ở kỹ năng này. Mở tab của từng đội để chấm.</p>`}
    ${k.don_vi.length ? html`<h3>Đơn vị đang thuê ở mảng ${k.mang}</h3><ul class="nl-ds">${k.don_vi.map(a => html`<li data-ag="${a.id}"><i class="o-icon tim">${icon('hai_ben')}</i><div><b>${a.ten}</b></div>${icon('phai')}</li>`)}</ul>` : ''}`,
  d => { on(d, 'click', '[data-nguoi]', b => { d.dong(); moNguoi(b.dataset.nguoi); }); on(d, 'click', '[data-ag]', b => { d.dong(); moAg(+b.dataset.ag); }); });

  /* ---------- Bảng kỹ năng x người của một bên. Máy tính là bảng, điện thoại là danh sách người ---------- */
  const veBen = async (el, noi, q, loai) => {
    const L = { loai, q: '', trang: 1, moi_trang: 8 };
    ve(noi, html`<div class="nl-dem" data-dem></div><div data-ds></div>`);
    const tai = async () => {
      const d = await App.nap($('[data-ds]', noi), () => api.get('/api/dv/nl/bang', L)), s = d.so, K = d.khung;
      nutKhung(el, d.sua && K.length);
      if (!K.length) return ve(noi, chuaKhung(d.sua));
      if (!d.tong) return ve(noi, loai === 'dt' ? trong(`Chưa có ai phía ${Dv.khach()}`, 'Thêm người ở màn Phối hợp hai bên, rồi quay lại chấm.', App.duocVao('phoi-hop') ? html`<a class="nut chinh" href="#phoi-hop">Mở Phối hợp</a>` : '') : trong('Chưa có ai trong đội'));
      const dem1 = (n, chu, m) => n ? html`<span class="${m}"><b class="so">${n}</b> ${chu}</span>` : '';
      ve($('[data-dem]', noi), html`<span><b class="so">${s.da}/${d.tong}</b> người đã chấm</span>${dem1(s.thieu, 'chỗ dưới mức cần', 'do')}${dem1(s.huong, 'chưa chọn hướng', 'cam')}${dem1(s.xn, `chưa ai phía ${Dv.khach()} xác nhận`, 'cam')}${dem1(s.cu, 'quá 180 ngày', 'cam')}`);
      const cua = n => d.o[n.id] || {}, phu = n => n.chuc || n.vai || `${n.viec} việc đang giữ`;
      veEm($('[data-ds]', noi), html`<div class="bang nl-khung">${phanTrang(d)}<table class="nl-mt"><thead><tr><th>Kỹ năng</th><th>Cần</th>${d.ds.map(n => html`<th><button type="button" data-nguoi="${loai}-${n.id}" title="Mở đánh giá của ${n.ten}">${dd(loai, n.id, n.ten)}<b>${n.ten}</b><small>${phu(n)}</small></button></th>`)}</tr></thead>
        <tbody>${K.map(k => html`<tr><th scope="row">${k.ten}<small>${k.mang}</small></th><td class="so">${k.can}</td>${d.ds.map(n => { const v = cua(n)[k.ten]; return html`<td><button type="button" data-nguoi="${loai}-${n.id}" aria-label="${n.ten}, ${k.ten}: ${v ? `mức ${v.muc}, cần ${v.can}` : 'chưa chấm'}">${v ? o1(v.muc, v.can, v.muc < v.can && !v.huong ? html`<i title="Chưa chọn hướng xử lý"></i>` : '') : html`<span class="nl-m rong">·</span>`}</button></td>`; })}</tr>`)}</tbody></table></div>
        <ul class="nl-ds nl-ng">${d.ds.map(n => { const v = cua(n), thieu = K.filter(k => v[k.ten]?.muc < v[k.ten]?.can); return html`<li data-nguoi="${loai}-${n.id}">${dd(loai, n.id, n.ten)}<div><b>${n.ten}</b><small class="mo">${phu(n)}, đã chấm ${n.da}/${K.length}</small>${thieu.length ? html`<p>${thieu.map(k => html`<span class="nl-m ${mau(v[k.ten].muc, v[k.ten].can)}">${k.ten} <b>${v[k.ten].muc}</b>/${v[k.ten].can}</span>`)}</p>` : ''}</div>${icon('phai')}</li>`; })}</ul>
        <p class="mo nl-chu">Ô 2/3 là đang mức 2, cần mức 3. ${MUC.map((m, i) => `${i} ${m.toLowerCase()}`).join(', ')}. Điểm để chia việc và đào tạo, không nối vào lương.</p>`);
    };
    on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
    on(el, 'change', '.phan-trang [name=moi]', s => { L.moi_trang = +s.value; L.trang = 1; tai(); });
    await tai();
  };

  /* ---------- Một người ---------- */
  const veNguoi = r => {
    const co = r.ds.filter(k => k.muc != null), thieu = co.filter(k => k.muc < k.can), dat = co.filter(k => k.muc >= k.can), chua = r.ds.length - co.length;
    const nhan = k => html`${k.huong ? html`<em class="mk-co">${HUONG[k.huong]}</em>` : k.muc < k.can ? html`<em class="mk-co cam">Chưa chọn hướng</em>` : ''}${k.chan ? html`<em class="mk-co cam">Vướng: ${CHAN[k.chan].toLowerCase()}</em>` : ''}${k.cu ? html`<em class="mk-co cam">Quá 180 ngày</em>` : ''}${k.tu ? html`<em class="mk-co">Tự chấm</em>` : ''}${k.muc < k.can && r.loai === 'dt' ? k.xn ? html`<em class="mk-co">${k.xn} xác nhận</em>` : html`<em class="mk-co cam">Chưa ai phía ${Dv.khach()} xác nhận</em>` : ''}`;
    const dong = k => html`<li>${o1(k.muc, k.can)}<div><b>${k.ky_nang}</b><span class="dv-dau">${nhan(k)}</span>${k.bang ? html`<small class="xuong">${k.bang}</small>` : k.muc >= 3 ? html`<small class="dv-tra">Chưa ghi bằng chứng</small>` : ''}</div><small class="mo">${fmt.ngay(k.ngay).slice(0, 5)}</small></li>`;
    return html`<div class="dv-viec nl-dau">${r.sua ? html`<button type="button" class="nut chinh" data-cham>${icon('sua')}${co.length ? 'Chấm lại' : 'Chấm năng lực'}</button>` : ''}<span class="mo">${[r.chuc || r.vai, `đang giữ ${r.viec} việc`].filter(Boolean).join(', ')}</span></div>
      ${thieu.length ? html`<h3>Dưới mức cần (${thieu.length})</h3><ul class="nl-ds nl-kn">${thieu.map(dong)}</ul>` : ''}${dat.length ? html`<h3>Đạt (${dat.length})</h3><ul class="nl-ds nl-kn">${dat.map(dong)}</ul>` : ''}
      ${chua ? html`<p class="mo">${co.length ? `Còn ${chua} kỹ năng chưa chấm. Kỹ năng người này không cần làm thì cứ để trống.` : 'Chưa chấm lần nào. Chỉ chấm những kỹ năng vị trí này cần, ghi việc thật làm bằng chứng.'}</p>` : ''}
      ${r.lich_su.length ? html`<details class="nl-ls"><summary>Lịch sử chấm (${r.lich_su.length})</summary><ul class="dv-ls">${r.lich_su.map(b => html`<li>${b.user_id ? ddNV(b.user_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<div><p><b>${b.viec}</b><small class="mo">${fmt.gio(b.luc)}</small></p>${b.nd ? html`<p class="xuong">${b.nd}</p>` : ''}</div></li>`)}</ul></details>` : ''}`;
  };
  const moNguoi = id => Mk.ngan('/api/dv/nl/mot', id, veNguoi, (d, r, lai) => on(d, 'click', '[data-cham]', () => cham(r(), lai)));

  /* Mỗi kỹ năng một dòng: bấm mức. Dưới mức cần thì mở ra ô bằng chứng, hướng xử lý */
  const cham = (r, lai) => {
    const co = r.ds.some(k => k.muc != null), chonCan = (i, v) => chon('can', [1, 2, 3, 4].map(n => [n, `Cần ${n}`]), v, { nhan: 'Mức cần' });
    App.modal({ tieuDe: `Chấm: ${r.ten}`, nut: 'Lưu', than: html`<div class="nl-dau-cham">${o('Ngày chấm', oNgay('ngay', new Date().toLocaleDateString('sv')))}${r.loai === 'dt' ? o(`Người phía ${Dv.khach()} cùng xác nhận`, html`<input name="xn" maxlength="80" autocomplete="off" value="">`, { goi: 'Điểm chỉ do mình chấm thì dễ lệch' }) : ''}</div>
      <p class="mo nl-chu">${MUC.map((m, i) => `${i} ${m.toLowerCase()}`).join(', ')}. Không cần kỹ năng nào thì để trống.</p>
      <div class="nl-cham">${r.ds.map((k, i) => html`<section data-i="${i}"><div class="nl-cham-dau"><b>${k.ky_nang}</b>${chonCan(i, k.can || k.can_da)}</div><div class="nl-chon" role="group" aria-label="Mức của ${k.ky_nang}">${MUC.map((m, n) => html`<button type="button" data-muc="${n}" aria-pressed="${String(k.muc === n)}" title="${m}">${n}</button>`)}</div>
        <div class="nl-them" hidden><textarea name="bang" rows="2" maxlength="1000" placeholder="Bằng chứng: việc nào, bài nào, ngày nào" aria-label="Bằng chứng">${k.bang || ''}</textarea><div data-duoi>${chon('huong', Object.entries(HUONG), k.huong || '', { rong: 'Hướng xử lý', nhan: 'Hướng xử lý' })}${chon('chan', Object.entries(CHAN), k.chan || '', { rong: 'Chưa biết làm', nhan: 'Vướng ở đâu' })}</div></div></section>`)}</div>${co ? html`<label class="kiem"><input type="checkbox" name="het"><span>Đã xem lại cả những mục không đổi, ghi ngày mới cho hết</span></label>` : ''}`,
      mo: d => {
        const xem = s => { const b = $('[data-muc][aria-pressed=true]', s), m = b && +b.dataset.muc, thieu = b && m < +$('[name=can]', s).value; $('.nl-them', s).hidden = !b; $('[data-duoi]', s).hidden = !thieu; s.className = b ? thieu ? 'thieu' : 'dat' : ''; };
        $$('.nl-cham section', d).forEach(xem);
        on(d, 'click', '[data-muc]', b => { const s = b.closest('section'), bat = b.getAttribute('aria-pressed') === 'true'; $$('[data-muc]', s).forEach(x => x.setAttribute('aria-pressed', String(!bat && x === b))); xem(s); d.dispatchEvent(new Event('doi-anh')); });
        if (co) on(d, 'change', '[name=xn]', i => { $('[name=het]', d).checked = !!i.value.trim(); }); /* người khách xác nhận là xác nhận cả bảng */
        on(d, 'change', '.nl-cham [name=can]', x => xem(x.closest('section')));
      },
      luu: async (f, d) => {
        const ds = $$('.nl-cham section', d).map(s => { const k = r.ds[+s.dataset.i], b = $('[data-muc][aria-pressed=true]', s), l = n => $(`[name=${n}]`, s).value; return { ky_nang: k.ky_nang, updated: k.updated, muc: b ? +b.dataset.muc : '', can: +l('can'), bang: l('bang').trim(), huong: l('huong'), chan: l('chan') }; }).filter(v => v.muc !== '' || v.updated);
        if (!ds.length) throw new Error('Chưa chấm kỹ năng nào');
        const { so } = await api.post('/api/dv/nl', { loai: r.loai, ai: r.ai, ngay: f.ngay, xn: f.xn || '', het: !!$('[name=het]', d)?.checked, ds }); App.toast(so ? `Đã lưu ${so} kỹ năng` : 'Không có gì thay đổi'); await lai();
      } });
  };

  /* ---------- Khung kỹ năng ---------- */
  const suaKhung = async () => {
    const d = await api.get('/api/dv/nl'), mang = m => [...new Set([...d.mang, m].filter(Boolean))].map(t => [t, t]);
    const hang = (k = {}) => html`<div class="nl-hang" data-cu="${k.can && d.ds.length ? k.ten : ''}"><input name="ten" maxlength="80" autocomplete="off" placeholder="Tên kỹ năng" aria-label="Tên kỹ năng" value="${k.ten || ''}">${chon('mang', mang(k.mang), k.mang || '', { rong: 'Mảng', nhan: 'Mảng' })}${chon('can', [1, 2, 3, 4].map(n => [n, `Cần ${n}`]), k.can || 3, { nhan: 'Mức cần' })}<button type="button" class="nut-icon" data-bot aria-label="Bỏ kỹ năng">${icon('xoa')}</button></div>`;
    App.modal({ tieuDe: d.ds.length ? 'Khung kỹ năng' : 'Lấy khung mẫu', nut: 'Lưu khung', than: html`<p class="mo nl-chu">Chỉ giữ việc dự án này thật sự cần. Đơn vị thuê ngoài được nối vào theo mảng.</p><div data-hang>${(d.ds.length ? d.ds : d.mau).map(hang)}</div><button type="button" class="nut" data-them-kn>${icon('them')}Thêm kỹ năng</button>`,
      mo: m => { on(m, 'click', '[data-them-kn]', () => { $('[data-hang]', m).insertAdjacentHTML('beforeend', String(hang())); $('[data-hang] > :last-child input', m).focus(); }); on(m, 'click', '[data-bot]', b => { b.closest('.nl-hang').remove(); }); },
      luu: async (f, m) => { await api.post('/api/dv/nl/khung', { luc: d.luc, ds: $$('.nl-hang', m).map(h => ({ ten: $('[name=ten]', h).value, mang: $('[name=mang]', h).value, can: +$('[name=can]', h).value, cu: h.dataset.cu })) }); App.toast('Đã lưu khung'); await App.lamMoi(); } });
  };

  /* ---------- Đơn vị thuê ngoài ---------- */
  const mauDiem = n => n == null ? 'rong' : n < 3 ? 'do' : n < 4 ? 'cam' : 'la', thangNgan = k => `T${+k.slice(5)}`;
  const cotDiem = ds => ds.length ? html`<span class="nl-xu" aria-label="Điểm ${ds.length} tháng gần nhất">${[...ds].reverse().map(x => html`<i class="${mauDiem(x.diem)}" style="height:${Math.round(x.diem * 20)}%" title="Tháng ${+x.ky.slice(5)}: ${fmt.so(x.diem)}/5"></i>`)}</span>` : '';
  const diem = a => a.diem.length ? html`<span class="nl-diem"><b class="so ${mauDiem(a.diem[0].diem)}">${a.diem[0].diem.toLocaleString('vi-VN')}</b>${cotDiem(a.diem)}</span>` : html`<span class="mo">Chưa chấm</span>`;
  const nhacAg = a => a.nhac.map(n => html`<em class="mk-co ${n.muc}">${n.chu}</em>`);
  const veAg = async (el, noi, q) => {
    const L = { q: '', loc: q.tt || '', trang: 1, moi_trang: soDong() }; let d;
    ve(noi, html`<div data-o></div><div class="loc dv-loc nl-loc"><input type="search" name="q" placeholder="Tìm tên, mảng" aria-label="Tìm" enterkeyhint="search"></div><div class="bang the" data-ds></div>`);
    const dat = o2 => { Object.assign(L, { trang: 1 }, o2); return tai(); };
    const tai = async () => {
      d = await App.nap($('[data-ds]', noi), () => api.get('/api/dv/ag', L)); const s = d.so;
      ve($('[data-nut]', el), d.sua ? html`<button type="button" class="nut chinh" data-them-ag>${icon('them')}Thêm đơn vị</button>` : '');
      $('.nl-loc', noi).hidden = s.tat_ca < 6;
      veEm($('[data-o]', noi), s.tat_ca ? Tam.nhom({ thuoc: 'data-loc-ag', dang: L.loc, nhan: 'Tình trạng đơn vị', ds: [{ khoa: 'thue', ten: 'Đang thuê', so: s.thue, icon: 'hai_ben', mau: 'xanh', phu: `${s.dung} đã dừng` }, { khoa: 'han', ten: 'Hết hạn, sắp hết', so: s.han, icon: 'dong_ho', mau: s.han ? 'do' : 'xam', phu: 'trong 60 ngày' }, { khoa: 'giu', ten: 'Giữ tài khoản', so: s.giu, icon: 'khoa', mau: s.giu ? 'vang' : 'xam', phu: 'cần nhận lại khi dừng' }, { khoa: 'trung', ten: 'Cùng mảng', so: s.trung, icon: 'chep', mau: s.trung ? 'vang' : 'xam', phu: 'dễ chồng việc' }, { khoa: 'cham', ten: 'Chưa chấm', so: s.cham, icon: 'viec', mau: s.cham ? 'troi' : 'xam', phu: `tháng ${+d.thang.slice(5)}` }] }) : '');
      veEm($('[data-ds]', noi), html`${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang nl-ag"><thead><tr><th>Đơn vị</th><th>Cần để ý</th><th>Hết hạn</th><th>Đang giữ</th><th>Điểm chung</th></tr></thead><tbody>${d.ds.map(a => html`<tr data-ag="${a.id}"><td class="dau-the"><button type="button" class="dv-ten">${a.ten}</button><small class="mo">${a.mang}, ${a.thue_boi === 'khach' ? `${Dv.khach()} thuê` : 'mình thuê'}${a.tt ? '' : ', đã dừng'}</small></td><td class="nl-ca"><span class="dv-dau">${a.nhac.length ? nhacAg(a) : html`<span class="mo">Không có</span>`}</span></td><td data-nhan="Hết hạn">${a.den ? fmt.ngay(a.den) : html`<span class="mo">Chưa có</span>`}</td><td data-nhan="Đang giữ" class="${a.giu_gi ? 'nl-giu' : 'nl-an'}">${a.giu_gi || html`<span class="mo">Không</span>`}</td><td data-nhan="Điểm chung" class="nl-goc">${diem(a)}</td></tr>`)}</tbody></table>`
        : L.q || L.loc ? trong('Không có đơn vị nào khớp') : trong('Chưa ghi đơn vị nào', 'Ghi agency, cộng tác viên đang làm cho dự án: làm mảng gì, tới bao giờ, đang giữ tài khoản nào.')}`);
    };
    on(el, 'click', '[data-loc-ag]', b => dat({ loc: L.loc === b.dataset.locAg ? '' : b.dataset.locAg }));
    on(el, 'input', '.loc [name=q]', tre(() => dat({ q: $('.loc [name=q]', el).value.trim() })));
    on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
    on(el, 'change', '.phan-trang [name=moi]', s => dat({ moi_trang: +s.value }));
    on(el, 'click', '[data-them-ag]', () => suaAg());
    on(el, 'click', '[data-ag]', r => moAg(+r.dataset.ag));
    await tai();
    if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#nguon-luc?tab=ag'); moAg(+q.mo); });
  };
  const veAg1 = a => {
    const moi = a.cham[0];
    return html`${a.nhac.length ? html`<div class="dv-viec">${nhacAg(a)}</div>` : ''}${a.sua ? html`<div class="dv-viec"><button type="button" class="nut chinh" data-cham>${icon('sua')}Chấm tháng</button><button type="button" class="nut" data-sua>Sửa</button><button type="button" class="nut-icon" data-bo aria-label="Bỏ đơn vị" title="Bỏ">${icon('xoa')}</button></div>` : ''}
      <dl class="dv-tin"><div><dt>Mảng</dt><dd>${a.mang}</dd></div><div><dt>Ai thuê</dt><dd>${a.thue_boi === 'khach' ? Dv.khach() : 'Mình thuê'}</dd></div><div><dt>Thời hạn</dt><dd>${a.tu || a.den ? `${a.tu ? fmt.ngay(a.tu) : 'Chưa ghi'} đến ${a.den ? fmt.ngay(a.den) : 'chưa ghi'}` : 'Chưa có'}</dd></div><div><dt>Mình theo dõi</dt><dd>${Mk.nguoi(a.lam_id, 'Chưa có')}</dd></div>${a.dau_moi ? html`<div><dt>Đầu mối của họ</dt><dd>${a.dau_moi}</dd></div>` : ''}<div><dt>Đang giữ</dt><dd>${a.giu_gi || 'Không'}</dd></div></dl>
      <h3>Phạm vi</h3><p class="xuong ${a.pham_vi ? '' : 'mo'}">${a.pham_vi || 'Chưa ghi. Hai bên dễ hiểu khác nhau về phần việc.'}</p>${a.kenh.length ? html`<h3>Kênh đang chạy</h3><p>${a.kenh.map(k => k.ten).join(', ')}</p>` : ''}${a.ghi_chu ? html`<h3>Ghi chú</h3><p class="xuong">${a.ghi_chu}</p>` : ''}${a.link ? html`<p><a class="nut dv-link" href="${a.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở hợp đồng, tài liệu</a></p>` : ''}
      <h3>Điểm theo tháng</h3>${moi ? html`<div class="nl-diem-luoi"><table><thead><tr><th>Tiêu chí</th>${a.cham.slice(0, 6).reverse().map(c => html`<th>${thangNgan(c.ky)}</th>`)}</tr></thead><tbody>${a.tieu_chi.map(t => html`<tr><th scope="row" title="${t.hoi}">${t.ten}<small>${t.nang}%</small></th>${a.cham.slice(0, 6).reverse().map(c => html`<td>${c[t.k] ? html`<span class="nl-m ${mauDiem(c[t.k])}"><b>${c[t.k]}</b></span>` : html`<span class="nl-m rong">·</span>`}</td>`)}</tr>`)}<tr class="tong"><th scope="row">Chung</th>${a.cham.slice(0, 6).reverse().map(c => html`<td class="so"><b>${c.diem.toLocaleString('vi-VN')}</b></td>`)}</tr></tbody></table></div>${moi.nx ? html`<p class="xuong"><b>Nhận xét tháng ${+moi.ky.slice(5)}:</b> ${moi.nx}</p>` : ''}${moi.co < moi.tong ? html`<p class="mo">Tháng gần nhất mới chấm ${moi.co}/${moi.tong} tiêu chí, điểm chung chỉ tính phần đã chấm.</p>` : ''}` : html`<p class="mo">Chưa chấm tháng nào. Chấm đều mỗi tháng thì mới thấy đang tốt lên hay xấu đi.</p>`}${Mk.lichSu(a.lich_su)}`;
  };
  const moAg = id => Mk.ngan('/api/dv/ag/mot', id, veAg1, (d, r, lai) => {
    if (r().sua) Mk.ganGhi(d, 'ag', id, lai); else $('[data-ghi-chu]', d)?.remove();
    on(d, 'click', '[data-sua]', () => suaAg(r(), lai));
    on(d, 'click', '[data-cham]', () => chamAg(r(), lai));
    on(d, 'click', '[data-bo]', () => Mk.boMuc(r().ten, '/api/dv/ag/bo', id, 'Đơn vị không còn hiện ở danh sách, kênh họ đang giữ về chưa ai giữ. Chỉ thôi hợp tác thì bấm Sửa, chọn Đã dừng, để còn lịch sử điểm.', async () => { d.dong(); await App.lamMoi(); }, r().updated));
  });
  const chamAg = (a, lai) => {
    const nay = new Date(), th = [...Array(6)].map((_, i) => { const x = new Date(nay.getFullYear(), nay.getMonth() - i, 1); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`; });
    App.modal({ tieuDe: `Chấm: ${a.ten}`, nut: 'Lưu', than: html`${o('Tháng', chon('ky', th.map(k => [k, `Tháng ${+k.slice(5)}/${k.slice(0, 4)}`]), a.thang))}<div class="nl-cham">${a.tieu_chi.map(t => html`<section data-k="${t.k}"><div class="nl-cham-dau"><b>${t.ten}</b><small class="mo">${t.nang}%</small></div><small class="mo">${t.hoi}</small><div class="nl-chon" role="group" aria-label="${t.ten}">${[1, 2, 3, 4, 5].map(n => html`<button type="button" data-muc="${n}" aria-pressed="false">${n}</button>`)}</div></section>`)}</div>${o('Nhận xét, việc cụ thể', html`<textarea name="nx" rows="3" maxlength="1000"></textarea>`, { goi: 'Bắt buộc khi có tiêu chí từ 2 điểm trở xuống' })}<p class="mo nl-chu">1 kém, 3 đạt, 5 rất tốt. Chưa đủ căn cứ thì để trống.</p>`,
      mo: d => {
        const nap = () => { const c = a.cham.find(x => x.ky === $('[name=ky]', d).value) || {}; $$('.nl-cham section', d).forEach(s => $$('[data-muc]', s).forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.muc === c[s.dataset.k])))); $('[name=nx]', d).value = c.nx || ''; };
        nap(); on(d, 'change', '[name=ky]', nap);
        on(d, 'click', '[data-muc]', b => { const bat = b.getAttribute('aria-pressed') === 'true'; $$('[data-muc]', b.closest('section')).forEach(x => x.setAttribute('aria-pressed', String(!bat && x === b))); d.dispatchEvent(new Event('doi-anh')); });
      },
      luu: async (f, d) => { const k = Object.fromEntries($$('.nl-cham section', d).map(s => [s.dataset.k, +($('[aria-pressed=true]', s)?.dataset.muc || 0) || ''])); await api.post('/api/dv/ag/cham', { id: a.id, ky: f.ky, nx: f.nx, luc: a.cham.find(x => x.ky === f.ky)?.luc || '', ...k }); App.toast('Đã lưu điểm'); await lai(); } });
  };
  const suaAg = async (a = null, sau = () => App.lamMoi()) => {
    const x = a || { thue_boi: 'khach', tt: 1 }, { mang } = await api.get('/api/dv/nl'), ma = Dv.maMoi();
    App.modal({ tieuDe: a ? 'Sửa đơn vị' : 'Thêm đơn vị', nut: 'Lưu', than: html`<div class="luoi">${o('Tên đơn vị', html`<input name="ten" maxlength="120" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}<div class="nl-doi ca">${o('Mảng', chon('mang', [...new Set([...mang, x.mang].filter(Boolean))].map(m => [m, m]), x.mang || '', { rong: 'Chọn mảng' }), { bat: true })}${o('Ai thuê', chon('thue_boi', [['khach', `${Dv.khach()} thuê`], ['hp', 'Mình thuê']], x.thue_boi))}${o('Bắt đầu', oNgay('tu', x.tu))}${o('Hết hạn', oNgay('den', x.den))}</div>
      ${o('Phạm vi việc', html`<textarea name="pham_vi" rows="2" maxlength="1000" placeholder="Làm gì, giao gì, bao lâu một lần">${x.pham_vi || ''}</textarea>`, { ca: true })}${o('Đang giữ tài khoản, dữ liệu gì', html`<input name="giu_gi" maxlength="500" autocomplete="off" value="${x.giu_gi || ''}">`, { ca: true, goi: 'Ghi tên tài khoản, không ghi mật khẩu. Không giữ gì thì để trống' })}
      <div class="nl-doi ca">${o('Đầu mối của họ', html`<input name="dau_moi" maxlength="120" autocomplete="off" value="${x.dau_moi || ''}">`)}${o('Mình theo dõi', chon('lam_id', Mk.dsNguoi(x.lam_id), x.lam_id || '', { rong: 'Chưa có' }))}</div>${o('Link hợp đồng, tài liệu', html`<input name="link" type="url" maxlength="500" value="${x.link || ''}" placeholder="https://">`, { ca: true })}${a ? o('Trạng thái', chon('tt', [[1, 'Đang thuê'], [0, 'Đã dừng']], x.tt), { ca: true }) : ''}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="1000">${x.ghi_chu || ''}</textarea>`, { ca: true })}</div>`,
      luu: async f => { await api.post('/api/dv/ag', { ...f, ...(a ? { id: a.id, updated: a.updated } : { ma_gui: ma }) }); App.toast('Đã lưu'); await sau(); } });
  };
})();
