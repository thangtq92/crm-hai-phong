'use strict';
/* Phối hợp hai bên: đang chờ ai, ai lo mảng nào (dv-phoi-mang.js), yêu cầu (dv-yeu-cau.js), người hai bên, ma trận việc */
(() => {
  const TAB = [['cho', 'Đang chờ ai'], ['mang', 'Ai lo mảng nào'], ['yc', 'Yêu cầu'], ['nguoi', 'Người hai bên'], ['ma-tran', 'Ma trận việc']], KIEU = { hm: ['viec', 'Hạng mục'], yc: ['chat', 'Yêu cầu'], dk: ['hop', 'Cam kết hợp đồng'] };
  App.page('phoi-hop', {
    ten: 'Phối hợp hai bên', tenMenu: 'Phối hợp', icon: 'hai_ben',
    async render(el, q) {
      const tab = TAB.some(t => t[0] === q.tab) ? q.tab : 'cho';
      const nut = { nguoi: App.co('dt_moi') && ['data-them-dt', 'Thêm người'], 'ma-tran': App.co('hm_giao') && ['data-them-mt', 'Thêm nhóm'] }[tab] ?? (App.co('ghi') && ['data-ghi-yc', 'Ghi yêu cầu']);
      ve(el, html`<div class="dau ph-dau"><h1>Phối hợp hai bên</h1>${nut ? html`<button type="button" class="nut chinh" ${new An(nut[0])}>${icon('them')}${nut[1]}</button>` : ''}</div><div class="tab gach" role="group" aria-label="Phần">${TAB.map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-noi></div>`);
      on(el, 'click', '[data-phan]', b => App.diToi('phoi-hop', b.dataset.phan === 'cho' ? {} : { tab: b.dataset.phan }));
      on(el, 'click', '[data-ghi-yc]', () => App.themYeuCau());
      $('.tab.gach [aria-pressed=true]', el).scrollIntoView({ inline: 'center', block: 'nearest' });
      await { cho: veCho, mang: PhoiMang.ve, yc: Yc.tab, nguoi: veNguoi, 'ma-tran': veMaTran }[tab]($('[data-noi]', el), q, el);
    },
  });

  /* ---------- Đang chờ ai ---------- */
  const dong = r => html`<li data-mo="${r.kieu}-${r.id}"><i class="o-icon ${r.kieu === 'yc' ? 'tim' : r.kieu === 'dk' ? 'cam' : 'xanh'}" title="${KIEU[r.kieu][1]}">${icon(KIEU[r.kieu][0])}</i>
    <div><button type="button" class="dv-ten">${r.ten}</button><p>${r.viec}: ${r.trong ? html`<b class="ph-trong">chưa rõ ai</b>` : r.u ? App.tenNV(r.u) : r.dt_ten || r.ngoai}<span>${r.cho ? `chờ ${r.cho} ngày` : 'từ hôm nay'}</span>${r.nhom ? html`<span class="ph-nhom">${r.nhom}</span>` : ''}</p>${r.phu ? html`<p class="ph-phu">${r.phu}</p>` : ''}</div>
    <div class="ph-han">${r.qua ? html`<b class="qua-han">Trễ ${r.qua} ngày</b>` : r.han ? html`<span>${fmt.ngay(r.han).slice(0, 5)}</span>` : html`<span class="mo">Chưa hạn</span>`}${r.uu === 2 ? html`<em class="dv-uu u2">Gấp</em>` : ''}${r.chan ? html`<em class="mk-co cam" title="Số việc khác đang đợi việc này xong">Chặn ${r.chan} việc</em>` : ''}</div></li>`;
  const loiNhac = ds => `Chào anh chị, hiện có ${ds.length} việc đang chờ phía mình:\n${ds.map((r, i) => `${i + 1}. ${r.ten.trim()}: ${{ Duyệt: 'xem và duyệt', Làm: 'gửi giúp', 'Bổ sung': 'bổ sung thông tin', 'Cam kết': 'thực hiện theo hợp đồng', 'Nghiệm thu': 'xác nhận nghiệm thu' }[r.viec]}${r.dt_ten ? `, ${r.dt_ten}` : ''}${r.qua ? `, đã quá hạn ${r.qua} ngày` : r.han ? `, trước ${fmt.ngay(r.han)}` : ''}`).join('\n')}\nNhờ anh chị phản hồi giúp để kịp tiến độ.`;
  const veCho = async (noi, q) => {
    const L = { q: q.q || '', loc: ['qua', 'chan', 'trong'].includes(q.loc) ? q.loc : '', ai: q.ai || '', nhom: q.nhom || '' }, toi = 'u-' + App.me.id; let d, ben = ['hp', 'khach'].includes(q.ben) ? q.ben : '', xem = ben || 'hp';
    if (L.ai === toi) L.ai = 'toi';
    ve(noi, html`<div data-o></div><div class="ph-duoi"><button type="button" class="nut ph-toi" data-phan-toi aria-pressed="false">${icon('nguoi')}Việc của tôi</button><input type="search" name="q" value="${L.q}" placeholder="Tìm việc, tìm người" aria-label="Tìm" enterkeyhint="search"><span class="ph-loc" data-loc-them></span><span class="ph-nhac-dt" data-nhac></span><div data-cham></div></div><div data-cot></div>`);
    const cot = $('[data-cot]', noi), ten = { hp: 'Chờ phía mình', khach: `Chờ ${Dv.khach()}` };
    const coLoc = () => L.q || L.loc || L.ai || L.nhom;
    /* Ô chọn chỉ liệt kê nhóm việc, người đang có việc. Đang lọc theo cái không còn việc nào thì vẫn giữ trong ô để bỏ được */
    const tenAi = a => a.k[0] === 'u' ? App.tenNV(+a.k.slice(2)) : `${a.ten || 'Người đã bỏ'} (khách)`;
    const veLoc = () => { const { nhom, ai } = d.chon, dsAi = L.ai && L.ai !== 'toi' && !ai.some(a => a.k === L.ai) ? [...ai, { k: L.ai, so: 0 }] : ai, dsNhom = L.nhom && !nhom.some(n => n.ten === L.nhom) ? [...nhom, { ten: L.nhom, so: 0 }] : nhom;
      $('[data-phan-toi]', noi).setAttribute('aria-pressed', String(L.ai === 'toi'));
      ve($('[data-loc-them]', noi), html`${dsNhom.length ? chon('nhom', dsNhom.map(n => [n.ten, `${n.ten} (${n.so})`]), L.nhom, { rong: 'Tất cả nhóm việc', nhan: 'Nhóm việc' }) : ''}${dsAi.length > 1 || L.ai ? chon('ai', dsAi.map(a => [a.k === toi ? 'toi' : a.k, `${a.k === toi ? 'Tôi' : tenAi(a)} (${a.so})`]).concat(L.ai === 'toi' && !dsAi.some(a => a.k === toi) ? [['toi', 'Tôi (0)']] : []), L.ai, { rong: 'Tất cả mọi người', nhan: 'Người' }) : ''}${dienThoai() ? '' : chon('ben', [['hp', ten.hp], ['khach', ten.khach]], ben, { rong: 'Cả hai bên', nhan: 'Bên' })}`); };
    const nutNhac = () => html`<button type="button" class="nut mk-nho" data-chep-nhac>${icon('chep')}Chép lời nhắc</button>`;
    const veCot = () => { ve($('[data-nhac]', noi), xem === 'khach' && d.khach.ds.length ? nutNhac() : ''); veEm(cot, html`<div class="ph-chon mk-chuyen" role="group" aria-label="Chờ bên nào">${['hp', 'khach'].map(b => html`<button type="button" data-ben="${b}" aria-pressed="${String(b === xem)}">${ten[b]} ${dem(d[b].tong)}</button>`)}</div><div class="ph-hai ${ben ? 'mot' : ''}" data-xem="${xem}">${['hp', 'khach'].filter(b => !ben || dienThoai() || b === ben).map(b => html`<section class="tm-the ph-cot" data-cua="${b}"><h2><i class="ph-cham-mau ${b}"></i>${ten[b]} ${dem(d[b].tong)}${b === 'khach' && d[b].ds.length ? nutNhac() : ''}</h2>
      ${d[b].ds.length ? html`<ul class="ph-ds">${d[b].ds.map(dong)}</ul>${d[b].tong > d[b].ds.length ? html`<button type="button" class="nut ph-them" data-them="${b}">Xem thêm ${d[b].tong - d[b].ds.length}</button>` : ''}` : html`<p class="mo ph-rong">${coLoc() ? 'Không có việc nào khớp.' : b === 'hp' ? 'Không có việc nào chờ phía mình.' : `Không có việc nào chờ ${Dv.khach()}.`}</p>`}</section>`)}</div>${d.chua && !coLoc() ? html`<p class="mo ph-ghi">${d.chua} việc chưa tới lượt nên không tính: chưa tới ngày bắt đầu, hoặc đang đợi việc khác xong.</p>` : ''}`); };
    const tai = async () => {
      d = await App.nap(cot, () => api.get('/api/dv/phoi/cho', L)); const h = d.hp, k = d.khach, c = d.cham, hai = n => `mình ${h[n]}, khách ${k[n]}`;
      veEm($('[data-o]', noi), Tam.nhom({ thuoc: 'data-loc', dang: L.loc, nhan: 'Lọc việc đang chờ', ds: [{ khoa: '', ten: 'Đang chờ', so: h.so + k.so, icon: 'dong_ho', mau: 'xanh', phu: hai('so') }, { khoa: 'qua', ten: 'Quá hạn', so: h.qua + k.qua, icon: 'canh', mau: h.qua + k.qua ? 'do' : 'xam', phu: hai('qua') }, { khoa: 'chan', ten: 'Đang chặn việc khác', so: h.chan + k.chan, icon: 'khoa', mau: h.chan + k.chan ? 'cam' : 'xam', phu: hai('chan') }, { khoa: 'trong', ten: 'Chưa rõ ai', so: h.trong + k.trong, icon: 'nguoi', mau: h.trong + k.trong ? 'tim' : 'xam', phu: hai('trong') }] }));
      ve($('[data-cham]', noi), c.khach || c.minh ? html`<p class="ph-cham" title="Cộng từ các hạng mục bạn xem được. Phần khách trễ đã trừ khỏi phần của mình"><span>Tới nay: </span>${c.khach ? html`<b class="khach">khách trễ ${fmt.so(c.khach)} ngày</b> ở ${c.khach_viec} việc` : ''}${c.khach && c.minh ? ', ' : ''}${c.minh ? html`<b class="hp">mình trễ ${fmt.so(c.minh)} ngày</b> ở ${c.minh_viec} việc` : ''}</p>` : '');
      veLoc(); veCot();
    };
    on(noi, 'click', '[data-phan-toi]', () => { L.ai = L.ai === 'toi' ? '' : 'toi'; tai(); });
    on(noi, 'change', '.ph-loc select', s => { if (s.name === 'ben') { ben = s.value; xem = ben || 'hp'; return veCot(); } L[s.name] = s.value; tai(); });
    on(noi, 'input', '[name=q]', tre(i => { L.q = $('[name=q]', noi).value.trim(); tai(); }));
    on(noi, 'click', '[data-loc]', b => { L.loc = b.dataset.loc; tai(); });
    on(noi, 'click', '[data-ben]', b => { xem = b.dataset.ben; veCot(); });
    on(noi, 'click', '[data-them]', b => App.lam(b, async () => { const k = b.dataset.them, x = (await api.get('/api/dv/phoi/cho', { ...L, ben: k, tu: d[k].ds.length }))[k]; d[k].ds.push(...x.ds); d[k].tong = x.tong; veCot(); }));
    on(noi, 'click', '[data-chep-nhac]', () => App.chep(loiNhac(d.khach.ds), 'Đã chép. Dán vào nhóm chat với khách'));
    on(noi, 'click', '[data-mo]', r => { const [k, i] = r.dataset.mo.split('-'); if (k === 'hm') return Dv.mo(+i); if (k === 'yc') return Yc.mo(+i); if (App.duocVao('hop-dong')) App.diToi('hop-dong', { dk: i }); });
    await tai();
  };

  /* ---------- Người hai bên ---------- */
  const boDau = s => String(s || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  const giu = ds => { const co = ds.filter(([n]) => n); return co.length ? co.map(([n, t]) => `${n} ${t}`).join(', ') : 'Không giữ việc nào'; };
  /* Gom người theo vai. ds đã xếp nhiều việc trước; nhóm giữ thứ tự vai của dự án */
  const gomVai = (ds, khoa, thu) => { const m = new Map(); for (const p of ds) { if (!m.has(p[khoa])) m.set(p[khoa], []); m.get(p[khoa]).push(p); } return [...m.entries()].sort((a, b) => thu(a[1][0]) - thu(b[1][0])); };
  const mangCua = ds => ds.length ? html`<p class="ph-mang-cua">${ds.slice(0, 3).map(m => html`<em class="mk-co">${m}</em>`)}${ds.length > 3 ? html`<small class="mo" title="${ds.slice(3).join(', ')}">và ${ds.length - 3} mảng khác</small>` : ''}</p>` : '';
  const nhomVai = (ten, ds, dong1) => html`<section class="ph-vai-nhom"><h3>${ten} ${dem(ds.length)}</h3><ul class="ph-ds ph-nguoi">${ds.map(dong1)}</ul></section>`;
  const veNguoi = async (noi, q, el) => {
    const d = await App.nap(noi, () => api.get('/api/dv/phoi/nguoi')); let het = false, vai = '', tim = '';
    const VAI = d.vai.map(v => v.k), khop = (p, ten) => !tim || boDau([ten, p.chuc, p.phan, p.ten_vai, ...p.mang].filter(Boolean).join(' ')).includes(tim);
    const minh1 = p => html`<li data-ai="u-${p.id}">${ddNV(p.id)}<div><button type="button" class="dv-ten">${App.tenNV(p.id)}</button><p>${giu([[p.lam, 'việc đang làm'], [p.duyet, 'chờ duyệt'], [p.yc, 'yêu cầu']])}</p>${mangCua(p.mang)}</div><div class="ph-han">${p.duyet_duoc ? html`<span class="mk-tt la">Được duyệt</span>` : ''}${p.qua ? html`<b class="qua-han">${p.qua} việc quá hạn</b>` : ''}</div></li>`;
    const khach1 = p => html`<li data-dt="${p.id}">${chuDau(p.ten, 'be')}<div><div class="ph-ten"><button type="button" class="dv-ten">${p.ten}</button>${p.chuc ? html`<span class="mo">${p.chuc}</span>` : ''}</div><p>${giu([[p.lam, 'việc phải làm'], [p.duyet, 'chờ duyệt'], [p.yc, 'yêu cầu đang mở'], [p.dk, 'cam kết giữ']])}</p>${p.phan ? html`<p>Phụ trách: ${p.phan}</p>` : ''}${mangCua(p.mang)}</div><div class="ph-han">${p.duyet_duoc ? html`<span class="mk-tt la">Được duyệt</span>` : ''}${p.qua ? html`<b class="qua-han">${p.qua} việc quá hạn</b>` : ''}</div></li>`;
    const xem = () => { const loc = tim || vai, minhCo = d.minh.filter(p => (!vai || 'u:' + p.vai === vai) && khop(p, App.tenNV(p.id))), khach = d.khach.filter(p => (!vai || 'k:' + p.vai === vai) && khop(p, p.ten)), co = minhCo.filter(p => p.lam + p.duyet + p.yc), m = het || loc ? minhCo : co.length ? co : minhCo.slice(0, 8);
      ve($('[data-ds-nguoi]', noi), html`<div class="ph-hai het"><section class="tm-the ph-cot"><h2><i class="ph-cham-mau hp"></i>Phía Hải Phong ${dem(minhCo.length)}${m.length < minhCo.length ? html`<button type="button" class="nut mk-nho" data-het>Xem cả ${minhCo.length} người</button>` : ''}</h2>${m.length ? gomVai(m, 'ten_vai', p => p.thu).map(([t, ds]) => nhomVai(t, ds, minh1)) : html`<p class="mo ph-rong">Không có ai khớp.</p>`}</section>
      <section class="tm-the ph-cot"><h2><i class="ph-cham-mau khach"></i>Phía ${Dv.khach()} ${dem(khach.length)}</h2>${khach.length ? gomVai(khach, 'ten_vai', p => VAI.indexOf(p.vai)).map(([t, ds]) => nhomVai(t, ds, khach1)) : d.khach.length ? html`<p class="mo ph-rong">Không có ai khớp.</p>` : trong('Chưa ghi ai phía khách', 'Thêm người quyết định, đầu mối và người duyệt để biết việc đang chờ ai.', d.sua ? html`<button type="button" class="nut" data-them-dt>${icon('them')}Thêm người đầu tiên</button>` : '')}
        <details class="ph-vai-la"><summary>Mỗi vai làm được gì</summary><dl>${d.vai.map(v => html`<div><dt>${v.ten}</dt><dd>${v.y_nghia}</dd></div>`)}</dl></details></section></div>`); };
    const chua = d.chua.lam + d.chua.duyet, vaiMinh = gomVai(d.minh, 'vai', p => p.thu).map(([k, ds]) => ['u:' + k, `${ds[0].ten_vai} (${ds.length})`]), vaiKhach = gomVai(d.khach, 'vai', p => VAI.indexOf(p.vai)).map(([k, ds]) => ['k:' + k, `Khách: ${ds[0].ten_vai} (${ds.length})`]);
    ve(noi, html`${chua ? html`<p class="nhac vang ph-nhac">${icon('canh')}<span>${chua} việc đang chờ khách mà chưa ghi ai bên khách. <a href="#phoi-hop?loc=trong&ben=khach">Xem và chọn người</a></span></p>` : ''}${d.minh.length + d.khach.length > 5 ? html`<div class="ph-duoi"><input type="search" name="tim" placeholder="Tìm tên, chức danh, mảng" aria-label="Tìm người" enterkeyhint="search"><span class="ph-loc">${chon('vai', [...vaiMinh, ...vaiKhach], '', { rong: 'Tất cả vai trò', nhan: 'Vai trò' })}</span></div>` : ''}<div data-ds-nguoi></div>`);
    xem();
    on(noi, 'click', '[data-het]', () => { het = true; xem(); });
    on(noi, 'input', '[name=tim]', tre(i => { tim = boDau($('[name=tim]', noi).value.trim()); xem(); }, 200));
    on(noi, 'change', '[name=vai]', s => { vai = s.value; xem(); });
    on(noi, 'click', '[data-ai]', r => App.diToi('phoi-hop', { ai: r.dataset.ai }));
    on(noi, 'click', '[data-dt]', r => moDt(+r.dataset.dt));
    on(el, 'click', '[data-them-dt]', () => suaDt(null, d.vai));
  };
  const moDt = id => Mk.ngan('/api/dv/phoi/dt/mot', id, p => html`<div class="dv-viec"><span class="mk-tt ${p.duyet_duoc ? 'la' : 'xam'}">${p.ten_vai}</span>${p.sua ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button><button type="button" class="nut-icon" data-bo aria-label="Bỏ người này" title="Bỏ">${icon('xoa')}</button>` : ''}</div>
    <p class="mo">${p.y_nghia}.</p><dl class="dv-tin"><div><dt>Chức danh</dt><dd>${p.chuc || 'Chưa ghi'}</dd></div><div><dt>Phụ trách</dt><dd>${p.phan || 'Chưa ghi'}</dd></div></dl><div data-cong-dt="${p.id}"></div>
    <h3>Đang giữ ${dem(p.viec.length)}</h3>${p.viec.length ? html`<ul class="ph-viec">${p.viec.map(h => html`<li data-hm="${h.id}"><span><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${h.viec}</small></span>${h.toi ? html`<span class="${h.toi < homNay() ? 'qua-han' : ''}">${fmt.ngay(h.toi).slice(0, 5)}</span>` : html`<span class="mo">Chưa hạn</span>`}</li>`)}</ul>` : html`<p class="mo">Không có việc nào đang chờ người này.</p>`}`, (d, p, lai) => {
    const cong = () => veCong(d, id, p); cong();
    on(d, 'click', '[data-hm]', h => { d.dong(); Dv.mo(+h.dataset.hm); });
    on(d, 'click', '[data-sua]', async () => { const n = await api.get('/api/dv/phoi/nguoi').catch(e => App.toast(e.message, 'loi')); if (n?.vai) suaDt(p(), n.vai, async () => { await lai(); await cong(); }); });
    on(d, 'click', '[data-bo]', () => Mk.boMuc(p().ten, '/api/dv/phoi/dt/bo', id, p().viec.length ? `${p().viec.length} việc đang chờ người này sẽ thành chưa rõ ai. Người này không vào được cổng đối tác nữa.` : 'Người này không vào được cổng đối tác nữa.', async () => { d.dong(); await App.lamMoi(); }, p().updated));
  });
  /* Cổng đối tác: mời, thu hồi, tạo lại link, xem như khách. Trung tâm giữ tài khoản của khách, dự án chỉ cho biết ai được quản lý. Phần mềm không tự gửi link đi đâu */
  const veCong = async (d, id, p) => {
    const noi = $('[data-cong-dt]', d), chung = { da: document.documentElement.dataset.ma, dt: id }; let c;
    try { c = await api.get('/tt/api/doi-tac', chung); } catch (e) { return void ve(noi, html`<p class="mo">Chưa xem được phần cổng đối tác: ${e.message}</p>`); }
    if (!noi.isConnected) return;
    const nut = (viec, hinh, ten, chinh) => html`<button type="button" class="nut ${chinh ? 'chinh' : ''}" data-c="${viec}">${icon(hinh)}${ten}</button>`, gio = s => fmt.gio(s), chia = [[c.chia?.hm, 'hạng mục'], [c.chia?.hd, 'hợp đồng'], [c.chia?.cs, 'chỉ số'], [c.chia?.mc, 'mục hồ sơ']].filter(x => x[0]).map(x => x.join(' ')).join(', ');
    ve(noi, html`<section class="ph-cong"><h3>Cổng đối tác ${c.duoc ? html`<span class="mk-tt ${!c.mo ? 'xam' : c.vao ? 'la' : c.moi ? 'vang' : 'xam'}">${!c.mo ? 'Cổng đang tắt' : c.vao ? 'Đang mở' : c.moi ? 'Đã tạo link, chưa vào' : 'Chưa mời'}</span>` : ''}</h3>
      ${!c.duoc ? html`<p class="mo">Chủ hệ thống hoặc Quản lý dự án mới mời được người phía khách.</p>` : html`<p class="mo">${c.vao ? `Đăng nhập bằng ${c.vao.ten_dang_nhap}, vào lần cuối ${gio(c.vao.vao_luc)}.` : c.moi ? `Link dùng một lần, hết hạn ${gio(c.moi.het_han)}.` : 'Người này xem tiến độ, duyệt và gửi yêu cầu ở một trang riêng, không vào CRM.'}${c.vao && c.moi ? ` Link đặt lại mật khẩu còn hạn tới ${gio(c.moi.het_han)}.` : ''}</p>
        <p class="ph-chia">${chia ? html`Đang chia sẻ: <b>${chia}</b>` : 'Chưa chia sẻ mục nào, khách vào sẽ thấy trang trống.'}</p>
        <div class="ph-cong-nut">${nut('xem', 'nguoi', 'Xem như khách', !c.vao && !c.moi)}${c.mau || !c.mo ? '' : nut('moi', 'chep', c.vao ? 'Link đặt lại mật khẩu' : c.moi ? 'Tạo lại link' : 'Tạo link mời')}${c.vao || c.moi ? nut('thu', 'xoa', 'Thu hồi') : ''}</div>${c.mau ? html`<p class="mo">Đây là người mẫu nên không mời được.</p>` : ''}${c.mo ? '' : html`<p>Cổng đang tắt cho cả công ty, chưa ai phía khách vào được.${c.chu ? '' : ' Chủ hệ thống mới bật được.'}</p>`}${c.chu ? html`<p>${nut('cong', 'khoa', c.mo ? 'Tắt cổng của cả công ty' : 'Bật cổng đối tác', !c.mo)}</p>` : ''}
        <label class="ph-tien"><input type="checkbox" data-c-tien ${c.tien ? 'checked' : ''}><span>Cho khách xem số tiền trong hợp đồng<small class="mo">Áp dụng cho cả dự án, chỉ người quyết định và đầu mối phía khách thấy.</small></span></label>`}</section>`);
    if (!c.duoc) return;
    const goi = (duong, them = {}) => api.post('/tt/api/doi-tac/' + duong, { ...chung, ...them }), lam = { xem: () => open(`/doi-tac#nhu=${id}&da=${chung.da}`, '_blank', 'noopener'),
      moi: async b => { if ((c.moi || c.vao) && !await App.hoi(c.vao ? `Tạo link đặt lại mật khẩu cho ${p().ten}?` : 'Tạo link mới?', { nut: 'Tạo link', giaiThich: c.vao ? 'Chỉ gửi cho đúng người này. Ai cầm link cũng đặt được mật khẩu mới.' : 'Link cũ sẽ không dùng được nữa.' })) return;
        await App.lam(b, async () => { const r = await goi('moi'), link = `${location.origin}/doi-tac#moi=${r.ma}`; await veCong(d, id, p); hienLink(p().ten, link, r); }); },
      cong: async b => { if (await App.hoi(c.mo ? 'Tắt cổng đối tác?' : 'Bật cổng đối tác?', { nut: c.mo ? 'Tắt cổng' : 'Bật cổng', nguy: c.mo, giaiThich: c.mo ? 'Mọi người phía khách ở mọi dự án bị đăng xuất ngay và không vào lại được cho tới khi bật.' : 'Người có link mời sẽ vào được từ internet. Họ chỉ thấy phần đã chia sẻ. Áp dụng cho mọi dự án dịch vụ.' })) await App.lam(b, async () => { await goi('cong', { bat: !c.mo }); await veCong(d, id, p); }, c.mo ? 'Đã tắt cổng' : 'Đã bật cổng'); },
      thu: async b => { if (await App.hoi(`Thu hồi quyền của ${p().ten}?`, { nut: 'Thu hồi', nguy: true, giaiThich: 'Người này bị đăng xuất ngay và link đã gửi không dùng được nữa. Lời duyệt, yêu cầu cũ vẫn giữ.' })) await App.lam(b, async () => { await goi('thu-hoi'); await veCong(d, id, p); }, 'Đã thu hồi'); } };
    for (const b of $$('[data-c]', noi)) b.addEventListener('click', () => lam[b.dataset.c](b));
    /* Bật tiền: xác nhận kèm dấu bản của từng mục trong hộp. Mục đổi tiếp lúc hộp đang mở thì máy chủ trả 409, hỏi lại bằng danh sách mới */
    const mucDoi = r => html`<br><a href="#hop-dong?${r.loai === 'dk' ? 'dk' : 'mo'}=${r.id}" target="_blank" rel="noopener">${r.loai === 'dk' ? 'Điều khoản' : 'Hợp đồng'}: ${r.ten}</a>${r.loai === 'dk' ? (r.nd ? html`<br>${r.nd.length < 300 ? r.nd : r.nd + '…'}` : '') : html`<br>Giá trị: ${r.an_tien ? 'bạn chưa được xem' : r.tien == null ? 'chưa nhập' : fmt.tien(r.tien)}${r.link ? html`, <a href="${r.link}" target="_blank" rel="noopener noreferrer">link bản hợp đồng</a>` : ''}`}`;
    const hoiTien = (doi, lech) => App.hoi('Cho khách xem số tiền?', { nut: doi.length ? 'Đã xem lại, cho xem' : 'Cho xem', giaiThich: html`${lech ? html`<b>Có mục vừa được sửa tiếp nên chưa bật. Dưới đây là số mới nhất.</b><br><br>` : ''}Giá trị hợp đồng, điều khoản thanh toán và link bản hợp đồng sẽ hiện ở cổng.${doi.length ? html`<br><br><b>${doi.length} mục đã sửa số hoặc link từ lần chia gần nhất, khách sẽ thấy bản mới:</b>${doi.map(mucDoi)}<br><br>Mở từng mục, đọc lại rồi hãy bấm.` : ''}` });
    $('[data-c-tien]', noi).addEventListener('change', async e => {
      const o2 = e.target, bat = o2.checked; let doi = c.tien_doi || [], lech = false;
      do {
        if (bat && !await hoiTien(doi, lech)) { o2.checked = false; break; }
        lech = false;
        const xong = await App.lam(o2, async () => {
          try { await goi('tien', { bat, xac_nhan: Object.fromEntries(doi.map(r => [r.khoa, r.dau_ban])) }); } catch (er) { if (er.ma !== 409 || !bat) throw er; doi = (await api.get('/tt/api/doi-tac', chung)).tien_doi || []; lech = true; }
          if (!lech) App.toast(bat ? 'Khách đã xem được số tiền' : 'Đã ẩn số tiền');
        });
        if (!xong) o2.checked = !bat;
      } while (lech);
      await veCong(d, id, p);
    });
  };
  /* Link chỉ hiện đúng một lần này: máy chủ chỉ giữ mã băm */
  const hienLink = (ten, link, r) => { const m = App.modal({ tieuDe: r.dat_lai ? 'Link đặt lại mật khẩu' : `Link mời ${ten}`, than: html`<p>Chép link rồi tự gửi cho ${ten}. Dùng một lần, hết hạn sau ${r.gio} giờ, và chỉ hiện ở đây một lần.</p><textarea readonly rows="3" class="ph-link" aria-label="Link">${link}</textarea><button type="button" class="nut chinh" data-chep>${icon('chep')}Chép link</button>` }); on(m, 'click', '[data-chep]', () => App.chep(link, 'Đã chép link')); $('textarea', m).addEventListener('focus', e => e.target.select()); };
  const suaDt = (p, vai, sau = () => App.lamMoi()) => { const x = p || { vai: 'dau_moi' }, ma = Dv.maMoi();
    App.modal({ tieuDe: p ? 'Sửa người phía khách' : 'Thêm người phía khách', nut: 'Lưu', than: html`<div class="luoi">${o('Tên', html`<input name="ten" maxlength="80" autocomplete="off" value="${x.ten || ''}">`, { bat: true })}${o('Chức danh', html`<input name="chuc" maxlength="80" autocomplete="off" value="${x.chuc || ''}">`)}
      <fieldset class="ca ph-vai-chon"><legend>Vai</legend>${vai.map(v => html`<label><input type="radio" name="vai" value="${v.k}" ${v.k === x.vai ? 'checked' : ''}><span><b>${v.ten}</b><small>${v.y_nghia}</small></span></label>`)}</fieldset>${o('Phụ trách phần nào', html`<input name="phan" maxlength="200" autocomplete="off" value="${x.phan || ''}">`, { ca: true })}</div>`,
      luu: async f => { await api.post('/api/dv/phoi/dt', { ...f, ...(p ? { id: p.id, updated: p.updated } : { ma_gui: ma }) }); App.toast('Đã lưu'); await sau(); } }); };

  /* ---------- Ma trận việc ---------- */
  const o1 = (c, chu) => c ? html`<b class="ph-chu ${c}" title="${chu[c]}">${c}</b>` : '';
  const veMaTran = async (noi, q, el) => {
    let d; const goi = async b => { await api.post('/api/dv/phoi/ma-tran', { ...b, updated: d.updated }); await tai(); };
    const xem = () => { const hp = d.cot.filter(c => c.ben === 'hp'), kh = d.cot.filter(c => c.ben === 'khach'), hai = [['Mình', hp], [Dv.khach(), kh]];
      ve(noi, !d.hang.length ? trong('Chưa có ma trận việc', 'Ghi rõ mỗi nhóm việc thì vai nào làm, vai nào duyệt, để không việc nào bị hai bên tưởng bên kia lo.', d.sua ? html`<button type="button" class="nut" data-mau>${icon('chep')}Dùng mẫu 8 nhóm việc rồi sửa</button>` : '') : html`<p class="ph-giai">${Object.entries(d.chu).map(([k, t]) => html`<span>${o1(k, d.chu)}${t}</span>`)}<span class="mo">Để hai bên thống nhất, không phải phân quyền.</span></p>
        <div class="bang ph-mt"><table><thead><tr><th rowspan="2">Nhóm việc</th><th colspan="${hp.length}">Phía Hải Phong</th><th colspan="${kh.length}" class="ph-vach">Phía ${Dv.khach()}</th></tr><tr>${d.cot.map(c => html`<th class="${c === kh[0] ? 'ph-vach' : ''}">${c.ten.split(',')[0]}</th>`)}</tr></thead><tbody>${d.hang.map((h, i) => html`<tr ${d.sua ? html`data-dong="${i}"` : ''}><th scope="row">${d.sua ? html`<button type="button" class="dv-ten">${h.ten}</button>` : h.ten}${h.soi.map(s => html`<small class="dv-tra">${s}</small>`)}</th>${d.cot.map(c => html`<td class="${c === kh[0] ? 'ph-vach' : ''}">${o1(h.o[c.k], d.chu)}</td>`)}</tr>`)}</tbody></table></div>
        <ul class="ph-mt-dt">${d.hang.map((h, i) => html`<li ${d.sua ? html`data-dong="${i}"` : ''}><b>${h.ten}</b>${h.soi.map(s => html`<small class="dv-tra">${s}</small>`)}<dl>${hai.map(([ten, cot]) => { const co = cot.filter(c => h.o[c.k]).sort((a, b) => 'LDGB'.indexOf(h.o[a.k]) - 'LDGB'.indexOf(h.o[b.k])); return co.length ? html`<dt>${ten}</dt><dd>${co.map(c => html`<span>${o1(h.o[c.k], d.chu)}${c.ten.split(',')[0]}</span>`)}</dd>` : ''; })}</dl></li>`)}</ul>`); };
    const tai = async () => { d = await App.nap(noi, () => api.get('/api/dv/phoi/ma-tran')); xem(); };
    const sua = i => { const h = d.hang[i] || { ten: '', o: {} }, moi = i == null;
      const m = App.modal({ tieuDe: moi ? 'Thêm nhóm việc' : 'Sửa nhóm việc', nut: 'Lưu', than: html`<div class="luoi mot">${o('Nhóm việc', html`<input name="ten" maxlength="80" autocomplete="off" value="${h.ten}">`, { bat: true })}<p class="ph-giai">${Object.entries(d.chu).map(([k, t]) => html`<span>${o1(k, d.chu)}${t}</span>`)}<span class="mo">Bấm lại để bỏ chọn</span></p>${[['Phía Hải Phong', 'hp'], [`Phía ${Dv.khach()}`, 'khach']].map(([t, b]) => html`<fieldset class="ph-vai"><legend>${t}</legend>${d.cot.filter(c => c.ben === b).map(c => html`<div role="group" aria-label="${c.ten}"><span>${c.ten}</span>${Object.entries(d.chu).map(([k, ten]) => html`<label title="${ten}"><input type="checkbox" data-vai="${c.k}" value="${k}" aria-label="${ten}" ${h.o[c.k] === k ? 'checked' : ''}><b class="ph-chu ${k}">${k}</b></label>`)}</div>`)}</fieldset>`)}${moi ? '' : html`<button type="button" class="nut ph-bo" data-bo-dong>${icon('xoa')}Bỏ nhóm việc này</button>`}</div>`,
        luu: async f => { const dong = { ten: f.ten, o: Object.fromEntries($$('[data-vai]:checked', m).map(e => [e.dataset.vai, e.value])) }, hang = d.hang.map(({ ten: t, o: v }) => ({ ten: t, o: v })); if (moi) hang.push(dong); else hang[i] = dong; await goi({ hang }); App.toast('Đã lưu'); } });
      on(m, 'change', '[data-vai]', e => { if (e.checked) for (const k of $$('[data-vai]', e.closest('[role=group]'))) k.checked = k === e; });
      on(m, 'click', '[data-bo-dong]', async () => { if (await App.hoi(`Bỏ "${h.ten}"?`, { nut: 'Bỏ', nguy: true })) await App.lam(null, async () => { await goi({ hang: d.hang.filter((_, n) => n !== i).map(({ ten, o: v }) => ({ ten, o: v })) }); m.dong(); }, 'Đã bỏ'); }); };
    on(noi, 'click', '[data-mau]', b => App.lam(b, () => goi({ mau: true }), 'Đã thêm mẫu. Bấm từng dòng để sửa'));
    on(noi, 'click', '[data-dong]', r => sua(+r.dataset.dong));
    on(el, 'click', '[data-them-mt]', () => sua(null));
    await tai();
  };
})();
