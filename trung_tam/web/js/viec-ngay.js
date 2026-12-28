'use strict';
/* Tab Hôm nay: chọn việc chính đầu ca, cuối ca CRM kể việc đã xong và người ghi thêm chỗ đang vướng. Quản lý xem ngày của người trong nhóm. Dữ liệu: viec_ngay.py */
(() => {
  const { U, TT, hanGon } = MT.V, D3 = 3, NHAP = { nd: '', viec: '', go: '' };
  const gio = s => `${s.slice(11, 16)}${s.slice(0, 10) === homNay() ? '' : ' ' + fmt.ngayNgan(s)}`, hanTra = s => `${s.slice(11, 16)} ${s.slice(0, 10) === homNay() ? 'hôm nay' : s.slice(0, 10) === congNgay(homNay(), 1) ? 'ngày mai' : fmt.ngayNgan(s)}`;
  const dongViec = v => html`<li><button type="button" data-viec="${v.id}">${v.ten}</button><small class="${v.tre ? 'vn-tre' : ''}">${v.tt < 2 ? hanGon(v) : ''}</small><span class="tt ${TT[v.tt][1]}">${TT[v.tt][0]}</span></li>`;
  const ttVuong = w => w.tt === 3 ? ['Đã gỡ', 'tot'] : w.tra ? ['Đã trả lời', 'tot'] : w.qua ? ['Quá hạn trả lời', 'xau'] : ['Chờ trả lời', 'moi'];
  /* Một chỗ vướng: nội dung, ai gỡ, lời trả lời gần nhất */
  const dongVuong = (w, cho) => { const [t, m] = ttVuong(w); return html`<li class="vn-vuong"><p><b>${cho ? `${w.ai?.ten || ''}: ` : ''}</b>${w.nd}</p><small class="mo">${w.viec ? `Việc: ${w.viec}. ` : ''}${cho && w.go?.id === App.me.id ? '' : `${w.go?.ten || 'Người đã nghỉ'} gỡ. `}${w.tra || w.tt >= 2 ? '' : `Trả lời trước ${hanTra(w.han)}`}</small>
    ${w.tra ? html`<p class="vn-tra"><b>${w.tra.ten}</b> ${w.tra.nd || 'đã báo xong'} <small class="mo">${gio(w.tra.luc)}</small></p>` : ''}
    <div><span class="tt ${m}">${t}</span>${cho ? html`<button type="button" class="nut be chinh" data-tra="${w.phieu}">Trả lời</button>` : ''}${w.mo ? html`<button type="button" class="nut be" data-viec="${w.phieu}">Mở phiếu</button>` : ''}</div></li>`; };

  const oChon = D => { const san = new Set(D.chon.map(v => v.id)), ds = [...D.chon, ...D.mo.filter(v => !san.has(v.id))];
    return ds.length ? html`<p class="mo">Chọn 1 tới ${D3} việc bạn sẽ dồn sức trong hôm nay.</p><ul class="vn-chon">${ds.map(v => html`<li><label><input type="checkbox" value="${v.id}" ${san.has(v.id) ? 'checked' : ''}><span>${v.ten}</span><small class="${v.tre ? 'vn-tre' : ''}">${hanGon(v)}</small></label></li>`)}</ul><div class="vn-nut"><button type="button" class="nut chinh" data-luu-chon>Chọn làm việc chính</button>${san.size ? html`<button type="button" class="nut" data-thoi>Thôi</button>` : ''}</div>`
      : html`<p class="mo">Bạn chưa có việc nào đang mở. Bấm Thêm việc của tôi ở trên nếu muốn tự ghi một việc.</p>`; };
  const oVuong = D => D.go.length ? html`<div class="vn-o">${o('Đang vướng gì', html`<textarea name="nd" rows="2" maxlength="1000" placeholder="Không vướng thì để trống">${NHAP.nd}</textarea>`)}
      <div class="vn-hai" ${NHAP.nd.trim() ? '' : 'hidden'}>${o('Ai gỡ được', html`<select name="go">${D.go.map(n => html`<option value="${n.id}" ${String(n.id) === NHAP.go ? 'selected' : ''}>${n.ten}${n.chuc ? `, ${n.chuc}` : ''}</option>`)}</select>`)}${o('Vướng ở việc nào', html`<select name="viec"><option value="">Không gắn việc nào</option>${D.mo.map(v => html`<option value="${v.id}" ${String(v.id) === NHAP.viec ? 'selected' : ''}>${v.ten}</option>`)}</select>`)}
      <p class="mo nho-chu">Người này nhận một phiếu việc. Quản lý của bạn được báo và cần có lời trả lời trong một ngày làm việc. Đừng ghi tên, số điện thoại khách.</p></div></div>` : '';

  const veNhom = async (host, D, trang = 1) => {
    const N = await api.get(U + '/ngay/nhom', { ngay: D.ngay, trang, moi: 10 });
    ve(host, html`<h2>Nhóm đã ghi ${dem(N.tong)}</h2>${N.tong > 10 ? phanTrang({ tong: N.tong, trang, moi: 10, coTrang: [10] }) : ''}${N.ds.length ? html`<ul class="vn-nhom">${N.ds.map(r => html`<li><button type="button" data-ai="${r.ai?.id}">${MT.mat(r.ai)}<span><b>${r.ai?.ten || ''}</b><small class="mo">${[r.chon ? `${r.chon} việc chính` : '', r.ra ? `khép ngày ${r.ra.slice(11, 16)}` : ''].filter(Boolean).join(', ') || 'đã mở ngày'}</small></span>${r.vuong ? html`<em class="tt chu-y">${r.vuong} chỗ vướng</em>` : ''}</button></li>`)}</ul>` : html`<p class="mo">Chưa ai ghi. Phần này không bắt buộc.</p>`}`);
    host.onclick = e => { const b = e.target.closest('[data-trang]'); if (b && !b.disabled) veNhom(host, D, +b.dataset.trang).catch(l => App.toast(l.message, 'loi')); };
  };

  const traLoi = id => App.modal({ tieuDe: 'Trả lời chỗ vướng', rong: 'nho', nut: 'Gửi', than: o('Cách gỡ, hoặc khi nào có', html`<textarea name="nd" rows="3" maxlength="1000"></textarea>`, { bat: true }), luu: async f => { if (!f.nd?.trim()) throw new Error('Viết câu trả lời trước đã'); await api.post(U + '/loi', { id, nd: f.nd }); App.toast('Đã gửi, người báo vướng nhận được chuông'); MT.moi(); } });

  MT.veNgay = async (el, q) => {
    const D = await api.get(U + '/ngay', { ...(q.ai ? { ai: q.ai } : {}), ...(q.ngay ? { ngay: q.ngay } : {}) }), nay = D.minh && D.ngay === D.nay, di = m => { const k = { tab: 'ngay', ai: q.ai, ngay: D.ngay, ...m }; if (k.ngay >= D.nay) delete k.ngay; for (const i in k) if (!k[i]) delete k[i]; App.diToi('muc-tieu', k); };
    let sua = nay && !D.chon.length;
    ve(el, html`<div class="loc mt-loc"><div class="ns-thang"><button type="button" class="nut-icon" data-ng="-1" aria-label="Ngày trước">${icon('trai')}</button><b class="so">${D.ngay === D.nay ? 'Hôm nay' : thuNgay(D.ngay)}</b><button type="button" class="nut-icon" data-ng="1" aria-label="Ngày sau" ${D.ngay >= D.nay ? 'disabled' : ''}>${icon('phai')}</button></div>
        ${D.minh ? '' : html`<b class="vn-ai">${MT.mat(D.ai)}${D.ai?.ten || ''}</b><button type="button" class="nut" data-ve>Về ngày của tôi</button>`}</div>
      <div class="mt-hai vn"><div>
        ${D.cho?.length ? html`<section class="khoi"><h2>Chờ bạn trả lời ${dem(D.cho.length)}</h2><ul class="vn-ds">${D.cho.map(w => dongVuong(w, true))}</ul></section>` : ''}
        <section class="khoi" data-chinh></section>
        <section class="khoi"><h2>${nay ? 'Cuối ngày' : 'Đã xong trong ngày'}</h2>${D.xong.length ? html`<ul class="vn-ds">${D.xong.map(dongViec)}</ul>` : ''}${D.xong_chat ? html`<p class="mo">Xong ${D.xong_chat} việc giao trong chat.</p>` : ''}${D.xong.length || D.xong_chat ? '' : html`<p class="mo">${nay ? 'Bạn báo xong việc nào thì việc đó tự hiện ở đây, không phải kể lại.' : 'Không có việc nào báo xong ngày này.'}</p>`}
          ${D.vuong.length ? html`<h3 class="vn-h3">Chỗ vướng</h3><ul class="vn-ds">${D.vuong.map(w => dongVuong(w))}</ul>` : ''}
          ${nay ? html`${oVuong(D)}<div class="vn-nut"><button type="button" class="nut chinh" data-ra>${D.ra ? 'Báo thêm chỗ vướng' : 'Khép ngày'}</button>${D.ra ? html`<span class="mo">Đã khép ngày lúc ${D.ra.slice(11, 16)}</span>` : ''}</div>` : ''}</section></div>
      <aside>${D.quan_ly ? html`<section class="khoi" data-nhom><p class="mo">Đang lấy…</p></section>` : ''}<section class="khoi vn-ghi"><h2>Dùng để làm gì</h2><p>Để bạn nhớ việc chính và để chỗ vướng có người gỡ.</p><p><b>Không tính lương, không chấm công, không tính thưởng.</b> Không ghi cũng không sao, vẫn vào ca bình thường.</p><p class="mo">Chỉ bạn và quản lý của bạn xem được. Chỗ vướng thì người gỡ cũng thấy.</p></section></aside></div>`);
    const chinh = $('[data-chinh]', el), veChinh = () => ve(chinh, html`<h2>Việc chính</h2>${sua ? oChon(D) : D.chon.length ? html`<ul class="vn-ds">${D.chon.map(dongViec)}</ul>${nay ? html`<button type="button" class="nut-chu" data-doi>Đổi việc chính</button>` : ''}` : html`<p class="mo">Ngày này không chọn việc chính.</p>`}`);
    veChinh();
    if (D.quan_ly) { const h = $('[data-nhom]', el); veNhom(h, D).catch(e => ve(h, html`<p class="mo">Chưa lấy được. ${e.message}</p>`)); }
    on(el, 'click', '[data-ng]', b => di({ ngay: congNgay(D.ngay, +b.dataset.ng) })); on(el, 'click', '[data-ve]', () => di({ ai: '' })); on(el, 'click', '[data-ai]', b => di({ ai: b.dataset.ai }));
    on(el, 'click', '[data-viec]', b => MT.moViec(+b.dataset.viec)); on(el, 'click', '[data-tra]', b => traLoi(+b.dataset.tra));
    on(el, 'click', '[data-doi]', () => { sua = true; veChinh(); }); on(el, 'click', '[data-thoi]', () => { sua = false; veChinh(); });
    on(el, 'change', '.vn-chon input', i => { if ($$('.vn-chon input:checked', el).length > D3) { i.checked = false; App.toast(`Tối đa ${D3} việc chính. Bỏ bớt một việc rồi chọn lại`, 'loi'); } });
    on(el, 'click', '[data-luu-chon]', b => { const ds = $$('.vn-chon input:checked', el).map(i => +i.value); if (!ds.length) return App.toast('Chọn ít nhất một việc', 'loi'); return App.lam(b, async () => { await api.post(U + '/ngay/vao', { viec: ds }); App.lamMoi(); }, 'Đã chọn việc chính hôm nay'); });
    if (!nay) return;
    const khoi = $('.vn-o', el), doc = () => { if (!khoi) return; for (const [k, t] of [['nd', 'nd'], ['go', 'go'], ['viec', 'viec']]) NHAP[k] = $(`[name=${t}]`, khoi).value; $('.vn-hai', khoi).hidden = !NHAP.nd.trim(); };
    khoi?.addEventListener('input', doc);
    on(el, 'click', '[data-ra]', b => { doc(); const nd = NHAP.nd.trim(); if (D.ra && !nd) return App.toast('Ghi chỗ đang vướng rồi bấm lại', 'loi');
      return App.lam(b, async () => { await api.post(U + '/ngay/ra', nd ? { vuong: { nd, go: +NHAP.go, ...(NHAP.viec ? { viec_id: +NHAP.viec } : {}) } } : {}); NHAP.nd = NHAP.viec = NHAP.go = ''; MT.moi(); }, nd ? 'Đã báo chỗ vướng tới người gỡ' : 'Đã khép ngày'); });
  };
})();
