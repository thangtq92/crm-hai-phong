'use strict';
/* Trợ lý chuyên môn, tab Dùng skill: gõ việc cần làm thì gợi ý skill, bấm một skill thì mở phiếu giao việc bên phải (điện thoại: cả màn).
   Chữ đang gõ tự lưu trên máy theo từng skill. Tc.TAB.dung.mo(mã, {hm}) mở thẳng phiếu của một skill. */
(() => {
  const AI = ['claude', 'gpt', 'gemini'], TU_THUA = new Set(['cho', 'cua', 'mot', 'can', 'viec', 'lam', 'toi', 'giup', 'cac', 'nhung', 'theo', 'voi', 'trong', 'duoc', 'la', 'va', 'de']);
  const S = { q: '', chon: '', hm: '' };
  let E, dong1 = null;

  /* ---------- Gợi ý theo chữ gõ ---------- */
  const tuCua = s => Tc.khongDau(s).split(/[^a-z0-9]+/).filter(t => t.length > 1 && !TU_THUA.has(t));
  const trung = (chu, tu) => { const t = Tc.khongDau(chu), o = t.split(/[^a-z0-9]+/); return tu.reduce((n, x) => n + (o.includes(x) ? 1 : x.length > 2 && o.some(y => y.startsWith(x)) ? .7 : 0), 0); };
  const goiY = q => {
    const tu = tuCua(q); if (!tu.length) return [];
    return Tc.d().skill.filter(s => s.bat).map(s => { const mau = (s.viec_mau || []).map(m => [trung(m, tu), m]).sort((a, b) => b[0] - a[0])[0] || [0, '']; return { s, mau: mau[0] ? mau[1] : '', d: trung(s.ten, tu) * 3 + mau[0] * 2 + trung(s.vai_tro, tu) }; }).filter(x => x.d >= .7).sort((a, b) => b.d - a.d).slice(0, 5);
  };

  /* ---------- Danh sách skill ---------- */
  const the = s => html`<article class="tc-the" data-id="${s.ma}"><button type="button" data-skill="${s.ma}" aria-pressed="${String(S.chon === s.ma)}"><i class="tc-hinh ${s.tang}">${icon(Tc.hinhTang(s.tang))}</i><span><b>${s.ten}</b><small>${s.vai_tro}</small></span>${s.dem ? html`<em class="so" title="Số lượt đã chạy">${fmt.so(s.dem)} lượt</em>` : ''}</button></article>`;
  const veDs = () => {
    const d = Tc.d(), bat = d.skill.filter(s => s.bat), gy = goiY(S.q), noi = $('[data-tang]', E);
    if (!bat.length) return veEm(noi, html`<div class="khoi">${trong('Chưa có skill nào', d.quyen.ql ? 'Nhập gói skill ở Kho bối cảnh, hoặc bật skill ở tab Bộ skill.' : 'Nhờ quản lý dự án nhập gói skill rồi quay lại.', d.quyen.ql ? html`<button type="button" class="nut chinh" data-sang="kho">Mở Kho bối cảnh</button>` : '')}</div>`);
    veEm(noi, html`${S.q.trim() ? html`<section class="tc-goi" id="tc-goi-y"><h2>${gy.length ? 'Hợp nhất với việc của bạn' : 'Chưa thấy skill nào khớp'}</h2>${gy.length ? html`<div>${gy.map((x, i) => html`<button type="button" data-skill="${x.s.ma}" data-khoa="gy-${x.s.ma}" data-mau="${x.mau}" class="${i ? '' : 'nhat'}"><i class="tc-hinh ${x.s.tang}">${icon(Tc.hinhTang(x.s.tang))}</i><span><b>${x.s.ten}</b><small>${x.mau ? `Ví dụ: ${x.mau}` : x.s.vai_tro}</small></span>${i ? '' : html`<kbd>Enter</kbd>`}</button>`)}</div>` : html`<p class="mo">Thử từ ngắn hơn, hoặc chọn trong danh sách dưới đây.</p>`}</section>` : ''}
      ${Tc.TANG.map(([ma, ten, , mo]) => { const ds = bat.filter(s => s.tang === ma); return ds.length ? html`<section class="tc-tang" data-khoa="${ma}"><header><h2>${ten}</h2><p>${mo}</p></header><div class="tc-luoi">${ds.map(the)}</div></section>` : ''; })}`);
  };

  /* ---------- Phiếu giao việc ---------- */
  const khoaNhap = ma => 'tc-nhap-' + ma;
  const docNhap = ma => { try { return JSON.parse(nho.lay(khoaNhap(ma))) || {}; } catch { return {}; } };
  const congSan = () => { const ds = Tc.d().cong.filter(c => c.san); return ds.length ? ds : Tc.d().cong.filter(c => c.ma === 'chep'); };
  /* Nối Claude rồi thì nhớ lựa chọn ở ô riêng: ai từng chọn chép tay lúc chưa nối vẫn được chuyển sang gửi tự động */
  const oNho = k => Tc.d().tu_gui ? k + '-gui' : k;
  const macDinh = () => {
    const san = congSan().map(c => c.ma), co = k => san.includes(nho.lay(oNho(k))) ? nho.lay(oNho(k)) : '', ai = san.filter(m => AI.includes(m));
    const lam = co('tc-cong-lam') || ai[0] || (Tc.d().tu_gui ? 'phien' : san[0]) || 'chep', kiem = co('tc-cong-kiem') || ai.find(m => m !== lam) || lam;
    return { lam, kiem };
  };
  const oMot = (f, gt) => o(f.ten, html`<textarea data-vao="${f.k}" rows="2" maxlength="20000" placeholder="${f.goi_y || ''}">${gt || ''}</textarea>`, { bat: f.bat_buoc });
  const hinhLuong = n => html`<i class="tc-mini n${n}" aria-hidden="true"><u></u><span><u></u>${n === 3 ? html`<u></u>` : ''}</span><u></u><u class="n"></u></i>`;
  const phieu = (s, n, c) => html`<form class="tc-phieu" novalidate data-phieu="${s.ma}">
    <header><i class="tc-hinh ${s.tang}">${icon(Tc.hinhTang(s.tang))}</i><div><h2>${s.ten}</h2><small>${s.vai_tro}</small></div><button type="button" class="nut-icon" data-dong-phieu aria-label="Đóng phiếu">${icon('dong')}</button></header>
    <div class="tc-phieu-than">
      ${s.viec_mau?.length ? html`<div class="tc-mau" role="group" aria-label="Câu mẫu, chạm để điền">${s.viec_mau.slice(0, 5).map(m => html`<button type="button" data-cau="${m}">${m}</button>`)}</div>` : ''}
      ${o('Bạn cần gì', html`<textarea name="de" rows="3" maxlength="4000" placeholder="Viết như nhắn cho đồng nghiệp: làm gì, cho ai, dùng ở đâu">${n.de || ''}</textarea>`, { bat: true })}
      ${(s.dau_vao || []).map(f => oMot(f, n.vao?.[f.k]))}
      ${Tc.chuoiO(s)}
      <p class="tc-luu mo" data-luu role="status"></p>
      <fieldset class="tc-chon-luong"><legend>Kiểm chéo</legend>${[[3, '3 luồng', 'Hai người kiểm riêng, không thấy bài của nhau'], [2, '2 luồng', 'Một người kiểm cả hai phần, nhanh và rẻ hơn']].map(([v, t, g]) => html`<label><input type="radio" name="so_luong" value="${v}" ${(n.so_luong || 3) === v ? 'checked' : ''}><span>${hinhLuong(v)}<b>${t}</b><small>${g}</small></span></label>`)}</fieldset>
      <div class="tc-cong-chon">${o('AI làm', chon('cong_lam', congSan().map(x => [x.ma, x.ten]), c.lam))}${o('AI kiểm', chon('cong_kiem', congSan().map(x => [x.ma, x.ten]), c.kiem))}</div>
      <p class="tc-cong-ghi mo" data-cong-ghi></p>
      ${s.ctx?.length ? html`<details class="tc-ctx"><summary>${icon('kho')}<span>Bối cảnh gửi kèm: <b>${s.ctx.filter(x => !x.mat || x.cho_ai).length} tệp</b></span>${icon('xuong')}</summary><ul>${s.ctx.map(x => html`<li class="${x.mat && !x.cho_ai ? 'bo' : ''}">${icon(x.mat && !x.cho_ai ? 'khoa' : 'xong')}<span>${x.ten}</span>${x.mat ? Tc.chip(x.cho_ai ? 'Nội bộ, đã mở cho AI' : 'Nội bộ, không gửi', x.cho_ai ? 'cam' : 'xam') : ''}</li>`)}</ul></details>` : ''}
      <div data-canh></div>
    </div>
    <footer><div class="tc-gia" data-gia aria-live="polite"></div><button type="submit" class="nut chinh" ${Tc.dung() ? '' : 'disabled'}>Chạy</button></footer></form>`;

  const congGhi = (f, el) => {
    const lam = $('[name=cong_lam]', f).value, kiem = $('[name=cong_kiem]', f).value, dong = Tc.d().cong.filter(c => !c.san && AI.includes(c.ma)), noi = $('[data-cong-ghi]', f);
    ve(noi, lam === 'chep' || kiem === 'chep' ? 'Cổng chép tay: bạn chép từng lệnh sang AI đang dùng rồi dán kết quả về. Không cần khóa.' : lam === 'phien' || kiem === 'phien' ? Tc.d().tu_gui ? 'CRM tự mở phiên Claude làm việc này, kết quả tự về. Tính vào gói Claude đang dùng.' : 'Phiên Claude Code hoặc Cowork đang mở sẽ lấy việc này về làm.' : lam === kiem ? html`Người làm và người kiểm đang dùng chung một AI.${dong.length && Tc.ql() ? html` <button type="button" class="tc-lien" data-sang="cong">Mở thêm cổng</button> để hai bên khác nhau.` : ''}` : 'Người kiểm dùng AI khác người làm nên khó cùng sai một chỗ.');
  };
  const than = f => ({ skill: f.dataset.phieu, de: $('[name=de]', f).value.trim(), dau_vao: Object.fromEntries($$('[data-vao]', f).filter(t => !t.closest('.o').hidden).map(t => [t.dataset.vao, t.value.trim()])), so_luong: +$('[name=so_luong]:checked', f).value, cong_lam: $('[name=cong_lam]', f).value, cong_kiem: $('[name=cong_kiem]', f).value, ...Tc.chuoiThan(f) });

  const ganPhieu = (goc, s, dong) => {
    const f = $('.tc-phieu', goc), ma = Dv.maMoi(); let luotUoc = 0, daGui = false;
    const cao = t => { if (CSS.supports('field-sizing', 'content')) return; t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight + 2, 320) + 'px'; };
    const luu = () => { if (daGui) return; const b = than(f), co = b.de || Object.values(b.dau_vao).some(Boolean); nho.dat(khoaNhap(s.ma), co ? JSON.stringify({ de: b.de, vao: b.dau_vao, so_luong: b.so_luong, luc: Date.now() }) : ''); ve($('[data-luu]', f), co ? html`${icon('xong')}Đã giữ bản nháp trên máy này<button type="button" class="tc-lien" data-xoa-nhap>Xóa nháp</button>` : ''); };
    const uoc = async () => {
      const l = ++luotUoc, b = than(f), g = $('[data-gia]', f), h = Tc.d().han || {}; g.classList.add('dang');
      const r = await Tc.post('/uoc', { ...Tc.chuoiUoc(s, b), ...(S.hm ? { hm_id: +S.hm } : {}) }).catch(e => ({ loi: e.message })); if (l !== luotUoc || !f.isConnected) return; g.classList.remove('dang');
      const tay = [b.cong_lam, b.cong_kiem].every(c => !AI.includes(c)), con = h.tran_lan ? `hôm nay ${h.lan || 0}/${h.tran_lan} lượt` : '', tien = h.tran_usd ? `${Tc.usd(h.usd || 0)} trên ${Tc.usd(h.tran_usd)}` : '';
      veEm(g, r.loi ? html`<b class="qua-han">${r.loi}</b>` : html`<b>${tay ? 'Không tốn tiền API' : r.usd == null ? 'Chưa nhập giá' : `Khoảng ${Tc.usd(r.usd)}${b.chuoi ? ' mỗi bước' : ''}`}</b><small>${[!tay && r.cao > r.usd ? `cao nhất ${Tc.usd(r.cao)}` : '', con, tay ? '' : tien].filter(Boolean).join(', ')}</small>${h.tran_usd && !tay ? html`<i class="tc-tran" aria-hidden="true"><u style="transform:scaleX(${Math.min(1, (h.usd || 0) / h.tran_usd)})"></u></i>` : ''}`);
      const canh = [...(r.ctx_bo?.length ? [html`Không gửi cho AI vì là tệp nội bộ: ${r.ctx_bo.map(x => x.ten || x.ma).join(', ')}.`] : []), ...(r.canh || []).map(Tc.chuCua).filter(c => !(r.ctx_bo?.length && /tệp nội bộ/.test(c)) && !/dùng chung một AI/.test(c))];
      veEm($('[data-canh]', f), canh.length ? html`<div class="nhac vang tc-canh">${icon('canh')}<ul>${canh.map(c => html`<li>${c}</li>`)}</ul></div>` : '');
    };
    const uocTre = tre(uoc, 600), luuTre = tre(luu, 400);
    f.addEventListener('input', e => { if (e.target.tagName === 'TEXTAREA') { cao(e.target); e.target.closest('.o')?.classList.remove('tc-thieu'); } luuTre(); uocTre(); });
    on(f, 'change', '[name=cong_lam], [name=cong_kiem]', x => { nho.dat(oNho(x.name.replace('_', '-').replace('cong', 'tc-cong')), x.value); congGhi(f); uoc(); });
    on(f, 'click', '[data-cau]', b => { const t = $('[name=de]', f), cu = t.value; t.value = b.dataset.cau; cao(t); t.focus(); luu(); uocTre(); if (cu.trim() && cu.trim() !== b.dataset.cau) App.toast('Đã thay bằng câu mẫu', 'ok', { nut: [['Lấy lại chữ cũ', () => { t.value = cu; cao(t); luu(); }]], lau: 5000 }); });
    on(f, 'click', '[data-xoa-nhap]', () => { $$('textarea', f).forEach(t => { t.value = ''; t.style.height = ''; }); luu(); uocTre(); $('[name=de]', f).focus(); });
    on(f, 'click', '[data-dong-phieu]', () => dong());
    f.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); f.requestSubmit(); } });
    f.addEventListener('submit', e => {
      e.preventDefault(); e.stopPropagation(); const b = than(f);
      const thieu = [!b.de && $('[name=de]', f), ...Tc.chuoiCan(s, b).filter(x => x.bat_buoc && !b.dau_vao[x.k]).map(x => $(`[data-vao="${CSS.escape(x.k)}"]`, f))].filter(Boolean);
      thieu.forEach(t => t.closest('.o').classList.add('tc-thieu'));
      if (thieu.length) { thieu[0].focus(); return App.toast(`Còn ${thieu.length} ô cần điền`, 'loi'); }
      App.lam($('footer .chinh', f), async () => { const { id } = await Tc.post('/luot', { ...b, ...(S.hm ? { hm_id: +S.hm } : {}), ma_gui: ma }); daGui = true; nho.dat(khoaNhap(s.ma), ''); dong(); await Tc.moLuot(id); Tc.nap().then(() => { Tc.veDem?.(); veDs(); }).catch(() => { }); });
    });
    Tc.chuoiGan(f, s, docNhap(s.ma).vao || {}, oMot, () => { luu(); uoc(); });
    $$('textarea', f).forEach(cao); congGhi(f); uoc(); if (docNhap(s.ma).de) luu();
    on(f, 'click', '[data-sang]', b => { if (goc.closest('dialog')) dong(); Tc.sangTab(b.dataset.sang); });
  };

  /* Phiếu dính theo trang: cao vừa đúng phần màn hình còn lại để nút Chạy luôn thấy */
  const vuaMan = () => { const p = E?.isConnected && !E.hidden && $('[data-ben] .tc-phieu', E); if (p) p.style.maxHeight = Math.max(360, innerHeight - Math.max(16, p.parentElement.getBoundingClientRect().top) - 16) + 'px'; };
  for (const ev of ['scroll', 'resize']) addEventListener(ev, () => requestAnimationFrame(vuaMan), { passive: true });
  const danhDau = () => { $$('[data-skill]', E).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.skill === S.chon))); };
  const dongPhieu = () => { const cu = S.chon; S.chon = ''; dong1?.(); dong1 = null; E.firstElementChild.classList.remove('co-phieu'); ve($('[data-ben]', E), ''); danhDau(); history.replaceState(history.state, '', '#tro-ly-cm'); $(`.tc-the [data-skill="${CSS.escape(cu)}"]`, E)?.focus({ preventScroll: true }); };
  const mo = (ma, { cau = '' } = {}) => {
    const s = Tc.skill(ma); if (!s) return App.toast('Skill này không còn nữa', 'loi');
    if (S.chon === ma && $('.tc-phieu', dong1 ? document : E)) return;
    const n = docNhap(ma); if (cau && !n.de) n.de = cau;
    dong1?.(); dong1 = null; S.chon = ma; danhDau(); history.replaceState(history.state, '', `#tro-ly-cm?skill=${encodeURIComponent(ma)}${S.hm ? '&hm=' + S.hm : ''}`);
    if (dienThoai()) {
      const d = App.modal({ tieuDe: s.ten, keo: true, rong: 'tc-keo', than: html`<div data-ben></div>` });
      /* form nằm trong form thì trình duyệt bỏ: thay phần thân của hộp bằng phiếu */
      const h = $('form', d); h.replaceWith(ve(document.createElement('div'), phieu(s, n, macDinh()))); d.lastElementChild.className = 'tc-hop';
      ganPhieu(d, s, () => d.dong()); const dong = () => { if (d.open) d.dong(); }; dong1 = dong; d.addEventListener('close', () => { if (dong1 === dong) { dong1 = null; S.chon = ''; danhDau(); } });
      return;
    }
    const ben = $('[data-ben]', E); E.firstElementChild.classList.add('co-phieu'); ve(ben, phieu(s, n, macDinh())); ganPhieu(ben, s, dongPhieu); vuaMan();
    $('[name=de]', ben).focus({ preventScroll: true }); $(`.tc-the [data-skill="${CSS.escape(ma)}"]`, E)?.scrollIntoView({ block: 'nearest', behavior: document.documentElement.classList.contains('nhe') ? 'auto' : 'smooth' });
  };

  Tc.TAB.dung = {
    ten: 'Dùng skill', mo,
    dung(el, q) {
      E = el; dong1 = null; S.hm = /^\d+$/.test(q.hm || '') ? q.hm : ''; const ma = q.skill || S.chon; S.chon = '';
      ve(el, html`<div class="tc-dung"><div class="tc-trai"><div class="tc-hoi"><label for="tc-hoi">Bạn cần việc gì?</label><div>${icon('tim')}<input id="tc-hoi" type="search" autocomplete="off" enterkeyhint="go" maxlength="300" placeholder="Ví dụ: viết bài LinkedIn về dự án vừa bàn giao" value="${S.q}"></div></div><div data-tang></div></div><aside class="tc-ben" data-ben aria-label="Phiếu giao việc"></aside></div>`);
      veDs();
      on(el, 'input', '#tc-hoi', tre(i => { S.q = i.value; veDs(); danhDau(); }, 120));
      on(el, 'keydown', '#tc-hoi', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); S.q = i.value; const g = goiY(S.q)[0]; if (g) mo(g.s.ma, { cau: S.q }); } if (e.key === 'ArrowDown') { const b = $('.tc-goi button, .tc-the button', el); if (b) { e.preventDefault(); b.focus(); } } });
      on(el, 'keydown', '.tc-goi button', (b, e) => { const k = { ArrowDown: b.nextElementSibling, ArrowUp: b.previousElementSibling || $('#tc-hoi', el) }[e.key]; if (k) { e.preventDefault(); k.focus(); } });
      on(el, 'click', '[data-skill]', b => { const cau = b.closest('.tc-goi') ? S.q.trim() : ''; mo(b.dataset.skill, { cau: cau.split(/\s+/).length > 3 ? cau : '' }); });
      on(el, 'click', '[data-tang] [data-sang]', b => Tc.sangTab(b.dataset.sang));
      if (ma && Tc.skill(ma)) setTimeout(() => { if (el.isConnected && !el.hidden) mo(ma); });
    },
    lai() { if (E?.isConnected) { veDs(); danhDau(); } },
  };
})();
