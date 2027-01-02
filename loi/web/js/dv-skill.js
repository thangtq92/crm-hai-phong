'use strict';
/* Skill: cách làm dùng lại được cho người và cho AI, số đo từng lần dùng, hộp Soạn lệnh cho AI. CRM chỉ ghép chữ để người dùng tự chép, không gọi AI, không gửi ra ngoài.
   App.soanLenh(hm): hm là mã hạng mục, {id}, hoặc bỏ trống. App.soanLenh(hm, sk) chọn sẵn skill */
(() => {
  const TT = [['Nháp', 'cam'], ['Đang dùng', 'la'], ['Ngừng', 'xam']], KQ = { 2: ['Dùng ngay', 'la'], 1: ['Phải sửa', 'cam'], 0: ['Bỏ', 'do'] };
  const LY = { su_that: 'Sai hoặc thiếu sự thật', cach_lam: 'Sai cách làm, sai dạng', giong: 'Không đúng giọng', dau_vao: 'Đề bài thiếu', khac: 'Lý do khác' };
  const chip = ([ten, m]) => html`<span class="mk-tt ${m}">${ten}</span>`, gio = p => p == null ? '' : Math.abs(p) < 60 ? `${p} phút` : `${(p / 60).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} giờ`;
  const dong = s => String(s || '').split('\n').map(x => x.trim()).filter(Boolean);
  /* Thanh chia ba: dùng ngay, phải sửa, bỏ */
  const thanh = k => html`<span class="sk-thanh" role="img" aria-label="${k.ngay} dùng ngay, ${k.sua} phải sửa, ${k.bo_} bỏ">${[['la', k.ngay], ['cam', k.sua], ['do', k.bo_]].map(([m, n]) => n ? html`<i class="${m}" style="flex:${n}"></i>` : '')}</span>`;
  const do1 = k => k.lan ? html`<span class="sk-do"><b class="${k.yeu ? 'qua-han' : ''}">${k.ngay}/${k.lan} lần</b>${thanh(k)}</span>` : html`<span class="mo">Chưa có</span>`;

  App.page('skill', {
    ten: 'Skill', icon: 'nao',
    async render(el, q) {
      const L = { q: '', tt: ['0', '1', '2', 'yeu'].includes(q.tt) ? q.tt : '', nhom: '', trang: 1, moi_trang: soDong() }; let d;
      ve(el, html`<div class="dau"><h1>Skill</h1><div class="nhom-nut">${App.co('hs_sua') ? html`<button type="button" class="nut" data-them>${icon('them')}Thêm</button>` : ''}<button type="button" class="nut chinh" data-soan>${icon('nao')}Soạn lệnh</button></div></div><div data-cho></div><div data-o></div><div class="nl-dem" data-dem></div>
        <div class="loc dv-loc sk-loc"><input type="search" name="q" placeholder="Tìm skill" aria-label="Tìm" enterkeyhint="search"><span data-nhom></span></div><div class="bang the" data-ds></div>`);
      const noi = $('[data-ds]', el);
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/sk', L)); const s = d.so;
        ve($('[data-cho]', el), d.cho.length ? html`<section class="sk-cho"><b>Chép lệnh rồi, kết quả ra sao?</b><ul>${d.cho.slice(0, 3).map(c => html`<li><div><span>${c.sk}</span><small class="mo">${c.hm || 'Không gắn hạng mục'}, ${fmt.gio(c.luc)}</small></div><span class="sk-kq" data-lan="${c.id}">${[2, 1, 0].map(n => html`<button type="button" class="${KQ[n][1]}" data-kq="${n}">${KQ[n][0]}</button>`)}<button type="button" data-kq="khong" title="Chép nhưng chưa dùng tới, xóa dòng này">Chưa dùng</button></span></li>`)}</ul>${d.cho.length > 3 ? html`<small class="mo">Còn ${d.cho.length - 3} lần nữa, ghi xong ba dòng này sẽ hiện tiếp.</small>` : ''}</section>` : '');
        veEm($('[data-o]', el), s.tat_ca ? Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Tình trạng skill', ds: [{ khoa: '', ten: 'Tất cả', so: s.tat_ca, icon: 'nao', mau: 'xanh', phu: 'trong thư viện' }, { khoa: '1', ten: 'Đang dùng', so: s.dung, icon: 'xong', mau: 'la', phu: 'cả đội dùng được' }, { khoa: '0', ten: 'Nháp', so: s.nhap, icon: 'sua', mau: s.nhap ? 'vang' : 'xam', phu: 'chờ dùng thử' }, { khoa: 'yeu', ten: 'Cần sửa', so: s.yeu, icon: 'canh', mau: s.yeu ? 'do' : 'xam', phu: `dưới ${d.dat}% dùng ngay` }] }) : '');
        ve($('[data-dem]', el), s.lan ? html`<span><b class="so">${s.lan}</b> lần dùng có kết quả</span><span><b class="so">${Math.round(s.ngay * 100 / s.lan)}%</b> dùng được ngay</span>${s.phut != null ? html`<span>${s.phut < 0 ? 'Tốn thêm' : 'Tiết kiệm'} <b class="so">${gio(Math.abs(s.phut))}</b></span>` : ''}` : '');
        $('.sk-loc', el).hidden = s.tat_ca < 5; if (!$('[name=nhom]', el)) ve($('[data-nhom]', el), chon('nhom', d.nhom, L.nhom, { rong: 'Tất cả nhóm', nhan: 'Nhóm' }));
        veEm(noi, html`${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang sk-bang"><thead><tr><th>Skill</th><th>Trạng thái</th><th>Dùng ngay</th><th>Tiết kiệm</th><th>Người giữ</th></tr></thead><tbody>${d.ds.map(k => html`<tr data-mo="${k.id}"><td class="dau-the"><button type="button" class="dv-ten">${k.ten}</button><small class="mo mk-2dong">${k.khi}</small></td><td class="goc-the">${chip(k.yeu && k.tt === 1 ? ['Cần sửa', 'do'] : TT[k.tt])}</td><td data-nhan="Dùng ngay">${do1(k)}</td><td data-nhan="Tiết kiệm" class="${k.phut == null ? 'nl-an' : ''}">${k.phut == null ? html`<span class="mo">Chưa có</span>` : k.phut < 0 ? html`<span class="qua-han">Tốn thêm ${gio(-k.phut)}</span>` : gio(k.phut)}</td><td data-nhan="Người giữ" class="sk-giu">${Mk.nguoi(k.giu_id, 'Chưa có')}</td></tr>`)}</tbody></table>`
          : L.q || L.tt || L.nhom ? trong('Không có skill nào khớp') : trong('Chưa có skill nào', 'Skill là cách làm đã viết ra: cần gì, làm mấy bước, thế nào là đạt. Viết một lần, cả đội và AI cùng dùng.', d.sua ? html`<button type="button" class="nut chinh" data-mau>Lấy từ sáu mẫu có sẵn</button>` : '')}`);
      };
      Mk.ganLoc(el, L, tai);
      on(el, 'click', '[data-soan]', () => App.soanLenh());
      on(el, 'click', '[data-them]', b => App.menu(b, [{ ten: 'Lấy từ mẫu', icon: 'chep', lam: themMau }, { ten: 'Viết mới', icon: 'sua', lam: () => sua() }]));
      on(el, 'click', '[data-mau]', themMau);
      on(el, 'click', '[data-mo]', r => mo(+r.dataset.mo));
      on(el, 'click', '[data-kq]', b => { const id = +b.closest('[data-lan]').dataset.lan, kq = b.dataset.kq; if (kq === '1' || kq === '0') return ghiKq({ id, kq: +kq }, tai); App.lam(b, async () => { await api.post(kq === '2' ? '/api/dv/sk/kq' : '/api/dv/sk/khong', { id, kq: 2 }); await tai(); }, kq === '2' ? 'Đã ghi: dùng ngay' : 'Đã xóa dòng chờ'); });
      await tai();
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#skill'); mo(+q.mo); });
    },
  });

  /* ---------- Ghi kết quả một lần dùng. l.id: lần đã có; l.sk: ghi lần mới của skill đó ---------- */
  const ghiKq = (l, sau) => App.modal({ tieuDe: 'Kết quả lần dùng', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><fieldset class="mk-chon"><legend>Bản AI hoặc bản làm theo skill</legend>${[2, 1, 0].map(n => html`<label><input type="radio" name="kq" value="${n}" ${l.kq === n ? 'checked' : ''}><span>${KQ[n][0]}</span></label>`)}</fieldset><div data-ly>${o('Vì sao chưa dùng ngay được', chon('ly', Object.entries(LY), l.ly || '', { rong: 'Chọn lý do' }), { bat: true, goi: 'Sai sự thật thì sửa Hồ sơ dự án, sai cách làm mới sửa skill' })}</div>${o('Số phút tiết kiệm được', html`<input name="phut" type="number" inputmode="numeric" min="-600" max="2400" value="${l.phut ?? ''}">`, { goi: 'So với tự làm từ đầu. Tốn thêm thì ghi số âm, không rõ thì để trống' })}${o('Nhận xét', html`<textarea name="nx" rows="2" maxlength="1000">${l.nx || ''}</textarea>`)}</div>`,
    mo: d => { const xem = () => { $('[data-ly]', d).hidden = ['2', undefined].includes($('[name=kq]:checked', d)?.value); }; xem(); on(d, 'change', '[name=kq]', xem); },
    luu: async (f, d) => { const kq = $('[name=kq]:checked', d)?.value ?? ''; await api.post(l.sk ? '/api/dv/sk/dung' : '/api/dv/sk/kq', { id: l.sk || l.id, kq, ly: kq === '2' ? '' : f.ly, phut: f.phut, nx: f.nx, ...(l.sk ? { ma_gui: l.ma } : {}) }); App.toast('Đã ghi kết quả'); await sau(); } });

  /* ---------- Chi tiết ---------- */
  const veSk = k => {
    const ds = (ten, s, so) => dong(s).length ? html`<h3>${ten}</h3>${so ? html`<ol class="sk-dong">${dong(s).map(x => html`<li>${x}</li>`)}</ol>` : html`<ul class="sk-dong">${dong(s).map(x => html`<li>${x}</li>`)}</ul>`}` : '';
    return html`<div class="dv-viec">${k.tt < 2 ? html`<button type="button" class="nut chinh" data-soan>${icon('nao')}Soạn lệnh</button><button type="button" class="nut" data-ghi-lan>Ghi lần dùng</button>` : ''}${k.quyen_sua ? html`<button type="button" class="nut-icon" data-them-viec aria-label="Thao tác khác">${icon('ba_cham')}</button>` : ''}<span class="sk-tt">${chip(TT[k.tt])}<small class="mo">Bản ${k.pb}</small></span></div>
      ${k.tt === 0 && k.quyen_sua ? html`<p class="nhac vang">${icon('canh')}<span>${k.thieu_bat || 'Bản này đủ điều kiện. Bật lên để cả đội dùng.'}</span>${k.thieu_bat ? '' : html`<button type="button" class="nut" data-bat>Bật dùng</button>`}</p>` : ''}
      ${k.yeu ? html`<p class="nhac do">${icon('canh')}<span>Chỉ ${k.ngay}/${k.lan} lần dùng được ngay. Xem lý do bên dưới rồi sửa đúng chỗ.</span></p>` : ''}
      <p><b>Dùng khi:</b> ${k.khi}</p>${k.khong ? html`<p><b>Không dùng khi:</b> ${k.khong}</p>` : ''}
      ${k.lan ? html`<h3>Kết quả bản ${k.pb}</h3><div class="sk-so">${thanh(k)}<p>${[2, 1, 0].map(n => html`<span><i class="${KQ[n][1]}"></i>${KQ[n][0]} <b>${[k.bo_, k.sua, k.ngay][n]}</b></span>`)}${k.phut != null ? html`<span>${k.phut < 0 ? 'Tốn thêm' : 'Tiết kiệm'} <b>${gio(Math.abs(k.phut))}</b></span>` : ''}</p>${k.ly.length ? html`<ul>${k.ly.map(l => html`<li><b>${l.ten} (${l.n})</b><small class="mo">${l.sua}</small></li>`)}</ul>` : ''}${k.ban.filter(b => b.pb !== k.pb && b.lan).length ? html`<small class="mo">Bản trước: ${k.ban.filter(b => b.pb !== k.pb && b.lan).map(b => `bản ${b.pb} dùng ngay ${b.ngay}/${b.lan}`).join(', ')}</small>` : ''}</div>` : ''}
      ${ds('Đầu vào cần có', k.vao)}${ds('Các bước', k.buoc, true)}${ds('Đầu ra', k.ra)}${ds('Tự kiểm', k.kiem, true)}${k.vd ? html`<details class="nl-ls"><summary>Ví dụ đạt</summary><p class="xuong">${k.vd}</p></details>` : ''}
      <h3>Phần hồ sơ cần</h3><p class="sk-phan">${k.phan.length ? k.phan.map(p => html`<a class="mk-co ${['do', 'cam', ''][p.tt]}" href="#ho-so-da?mo=${p.id}" title="${['Còn trống', 'Mới là đề xuất', 'Đã chốt'][p.tt]}">${p.ten}${p.tt === 2 ? '' : p.tt ? ': chưa chốt' : ': trống'}</a>`) : html`<span class="mo">Mọi phần. Chọn đúng phần cần thì lệnh ngắn và AI ít sót hơn.</span>`}</p>
      <dl class="dv-tin"><div><dt>Trạng thái</dt><dd>${TT[k.tt][0]}, bản ${k.pb}</dd></div><div><dt>Người giữ</dt><dd>${Mk.nguoi(k.giu_id, 'Chưa có')}</dd></div><div><dt>Trước khi dùng kết quả</dt><dd>${k.duyet ? 'Phải có người duyệt' : 'Người làm tự xem'}</dd></div></dl>${k.link ? html`<p><a class="nut dv-link" href="${k.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở tài liệu gốc</a></p>` : ''}
      ${k.cac_lan.length ? html`<h3>Các lần dùng gần đây</h3><ul class="nl-ds">${k.cac_lan.slice(0, 12).map(l => html`<li>${l.user_id ? ddNV(l.user_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<div><b>${l.hm || 'Không gắn hạng mục'}</b><small class="mo">${[fmt.gio(l.luc), l.pb !== k.pb && `bản ${l.pb}`, l.ly && LY[l.ly].toLowerCase(), l.nx].filter(Boolean).join(', ')}</small></div>${l.kq == null ? l.user_id === App.me.id ? html`<button type="button" class="nut mk-nho" data-ghi="${l.id}">Ghi kết quả</button>` : html`<small class="mo">Chờ kết quả</small>` : chip(KQ[l.kq])}</li>`)}</ul>` : ''}${Mk.lichSu(k.lich_su)}`;
  };
  const mo = id => Mk.ngan('/api/dv/sk/mot', id, veSk, (d, r, lai) => {
    if (App.co('ghi')) Mk.ganGhi(d, 'sk', id, lai);
    const doiTt = (tt, bao) => App.lam(null, async () => { await api.post('/api/dv/sk/tt', { id, tt, updated: r().updated }); await lai(); }, bao);
    on(d, 'click', '[data-soan]', () => App.soanLenh(null, id, lai));
    on(d, 'click', '[data-ghi-lan]', () => ghiKq({ sk: id, ma: Dv.maMoi() }, lai));
    on(d, 'click', '[data-ghi]', b => ghiKq({ id: +b.dataset.ghi }, lai));
    on(d, 'click', '[data-bat]', () => doiTt(1, 'Đã bật, cả đội dùng được'));
    on(d, 'click', '[data-them-viec]', b => App.menu(b, [{ ten: 'Sửa', icon: 'sua', lam: () => sua(r(), lai) }, r().tt === 1 ? { ten: 'Ngừng dùng', icon: 'khoa', lam: () => doiTt(2, 'Đã ngừng') } : { ten: 'Bật dùng', icon: 'xong', lam: () => doiTt(1, 'Đã bật, cả đội dùng được') }, { ten: 'Bỏ', icon: 'xoa', do: true, lam: () => Mk.boMuc(r().ten, '/api/dv/sk/bo', id, 'Skill không còn hiện trong thư viện. Chỉ tạm thôi dùng thì chọn Ngừng dùng để còn số đo.', async () => { d.dong(); await App.lamMoi(); }, r().updated) }]));
  });

  /* ---------- Thêm, sửa ---------- */
  const themMau = async () => {
    const m = await api.get('/api/dv/sk/mau');
    App.modal({ tieuDe: 'Lấy từ mẫu', nut: 'Thêm vào thư viện', than: html`<p class="mo nl-chu">Thêm vào là nháp. Sửa cho hợp dự án, dùng thử một lần trên việc thật rồi mới bật.</p><div class="sk-mau">${[...m.ds].sort((a, b) => !!a.co - !!b.co).map(k => html`<label class="${k.co ? 'co' : ''}"><input type="checkbox" name="ma" data-ds value="${k.ma}" ${k.co ? 'disabled' : 'checked'}><span><b>${k.ten}</b><small class="mo">${k.co ? 'Đã có trong thư viện' : k.khi}</small></span></label>`)}</div>`,
      luu: async f => { const { so } = await api.post('/api/dv/sk/mau', { ma: f.ma }); App.toast(`Đã thêm ${so} skill`); await App.lamMoi(); } });
  };
  const sua = async (k = null, sau = () => App.lamMoi()) => {
    const m = await api.get('/api/dv/sk/mau'), x = k || { duyet: 1, mc: '', giu_id: App.me.id }, ma = Dv.maMoi(), co = x.mc.split(',');
    const vung = (ten, name, dai, goi, so = 3, bat = true) => o(ten, html`<textarea name="${name}" rows="${so}" maxlength="${dai}" placeholder="${goi}">${x[name] || ''}</textarea>`, { ca: true, bat });
    App.modal({ tieuDe: k ? 'Sửa skill' : 'Viết skill mới', nut: 'Lưu', than: html`${k?.tt === 1 ? html`<p class="nhac vang">${icon('canh')}<span>Đổi cách làm thì thành bản mới và về nháp, dùng thử lại rồi bật.</span></p>` : ''}<div class="luoi">${o('Tên skill', html`<input name="ten" maxlength="120" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}<div class="nl-doi ca">${o('Nhóm', chon('nhom', m.nhom, x.nhom || 'Nội dung'))}${o('Người giữ', chon('giu_id', Mk.dsNguoi(x.giu_id), x.giu_id || '', { rong: 'Chưa có' }))}</div>
      ${vung('Dùng khi', 'khi', 500, 'Tình huống nào thì lấy skill này ra', 2)}${vung('Không dùng khi', 'khong', 500, 'Lúc nào dùng sẽ hỏng việc', 2, false)}${vung('Đầu vào cần có', 'vao', 2000, 'Mỗi dòng một thứ phải có trước khi làm')}${vung('Các bước', 'buoc', 4000, 'Mỗi dòng một bước', 5)}${vung('Đầu ra', 'ra', 2000, 'Mỗi dòng một thứ phải trả về, đúng dạng nào')}${vung('Tự kiểm', 'kiem', 2000, 'Mỗi dòng một câu hỏi trả lời được bằng có hoặc không')}${vung('Ví dụ đạt', 'vd', 4000, 'Dán một bản đã được duyệt để học theo', 3, false)}
      <fieldset class="mk-chon ca"><legend>Phần hồ sơ dự án cần đưa vào lệnh</legend>${m.phan.map(([id, ten]) => html`<label><input type="checkbox" name="mc" data-ds value="${id}" ${co.includes(id) ? 'checked' : ''}><span>${ten}</span></label>`)}</fieldset>${o('Link tài liệu gốc', html`<input name="link" type="url" maxlength="500" placeholder="https://" value="${x.link || ''}">`, { ca: true })}<label class="kiem ca"><input type="checkbox" name="duyet" ${x.duyet ? 'checked' : ''}><span>Kết quả phải có người duyệt trước khi dùng</span></label></div>`,
      luu: async f => { await api.post('/api/dv/sk', { ...f, ...(k ? { id: k.id, updated: k.updated, pb: k.pb } : { ma_gui: ma }) }); App.toast('Đã lưu'); await sau(); } });
  };

  /* ---------- Soạn lệnh cho AI ---------- */
  App.soanLenh = async (hm = null, sk = null, sau = () => $('.trang-skill') && App.lamMoi()) => {
    const co = +(hm?.id || hm) || '', c = await api.get('/api/dv/sk/chon').catch(e => { App.toast(e.message, 'loi'); }); let kq = null, luot = 0;
    if (!c) return;
    if (!c.sk.length) return App.modal({ tieuDe: 'Soạn lệnh cho AI', rong: 'nho', than: trong('Chưa có skill nào bật', c.sua ? 'Thêm skill mẫu ở màn Skill rồi quay lại.' : 'Nhờ trưởng nhóm bật skill trong thư viện.', App.duocVao('skill') ? html`<a class="nut chinh" href="#skill" data-dong>Mở thư viện Skill</a>` : '') });
    const hms = co && !c.hm.some(h => h.id === co) ? [{ id: co, ten: hm?.ten || 'Hạng mục đang mở' }, ...c.hm] : c.hm;
    App.modal({ tieuDe: 'Soạn lệnh cho AI', rong: 'rong', nut: 'Chép lệnh', huy: 'Đóng', than: html`<div class="sk-soan"><div>${o('Skill', chon('sk', c.sk.map(k => [k.id, k.ten + (k.tt ? '' : ' (nháp, dùng thử)')]), sk || c.sk[0].id))}${o('Cho hạng mục', chon('hm', hms.map(h => [h.id, h.ten]), co, { rong: 'Chọn hạng mục' }))}${o('Đầu vào', html`<textarea name="them" rows="6" maxlength="8000"></textarea>`)}<p class="mo nl-chu">Lệnh tự ẩn số tiền, số điện thoại, tên người phía ${Dv.khach()}. CRM không gửi gì cho AI, bạn tự chép.</p></div>
        <div class="sk-ra" data-ra aria-live="polite"></div></div>`,
      mo: d => {
        const xem = async () => {
          const n = ++luot, k = c.sk.find(i => i.id === +$('[name=sk]', d).value);
          const r = await App.nap($('[data-ra]', d), () => api.post('/api/dv/sk/lenh', { sk: k.id, hm: $('[name=hm]', d).value, them: $('[name=them]', d).value })).catch(e => ({ loi: e.message }));
          if (n !== luot) return;
          kq = r.loi ? null : r;
          if (r.loi) return ve($('[data-ra]', d), html`<p class="nhac do">${icon('canh')}<span>${r.loi}</span></p>`);
          $('[name=them]', d).placeholder = r.vao.length ? `Dán vào đây:\n${r.vao.map(v => '- ' + v).join('\n')}` : 'Tài liệu, số liệu, yêu cầu riêng';
          const nang = r.mu.filter(m => m.muc === 'do').length;
          ve($('[data-ra]', d), html`${r.mu.length ? html`<details class="hs-mu ${nang ? 'do' : ''}" ${matchMedia('(min-width: 861px)').matches || nang ? 'open' : ''}><summary>${icon('canh')}<b>${r.mu.length} chỗ hở của lệnh này</b><span>${r.mu[0].chu}</span>${icon('xuong')}</summary><ul>${r.mu.map(m => html`<li>${m.duong ? html`<a class="${m.muc}" href="${m.duong}" target="_blank" rel="noopener"><i></i>${m.chu}</a>` : html`<a class="${m.muc}"><i></i>${m.chu}</a>`}</li>`)}</ul></details>` : html`<p class="nhac">${icon('xong')}<span>Lệnh đủ ý, chưa thấy chỗ hở.</span></p>`}<pre class="sk-lenh" tabindex="0" aria-label="Lệnh cho AI">${r.lenh}</pre>`);
        };
        xem(); on(d, 'change', '[name=sk], [name=hm]', xem); on(d, 'input', '[name=them]', tre(xem, 600));
      },
      luu: async () => {
        if (!kq) throw new Error('Lệnh chưa sẵn sàng, chờ một chút');
        await App.chep(kq.lenh, 'Đã chép. Dùng xong nhớ ghi kết quả ở màn Skill');
        if (App.co('ghi')) await api.post('/api/dv/sk/dung', { id: kq.sk.id, hm: kq.hm?.id || '' }).catch(e => App.toast('Đã chép, nhưng chưa ghi được lần dùng: ' + e.message, 'loi')); sau();
      } });
  };
})();
