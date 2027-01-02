'use strict';
/* Bản đồ bộ não, phần dùng chung cho bốn thẻ: dữ liệu đã gom, dòng việc, khung chi tiết một mục, ghim, chọn quý, giao việc. Dữ liệu: bo_nao_ke.py */
window.BN = (() => {
  const A = '/tt/api/bo-nao', TT = { c: 'Đã có', d: 'Đề xuất, chờ duyệt', t: 'Còn trống' }, MUC = { gap: 'Gấp', quan: 'Quan trọng', thuong: 'Bình thường', de_sau: 'Để sau', xong: 'Đã xong' }, BUOC = ['Chờ nhận', 'Đang làm', 'Chờ duyệt', 'Đã xong'];
  const MAU = ['#2f62b5', '#1f8f7a', '#e2852a', '#7d68c4', '#2d9bc7', '#c9508a', '#b08a2e', '#4f9a3f', '#d0583f', '#5b6fd6', '#3b8ea5', '#a0629a', '#8a7a3c', '#5f7f9c'];
  /* Bỏ dấu từng chữ một để độ dài không đổi, tô được đúng chỗ khớp */
  const boDau = s => Array.from(String(s).normalize('NFC'), c => { const k = c.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace('đ', 'd'); return k.length === c.length ? k : c; }).join('');
  _i.ghim = 'M9 4h6l-1 6 3 3H7l3-3zM12 13v7'; _i.duong = 'M4 19l5-6 4 3 7-9M15 7h5v5'; _i.cot3 = 'M4 5h4v14H4zM10 5h4v9h-4zM16 5h4v11h-4z'; _i.lan = 'M3 6h9M3 12h14M3 18h7M16 6h5M14 18h7'; _i.hinh = 'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 9h.1'; _i.noi = 'M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1';
  const B = { A, TT, MUC, BUOC, MAU, boDau, D: null, giu: false };

  /* ---- Dữ liệu ---- */
  B.nap = d => {
    B.D = d; B.ds = []; B.theo = Object.create(null);
    for (const b of d.ban) {
      b.muc = []; b.vung.forEach((v, i) => { v.mau = MAU[i % MAU.length]; v.b = b; for (const m of v.muc) { m.v = v; m.b = b; m.k = b.ma + '/' + m.id; m.lien = new Set(m.noi); m.quyet = b.quyet.find(q => q.muc === m.id); b.muc.push(m); B.ds.push(m); B.theo[m.k] = m; } });
      for (const m of b.muc) for (const n of m.noi) B.theo[b.ma + '/' + n]?.lien.add(m.id);
    }
  };
  const HANG = { gap: 0, quan: 1, thuong: 2, de_sau: 3, xong: 4 };
  B.trong = ma => ma ? B.ds.filter(m => m.b.ma === ma) : B.ds;
  B.viec = ma => B.trong(ma).filter(m => m.uu && m.uu.m !== 'xong').sort((a, b) => HANG[a.uu.m] - HANG[b.uu.m] || b.uu.d - a.uu.d || a.ten.localeCompare(b.ten, 'vi'));
  B.di = q => { B.giu = true; App.diToi('bo-nao', Object.fromEntries(Object.entries(q).filter(([, v]) => v))); };
  B.quy = (q, ngan) => q === 'sau' ? 'Để sau' : ngan ? `Q${q[5]}/${q.slice(0, 4)}` : `Quý ${q[5]}/${q.slice(0, 4)}`;
  B.con = han => { const n = soNgay(B.D.nay, han); return n < 0 ? `Quá ${-n} ngày` : n === 0 ? 'Hôm nay' : n <= 45 ? `Còn ${n} ngày` : fmt.ngay(han); };

  /* Khung CRM vẽ màn ở ngoài trang rồi mới gắn vào: việc cần đo kích thước, cuộn, đặt con trỏ phải chờ gắn xong */
  B.ganXong = (el, lam) => { let n = 0; const xem = () => { if (el.isConnected) lam(); else if (n++ < 80) setTimeout(xem, 25); }; xem(); };
  /* Màn đang hiện tự vẽ lại sau khi lưu; chỉ nhận màn đã gắn, vì khung CRM có thể vẽ ngầm rồi bỏ */
  B.khiDoi = (el, lam, moTai = B.mo) => B.ganXong(el, () => { B.doi = lam; B.moTai = moTai; });

  /* ---- Mảnh dùng lại ---- */
  B.cham = t => html`<i class="bn-cham ${t}" title="${TT[t]}"></i>`;
  B.nhanMuc = m => html`<span class="bn-mu ${m}">${MUC[m]}</span>`;
  B.logo = b => b.logo ? html`<img class="bn-logo" src="${b.logo}" alt="">` : html`<span class="bn-logo">${icon('nao')}</span>`;
  /* Một dòng việc; bấm vào mở khung chi tiết */
  B.dong = (m, { da = true, vung = true, lyDo = 1 } = {}) => html`<button type="button" class="bn-dong ${m.uu?.m || m.tt}" data-muc="${m.k}">${m.uu ? html`<i class="bn-vach ${m.uu.m}" aria-hidden="true"></i>` : B.cham(m.tt)}<span><b>${m.ten}</b>${da || vung || !m.uu ? html`<small>${[da && m.b.ten, vung && m.v.ten].filter(Boolean).join(' · ') || TT[m.tt]}</small>` : ''}${m.uu && lyDo ? html`<em>${m.uu.ly.slice(0, lyDo).join(' · ')}</em>` : ''}</span>${m.uu?.viec ? html`<u class="bn-ai" title="Đã giao ${m.uu.viec.ai}">${chuDau(m.uu.viec.ai, 'be')}</u>` : m.uu?.han ? html`<time class="${soNgay(B.D.nay, m.uu.han) <= 7 ? 'gan' : ''}">${B.con(m.uu.han)}</time>` : ''}</button>`;

  /* Bản đồ bài học: câu nhắc bằng lời thường, xếp theo lúc Chủ hệ thống cần tới, để không phải dò từng chấm */
  B.docTruoc = b => { const t = b.tom, n = B.viec(b.ma).length; return html`<header><div><h2>Bạn nên nhớ</h2><p class="mo">Bấm một câu để xem chuyện đã xảy ra.</p></div></header>
    ${t.nhac.map(k => k.bai.length ? html`<h3 class="bn-khi">${k.ten}</h3>${k.bai.map(d => html`<button type="button" class="bn-dong" data-muc="${b.ma}/${d.id}"><span>${d.cau}</span></button>`)}` : '')}
    <section class="bn-tom"><h3>Cả kho bài học</h3><p><b>${t.may}</b> bài máy tự chặn, không cần nhớ</p><p><b>${t.nho}</b> bài còn phải nhớ, phần lớn của đội kỹ thuật</p><p><b>${t.lap}</b> bài đã gặp lại từ hai lần</p><p class="mo">Tự đổi theo mỗi bản đưa lên, không ai phải nhập.</p></section>
    <a class="nut bn-het" href="#phong-lap-trinh?the=kinh-nghiem">Xem cả kho${icon('phai')}</a>${n ? html`<button type="button" class="nut bn-het" data-xem="uu-tien">${n} bài chưa có gì chặn${icon('phai')}</button>` : ''}`; };

  /* ---- Khung chi tiết ---- */
  B.chiTiet = m => {
    const u = m.uu, v = u?.viec, q = m.quyet, lien = [...m.lien].map(i => B.theo[m.b.ma + '/' + i]).filter(Boolean).sort((a, b) => (a.tt === 'c') - (b.tt === 'c'));
    return html`<div class="bn-ct" data-ct="${m.k}"><p class="bn-ct-dau">${B.logo(m.b)}<span>${m.b.ten} · ${m.v.ten}</span></p><h2>${m.ten}</h2><p class="bn-ct-nhan">${u && u.m !== 'xong' ? B.nhanMuc(u.m) : ''}<span class="bn-nhan-tt ${m.tt}">${TT[m.tt]}</span>${m.them_luc ? html`<span class="bn-moi">Mới thêm ${fmt.ngayNgan(m.them_luc)}</span>` : m.doi_luc ? html`<span class="bn-moi">Vừa đổi ${fmt.ngayNgan(m.doi_luc)}</span>` : ''}</p>
      <p class="bn-ct-mo">${m.mo || 'Mục này chưa có mô tả.'}</p>
      ${q ? html`<section class="bn-quyet"><h3>${q.hoi}</h3>${q.cham ? html`<p><b>Nếu chậm:</b> ${q.cham}</p>` : ''}${q.khuyen ? html`<p><b>Đề xuất:</b> ${q.khuyen}</p>` : ''}</section>` : ''}
      ${u && u.m !== 'xong' ? html`<section><h3>Vì sao xếp ${MUC[u.m].toLowerCase()}</h3><ul class="bn-ly">${u.ly.map(l => html`<li>${l}</li>`)}</ul></section>
      <section class="bn-chinh"><div><h3>Mức ưu tiên</h3><div class="bn-doan" role="group" aria-label="Mức ưu tiên">${[[0, 'Theo gợi ý'], [1, 'Ưu tiên'], [-1, 'Để sau']].map(([g, t]) => html`<button type="button" data-ghim="${g}" aria-pressed="${String(u.ghim === g)}">${t}</button>`)}</div></div>
        <label><h3>Làm vào quý</h3><select data-chang><option value="">Gợi ý${u.chot ? '' : ': ' + B.quy(u.chang)}</option>${[...B.D.quy, 'sau'].map(k => html`<option value="${k}" ${u.chot && u.chang === k ? 'selected' : ''}>${B.quy(k)}</option>`)}</select></label></section>` : ''}
      ${v ? html`<section class="bn-phieu"><h3>Phiếu giao việc</h3><div>${chuDau(v.ai, 'be')}<span><b>${v.ai}</b><small class="${v.tre ? 'tre' : ''}">${BUOC[v.tt]}, hạn ${fmt.ngay(v.han)}${v.tre ? ', đang trễ' : ''}</small></span><button type="button" class="nut be" data-phieu="${v.id}">Mở phiếu</button><button type="button" class="nut-icon" data-bo-noi aria-label="Bỏ nối phiếu này" title="Bỏ nối. Phiếu vẫn còn ở Giao việc">${icon('dong')}</button></div></section>` : ''}
      <div class="bn-ct-nut">${v ? '' : html`<button type="button" class="nut ${u ? 'chinh' : ''}" data-giao>${icon('viec')}Giao việc này</button>`}${m.link ? html`<a class="nut" href="${m.link}" target="_blank" rel="noopener noreferrer">Mở nguồn${icon('phai')}</a>` : ''}<button type="button" class="nut" data-chep>${icon('noi')}Chép link</button></div>
      ${lien.length ? html`<section><h3>Liên quan ${lien.length} mục</h3><div class="bn-noi">${lien.map(n => html`<button type="button" data-muc="${n.k}">${B.cham(n.tt)}<span>${n.ten}</span><small>${n.v.ten}</small></button>`)}</div></section>` : ''}</div>`;
  };
  /* Gắn thao tác cho một khung chi tiết. mo(k): mở mục liên quan; veLai(): vẽ lại khung sau khi đổi */
  B.gan = (host, { mo, veLai }) => {
    const cua = b => B.theo[b.closest('[data-ct]').dataset.ct];
    on(host, 'click', '.bn-ct [data-muc]', b => mo(b.dataset.muc));
    on(host, 'click', '[data-ghim]', (b) => { const m = cua(b), g = +b.dataset.ghim; if (g !== m.uu.ghim) B.luu(m, { ghim: g }, g > 0 ? 'Đã đưa lên ưu tiên' : g < 0 ? 'Đã để sau' : 'Đã về gợi ý của CRM').finally(veLai); });
    on(host, 'change', '[data-chang]', s => { const m = cua(s); B.luu(m, { chang: s.value }, s.value ? `Đã chốt ${B.quy(s.value).toLowerCase()}` : 'Đã về gợi ý của CRM').finally(veLai); });
    on(host, 'click', '[data-chep]', b => App.chep(`${location.origin}/admin/bo-nao?muc=${encodeURIComponent(cua(b).k)}`, 'Đã chép link'));
    on(host, 'click', '[data-giao]', b => App.lam(b, () => B.giao(cua(b), veLai)));
    on(host, 'click', '[data-phieu]', b => App.lam(b, async () => { await B.taiViec(); MT.moViec(+b.dataset.phieu); }));
    on(host, 'click', '[data-bo-noi]', async b => { const m = cua(b); if (await App.hoi('Bỏ nối phiếu này?', { nut: 'Bỏ nối', giaiThich: 'Phiếu vẫn còn ở Giao việc, chỉ không hiện ở mục này nữa.' })) B.noiViec(m, 0).then(veLai, e => App.toast(e.message, 'loi')); });
  };
  B.mo = k => {
    const m = B.theo[k]; if (!m) return App.toast('Mục này không còn trên bản đồ', 'loi');
    let nay = k; const cu = [], d = App.modal({ tieuDe: 'Chi tiết', keo: true, rong: 'bn-keo', than: B.chiTiet(m) }), than = $('.than', d);
    const veLai = () => { ve(than, html`${cu.length ? html`<button type="button" class="nut be bn-lui" data-lui>${icon('trai')}Mục trước</button>` : ''}${B.chiTiet(B.theo[nay])}`); };
    B.gan(d, { mo: i => { cu.push(nay); nay = i; veLai(); than.scrollTop = 0; }, veLai });
    on(d, 'click', '[data-lui]', () => { nay = cu.pop(); veLai(); });
  };

  /* ---- Lưu ---- */
  const nhan = r => { for (const m of B.trong(r.ma)) { const u = r.xep[m.id]; if (u) m.uu = u; else delete m.uu; } B.doi?.(); };
  /* Lưu lần lượt: kéo hai lần liền mà lượt trước trả về trễ thì không đè lượt sau */
  let hang = Promise.resolve(); const gui = (d, o) => { const r = hang.then(() => api.post(A + d, o)); hang = r.catch(() => { }); return r; };
  B.luu = async (m, o, bao) => { try { nhan(await gui('/ke', { ma: m.b.ma, muc: m.id, ...o })); if (bao) App.toast(bao); } catch (e) { App.toast(e.message, 'loi'); } };
  B.noiViec = async (m, viec_id) => nhan(await gui('/noi-viec', { ma: m.b.ma, muc: m.id, viec_id }));
  B.taiViec = async () => { const s = App.pages['muc-tieu']?._sau; if (s) await taiJs(s); };
  B.giao = async (m, xong) => {
    await B.taiViec(); const q = m.quyet;
    await MT.giao({ ten: m.ten.slice(0, 120), mo_ta: [`Từ Bản đồ bộ não, ${m.b.ten}, ${m.v.ten}.`, m.mo, q && `Cần quyết: ${q.hoi}${q.khuyen ? ` Đề xuất: ${q.khuyen}` : ''}`, m.b.link && m.link?.startsWith(m.b.link) ? '' : m.link].filter(Boolean).join('\n').slice(0, 2000), xong_khi: q ? `Đã quyết: ${q.hoi}`.slice(0, 200) : '', han: m.uu?.han >= homNay() && m.uu.han <= congNgay(homNay(), 365) ? m.uu.han : '', uu: m.uu?.m === 'gap',
      sau: async id => { await B.noiViec(m, id); xong?.(); } });
  };
  return B;
})();
