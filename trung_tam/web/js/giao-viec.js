'use strict';
/* Việc được giao: thẻ việc, chuyển bước, tab Việc của tôi. Phiếu việc ở viec-phieu.js, hộp giao ở viec-giao.js, báo cáo phản hồi ở viec-phan-hoi.js, bảng việc ở viec-bang.js, việc nhóm không còn ai theo ở viec-ket.js, bộ mẫu ở viec-mau.js */
(() => {
  const U = '/tt/api/viec', TT = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const NUT = { nhan: 'Nhận việc', duyet: 'Duyệt', tra: 'Trả lại' }, BAO = { nhan: 'Đã nhận việc', duyet: 'Đã duyệt, việc xong', tra: 'Đã trả lại, người làm nhận được chuông', bo: 'Đã hủy việc' };
  const BUOC = { giao: 'giao việc', nhan: 'nhận việc', gui: 'gửi duyệt', xong: 'báo xong', duyet: 'duyệt', tra: 'trả lại', sua: 'sửa việc', loi: 'viết', bo: 'hủy', hoi: 'hỏi lại', dap: 'trả lời', xin_lui: 'xin lùi hạn', lui_duoc: 'đồng ý lùi hạn', lui_khong: 'giữ hạn cũ', chia: 'chia sẻ tới' };
  /* Hạn phản hồi việc vừa giao */
  _i.hen_gio = 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4.500l3 1.800';
  const hanPh = h => { const qua = h.slice(0, 16) < new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16), d = h.slice(0, 10), l = `${h.slice(11, 16)}${d === homNay() ? '' : d === congNgay(homNay(), 1) ? ' ngày mai' : ' ' + fmt.ngayNgan(d)}`; return { qua, chu: qua ? `Quá hạn phản hồi từ ${l}` : `Cần phản hồi trước ${l}` }; };
  const nutCua = (v, k) => k === 'xong' ? (v.duyet ? 'Gửi duyệt' : 'Đã xong') : NUT[k];
  const hanGon = v => v.tt === 3 ? `Xong ${fmt.ngayNgan(v.xong_luc)}` : v.tt === 2 ? `Hạn ${fmt.ngayNgan(v.han)}` : v.tre ? `Trễ ${-soNgay(homNay(), v.han)} ngày` : hanChu(v.han);
  /* Dòng số nhỏ dưới thẻ: bước nhỏ, việc con, lời trao đổi, tiến độ */
  const soNho = v => v.muc || v.con || v.loi ? html`<p class="mt-so">${v.muc ? html`<span title="Bước đã xong">${icon('xong')}${v.muc.xong}/${v.muc.tong}</span>` : ''}${v.con ? html`<span title="Việc con đã xong">${icon('viec')}${v.con.xong}/${v.con.tong} việc con</span>` : ''}${v.loi ? html`<span title="Lời trao đổi">${icon('chat')}${v.loi}</span>` : ''}${v.pt == null ? '' : html`<i class="mt-td" role="img" aria-label="Đã xong ${v.pt}%"><s style="width:${v.pt}%"></s></i><b class="so">${v.pt}%</b>`}</p>` : '';
  const the = (v, aiLam = true) => html`<article class="mt-v ${v.uu ? 'uu' : ''} ${v.tre ? 'tre' : ''}"><p class="mt-ma"><span class="so">V${v.id}</span>${v.uu ? html`<em>Ưu tiên</em>` : ''}${v.cha ? html`<span class="mt-cha" title="Việc cha: ${v.cha.ten}">${icon('phai')}${v.cha.ten}</span>` : ''}</p><button type="button" class="mt-v-ten" data-viec="${v.id}">${v.ten}</button><small>${v.da ? html`${icon('cot')}<span title="Dự án">${v.da.ten}</span>` : v.kq_ten ? html`${icon('dich')}<span>${v.kq_ten}</span>` : v.phong ? html`${icon('chat')}<span>${v.phong.ten}</span>` : 'Việc thường ngày'}</small>${soNho(v)}
    ${v.tra && v.tt < 2 ? html`<p class="mt-tra"><b>Cần sửa:</b> ${v.tra}</p>` : ''}
    ${v.ph && v.tt < 2 ? html`<p class="mt-ph ${hanPh(v.ph).qua ? 'qua' : ''}">${icon('hen_gio')}<span>${hanPh(v.ph).chu}</span></p>` : ''}
    <footer>${aiLam ? html`${MT.mat(v.ai)}<span>${v.ai?.ten || ''}${v.phoi.length ? ` và ${v.phoi.length} người phối hợp` : ''}</span>` : html`<span>${v.giao?.id === v.ai?.id ? 'Tự đề xuất' : `${v.giao?.ten || ''} giao`}</span>`}<time class="so">${hanGon(v)}</time></footer>
    ${v.lam.some(k => NUT[k] || k === 'xong') ? html`<div class="mt-nut">${v.lam.filter(k => NUT[k] || k === 'xong').map((k, i) => html`<button type="button" class="nut be ${i ? '' : 'chinh'}" data-buoc="${k}" data-id="${v.id}">${nutCua(v, k)}</button>`)}</div>` : ''}</article>`;
  MT.dongViec = v => html`<li>${MT.mat(v.ai)}<button type="button" data-viec="${v.id}">${v.ten}<small>${v.ai?.ten || ''}, ${hanGon(v).toLowerCase()}</small></button><span class="tt ${TT[v.tt][1]}">${TT[v.tt][0]}</span></li>`;

  /* ---------- Chuyển bước ---------- */
  const guiBuoc = async (nut, id, viec, ly_do = '', chu = BAO[viec]) => { if (await App.lam(nut, async () => { await api.post(U + '/buoc', { id, viec, ly_do }); return true; }, chu)) { MT.moi(); return true; } };
  /* Dữ liệu việc vừa đổi: vẽ lại màn đang mở. Trong màn chat thì chỉ tải lại danh sách việc */
  MT.moi = () => { App.demViec(); App.hien === 'chat-nb' ? App.NB.viecMoi?.() : App.lamMoi(); };
  const lam = (nut, v, viec) => {
    if (viec === 'tra') return App.modal({ tieuDe: 'Trả lại để làm thêm', rong: 'nho', nut: 'Trả lại', than: html`<p class="mt-hop-ten"><b>${v.ten}</b></p>${o('Cần sửa gì', html`<textarea name="ly_do" maxlength="300" rows="3"></textarea>`, { bat: true })}`, luu: async f => { await api.post(U + '/buoc', { id: v.id, viec, ly_do: f.ly_do }); App.toast(BAO.tra); MT.moi(); } });
    if (viec === 'xong') return App.viecChung().then(c => c.ketQua({ ten: v.ten, xong_khi: v.xong_khi, duyet: v.duyet, tieuDe: v.duyet ? 'Gửi duyệt việc này?' : '', nut: nutCua(v, viec), bao: v.duyet ? 'Đã gửi duyệt' : 'Đã xong việc', gui: async r => { await api.post(U + '/buoc', { id: v.id, viec, ly_do: r.nd, anh: r.anh, link: r.link }); MT.moi(); } }), e => App.toast(e.message, 'loi'));
    return guiBuoc(nut, v.id, viec);
  };
  /* Việc giao trong Chat nội bộ: hai bước, đánh dấu xong ngay tại đây hoặc mở đúng tin để hỏi lại */
  const hanChat = v => !v.han ? 'Không hạn' : `${v.tre ? 'Trễ' : 'Hạn'} ${v.han.slice(11)}${v.han.slice(0, 10) === homNay() ? ' hôm nay' : ' ' + fmt.ngayNgan(v.han)}`;
  const theChat = v => html`<article class="mt-v ${v.tre ? 'tre' : ''}">${v.roi ? html`<p class="mt-v-ten">${v.ten}</p>` : html`<button type="button" class="mt-v-ten" data-mo-chat="${v.tin}">${v.ten}</button>`}<small>${icon('chat')}<span>${v.phong || 'Nhắn riêng'}</span></small>
    <footer><span>${v.giao ? `${v.giao} giao` : 'Tự ghi'}</span><time class="so">${hanChat(v)}</time></footer>${v.roi ? html`<p class="mo nho-chu">Bạn đã rời nhóm. Làm xong thì báo ${v.giao} đánh dấu giúp.</p>` : html`<div class="mt-nut"><button type="button" class="nut be chinh" data-xong-chat="${v.tin}">Đã xong</button><button type="button" class="nut be" data-mo-chat="${v.tin}">Mở chat</button></div>`}</article>`;
  const gan = (el, tim) => { on(el, 'click', '[data-buoc]', b => lam(b, tim(+b.dataset.id), b.dataset.buoc)); on(el, 'click', '[data-viec]', b => MT.moViec(+b.dataset.viec)); };

  MT.V = { U, TT, BUOC, the, lam, gan, hanGon, nutCua, guiBuoc, hanPh };

  /* ---------- Tab Việc của tôi ---------- */
  MT.veToi = async el => {
    const D = await api.get(U + '/toi'), chat = D.chat, ds = [...D.mo, ...D.cho_duyet, ...D.phoi], uu = D.mo.filter(v => v.uu && v.tt < 2), khac = D.mo.filter(v => !v.uu && v.tt < 2), cho = D.mo.filter(v => v.tt === 2);
    const nhom = (ten, c, ai) => c.length ? html`<section><h2>${ten} ${dem(c.length)}</h2><div class="mt-luoi">${c.map(v => the(v, ai))}</div></section>` : '';
    ve(el, html`${D.cham.cham ? html`<a class="mt-ph qua mt-cham-toi" href="#muc-tieu?tab=phan-hoi">${icon('hen_gio')}<span>Tháng này bạn chậm phản hồi <b>${D.cham.cham} lần</b>${D.cham.cham >= D.cham.lan ? ', đã vào nhóm chậm nhiều lần' : ''}. Việc mới giao cần phản hồi trong ${D.cham.phut} phút giờ làm.</span>${icon('phai')}</a>` : ''}<div class="mt-hai"><div class="mt-cot-chinh">${nhom('Chờ bạn duyệt', D.cho_duyet, true)}${nhom('Ưu tiên tuần này', uu, false)}${nhom('Việc khác', khac, false)}${chat.tong ? html`<section><h2>Giao trong chat ${dem(chat.tong)}</h2><div class="mt-luoi">${chat.ds.map(theChat)}</div>${chat.tong > chat.ds.length ? html`<button type="button" class="nut mt-them-o" data-het-chat>Xem đủ ${chat.tong} việc trong Chat nội bộ</button>` : ''}</section>` : ''}${nhom('Việc tôi phối hợp', D.phoi, true)}${nhom('Đang chờ duyệt', cho, false)}<div data-ket></div>${D.mo_tong > D.mo.length ? html`<p><a class="nut mt-them-o" href="#muc-tieu?tab=giao&ai=${App.me.id}">Còn ${fmt.so(D.mo_tong - D.mo.length)} việc chưa hiện, xem ở Bảng việc</a></p>` : ''}
        ${ds.length || chat.tong ? '' : html`<div class="khoi">${trong('Bạn chưa có việc nào được giao', 'Việc quản lý giao sẽ hiện ở đây và ở chuông. Bạn cũng tự thêm được việc cho mình.')}</div>`}</div>
      <aside class="khoi"><div data-cua-toi><h2>Kết quả tôi chịu trách nhiệm</h2>${D.kq.length ? html`<ul class="mt-toi-kq">${D.kq.map(k => html`<li><b>${k.ten}</b><p><span class="so">${k.an ? '' : `${k.nay == null ? '' : `Đang ${MT.so(k.nay, k.dv)}, `}đích ${MT.so(k.dich, k.dv)}`}</span> ${MT.nhan(k.muc)}</p>${MT.thanh(k.p, k.muc, k.nhip)}${k.nhap ? html`<button type="button" class="nut be" data-nhap="${k.id}">${icon('sua')}Nhập số</button>` : ''}</li>`)}</ul>` : html`<p class="mo">Quý này bạn chưa đứng tên kết quả nào.</p>`}</div>
        <p class="mo nho-chu mt-ghi">${D.xong_tuan ? `Tuần này bạn đã xong ${D.xong_tuan} việc. ` : ''}Việc gọi, nhắn khách hằng ngày nằm ở màn Việc hôm nay của từng dự án.</p></aside></div>`);
    gan(el, id => ds.find(v => v.id === id)); MT.veCuaToi($('[data-cua-toi]', el)).catch(() => { }); /* chưa lấy được thì giữ danh sách kết quả đã vẽ */
    MT.veKet($('[data-ket]', el)).catch(e => { const c = $('[data-ket]', el); if (c) c.textContent = 'Chưa lấy được việc nhóm không còn ai theo. ' + e.message; });
    on(el, 'click', '[data-mo-chat]', b => { const v = chat.ds.find(i => i.tin === +b.dataset.moChat); App.diToi('chat-nb', { p: v.p, tin: v.tin }); });
    on(el, 'click', '[data-het-chat]', () => App.diToi('chat-nb', { x: 'viec' }));
    on(el, 'click', '[data-xong-chat]', async b => { const v = chat.ds.find(i => i.tin === +b.dataset.xongChat); try { await App.viecChung(); } catch (e) { return App.toast(e.message, 'loi'); } App.VC.ketQua({ ten: v.ten, link: false, dai: 500, duong: '/tt/api/tc/anh', bao: 'Đã xong, người giao thấy ngay trong chat', gui: async r => { await api.post('/tt/api/tc/viec/xong', { id: v.tin, xong: true, kq: r.nd, anh: r.anh }); App.lamMoi(); } }); });
    on(el, 'click', '[data-nhap]', b => MT.nhapSo(D.kq.find(k => k.id === +b.dataset.nhap)));
  };
})();
