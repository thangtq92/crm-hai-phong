'use strict';
/* Nói chuyện riêng: lịch 15 phút hai tuần một lần, màn chuẩn bị, ghi chú và điều hứa. Máy chủ: noi_chuyen.py, noi_rieng.py.
   Ghi chú viết dở chỉ giữ trong bộ nhớ của trang (NHAP), không ghi ra ổ máy khách, không đưa vào câu báo lỗi */
(() => {
  const U = '/tt/api/noi-chuyen', NHAP = new Map();
  const di = q => App.diToi('noi-chuyen', q), luc = h => `${h.gio}, ${thuNgay(h.ngay)}`;
  const mat = (n, phu) => html`<div class="co-dd">${chuDau(n?.ten || '?', 'be', n || {})}<div><b>${n?.ten || 'Tài khoản đã đóng'}</b><small>${phu}</small></div></div>`;
  const lanTruoc = gan => gan ? `Lần trước ${fmt.ngay(gan)}` : 'Chưa nói chuyện lần nào';
  const KIN = 'Trên CRM chỉ hai người trong buổi mở được ghi chú và điều hứa. Chủ hệ thống chỉ thấy có nói chuyện hay chưa. Chữ được lưu trên máy chủ chạy CRM, nên người quản lý máy chủ vẫn có cách đọc. Không ghi mật khẩu ở đây.';

  /* ---------- Hẹn, dời ---------- */
  const oHen = (ngay, gio, tu) => html`<div class="luoi ncr-hai">${o('Ngày', oNgay('ngay', ngay, { min: tu }))}${o('Giờ', html`<input type="time" name="gio" value="${gio}" step="300">`)}</div>`;
  const moHen = ({ nguoi, ma = '', ngay, gio = '09:00', nay }) => App.modal({
    tieuDe: ma ? 'Dời buổi nói chuyện' : 'Hẹn nói chuyện riêng', rong: 'nho', nut: ma ? 'Dời lịch' : 'Hẹn',
    than: html`<p class="tt-duoi">Với <b>${nguoi.ten}</b>, khoảng 15 phút. Người kia nhận thông báo ngay.</p>${oHen(ngay || nay, gio, nay)}`,
    luu: async f => { const r = await api.post(U + '/hen', { ...(ma ? { ma } : { nv: nguoi.id }), ngay: f.ngay, gio: f.gio }); App.toast(ma ? 'Đã dời lịch' : 'Đã hẹn'); ma ? App.lamMoi() : di({ ma: r.ma }); },
  });

  /* ---------- Danh sách ---------- */
  const the = (d, nay, quanLy) => { const h = d.hen, qua = h && h.ngay < nay; return html`<li class="ncr-the">${mat(d.nguoi, lanTruoc(d.gan))}
      <p>${h ? html`<span class="tt ${qua ? 'chu-y' : h.ngay === nay ? 'dang' : 'moi'}">${qua ? 'Đã qua lịch' : h.ngay === nay ? 'Hôm nay' : 'Đã hẹn'}</span> <span class="so">${luc(h)}</span>` : html`<span class="tt dung">Chưa hẹn</span>`}</p>
      ${h ? html`<a class="nut" href="#noi-chuyen?ma=${h.ma}">Mở buổi hẹn</a>` : quanLy ? html`<button type="button" class="nut" data-hen="${d.nguoi?.id}">Hẹn</button>` : ''}</li>`; };
  const veCu = async (h, q) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get(U + '/cu', { trang, moi }); if (!D.tong) return;
    ve(h, html`<section class="khoi"><div class="khoi-dau"><h2>Các buổi đã nói chuyện</h2></div>${phanTrang({ tong: D.tong, trang, moi })}<ul class="ncr-cu">${D.ds.map(c => html`<li><a href="#noi-chuyen?ma=${c.ma}">${mat(c.nguoi, thuNgay(c.hop))}${icon('phai')}</a></li>`)}</ul></section>`);
    on(h, 'click', '[data-trang]', b => di({ ...q, trang: b.dataset.trang })); on(h, 'change', '[name=moi]', () => di({ ...q, trang: 1 }));
  };
  const veToi = async (el, q) => {
    const tn = +q.tn || 1, D = await api.get(U, { trang: tn, moi: 20 });
    ve(el, html`${D.ql ? html`<section class="khoi"><div class="khoi-dau"><h2>Với quản lý của bạn</h2></div><ul class="ncr-ds">${the(D.ql, D.nay, false)}</ul>${D.ql.hen ? '' : html`<p class="mo nho-chu tt-tren">Quản lý là người đặt lịch. Cần nói sớm thì nhắn cho họ.</p>`}</section>` : ''}
      ${D.tong ? html`<section class="khoi" data-nhom><div class="khoi-dau"><h2>Người bạn quản lý</h2></div>${D.tong > 20 ? phanTrang({ tong: D.tong, trang: tn, moi: 20, coTrang: [20] }) : ''}<ul class="ncr-ds">${D.ds.map(d => the(d, D.nay, true))}</ul></section>` : ''}
      ${D.ql || D.tong ? '' : html`<div class="khoi">${trong('Chưa có ai để hẹn', 'Lịch này đi theo người quản lý trực tiếp ghi trong hồ sơ nhân viên. Hồ sơ của bạn chưa có quản lý, cũng chưa có ai do bạn quản lý.')}</div>`}<div data-cu></div>`);
    on(el, 'click', '[data-hen]', b => moHen({ nguoi: D.ds.find(d => d.nguoi?.id === +b.dataset.hen).nguoi, nay: D.nay }));
    const nhom = $('[data-nhom]', el); if (nhom) on(nhom, 'click', '[data-trang]', b => di({ ...q, tn: b.dataset.trang }));
    await veCu($('[data-cu]', el), q);
    return D;
  };
  const veSo = async (el, q) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get(U + '/so', { trang, moi });
    ve(el, html`<p class="nhac tt-duoi">${icon('khoa')}<span>Bảng này chỉ cho biết có nói chuyện hay chưa. Ghi chú và điều hứa không hiện ở đây.</span></p>
      ${D.tong ? html`<div class="bang the">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th>Nhân viên</th><th>Quản lý trực tiếp</th><th>Lần gần nhất</th><th>Hai tuần qua</th></tr></thead><tbody>${D.ds.map(d => html`<tr><td class="dau-the"><b>${d.ten}</b><small class="mo ncr-ph">${d.phong}</small></td><td data-nhan="Quản lý">${d.ten_ql}</td><td data-nhan="Lần gần nhất" class="so">${d.gan ? fmt.ngay(d.gan) : 'Chưa có'}</td><td class="goc-the"><span class="tt ${d.co ? 'tot' : 'dung'}">${d.co ? 'Đã nói chuyện' : 'Chưa'}</span></td></tr>`)}</tbody></table></div>`
        : html`<div class="khoi">${trong('Chưa có ai để hiện', 'Ghi quản lý trực tiếp trong hồ sơ nhân viên thì người đó hiện ở đây.')}</div>`}`);
    on(el, 'click', '[data-trang]', b => di({ tab: 'so', trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({ tab: 'so' }));
  };

  /* ---------- Một buổi ---------- */
  const muc = (ic, ten, ds, chua) => html`<section class="ncr-muc"><h3>${icon(ic)}${ten}</h3>${ds?.length ? html`<ul>${ds}</ul>` : html`<p class="mo">${chua}</p>`}</section>`;
  const veSoan = (D, ten) => { const s = D.soan; return html`<section class="khoi ncr-soan"><div class="khoi-dau"><h2>CRM soạn sẵn</h2><p class="mo">Từ ${fmt.ngay(s.tu)} tới nay</p></div>
      ${muc('lap', 'Đã hứa lần trước', D.truoc?.map(h => html`<li><label class="kiem"><input type="checkbox" data-lam="${h.id}" ${h.xong ? 'checked' : ''}><span>${h.nd} <small class="mo">${ten(h.ai)} hứa</small></span></label></li>`), D.truoc ? 'Lần trước chưa ghi điều nào.' : 'Đang chờ người kia xác nhận.')}
      ${muc('xong', `Việc đã xong${s.so_viec ? ` (${s.so_viec})` : ''}`, [...s.viec.map(v => html`<li>${v.ten} <small class="mo">${fmt.ngayNgan(v.luc)}</small></li>`), ...(s.so_viec > s.viec.length ? [html`<li class="mo">và ${s.so_viec - s.viec.length} việc nữa</li>`] : []), ...(s.chat ? [html`<li class="mo">${s.chat} việc giao trong chat</li>`] : [])], 'Chưa có việc nào ghi xong.')}
      ${muc('canh', 'Chỗ vướng', s.vuong?.map(v => html`<li>${v.nd} <small class="mo">${fmt.ngayNgan(v.ngay)}, ${v.go ? 'đã gỡ' : 'chưa gỡ'}</small></li>`), 'Chưa có chỗ vướng nào được ghi.')}
      ${muc('tim_yeu', 'Lời khen', s.khen?.map(k => html`<li>${k.cau} <small class="mo">${k.gia_tri}, ${k.ten} khen</small></li>`), 'Chưa có lời khen nào được ghi.')}</section>`; };
  const dongHua = (D, h = {}) => html`<div class="ncr-hua" data-id="${h.id || ''}">${chon('ai', [[D.ql.id, D.ql.ten], [D.nv.id, D.nv.ten]], h.ai || App.me.id, { nhan: 'Ai hứa' })}<input name="nd" maxlength="300" value="${h.nd || ''}" placeholder="Sẽ làm gì, trước ngày nào" aria-label="Điều hứa" autocomplete="off"><button type="button" class="nut-icon" data-bo-hua aria-label="Bỏ điều hứa này" title="Bỏ">${icon('dong')}</button></div>`;
  const veBuoi = async (el, ma) => {
    const D = await api.get(U + '/buoi', { ma }), kia = D.ql?.id === App.me.id ? D.nv : D.ql, ten = i => i === App.me.id ? 'Bạn' : kia?.ten || '';
    const n = NHAP.get(ma), nd = n?.nd ?? D.nd, hua = n?.hua ?? D.hua; if (n) D.ban = n.ban;
    ve(el, html`<div class="ncr-ve"><a class="nut be" href="#noi-chuyen">${icon('trai')}Về danh sách</a></div>
      <div class="dau ncr-dau"><div><h1>Nói chuyện với ${kia?.ten || 'tài khoản đã đóng'}</h1><p class="mo">${D.tt ? `Đã nói chuyện ${thuNgay(D.hop)}` : `${luc(D)}, khoảng 15 phút`}</p></div>${D.soan ? html`<div class="ncr-nut"><button type="button" class="nut" data-doi>Dời lịch</button><button type="button" class="nut chinh" data-xong>${icon('xong')}Đã nói chuyện</button></div>` : ''}</div>
      ${!D.tt && !D.soan ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Hai người không còn là quản lý và nhân viên trực tiếp, buổi hẹn này đã thôi.</span></p>` : ''}
      ${D.khoa === 'kia' ? html`<p class="nhac vang tt-duoi">${icon('khoa')}<span>${kia.ten} vừa được người khác đặt lại mật khẩu nên chưa mở được ghi chú cũ. Hỏi trực tiếp ${kia.ten}, đúng là họ đang dùng tài khoản và đã tự đổi mật khẩu thì mở lại.</span><button type="button" class="nut" data-mo-khoa>Mở lại cho ${kia.ten}</button></p>` : D.khoa ? html`<p class="nhac vang tt-duoi">${icon('khoa')}<span>Mật khẩu của bạn vừa được người khác đặt lại nên ghi chú cũ tạm khóa. Bạn tự đổi mật khẩu trước, vì người đặt lại vẫn biết mật khẩu đó. Rồi nhờ ${kia?.ten || 'người kia'} mở buổi này và bấm mở lại cho bạn.</span></p>` : ''}
      <div class="ncr-hai-cot ${D.soan ? '' : 'mot'}">${D.soan ? veSoan(D, ten) : ''}
        ${D.nd == null ? '' : html`<form class="khoi ncr-ghi" novalidate><div class="khoi-dau"><h2>Ghi chú của hai người</h2></div>
          <textarea name="ghi" rows="7" maxlength="5000" aria-label="Ghi chú" placeholder="Điều cần nhớ sau buổi này">${nd}</textarea>
          <h3>Điều hứa làm trước buổi sau</h3><div data-hua>${hua.map(h => dongHua(D, h))}</div><button type="button" class="nut be" data-them-hua>${icon('them')}Thêm điều hứa</button>
          <div class="ncr-luu"><button type="submit" class="nut chinh">Lưu ghi chú</button><span class="mo nho-chu" data-tt role="status">${n ? 'Có phần chưa lưu' : ''}</span></div>
          <p class="mo nho-chu ncr-kin">${icon('khoa')}<span>${KIN}</span></p></form>`}</div>`);
    on(el, 'change', '[data-lam]', i => App.lam(i, async () => { try { await api.post(U + '/hua', { id: +i.dataset.lam, xong: i.checked }); } catch (e) { i.checked = !i.checked; throw e; } }));
    on(el, 'click', '[data-doi]', () => moHen({ nguoi: kia, ma, ngay: D.ngay < D.nay ? D.nay : D.ngay, gio: D.gio, nay: D.nay }));
    on(el, 'click', '[data-mo-khoa]', async b => { if (await App.hoi(`Bạn đã hỏi trực tiếp ${kia.ten}?`, { nut: 'Đúng, mở lại', giaiThich: 'Mở nhầm, hoặc họ chưa tự đổi mật khẩu, thì người khác đọc được mọi ghi chú cũ của hai người.' })) App.lam(b, async () => { await api.post(U + '/mo-khoa', { ma }); await App.lamMoi(); }, 'Đã mở lại'); });
    const f = $('.ncr-ghi', el), doc = () => ({ nd: $('[name=ghi]', f).value, ban: D.ban, hua: $$('.ncr-hua', f).map(h => ({ ...(h.dataset.id ? { id: +h.dataset.id } : {}), ai: +$('[name=ai]', h).value, nd: $('[name=nd]', h).value.trim() })) });
    const doi = () => { NHAP.set(ma, doc()); $('[data-tt]', f).textContent = 'Có phần chưa lưu'; };
    const luu = async () => { const g = doc(); D.ban = (await api.post(U + '/ghi', { ma, ...g, hua: g.hua.filter(h => h.nd) })).ban; NHAP.delete(ma); };
    if (f) {
      f.addEventListener('input', doi); f.addEventListener('change', doi);
      on(f, 'click', '[data-them-hua]', () => { const h = $('[data-hua]', f); if (h.children.length >= 10) return App.toast('Mỗi buổi ghi tối đa 10 điều hứa', 'loi'); const t = document.createElement('div'); ve(t, dongHua(D)); h.append(t.firstElementChild); $('[name=nd]', h.lastElementChild).focus(); });
      on(f, 'click', '[data-bo-hua]', b => { b.closest('.ncr-hua').remove(); doi(); });
      f.addEventListener('submit', e => { e.preventDefault(); App.lam($('[type=submit]', f), async () => { await luu(); await App.lamMoi(); }, 'Đã lưu'); });
    }
    on(el, 'click', '[data-xong]', () => App.modal({
      tieuDe: 'Đã nói chuyện', rong: 'nho', nut: 'Xong buổi này', than: html`<p class="tt-duoi">Ghi chú vẫn sửa được sau khi bấm.</p><label class="kiem"><input type="checkbox" name="hen" checked>Hẹn luôn buổi sau</label><div data-ke>${oHen(D.ke, D.gio, congNgay(D.nay, 1))}</div>`,
      mo: d => $('[name=hen]', d).addEventListener('change', e => { $('[data-ke]', d).hidden = !e.target.checked; }),
      luu: async g => { if (f && NHAP.has(ma)) await luu(); await api.post(U + '/xong', { ma, ngay: g.hen ? g.ngay : '', gio: g.gio }); App.toast('Đã xong buổi này'); di({}); },
    }));
  };
  addEventListener('beforeunload', e => { if (NHAP.size) e.preventDefault(); });

  App.page('noi-chuyen', {
    ten: 'Nói chuyện riêng', icon: 'hai_ben',
    async render(el, q) {
      if (q.ma) return veBuoi(el, q.ma);
      const tab = App.la('chu') && q.tab === 'so' ? 'so' : 'toi';
      ve(el, html`<div class="dau"><div><h1>Nói chuyện riêng</h1><p class="mo">15 phút, hai tuần một lần, quản lý với từng người</p></div></div>
        ${App.la('chu') ? html`<div class="tab gach">${[['toi', 'Của tôi'], ['so', 'Cả công ty']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div>` : ''}<div data-than></div>`);
      on(el, 'click', '[data-tab]', b => di(b.dataset.tab === 'so' ? { tab: 'so' } : {}));
      await (tab === 'so' ? veSo : veToi)($('[data-than]', el), q);
    },
  });
})();
