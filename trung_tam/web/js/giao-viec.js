'use strict';
/* Việc được giao: thẻ việc, chuyển bước, tab Việc của tôi. Phiếu việc và hộp giao ở viec-phieu.js, bảng việc ở viec-bang.js, bộ mẫu ở viec-mau.js */
(() => {
  const U = '/tt/api/viec', TT = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const NUT = { nhan: 'Nhận việc', duyet: 'Duyệt', tra: 'Trả lại' }, BAO = { nhan: 'Đã nhận việc', duyet: 'Đã duyệt, việc xong', tra: 'Đã trả lại, người làm nhận được chuông', bo: 'Đã hủy việc' };
  const BUOC = { giao: 'giao việc', nhan: 'nhận việc', gui: 'gửi duyệt', xong: 'báo xong', duyet: 'duyệt', tra: 'trả lại', sua: 'sửa việc', loi: 'viết', bo: 'hủy', hoi: 'hỏi lại', dap: 'trả lời', xin_lui: 'xin lùi hạn', lui_duoc: 'đồng ý lùi hạn', lui_khong: 'giữ hạn cũ' };
  const nutCua = (v, k) => k === 'xong' ? (v.duyet ? 'Gửi duyệt' : 'Đã xong') : NUT[k];
  const hanGon = v => v.tt === 3 ? `Xong ${fmt.ngayNgan(v.xong_luc)}` : v.tt === 2 ? `Hạn ${fmt.ngayNgan(v.han)}` : v.tre ? `Trễ ${-soNgay(homNay(), v.han)} ngày` : hanChu(v.han);
  /* Dòng số nhỏ dưới thẻ: bước nhỏ, việc con, lời trao đổi, tiến độ */
  const soNho = v => v.muc || v.con || v.loi ? html`<p class="mt-so">${v.muc ? html`<span title="Bước đã xong">${icon('xong')}${v.muc.xong}/${v.muc.tong}</span>` : ''}${v.con ? html`<span title="Việc con đã xong">${icon('viec')}${v.con.xong}/${v.con.tong} việc con</span>` : ''}${v.loi ? html`<span title="Lời trao đổi">${icon('chat')}${v.loi}</span>` : ''}${v.pt == null ? '' : html`<i class="mt-td" role="img" aria-label="Đã xong ${v.pt}%"><s style="width:${v.pt}%"></s></i><b class="so">${v.pt}%</b>`}</p>` : '';
  const the = (v, aiLam = true) => html`<article class="mt-v ${v.uu ? 'uu' : ''} ${v.tre ? 'tre' : ''}"><p class="mt-ma"><span class="so">V${v.id}</span>${v.uu ? html`<em>Ưu tiên</em>` : ''}${v.cha ? html`<span class="mt-cha" title="Việc cha: ${v.cha.ten}">${icon('phai')}${v.cha.ten}</span>` : ''}</p><button type="button" class="mt-v-ten" data-viec="${v.id}">${v.ten}</button><small>${v.kq_ten ? html`${icon('dich')}<span>${v.kq_ten}</span>` : v.phong ? html`${icon('chat')}<span>${v.phong.ten}</span>` : 'Việc thường ngày'}</small>${soNho(v)}
    ${v.tra && v.tt < 2 ? html`<p class="mt-tra"><b>Cần sửa:</b> ${v.tra}</p>` : ''}
    <footer>${aiLam ? html`${MT.mat(v.ai)}<span>${v.ai?.ten || ''}</span>` : html`<span>${v.giao?.id === v.ai?.id ? 'Tự đề xuất' : `${v.giao?.ten || ''} giao`}</span>`}<time class="so">${hanGon(v)}</time></footer>
    ${v.lam.some(k => NUT[k] || k === 'xong') ? html`<div class="mt-nut">${v.lam.filter(k => NUT[k] || k === 'xong').map((k, i) => html`<button type="button" class="nut be ${i ? '' : 'chinh'}" data-buoc="${k}" data-id="${v.id}">${nutCua(v, k)}</button>`)}</div>` : ''}</article>`;
  MT.dongViec = v => html`<li>${MT.mat(v.ai)}<button type="button" data-viec="${v.id}">${v.ten}<small>${v.ai?.ten || ''}, ${hanGon(v).toLowerCase()}</small></button><span class="tt ${TT[v.tt][1]}">${TT[v.tt][0]}</span></li>`;

  /* ---------- Chuyển bước ---------- */
  const guiBuoc = async (nut, id, viec, ly_do = '', chu = BAO[viec]) => { if (await App.lam(nut, async () => { await api.post(U + '/buoc', { id, viec, ly_do }); return true; }, chu)) { App.demViec(); App.lamMoi(); return true; } };
  const lam = (nut, v, viec) => {
    if (viec === 'tra') return App.modal({ tieuDe: 'Trả lại để làm thêm', rong: 'nho', nut: 'Trả lại', than: html`<p class="mt-hop-ten"><b>${v.ten}</b></p>${o('Cần sửa gì', html`<textarea name="ly_do" maxlength="300" rows="3"></textarea>`, { bat: true })}`, luu: async f => { await api.post(U + '/buoc', { id: v.id, viec, ly_do: f.ly_do }); App.toast(BAO.tra); App.demViec(); App.lamMoi(); } });
    if (viec === 'xong') return App.modal({ tieuDe: v.duyet ? 'Gửi duyệt việc này?' : 'Việc này đã xong?', rong: 'nho', nut: nutCua(v, viec), than: html`<p class="mt-hop-ten"><b>${v.ten}</b><br><span class="mo">Xong khi: ${v.xong_khi}</span></p>${o('Ghi kết quả', html`<textarea name="ly_do" maxlength="300" rows="2" placeholder="Ví dụ: đã gọi 40 khách, 6 khách đặt lại"></textarea>`)}`, luu: async f => { await api.post(U + '/buoc', { id: v.id, viec, ly_do: f.ly_do }); App.toast(v.duyet ? 'Đã gửi duyệt' : 'Đã xong việc'); App.demViec(); App.lamMoi(); } });
    return guiBuoc(nut, v.id, viec);
  };
  /* Việc giao trong Chat nội bộ: hai bước, đánh dấu xong ngay tại đây hoặc mở đúng tin để hỏi lại */
  const hanChat = v => !v.han ? 'Không hạn' : `${v.tre ? 'Trễ' : 'Hạn'} ${v.han.slice(11)}${v.han.slice(0, 10) === homNay() ? ' hôm nay' : ' ' + fmt.ngayNgan(v.han)}`;
  const theChat = v => html`<article class="mt-v ${v.tre ? 'tre' : ''}"><button type="button" class="mt-v-ten" data-mo-chat="${v.tin}">${v.ten}</button><small>${icon('chat')}<span>${v.phong || 'Nhắn riêng'}</span></small>
    <footer><span>${v.giao ? `${v.giao} giao` : 'Tự ghi'}</span><time class="so">${hanChat(v)}</time></footer><div class="mt-nut"><button type="button" class="nut be chinh" data-xong-chat="${v.tin}">Đã xong</button><button type="button" class="nut be" data-mo-chat="${v.tin}">Mở chat</button></div></article>`;
  const gan = (el, tim) => { on(el, 'click', '[data-buoc]', b => lam(b, tim(+b.dataset.id), b.dataset.buoc)); on(el, 'click', '[data-viec]', b => MT.moViec(+b.dataset.viec)); };

  MT.V = { U, TT, BUOC, the, lam, gan, hanGon, nutCua, guiBuoc };

  /* ---------- Tab Việc của tôi ---------- */
  MT.veToi = async el => {
    const D = await api.get(U + '/toi'), chat = D.chat, ds = [...D.mo, ...D.cho_duyet], uu = D.mo.filter(v => v.uu && v.tt < 2), khac = D.mo.filter(v => !v.uu && v.tt < 2), cho = D.mo.filter(v => v.tt === 2);
    const nhom = (ten, c, ai) => c.length ? html`<section><h2>${ten} ${dem(c.length)}</h2><div class="mt-luoi">${c.map(v => the(v, ai))}</div></section>` : '';
    ve(el, html`<div class="mt-hai"><div class="mt-cot-chinh">${nhom('Chờ bạn duyệt', D.cho_duyet, true)}${nhom('Ưu tiên tuần này', uu, false)}${nhom('Việc khác', khac, false)}${chat.tong ? html`<section><h2>Giao trong chat ${dem(chat.tong)}</h2><div class="mt-luoi">${chat.ds.map(theChat)}</div>${chat.tong > chat.ds.length ? html`<button type="button" class="nut mt-them-o" data-het-chat>Xem đủ ${chat.tong} việc trong Chat nội bộ</button>` : ''}</section>` : ''}${nhom('Đang chờ duyệt', cho, false)}
        ${ds.length || chat.tong ? '' : html`<div class="khoi">${trong('Bạn chưa có việc nào được giao', 'Việc quản lý giao sẽ hiện ở đây và ở chuông. Bạn cũng tự thêm được việc cho mình.')}</div>`}</div>
      <aside class="khoi"><h2>Kết quả tôi chịu trách nhiệm</h2>${D.kq.length ? html`<ul class="mt-toi-kq">${D.kq.map(k => html`<li><b>${k.ten}</b><p><span class="so">${k.an ? '' : `${k.nay == null ? '' : `Đang ${MT.so(k.nay, k.dv)}, `}đích ${MT.so(k.dich, k.dv)}`}</span> ${MT.nhan(k.muc)}</p>${MT.thanh(k.p, k.muc, k.nhip)}${k.nhap ? html`<button type="button" class="nut be" data-nhap="${k.id}">${icon('sua')}Nhập số</button>` : ''}</li>`)}</ul>` : html`<p class="mo">Quý này bạn chưa đứng tên kết quả nào.</p>`}
        <p class="mo nho-chu mt-ghi">${D.xong_tuan ? `Tuần này bạn đã xong ${D.xong_tuan} việc. ` : ''}Việc gọi, nhắn khách hằng ngày nằm ở màn Việc hôm nay của từng dự án.</p></aside></div>`);
    gan(el, id => ds.find(v => v.id === id));
    on(el, 'click', '[data-mo-chat]', b => { const v = chat.ds.find(i => i.tin === +b.dataset.moChat); App.diToi('chat-nb', { p: v.p, tin: v.tin }); });
    on(el, 'click', '[data-het-chat]', () => App.diToi('chat-nb', { x: 'viec' }));
    on(el, 'click', '[data-xong-chat]', async b => { if (await App.lam(b, async () => { await api.post('/tt/api/tc/viec/xong', { id: +b.dataset.xongChat, xong: true }); return true; }, 'Đã xong, người giao thấy ngay trong chat')) App.lamMoi(); });
    on(el, 'click', '[data-nhap]', b => MT.nhapSo(D.kq.find(k => k.id === +b.dataset.nhap)));
  };
})();
