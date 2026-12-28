'use strict';
/* Ngăn kéo một video: đề bài, kịch bản, kế hoạch, hàng đợi, lịch sử. Mỗi lúc chỉ một nút chính, theo bước video đang đứng */
(() => {
  const TT = ['Đang viết', 'Chờ duyệt', 'Đã duyệt'], MUC = { do: 'Phải sửa', cam: 'Nên sửa', nhac: 'Lưu ý' }, giay = n => String(n).replace('.', ',');
  const PHAN = [['de', 'Đề bài'], ['kb', 'Kịch bản'], ['ke', 'Kế hoạch'], ['lenh', 'Hàng đợi'], ['nk', 'Lịch sử']];

  Md.xemMau = async id => {
    const D = await Md.nap(), m = await api.get('/api/media/mau/xem', { id });
    const d = App.modal({ tieuDe: m.ten, keo: true, than: html`<div class="md-xem"><p><em class="md-tag">${m.doi_thu || D.cua[m.cua]}</em> ${Md.link(m.link)}</p>
      ${m.nghi.length ? html`<p class="nhac vang">Lời mẫu có đoạn trông như ra lệnh cho AI. Đọc lại trước khi dùng: ${m.nghi[0].doan ?? m.nghi[0]}</p>` : ''}
      ${m.chang.length ? html`<h3>Cách họ dẫn dắt</h3><ol class="md-chang">${m.chang.map(c => html`<li class="v-${c.chang}"><b>${c.ten_chang}</b><span>${c.loi}</span></li>`)}</ol><p class="mo">Phần mềm tự đoán chặng theo chữ, có thể nhầm.</p>` : ''}
      ${m.hoc.length ? html`<h3>Điểm học được</h3><ul>${m.hoc.map(h => html`<li>${h}</li>`)}</ul>` : ''}${m.khong_chep.length ? html`<h3>Không được chép</h3><ul>${m.khong_chep.map(h => html`<li>${h}</li>`)}</ul>` : ''}
      ${m.duoc_sua ? html`<div class="md-nuts"><button type="button" class="nut" data-sua>${icon('sua')}Sửa mẫu</button><button type="button" class="nut" data-bo>${icon('xoa')}Bỏ khỏi kho</button></div>` : ''}</div>` });
    on(d, 'click', '[data-sua]', () => { d.dong(); Md.suaMau(m); });
    on(d, 'click', '[data-bo]', async b => { if (await App.hoi('Bỏ mẫu này khỏi kho?', { nut: 'Bỏ', nguy: true, giaiThich: 'Video đã làm theo mẫu này vẫn giữ nguyên.' })) App.lam(b, async () => { await api.post('/api/media/mau/bo', { id }); d.dong(); App.lamMoi(); }, 'Đã bỏ mẫu'); });
  };

  Md.xem = async (id, phan = '') => {
    const D = await Md.nap(); let x = await api.get('/api/media/bai', { id }), ban = 0, doi = false;
    const d = App.modal({ tieuDe: x.bai.ten, keo: true, rong: 'md-rong', than: html`<div class="md-xem"></div>` }), host = $('.md-xem', d);
    d.addEventListener('close', () => App.lamMoi());
    phan ||= ['de', 'kb', 'kb', 'lenh'][x.bai.buoc] || 'kb';
    const chep = async (u, q, bao) => App.chep((await api.get(u, q)).chu, bao);
    const tai = async () => { x = await api.get('/api/media/bai', { id }); ve1(); };

    const deBai = () => { const b = x.bai; return html`<dl class="md-dl">${[['Sản phẩm', b.san_pham], ['Mục tiêu', Object.fromEntries(D.muc_tieu)[b.muc_tieu]], ['Khách là ai', b.khach], ['Nỗi đau', b.noi_dau], ['Thông điệp', b.thong_diep], ['Bằng chứng', b.bang_chung], ['Kênh', [D.kenh[b.kenh]?.ten, b.kho, b.giay ? b.giay + ' giây' : ''].filter(Boolean).join(', ')], ['Dạng video', D.dang[b.dang]?.ten], ['Cách làm', D.skill[b.skill]?.ten], ['Mẫu tham khảo', x.mau.map(m => m.ten).join(', ')]].map(([t, g]) => html`<div><dt>${t}</dt><dd>${g || html`<span class="mo">Chưa có</span>`}</dd></div>`)}</dl>
      ${x.sua ? html`<div class="md-nuts"><button type="button" class="nut" data-sua-de>${icon('sua')}Sửa đề bài</button><button type="button" class="nut" data-nhan>${icon('chep')}Nhân bản</button><button type="button" class="nut" data-bo>${icon('xoa')}Bỏ video</button></div>` : ''}`; };

    const kichBan = () => {
      const k = x.kb[ban = Math.min(ban, Math.max(0, x.kb.length - 1))]; if (!k) return html`${trong('Chưa có kịch bản', x.bai.dang ? 'Dựng khung theo dạng đã chọn, hoặc chép lệnh cho Claude viết.' : 'Chọn cách làm trước.')}`;
      const sua = x.sua && x.bai.buoc < 4 && k.tt === 0, tung = {}; k.loi.forEach(l => (tung[l.canh] ||= []).push(l));
      const ds = l => (l || []).map(e => html`<p class="md-loi m-${e.muc}"><b>${MUC[e.muc]}:</b> ${e.chu}.${e.sua ? html` <span>${e.sua}</span>` : ''}</p>`);
      return html`<div class="md-kb-dau"><div class="tab" role="group" aria-label="Bản kịch bản">${x.kb.map((y, n) => html`<button type="button" data-ban="${n}" aria-pressed="${String(n === ban)}">Bản ${y.ban}</button>`)}</div><em class="md-tag ${['', 'vang', 'la'][k.tt]}">${TT[k.tt]}</em>
          <span class="md-diem ${k.dat ? 'dat' : ''}"><b class="so">${k.diem ?? 0}</b>/100, ${k.dat ? 'gửi duyệt được' : 'còn lỗi phải sửa'}</span></div>
        ${k.tra ? html`<p class="nhac do">Người duyệt trả lại: ${k.tra}</p>` : ''}${ds(tung[0])}
        <div class="md-canh">${k.canh.map((c, n) => html`<section class="v-${c.vai}" data-canh="${n}"><header><b>${n + 1}. ${D.chang[c.vai] || 'Cảnh'}</b><span class="so">${giay(c.tu)} đến ${giay(c.den)} giây</span></header>
          ${sua ? html`<div class="md-o3">${[['loi', 'Lời nói'], ['hinh', 'Hình quay'], ['chu', 'Chữ trên hình']].map(([f, t]) => html`<label><span>${t}</span><textarea name="${f}" rows="2" maxlength="1000" placeholder="${f === 'hinh' ? c.meo : ''}">${c[f]}</textarea></label>`)}</div>` : html`<div class="md-o3">${[['loi', 'Lời nói'], ['hinh', 'Hình quay'], ['chu', 'Chữ trên hình']].map(([f, t]) => html`<div><span>${t}</span><p>${c[f] || html`<span class="mo">Trống</span>`}</p></div>`)}</div>`}${ds(tung[n + 1])}</section>`)}</div>
        ${sua ? html`<div class="md-nuts"><button type="button" class="nut" data-luu>Lưu và chấm lại</button><button type="button" class="nut" data-chep-kb>${icon('chep')}Chép lệnh cho Claude viết</button><button type="button" class="nut" data-dan>Dán kết quả từ Claude</button><button type="button" class="nut" data-ban-moi>Thêm bản mở đầu khác</button></div>` : ''}`;
    };

    const keHoach = () => html`${x.ke_tt?.cau?.length ? html`<p class="nhac ${x.ke_tt.kip ? '' : 'vang'}">${x.ke_tt.cau.join(' ')}</p>` : ''}${x.ke.length ? html`<ol class="md-ke">${x.ke.map(k => html`<li class="${k.xong ? 'xong' : k.den < homNay() ? 'tre' : ''}"><i></i><div><b>${k.ten}</b><small class="mo">${fmt.ngayNgan(k.tu)}${k.den !== k.tu ? ' đến ' + fmt.ngayNgan(k.den) : ''}, ${k.ten_vai}</small></div>${x.sua ? html`<span data-buoc="${k.thu_tu}">${nvChon('nguoi_id', k.nguoi_id || '', { rong: 'Chưa giao', nhan: 'Người làm ' + k.ten })}</span>` : html`<small>${k.nguoi_id ? App.tenNV(k.nguoi_id) : 'Chưa giao'}</small>`}</li>`)}</ol>` : trong('Chưa có kế hoạch', 'Đặt hạn đăng ở đề bài để phần mềm tính lùi từng bước.')}`;

    const hangDoi = () => html`${x.lenh.length ? html`<div class="md-lenh">${x.lenh.map(l => html`<section class="khoi"><header><b>${l.ten_viec}${l.ban ? `, bản ${l.ban}` : ''}</b><em class="md-tag ${{ cho_duyet_chi: 'vang', dang_lam: 'la' }[l.tt] || ''}">${l.tt === 'dang_lam' ? 'Trong hàng đợi' : D.tt_lenh[l.tt]}</em></header>
        <p>${l.ten_skill}. ${l.ton_tien ? (l.tran_chi ? html`Được chi tối đa ${fmt.tien(l.tran_chi)}` : 'Tốn tiền, chờ người duyệt đặt mức chi') : 'Không tốn thêm tiền'}</p>${l.bao ? html`<p class="mo">${l.bao}</p>` : ''}
        <div class="md-nuts">${l.tt === 'dang_lam' && x.sua ? html`<button type="button" class="nut" data-chep-lenh="${l.id}">${icon('chep')}Chép lệnh</button>` : ''}${l.tt === 'cho_duyet_chi' && x.duyet ? html`<button type="button" class="nut chinh" data-chi="${l.id}">Duyệt chi</button>` : ''}${['cho_duyet_chi', 'dang_lam'].includes(l.tt) && x.sua ? html`<button type="button" class="nut" data-huy="${l.id}">Hủy lệnh</button>` : ''}</div></section>`)}</div><p class="mo">Người dựng bấm Chép lệnh, dán vào Claude trên máy của mình.</p>` : trong('Chưa có lệnh nào', x.bai.buoc < 3 ? 'Duyệt kịch bản xong thì đưa video vào hàng đợi.' : 'Bấm Đưa vào hàng đợi để soạn sẵn lệnh làm video.')}`;

    const lichSu = () => html`<ul class="md-nk">${x.nk.map(n => html`<li><b>${n.viec}</b>${n.nd ? html`<span>${n.nd}</span>` : ''}<small class="mo">${n.user_id ? App.tenNV(n.user_id) + ', ' : ''}${fmt.gio(n.luc)}</small></li>`)}</ul>`;

    const nutChinh = () => {
      const b = x.bai, cho = x.kb.find(k => k.tt === 1), chay = x.lenh.some(l => ['cho_duyet_chi', 'cho_tram', 'dang_lam'].includes(l.tt));
      if (b.buoc === 0 && x.sua) return html`<button type="button" class="nut chinh" data-sua-de>Làm tiếp đề bài</button>`;
      if (b.buoc === 1 && x.sua) return x.kb.length ? html`<button type="button" class="nut chinh" data-gui>Gửi duyệt kịch bản</button>` : html`<button type="button" class="nut chinh" data-khung>Dựng khung kịch bản</button>`;
      if (b.buoc === 2) return x.duyet && cho ? html`<button type="button" class="nut" data-tra="${cho.id}">Trả lại</button><button type="button" class="nut chinh" data-duyet="${cho.id}">Duyệt bản ${cho.ban}</button>` : html`<span class="mo">Đang chờ người duyệt</span>`;
      if (b.buoc === 3 && x.sua && !chay) return html`<button type="button" class="nut chinh" data-hang>Đưa vào hàng đợi</button>`;
      return '';
    };
    const ve1 = () => {
      doi = false;
      ve(host, html`<ol class="md-tien">${D.buoc.slice(0, Md.COT).map((t, n) => html`<li class="${n < x.bai.buoc ? 'xong' : n === x.bai.buoc ? 'dang' : ''}">${t}</li>`)}</ol>
        <div class="md-tom"><span>${x.bai.han ? `Đăng ${fmt.ngay(x.bai.han)}` : 'Chưa đặt hạn'}</span><span class="co-dd">${ddNV(x.bai.giu_id)}${x.bai.giu_id ? App.tenNV(x.bai.giu_id) : 'Chưa giao'}</span><div class="md-nuts md-chinh">${nutChinh()}</div></div>
        <div class="tab gach" role="group" aria-label="Phần của video">${PHAN.map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === phan)}">${t}</button>`)}</div><div data-noi>${{ de: deBai, kb: kichBan, ke: keHoach, lenh: hangDoi, nk: lichSu }[phan]()}</div>`);
    };
    const luuKb = async () => {
      const k = x.kb[ban], canh = k.canh.map((c, n) => ({ ...c, ...Object.fromEntries(['loi', 'hinh', 'chu'].map(f => [f, $(`[data-canh="${n}"] [name=${f}]`, host)?.value ?? c[f]])) }));
      await api.post('/api/media/kb/luu', { id: k.id, v: k.v, canh, ten: k.ten, mo: k.mo }); doi = false;
    };
    const lam = (chon_, fn, bao) => on(d, 'click', chon_, b => App.lam(b, async () => { if (doi) await luuKb(); await fn(b); await tai(); }, bao));

    d.addEventListener('input', e => { if (e.target.closest('[data-canh]')) doi = true; });
    lam('[data-phan]', b => { phan = b.dataset.phan; }); lam('[data-ban]', b => { ban = +b.dataset.ban; }); lam('[data-luu]', luuKbRong, 'Đã lưu và chấm lại');
    async function luuKbRong() { await luuKb(); }
    lam('[data-khung]', () => { phan = 'kb'; return api.post('/api/media/kb/tao', { id, kieu: 'khung' }); });
    lam('[data-ban-moi]', async () => { await api.post('/api/media/kb/tao', { id, kieu: 'chep', tu: x.kb[ban].id }); ban = x.kb.length; }, 'Đã thêm bản mới, viết lại cảnh mở đầu');
    lam('[data-chep-kb]', () => chep('/api/media/kb/lenh', { id }, 'Đã chép lệnh. Dán vào Claude, xong chép kết quả về đây'));
    lam('[data-gui]', () => { phan = 'kb'; return api.post('/api/media/kb/gui', { id }); }, 'Đã gửi duyệt');
    lam('[data-duyet]', async b => { await api.post('/api/media/kb/duyet', { id: +b.dataset.duyet, dong_y: true }); phan = 'lenh'; }, 'Đã duyệt kịch bản');
    on(d, 'click', '[data-hang]', () => App.modal({ tieuDe: 'Đưa vào hàng đợi', rong: 'nho', nut: 'Đưa vào hàng đợi', than: html`<div class="luoi mot">${o('Dựng bằng cách nào', chon('skill', x.cach_dung.map(k => [k, D.skill[k].ten + (D.skill[k].ton_tien ? ', tốn tiền' : '')])), { goi: 'Cách tốn tiền phải có người duyệt mức chi trước' })}
      ${x.kb.filter(k => k.tt === 2).length > 1 ? o('Kịch bản', chon('kb_id', x.kb.filter(k => k.tt === 2).map(k => [k.id, 'Bản ' + k.ban]))) : ''}${o('Được chi tối đa (đồng)', html`<input name="tran_chi" inputmode="numeric" value="${x.bai.tran_chi || ''}" placeholder="Bỏ trống nếu không tốn tiền">`)}</div>`,
      luu: async f => { const r = await api.post('/api/media/lenh', { id, viec: 'dung', ...f }); phan = 'lenh'; await tai(); App.toast(r.tt === 'cho_duyet_chi' ? 'Cách làm này tốn tiền, lệnh đang chờ duyệt chi' : 'Đã đưa vào hàng đợi'); } }));
    lam('[data-chep-lenh]', b => chep('/api/media/lenh/chu', { id: b.dataset.chepLenh }, 'Đã chép lệnh. Dán vào Claude trên máy dựng'));
    on(d, 'click', '[data-tra]', b => App.modal({ tieuDe: 'Trả kịch bản', rong: 'nho', nut: 'Trả lại', than: o('Cần sửa gì', html`<textarea name="ly_do" rows="3" maxlength="500"></textarea>`, { bat: true }), luu: async f => { await api.post('/api/media/kb/duyet', { id: +b.dataset.tra, ly_do: f.ly_do }); await tai(); } }));
    on(d, 'click', '[data-dan]', () => App.modal({ tieuDe: 'Dán kết quả từ Claude', nut: 'Nhận kịch bản', than: o('Chép cả phần Claude trả lời rồi dán vào đây', html`<textarea name="chu" rows="10"></textarea>`, { bat: true }), luu: async f => { const r = await api.post('/api/media/dan', { viec: 'kich_ban', id, chu: f.chu }); await tai(); App.toast(r.can_hoi.length ? `Đã nhận. Claude hỏi thêm: ${r.can_hoi[0]}` : 'Đã nhận kịch bản'); } }));
    on(d, 'click', '[data-chi]', b => App.modal({ tieuDe: 'Duyệt chi cho lệnh này', rong: 'nho', nut: 'Duyệt chi', than: o('Được chi tối đa (đồng)', html`<input name="tran_chi" inputmode="numeric">`, { bat: true, goi: 'Lệnh ghi rõ mức này để người dựng dừng lại khi chạm trần' }), luu: async f => { await api.post('/api/media/lenh/duyet_chi', { id: +b.dataset.chi, dong_y: true, tran_chi: f.tran_chi }); await tai(); } }));
    on(d, 'click', '[data-huy]', async b => { if (await App.hoi('Hủy lệnh này?', { nut: 'Hủy lệnh', huy: 'Giữ lại', nguy: true })) App.lam(b, async () => { await api.post('/api/media/lenh/huy', { id: +b.dataset.huy }); await tai(); }, 'Đã hủy lệnh'); });
    on(d, 'click', '[data-sua-de]', () => { d.dong(); Md.them({ ...x.bai, mau: x.mau }, 1); });
    on(d, 'click', '[data-nhan]', b => App.lam(b, async () => { const r = await api.post('/api/media/bai/nhan_ban', { id }); d.dong(); Md.xem(r.id, 'de'); }, 'Đã nhân bản'));
    on(d, 'click', '[data-bo]', async b => { if (await App.hoi('Bỏ video này?', { nut: 'Bỏ video', nguy: true, giaiThich: 'Lệnh đang chờ cũng bị hủy theo.' })) App.lam(b, async () => { await api.post('/api/media/bai/bo', { id }); d.dong(); }, 'Đã bỏ video'); });
    on(d, 'change', '[data-buoc] select', s => App.lam(null, async () => { await api.post('/api/media/ke/giao', { id, thu_tu: +s.closest('[data-buoc]').dataset.buoc, nguoi_id: s.value }); }, 'Đã giao'));
    ve1();
  };
})();
