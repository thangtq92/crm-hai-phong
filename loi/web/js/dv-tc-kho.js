'use strict';
/* Trợ lý chuyên môn, tab Kho bối cảnh: các tệp chữ gửi kèm lệnh cho AI. Tệp nội bộ mặc định không gửi, quản lý mở riêng từng tệp. Nhập gói skill và bối cảnh cũng ở đây.
   Tc.banCu(ds, ban) danh sách phiên bản, dùng chung với tab Bộ skill. */
(() => {
  let E, ds = [], q = '';
  const so = n => n == null ? '' : `${fmt.so(n)} chữ`;
  Tc.banCu = (cu, dang) => cu?.length ? html`<details class="nl-ls"><summary>Các phiên bản trước (${cu.length})</summary><ul class="tc-ban">${cu.map(b => html`<li><span><b>Bản ${b.ban}</b><small class="mo">${[fmt.gio(b.luc), b.ten_nguoi].filter(Boolean).join(', ')}</small></span>${b.ban === dang ? Tc.chip('Đang dùng', 'la') : html`<button type="button" class="nut mk-nho" data-ban="${b.ban}">Xem</button>`}</li>`)}</ul></details>` : '';
  /* Chưa có danh sách riêng thì gom từ các skill */
  const gom = () => { const m = new Map(); for (const s of Tc.d().skill) for (const c of s.ctx || []) { const x = m.get(c.ma) || { ...c, so_skill: 0 }; x.so_skill++; m.set(c.ma, x); } return [...m.values()]; };
  const dem = ma => Tc.d().skill.filter(s => s.ctx?.some(c => c.ma === ma)).length;
  const veDs = () => {
    const tu = Tc.khongDau(q), loc = ds.filter(c => !tu || Tc.khongDau(`${c.ma} ${c.ten} ${c.ghi_chu || ''}`).includes(tu)), ql = Tc.ql();
    veEm($('[data-ds]', E), loc.length ? html`${loc.map(c => { const n = c.dung ?? dem(c.ma); return html`<article class="tc-tep" data-id="${c.ma}"><button type="button" data-ctx="${c.ma}"><i class="tc-hinh ${c.mat ? 'mat' : 'mo-ra'}">${icon(c.mat ? 'khoa' : 'kho')}</i><span><b>${c.ten}</b><small>${[c.ma, c.ban && `bản ${c.ban}`, so(c.dai), n ? `${n} skill dùng` : 'chưa skill nào dùng'].filter(Boolean).join(', ')}</small></span></button>
      <div>${c.mat ? Tc.chip('Nội bộ', 'cam', 'khoa') : Tc.chip('Gửi kèm lệnh', 'la')}${c.mat ? html`<label class="tc-cho"><span>${c.cho_ai ? 'AI được đọc' : 'Không gửi cho AI'}</span>${Tc.congTac(`Cho AI đọc ${c.ten}`, c.cho_ai, html`data-cho-ai="${c.ma}"`, !ql)}</label>` : ''}</div></article>`; })}` : ds.length ? trong('Không có tệp nào khớp') : trong('Kho đang trống', ql ? 'Nhập gói để đưa cả bộ skill và bối cảnh vào một lần, hoặc thêm từng tệp.' : 'Nhờ quản lý dự án nhập gói bối cảnh.', ql ? html`<button type="button" class="nut chinh" data-nhap-goi>${icon('len')}Nhập gói</button>` : ''));
  };
  const tai = async () => { const x = await Tc.get('/ctx').catch(e => { if (e.ma === 404 || e.ma === 400) return {}; throw e; }); ds = x.ds || gom(); veDs(); };
  const tong = async () => { await Tc.nap(); await tai(); Tc.TAB.dung.lai(); };

  const mo = async (ma, ban) => {
    const c = await Tc.get('/ctx', { ma, ...(ban ? { ban } : {}) }), ql = Tc.ql();
    const d = App.modal({ tieuDe: c.ten, keo: true, than: html`<div class="dv-ct"><div class="dv-viec">${c.mat ? Tc.chip(c.cho_ai ? 'Nội bộ, đã mở cho AI' : 'Nội bộ, không gửi cho AI', 'cam', 'khoa') : Tc.chip('Gửi kèm lệnh', 'la')}<span class="mo">Bản ${c.ban}</span>${ql && !ban ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : ''}</div>${c.ghi_chu ? html`<p class="mo">${c.ghi_chu}</p>` : ''}<div class="tc-bai">${TcChu.md(c.noi_dung)}</div>${ban ? '' : Tc.banCu(c.ban_cu, c.ban)}</div>` });
    on(d, 'click', '[data-sua]', () => { d.dong(); sua(c); }); on(d, 'click', '[data-ban]', b => App.lam(b, () => mo(ma, +b.dataset.ban)));
  };
  const sua = (c = null) => App.modal({ tieuDe: c ? 'Sửa tệp bối cảnh' : 'Thêm tệp bối cảnh', rong: 'rong', nut: c ? 'Lưu thành bản mới' : 'Thêm', than: html`<div class="luoi">${o('Tên tệp', html`<input name="ten" maxlength="160" autocomplete="off" value="${c?.ten || ''}">`, { bat: true })}${o('Mã', html`<input name="ma" maxlength="60" autocomplete="off" autocapitalize="none" value="${c?.ma || ''}" ${c ? 'readonly' : ''}>`, { bat: true, goi: 'Chữ thường không dấu, số, gạch nối. Skill gọi tệp theo mã này' })}${o('Nội dung', html`<textarea name="noi_dung" rows="16" maxlength="60000" class="tc-soan">${c?.noi_dung || ''}</textarea><small data-dem></small>`, { ca: true, bat: true })}${o('Ghi chú', html`<input name="ghi_chu" maxlength="300" value="${c?.ghi_chu || ''}">`, { ca: true })}<label class="kiem ca"><input type="checkbox" name="mat" ${c?.mat ? 'checked' : ''}><span>Tệp nội bộ, không gửi cho AI trừ khi mở riêng</span></label></div>`,
    mo: d => { const t = $('[name=noi_dung]', d), x = () => { $('[data-dem]', d).textContent = `${fmt.so(t.value.length)} trên 60.000 chữ`; }; x(); t.addEventListener('input', x); },
    luu: async f => { if (!f.ten || !f.ma || !f.noi_dung) throw new Error('Điền đủ tên, mã và nội dung'); await Tc.post('/ctx', { ...f, mat: f.mat ? 1 : 0, cho_ai: f.mat && c?.cho_ai ? 1 : 0, ...(c ? { ban: c.ban } : {}) }); App.toast('Đã lưu'); await tong(); } });

  /* ---------- Nhập gói ---------- */
  const muc = (ten, x, viec, mau) => { const t = [...(x.skill || []), ...(x.ctx || [])].filter(y => y.viec === viec).map(y => y.ten), n = Tc.so(x[viec === 'giu' ? 'bo' : viec]); return html`<div class="tc-goi-so ${mau}"><b class="so">${n}</b><span>${ten}</span>${t.length ? html`<small>${t.slice(0, 6).join(', ')}${t.length > 6 ? ` và ${t.length - 6} mục nữa` : ''}</small>` : ''}</div>`; };
  const nhapGoi = () => {
    let goi = null; const ma = Dv.maMoi();
    App.modal({ tieuDe: 'Nhập gói skill và bối cảnh', rong: 'nho', nut: 'Nhập vào dự án', than: html`<label class="tc-tha" data-tha><input type="file" accept=".json,application/json" data-tep class="an-chu">${icon('len')}<b>Chọn tệp gói .json</b><small>hoặc kéo thả vào đây, tối đa 3 MB</small></label><div data-kq aria-live="polite"></div><p class="mo nl-chu">Nhập lại gói cũ chỉ cập nhật chỗ khác, không tạo trùng. Bản đang dùng được giữ thành phiên bản trước.</p>`,
      mo: d => {
        const nut = $('footer .chinh', d), kq = $('[data-kq]', d), khung = $('[data-tha]', d); nut.disabled = true;
        const doc = async tep => {
          goi = null; nut.disabled = true; if (!tep) return; ve(kq, Tc.cho('dong', 2));
          try {
            if (tep.size > 3 * 1024 * 1024) throw new Error('Tệp lớn hơn 3 MB'); let g; try { g = JSON.parse(await tep.text()); } catch { throw new Error('Tệp này không đọc được, cần đúng tệp gói .json'); } if (g?.loai !== 'goi-tro-ly') throw new Error('Đây không phải gói của Trợ lý chuyên môn');
            const x = await Tc.post('/goi/xem', { goi: g }); goi = g; nut.disabled = false; $('b', khung).textContent = tep.name;
            ve(kq, html`<div class="tc-goi-kq">${muc('thêm mới', x, 'them', 'la')}${muc('cập nhật', x, 'sua', 'xanh')}${muc('giữ nguyên', x, 'giu', 'xam')}</div>${x.thieu?.length ? html`<p class="nhac vang">${icon('canh')}<span>Skill trong gói cần các tệp chưa có ở đâu: ${x.thieu.join(', ')}</span></p>` : ''}`);
          } catch (e) { ve(kq, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
        };
        $('[data-tep]', d).addEventListener('change', e => doc(e.target.files[0]));
        for (const ev of ['dragover', 'dragleave', 'drop']) khung.addEventListener(ev, e => { e.preventDefault(); khung.classList.toggle('nhan', ev === 'dragover'); if (ev === 'drop') doc(e.dataTransfer.files[0]); });
      },
      luu: async () => { if (!goi) throw new Error('Chọn tệp gói trước'); const x = await Tc.post('/goi/nhap', { goi, ma_gui: ma }); App.toast(`Đã nhập: thêm ${Tc.so(x.them)}, cập nhật ${Tc.so(x.sua)}`); await tong(); } });
  };

  Tc.TAB.kho = {
    ten: 'Kho bối cảnh',
    async dung(el) {
      E = el; const ql = Tc.ql();
      ve(el, html`<div class="loc dv-loc tc-loc-kho" data-khong-gom><input type="search" name="q" placeholder="Tìm tệp" aria-label="Tìm tệp" value="${q}">${ql ? html`<span class="tc-day"></span><button type="button" class="nut" data-nhap-goi>${icon('len')}Nhập gói</button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm tệp</button>` : ''}</div><p class="nhac tc-nhac">${icon('khoa')}<span>Tệp <b>Nội bộ</b> không bao giờ tự gửi cho AI. ${ql ? 'Bật công tắc ở đúng tệp nào thì chỉ tệp đó được gửi.' : 'Chỉ quản lý mở được.'}</span></p><div class="tc-teps" data-ds></div>`);
      on(el, 'input', '[name=q]', tre(i => { q = i.value; veDs(); }, 120)); on(el, 'click', '[data-ctx]', b => App.lam(b, () => mo(b.dataset.ctx))); on(el, 'click', '[data-them]', () => sua()); on(el, 'click', '[data-nhap-goi]', nhapGoi);
      on(el, 'change', '[data-cho-ai]', async i => {
        const c = ds.find(x => x.ma === i.dataset.choAi), bat = i.checked;
        if (bat && !await App.hoi(`Cho AI đọc "${c.ten}"?`, { nut: 'Cho AI đọc', giaiThich: 'Từ lượt sau, nội dung tệp nội bộ này được gửi cho nhà cung cấp AI ở cổng đang chọn. Tắt lại lúc nào cũng được.' })) { i.checked = false; return; }
        const xong = await App.lam(i, async () => { await Tc.post('/ctx', { ma: c.ma, cho_ai: bat ? 1 : 0 }); c.cho_ai = bat ? 1 : 0; veDs(); Tc.nap().then(() => Tc.TAB.dung.lai()).catch(() => { }); }, bat ? 'Đã mở cho AI đọc' : 'Đã tắt, AI không đọc nữa'); if (!xong) i.checked = !bat;
      });
      await Tc.taiCham($('[data-ds]', el), tai, Tc.cho('dong', 6));
    },
  };
})();
