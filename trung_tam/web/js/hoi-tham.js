'use strict';
/* Hỏi thăm hằng tháng: dải ngắn ở Trang của tôi, hộp trả lời, hộp kết quả, công tắc ở Cài đặt hệ thống. Chỉ tải khi phần này đang bật hoặc mở cài đặt.
   Cách giữ kín người trả lời nằm ở trung_tam/hoi_tham.py. Ở đây: không nhớ gì về phiếu đã gửi trong trình duyệt, kẻo máy dùng chung để lộ */
(() => {
  const D = '/tt/api/hoi-tham', thang = t => `tháng ${+t.slice(5)}`, ngay = s => `${s.slice(8)}/${s.slice(5, 7)}`;
  const KIEU = html`<style>
    .ht { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; padding: 12px 16px; } .ht > .icon { flex: none; width: 24px; height: 24px; color: var(--chinh); } .ht > div { flex: 1; min-width: 0; } .ht b, .ht small { display: block; overflow-wrap: anywhere; } .ht small { color: var(--chu-mo); } .ht .xau { color: var(--do); } .ht > span { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
    .ht-cau { margin: 0 0 16px; padding: 0; border: 0; } .ht-cau legend { padding: 0; margin-bottom: 8px; font-weight: 600; } .ht-muc { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; } .ht-muc label { position: relative; display: grid; place-items: center; min-height: 44px; font-size: 17px; font-weight: 650; border: 1px solid var(--vien-dam); border-radius: 10px; cursor: pointer; } .ht-muc input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; } .ht-muc label:has(:checked) { color: #fff; background: var(--chinh); border-color: var(--chinh); } .ht-muc label:has(:focus-visible) { outline: 2px solid var(--chinh); outline-offset: 2px; }
    .ht-dau { display: flex; justify-content: space-between; gap: 12px; margin-top: 4px; font-size: var(--chu-nho); color: var(--chu-mo); } .ht-kin { margin-top: 14px; font-size: var(--chu-nho); color: var(--chu-mo); } .ht-kin summary { width: fit-content; font-weight: 600; color: var(--chinh); cursor: pointer; } .ht-kin p { margin: 6px 0 0; }
    .ht-dot + .ht-dot { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--vien); } .ht-dot h3 { display: flex; align-items: baseline; gap: 8px; font-size: 16px; } .ht-dot h3 small { font-weight: 400; color: var(--chu-mo); } .ht-dot dl { display: grid; gap: 8px; margin: 10px 0; } .ht-dot dl div { display: grid; grid-template-columns: 1fr 96px 34px; align-items: center; gap: 10px; } .ht-dot dt { min-width: 0; } .ht-dot dd { margin: 0; font-weight: 700; text-align: right; } .ht-dot dl i { height: 8px; border-radius: 4px; background: linear-gradient(var(--m1), var(--m1)) 0 / var(--p) 100% no-repeat var(--vien); }
    .ht-dot > p { margin: 8px 0; overflow-wrap: anywhere; } .ht-gop { margin: 8px 0; padding: 0; list-style: none; } .ht-gop li { padding: 8px 0; border-top: 1px solid var(--vien); white-space: pre-line; overflow-wrap: anywhere; }
    @media (max-width: 860px) { .ht { flex-wrap: wrap; padding: 12px; } .ht > div { flex-basis: calc(100% - 40px); } .ht > span { flex: 1; } .ht > span .nut { flex: 1; min-height: 44px; } .ht-dot dl div { grid-template-columns: 1fr 64px 30px; } .ht-dot .nut { min-height: 44px; } }
  </style>`;
  const KIN = html`<details class="ht-kin"><summary>CRM giữ kín thế nào</summary>
    <p>Điểm và góp ý không ghi kèm tên hay giờ gửi. Kết quả chỉ hiện sau khi đợt đóng và khi có từ 5 người trả lời.</p>
    <p>Trong lúc đợt mở, CRM giữ tạm danh sách ai đã gửi để không ai gửi hai lần, danh sách này không ai xem được trên màn hình và bị xóa khi đóng đợt.</p>
    <p>Phiếu được gom đủ 5 người mới lưu. Nếu CRM khởi động lại trước lúc đó, phiếu đang chờ sẽ mất và bạn thấy lời mời hiện lại, nhờ bạn trả lời lần nữa.</p>
    <p>Người giữ máy chủ vẫn có thể can thiệp vào phần mềm, và cách viết của bạn có thể làm người quen đoán ra.</p></details>`;

  const traLoi = (S, xong) => App.modal({
    tieuDe: `Hỏi thăm ${thang(S.dot.thang)}`, rong: 'ht-hop', nut: 'Gửi',
    than: html`${S.cau.map(([c, a, b], i) => html`<fieldset class="ht-cau"><legend>${i + 1}. ${c}</legend><div class="ht-muc">${[1, 2, 3, 4, 5].map(n => html`<label><input type="radio" name="c${i}" value="${n}" aria-label="${n}${n === 1 ? ', ' + a : n === 5 ? ', ' + b : ''}">${n}</label>`)}</div><div class="ht-dau"><span>${a}</span><span>${b}</span></div></fieldset>`)}
      ${o('Góp ý, không bắt buộc', html`<textarea name="gop" rows="3" maxlength="500" autocomplete="off"></textarea>`, { goi: 'Đừng ghi tên mình hay chi tiết chỉ mình bạn biết. Lãnh đạo đọc nguyên văn.' })}${KIN}`,
    luu: async f => {
      const diem = S.cau.map((_, i) => +f['c' + i]); if (diem.some(n => !n)) throw new Error('Chọn mức cho đủ 3 câu');
      await api.post(D + '/gui', { diem, gop_y: f.gop }); App.toast('Đã nhận phiếu, cảm ơn bạn'); xong();
    },
  });

  const dangViec = (d, xong) => App.modal({
    tieuDe: `Một việc sẽ đổi sau ${thang(d.thang)}`, rong: 'nho', nut: 'Đăng cho mọi người',
    than: html`${o('Việc gì, ai làm, bao giờ xong', html`<textarea name="viec" rows="4" maxlength="300" placeholder="Ví dụ: từ thứ Hai, đơn gấp có một người trực riêng tới 18 giờ"></textarea>`, { goi: 'Mọi nhân viên thấy câu này. Đăng rồi không sửa được. Đừng nhắc ai đã góp ý.' })}`,
    luu: async f => { await api.post(D + '/viec', { dot: d.id, viec: f.viec }); App.toast('Đã đăng'); xong(); },
  });

  const veDot = (d, { cau, ql }) => html`<section class="ht-dot" data-dot="${d.id}"><h3>${thang(d.thang).replace('t', 'T')}<small>${d.so ? `${fmt.so(d.so)} người trả lời` : ''}</small></h3>
    ${d.so ? html`<dl>${d.tb.map((n, i) => html`<div><dt>${cau[i]}</dt><i style="--p:${n * 20}%" aria-hidden="true"></i><dd class="so">${fmt.so(n)}</dd></div>`)}</dl><p>${d.viec ? html`<b>Sẽ đổi:</b> ${d.viec}` : html`<span class="mo">Lãnh đạo chưa đăng việc sẽ đổi, hạn ${ngay(d.han)}.</span>`}</p>${ql ? html`<div data-gop><button type="button" class="nut be" data-xem-gop="1">Đọc góp ý</button></div>` : ''}` : html`<p class="mo">Chưa đủ 5 người trả lời nên không có kết quả. Các phiếu đã bị xóa.</p>`}</section>`;
  const ketQua = async () => {
    let trang = 1, K = await api.get(D + '/ds', { trang });
    const d = App.modal({ tieuDe: 'Kết quả hỏi thăm', than: html`<p class="mo">Điểm trung bình, thang 1 tới 5.</p><div data-ds>${K.ds.map(x => veDot(x, K))}</div><button type="button" class="nut" data-them ${K.tong > K.moi ? '' : 'hidden'}>Xem đợt cũ hơn</button>` });
    on(d, 'click', '[data-them]', b => App.lam(b, async () => { K = await api.get(D + '/ds', { trang: ++trang }); $('[data-ds]', d).insertAdjacentHTML('beforeend', String(html`${K.ds.map(x => veDot(x, K))}`)); b.hidden = trang * K.moi >= K.tong; }));
    on(d, 'click', '[data-xem-gop]', b => App.lam(b, async () => {
      const g = b.closest('[data-gop]'), t = +b.dataset.xemGop, G = await api.get(D + '/gop-y', { dot: b.closest('[data-dot]').dataset.dot, trang: t });
      b.remove(); g.insertAdjacentHTML('beforeend', String(G.tong ? html`${t === 1 ? html`<b>Góp ý</b>` : ''}<ul class="ht-gop">${G.ds.map(c => html`<li>${c}</li>`)}</ul>${t * G.moi < G.tong ? html`<button type="button" class="nut be" data-xem-gop="${t + 1}">Xem thêm góp ý</button>` : ''}` : html`<p class="mo">Không ai viết góp ý.</p>`));
    }));
  };

  App.hoiTham = async el => {
    const ve1 = async () => {
      const S = await api.get(D), { dot, cuoi, ql } = S; if (!S.bat || !el) return ve(el, '');
      const no = ql && cuoi?.han, tre = no && S.nay > cuoi.han, xem = cuoi ? html`<button type="button" class="nut" data-ket-qua>Kết quả</button>` : '';
      const [tieu, phu, nut] = no ? [`Đăng một việc sẽ đổi sau hỏi thăm ${thang(cuoi.thang)}`, html`<small class="${tre ? 'xau' : ''}">${tre ? `Quá hạn từ ${ngay(cuoi.han)}` : `Hạn ${ngay(cuoi.han)}`}. Chưa đăng thì chưa mở được đợt sau.</small>`, html`${xem}<button type="button" class="nut chinh" data-dang>Đăng việc</button>`]
        : dot && ql ? [`Đang hỏi thăm ${thang(dot.thang)}`, html`<small>Nhận phiếu hết ngày ${ngay(dot.den)}. Có kết quả khi đợt đóng và đủ ${S.nguong} người trả lời.</small>`, xem]
        : dot && dot.da ? ['Đã nhận phiếu của bạn', html`<small>Có kết quả sau ngày ${ngay(dot.den)}, nếu đủ ${S.nguong} người trả lời.</small>`, xem]
        : dot ? [`Hỏi thăm ${thang(dot.thang)}`, html`<small>3 câu, chưa tới một phút, không ghi tên. Nhận hết ngày ${ngay(dot.den)}.</small>`, html`${xem}<button type="button" class="nut chinh" data-tra-loi>Trả lời</button>`]
        : ql && !S.chua_mo ? ['Hỏi thăm hằng tháng', html`<small>3 câu cho nhân viên, mở trong 7 ngày rồi tự đóng.</small>`, html`${xem}<button type="button" class="nut chinh" data-mo-dot>Mở đợt ${thang(S.nay.slice(0, 7))}</button>`]
        : cuoi?.so ? [cuoi.viec ? `Sẽ đổi: ${cuoi.viec}` : `Có kết quả hỏi thăm ${thang(cuoi.thang)}`, html`<small>${cuoi.viec ? `Từ hỏi thăm ${thang(cuoi.thang)}` : `Lãnh đạo sẽ đăng một việc sẽ đổi trước ngày ${ngay(cuoi.han)}`}</small>`, xem]
        : cuoi ? [`Hỏi thăm ${thang(cuoi.thang)} chưa đủ ${S.nguong} người trả lời`, html`<small>Không có kết quả, các phiếu đã bị xóa.</small>`, xem]
        : ql ? ['Hỏi thăm hằng tháng', html`<small>${S.chua_mo}</small>`, ''] : [];
      ve(el, tieu ? html`${KIEU}<section class="khoi ht">${icon('chat')}<div><b>${tieu}</b>${phu}</div><span>${nut}</span></section>` : '');
      el._ht = S;
    };
    on(el, 'click', '[data-tra-loi]', () => traLoi(el._ht, ve1));
    on(el, 'click', '[data-dang]', () => dangViec(el._ht.cuoi, ve1));
    on(el, 'click', '[data-ket-qua]', b => App.lam(b, ketQua));
    on(el, 'click', '[data-mo-dot]', async b => { if (await App.hoi('Mở đợt hỏi thăm?', { giaiThich: 'Mọi nhân viên thấy lời mời ở Trang của tôi trong 7 ngày. Khi có kết quả, bạn có 7 ngày để đăng một việc sẽ đổi. Chưa đăng thì không mở được đợt sau.', nut: 'Mở đợt' }) && await App.lam(b, () => api.post(D + '/mo'), 'Đã mở đợt hỏi thăm')) ve1(); });
    await ve1();
  };

  /* Một dòng ở Cài đặt hệ thống, mục Trang của tôi */
  App.caiDatHoiTham = async (el, dong) => {
    let { bat } = await api.get(D);
    const ve1 = () => ve(el, dong('Hỏi thăm hằng tháng', bat ? 'Đang bật. Chủ hệ thống, Giám đốc mở đợt ở Trang của tôi, mỗi tháng một đợt' : 'Đang tắt. 3 câu và một ô góp ý, không ghi tên. Chỉ bật khi lãnh đạo sẵn sàng đổi một việc sau mỗi đợt', html`<button type="button" class="nut" data-ht-bat>${bat ? 'Tắt' : 'Bật'}</button>`));
    on(el, 'click', '[data-ht-bat]', async b => { if (await App.lam(b, () => api.post(D + '/bat', { bat: !bat }), bat ? 'Đã tắt' : 'Đã bật')) { bat = !bat; ve1(); } });
    ve1();
  };
})();
