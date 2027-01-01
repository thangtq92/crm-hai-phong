'use strict';
/* Sân khấu của màn Văn phòng Agent. Dùng nguyên mặt bằng, bối cảnh, máy vẽ của Văn phòng 5D (vp-*.js); chỉ đổi tên phòng và ai ngồi đâu.
   Agent có việc thì gõ máy, việc đang chờ thì sang Phòng chờ, chưa có việc thì ngồi tại chỗ. Không có đi lại ngẫu nhiên. */
(() => {
  const VP = window.VP, MAU = { cn: '#4FA3FF', mkt: '#F2B84B', media: '#B79CFF', qc: '#45D0D8' };
  /* Phòng trong hình: id giữ như vp-mat-bang.js để bối cảnh nhiều tầng đặt đúng chỗ. d: phòng AI, tat: nơi ngồi của người chưa khai ở CHO */
  const O = { gd: ['Ban điều hành', '', 'Bốn Leader: nhận việc, chia việc, gom báo cáo cho bạn.'], mkt: ['Marketing, chiến lược', 'mkt', 'Nghiên cứu ngành, lập chiến dịch, chăm khách, đo lường, kiểm duyệt.'], media: ['Marketing, nội dung', 'mkt', 'Bài viết, website, thiết kế, soạn tin trả lời khách.'],
    it: ['Quảng cáo, trực số', 'qc', 'Gắn mã đo, lên camp, trực số hằng ngày, tính lãi thật.'], hop2: ['Công nghệ, thiết kế', 'cn', 'Chia việc, canh hạn mức AI, làm rõ yêu cầu, trải nghiệm, cấu trúc, giao diện.'], vh: ['Công nghệ, xây dựng', 'cn', 'Viết mã, kiểm thử, bảo mật, đưa lên, sơ cứu sự cố.'], sale: ['Media, xưởng video', 'media', 'Từ mẫu thắng, kịch bản, dựng phim tới đăng kênh và làm ấn phẩm. Thợ landing và người ra đề bài video của Marketing ngồi cùng.'],
    hop1: ['Quảng cáo, mẫu và ngân sách', 'qc', 'Chọn hàng, soi mẫu, lập kế hoạch, viết mẫu, soát chính sách.'], tra: ['Phòng chờ', '', 'Agent đang giữ việc chờ duyệt hoặc chờ người khác.'], le: ['Sảnh, đón khách', 'mkt', 'Lối vào văn phòng, nơi tiếp nhận khách mới.'] };
  const NHAN = { mkt: 'Marketing', media: 'Nội dung', it: 'Trực số', hop2: 'Thiết kế', vh: 'Công nghệ', sale: 'Media', hop1: 'Quảng cáo', le: 'Sảnh' }; // tên ngắn trên hình, chấm màu cho biết của phòng nào
  const TAT = { cn: 'vh', mkt: 'mkt', media: 'sale', qc: 'hop1' }, CHO = Object.fromEntries(Object.entries({
    gd: 'truong mkt-truong media-truong qc-truong', hop2: 'phan-tich-nghiep-vu trai-nghiem kien-truc thiet-ke dieu-phoi canh-han-muc', media: 'mkt-bien-tap mkt-website mkt-thiet-ke mkt-soan-tin', it: 'qc-gan-ma qc-len-camp qc-truc-so qc-lai-that', le: 'mkt-tiep-nhan', sale: 'mkt-video media-lam-landing',
  }).flatMap(([p, m]) => m.split(' ').map(i => [i, p])));
  /* Vai có gương mặt nữ trong hình dt-<mã>.svg, để dáng người khớp với mặt */
  const NU = new Set('pho-chat-luong dieu-phoi phan-tich-nghiep-vu thiet-ke lap-trinh-man bao-mat canh-han-muc mkt-nghien-cuu mkt-website mkt-thiet-ke mkt-cham-khach mkt-tiep-nhan media-truong media-soi-kenh media-xay-kenh media-anh media-dung-phim media-kiem-hinh media-lam-anh media-lam-landing media-lam-slide qc-truong qc-chon-hang qc-soi-mau qc-ke-hoach qc-len-camp qc-lai-that'.split(' '));
  const NHO = window.CanhNho('van-phong-ai', () => 'hp-va-canh-' + (App.me?.id || ''), () => VP.BOI_CANH, 'ngang');

  VP.vanPhongAi = (cho0, d0, { TT, XEP, dem }) => {
    let cho = cho0, hong = false, d = d0, SAN = null, chon = null, loc = ''; const PHONG = VP.PHONG.map(p => ({ ...p, ten: O[p.id][0] })), A = new Map();
    const doc = () => { A.clear(); for (const p of d.phong) for (const v of p.vai) A.set(v.ma, { ...v, p, ph: CHO[v.ma] || TAT[p.ma], lam: v.tt === 'dang' || v.tt === 'doan' }); }, hien = () => [...A.values()].filter(v => !loc || v.p.ma === loc), noi = v => v.tt === 'cho' ? 'tra' : v.ph, mat = v => html`<img class="dd pl-mat" style="--m:${MAU[v.p.ma]}" src="/tt/img/dt-${v.ma}.svg" alt="">`; doc();
    const goc = document.createElement('div'); goc.className = 'bd-san vp-san pl-san va-san meo';
    ve(goc, html`<div class="vp-cho" role="status"><i></i><p data-i="cho">Đang mở văn phòng</p></div>
      <div class="vp-trai"><p class="vp-nay">Số thật lúc này</p><b class="vp-tien" data-i="dau"></b><div class="vp-so" data-i="so"></div><div class="vp-ds" data-i="ds"></div></div>
      <div class="bd-phai"><button type="button" class="bd-v vp-nut-canh" data-canh aria-expanded="false">Bối cảnh</button><button type="button" class="bd-v" data-g="toan">Toàn cảnh</button><button type="button" class="bd-v" data-g="thang">Nhìn thẳng</button><button type="button" class="bd-v" data-g="gan">Lại gần</button></div>
      <aside class="vp-the pl-the" data-i="the" hidden></aside><div class="bd-duoi vp-duoi va-loc" role="group" aria-label="Xem từng phòng" data-i="loc"></div>`);
    ve(cho, ''); cho.append(goc); const o = k => $(`[data-i=${k}]`, goc);

    function bang() {
      const k = dem({ phong: d.phong.filter(p => !loc || p.ma === loc) }), lam = hien().filter(v => v.lam || v.tt === 'hong' || v.tt === 'cho').sort((a, b) => XEP.indexOf(a.tt) - XEP.indexOf(b.tt)), chua = k.tat + k.chua + k.khong_ro;
      o('dau').textContent = k.dang ? `${k.dang} agent đang làm` : `${hien().length} agent`; ve(o('so'), [['Đang chờ', k.cho], ['Đang vướng', k.hong], ['Sẵn sàng', k.ranh], ...(chua ? [['Chưa bật', chua]] : [])].map(([t, n]) => html`<span><b class="so">${fmt.so(n)}</b>${t}</span>`));
      ve(o('ds'), lam.length ? lam.slice(0, 6).map(v => html`<button type="button" data-ai="${v.ma}" class="${v.tt === 'dang' ? 'co' : v.tt}">${mat(v)}<span><b>${v.goi}</b><small>${v.ngan}. ${v.ten_tt}</small></span></button>`) : html`<p class="va-yen">Chưa có việc đang chạy. Bấm một agent để xem phần việc của người đó.</p>`);
      ve(o('loc'), html`<button type="button" data-loc="" aria-pressed="${String(!loc)}">Cả văn phòng <b>${A.size}</b></button>${d.phong.map(p => html`<button type="button" data-loc="${p.ma}" aria-pressed="${String(loc === p.ma)}" style="--m:${MAU[p.ma]}"><i></i>${p.ten.replace('Phòng ', '')} <b>${p.vai.length}</b></button>`)}`);
      SAN?.tenPhong(p => { const [ten, pa] = O[p.id], n = hien().filter(v => noi(v) === p.id).length; return html`<i class="pl-cham" style="--m:${MAU[pa] || '#C99D3E'}"></i>${NHAN[p.id] || ten}${n ? html`<b>${n}</b>` : ''}`; });
    }
    const x = html`<button type="button" class="vp-x" data-dong-the aria-label="Đóng">×</button>`;
    const than = v => html`<div class="vp-td">${mat(v)}<div><b>${v.nguoi}</b><small>${v.ten}, ${v.p.ten}</small></div></div><p class="vp-tt ${v.tt === 'dang' ? 'co' : ''}"><b>${v.ten_tt}</b>${v.chu ? `. ${v.chu}` : ''}</p><p>${v.viec}.</p><dl class="pl-vao"><div><dt>Nhận vào</dt><dd>${v.nhan}</dd></div><div><dt>Trả ra</dt><dd>${v.tra}</dd></div></dl>`;
    function the() {
      const h = o('the'), v = A.get(chon), p = !v && PHONG.find(q => q.id === chon); h.hidden = !v && !p; goc.classList.toggle('co-the', !h.hidden); if (h.hidden) return;
      if (v) { ve(h, html`${x}${than(v)}<p class="bd-nut"><button type="button" class="bd-v" data-theo>Đi theo</button> <a class="bd-v" href="${v.p.dich}">Mở ${v.p.ten}</a></p>`); return; }
      const ds = hien().filter(q => noi(q) === p.id), pa = d.phong.find(q => q.ma === O[p.id][1]);
      ve(h, html`${x}<h3>${p.ten}</h3><p>${O[p.id][2]}</p>${ds.length ? html`<h4>Đang ở đây<em class="so">${ds.length}</em></h4><ul class="vp-ng">${ds.map(q => html`<li><button type="button" data-ai="${q.ma}">${mat(q)}<span><b>${q.nguoi}</b><small>${q.ten}. ${q.ten_tt}</small></span></button></li>`)}</ul>` : html`<p class="mo2">Chưa có ai ở đây.</p>`}${pa ? html`<p class="bd-nut"><a class="bd-v" href="${pa.dich}">Mở ${pa.ten}</a></p>` : ''}`);
    }
    function mo(id, theo) { if (id && A.has(id) && loc && A.get(id).p.ma !== loc) { loc = ''; xep(); } chon = id; SAN?.re(null); if (SAN) { if (!id || A.has(id)) SAN.chon(id, !!theo); else SAN.phong(id); } the(); }

    /* Ai ngồi đâu. Màn hình tại bàn sáng hết vì máy đang bật; chỉ người có việc mới gõ */
    function xep() {
      bang(); if (chon) the(); if (!SAN) return; const L = SAN.luat; L.dat(hien().map(v => ({ id: v.ma, ph: v.ph, o: noi(v), nu: NU.has(v.ma), that: true })));
      for (const p of L.ds) if (p.ngoi && !p.duong) { const k = A.get(p.id).lam ? 'go' : 'nghe'; if (p.kd !== k) L.chuyen(p, k); } SAN.moiNhan();
      const c = dem(d), n = A.size; SAN.tivi({ dau: 'Agent đang làm', tien: `${c.dang} trên ${n}`, phu: `${c.cho} đang chờ, ${c.hong} đang vướng`, cot: d.phong.flatMap(p => [p.vai.filter(v => v.tt === 'dang').length + .2, p.vai.length / 4]) });
    }
    on(goc, 'click', '[data-ai]', b => mo(b.dataset.ai, 1)); on(goc, 'click', '[data-dong-the]', () => mo(null)); on(goc, 'click', '[data-theo]', () => mo(chon, 1)); on(goc, 'click', '[data-loc]', b => { loc = b.dataset.loc; chon = null; the(); xep(); SAN?.toan(); });
    on(goc, 'click', '[data-g]', b => { if (b.dataset.g === 'toan') mo(null); SAN?.[b.dataset.g](); });
    bang(); const bao_ = t => { o('cho').textContent = t; }, nhan = p => { const v = A.get(p.id); return v ? { ten: v.goi, viec: p.duong ? `Đang sang ${O[p.o][0]}` : v.lam || v.tt === 'hong' || v.tt === 'cho' ? v.chu || v.ten_tt : v.ngan, mat: mat(v), tt: TT[v.tt] || 'cho', khoa: '' } : { ten: '', viec: '', mat: '', tt: '', khoa: '' }; };
    const re = (id, h) => { const v = A.get(id); if (!v) return false; h.classList.add('nho'); h.classList.remove('hep'); ve(h, than(v)); return true; };
    const doiCanh = async ma => { goc.classList.remove('xong'); bao_('Đang đổi bối cảnh'); await new Promise(r => setTimeout(r, 350)); try { await SAN.doiCanh(ma); NHO.chon(ma); } catch { App.toast('Chưa đổi được bối cảnh. Kiểm tra mạng rồi thử lại', 'loi'); } xep(); requestAnimationFrame(() => goc.classList.add('xong')); };
    const nha = { canh: VP.canhAi ||= VP.dungCanh(), PHONG, ten: 'Văn phòng của đội agent nhìn từ trên cao', le: [54, 92], leHep: [112, 120], anh: { san: VP.ANH.san, dinh: VP.ANH.dinh, man: VP.anhMan(VP.ANH) } };
    const xong = VP.San(goc, { chon: id => mo(id), phong: id => mo(chon === id ? null : id), nhan, the: re, hong: () => { hong = true; const c = NHO.nay(); if (c !== 'ngang' && !document.hidden && goc.isConnected) VP.canhHong(c, NHO); SAN = null; goc.remove(); if (cho.isConnected) ve(cho, html`<p class="nhac vang">${icon('canh')}<span>Hình 3D vừa bị trình duyệt tắt. Mở lại màn này để xem tiếp.</span></p>`); } }, bao_, nha).then(async s => {
      SAN = s; const m = NHO.nay(); if (m !== 'ngang') { bao_('Đang dựng tòa nhà'); try { await s.doiCanh(m); } catch { VP.canhHong(m, NHO); App.toast('Chưa dựng được tòa nhà, đang mở mặt bằng một tầng', 'loi'); } }
      VP.chonCanh(goc, doiCanh, NHO); xep(); requestAnimationFrame(() => goc.classList.add('xong'));
    });
    return { xong, hong: () => hong || !!SAN?.hong, ganLai(c, m) { cho = c; ve(c, ''); c.append(goc); this.dat(m); SAN?.bat(); }, mo: id => mo(id, 1), dat(m) { d = m; doc(); if (chon && !A.has(chon) && !PHONG.some(p => p.id === chon)) chon = null; xep(); }, _xem: () => ({ SAN, A, noi }) };
  };
})();
