'use strict';
/* Việc được giao: hộp Giao việc, thẻ việc, tab Giao việc (bốn cột), tab Việc của tôi, hộp xem một việc */
(() => {
  const U = '/tt/api/viec', TT = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const NUT = { nhan: 'Nhận việc', duyet: 'Duyệt', tra: 'Trả lại' }, BAO = { nhan: 'Đã nhận việc', duyet: 'Đã duyệt, việc xong', tra: 'Đã trả lại, người làm nhận được chuông', bo: 'Đã hủy việc' };
  const BUOC = { giao: 'giao việc', nhan: 'nhận việc', gui: 'gửi duyệt', xong: 'báo xong', duyet: 'duyệt', tra: 'trả lại', sua: 'sửa việc', bo: 'hủy', hoi: 'hỏi lại', dap: 'trả lời', xin_lui: 'xin lùi hạn', lui_duoc: 'đồng ý lùi hạn', lui_khong: 'giữ hạn cũ' };
  const nutCua = (v, k) => k === 'xong' ? (v.duyet ? 'Gửi duyệt' : 'Đã xong') : NUT[k];
  const hanGon = v => v.tt === 3 ? `Xong ${fmt.ngayNgan(v.xong_luc)}` : v.tt === 2 ? `Hạn ${fmt.ngayNgan(v.han)}` : v.tre ? `Trễ ${-soNgay(homNay(), v.han)} ngày` : hanChu(v.han);
  const the = (v, aiLam = true) => html`<article class="mt-v ${v.uu ? 'uu' : ''} ${v.tre ? 'tre' : ''}"><button type="button" class="mt-v-ten" data-viec="${v.id}">${v.ten}</button><small>${v.uu && aiLam ? html`<em>Ưu tiên</em>` : ''}${v.kq_ten ? html`${icon('dich')}<span>${v.kq_ten}</span>` : 'Việc thường ngày'}</small>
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

  MT.moViec = async id => {
    let D; try { D = await api.get(U + '/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const v = D.viec, phu = (D.nhanh?.lam || []).filter(k => /^(hoi|lui)/.test(k)), d = App.modal({ tieuDe: v.ten, than: html`<p class="mt-d-tt"><span class="tt ${TT[v.tt][1]}">${TT[v.tt][0]}</span>${v.uu ? html`<span class="tt chu-y">Ưu tiên</span>` : ''}<span class="${v.tre ? 'mt-tre' : ''}">${hanGon(v)}${v.tt < 2 ? `, ${fmt.ngay(v.han)}` : ''}</span></p>
      ${v.tra && v.tt < 2 ? html`<p class="mt-tra"><b>Cần sửa:</b> ${v.tra}</p>` : ''}
      <dl class="mt-dl"><dt>Xong khi</dt><dd>${v.xong_khi}</dd><dt>Phục vụ kết quả</dt><dd>${v.kq_ten || 'Việc thường ngày, không gắn mục tiêu'}</dd><dt>Người làm</dt><dd>${v.ai?.ten || ''}</dd><dt>Người giao</dt><dd>${v.giao?.id === v.ai?.id ? 'Tự đề xuất' : v.giao?.ten || ''}</dd></dl>
      ${v.lam.length ? html`<div class="mt-d-nut">${v.lam.map((k, i) => k === 'sua' ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : k === 'bo' ? html`<button type="button" class="nut" data-bo>Hủy việc</button>` : html`<button type="button" class="nut ${i ? '' : 'chinh'}" data-b="${k}">${nutCua(v, k)}</button>`)}</div>` : ''}
      ${phu.length ? html`${D.nhanh.lui ? html`<p class="mt-tra"><b>Xin lùi tới ${fmt.ngay(D.nhanh.lui.han)}:</b> ${D.nhanh.lui.nd}</p>` : ''}<div class="mt-d-nut">${phu.map(k => html`<button type="button" class="nut" data-phu="${k}">${App.TB.LAM[k]}</button>`)}</div>` : ''}
      <h3 class="tb-h3">Đã qua</h3><ul class="mt-qua">${D.buoc.map(b => html`<li><time class="so">${b.luc.slice(11, 16)} ${fmt.ngayNgan(b.luc)}</time><span><b>${b.ai}</b> ${BUOC[b.viec] || b.viec}${b.nd ? html`<small>${b.nd}</small>` : ''}</span></li>`)}</ul>` });
    on(d, 'click', '[data-b]', b => { d.dong(); lam(null, v, b.dataset.b); });
    on(d, 'click', '[data-phu]', b => { d.dong(); App.TB.xuLy(null, b.dataset.phu, { v: D.nhanh }, () => App.lamMoi()); });
    on(d, 'click', '[data-sua]', () => { d.dong(); MT.giao({}, v); });
    on(d, 'click', '[data-bo]', async () => { if (await App.hoi('Hủy việc này?', { nut: 'Hủy việc', nguy: true, giaiThich: v.ai?.id === App.me.id ? 'Việc sẽ biến khỏi danh sách.' : 'Việc sẽ biến khỏi danh sách của người làm, và họ nhận được chuông.' }) && await guiBuoc(null, v.id, 'bo')) d.dong(); });
  };

  /* ---------- Hộp Giao việc ---------- */
  MT.giao = async ({ ai = 0, kq_id = 0 } = {}, v) => {
    let D; try { D = await api.get(U + '/giao'); } catch (e) { return App.toast(e.message, 'loi'); }
    const minh = App.me.id, nhieu = D.nguoi.length > 1, quy = [...new Set(D.kq.map(k => k.quy))], thu2 = n => congNgay(n, -((new Date(n + 'T00:00').getDay() + 6) % 7));
    const han0 = v?.han || (() => { const t6 = congNgay(thu2(D.nay), 4); return t6 > D.nay ? t6 : congNgay(D.nay, 3); })(); /* mặc định thứ Sáu tuần này */
    const chonKq = html`<select name="kq_id"><option value="">Việc thường ngày, không gắn mục tiêu</option>${v?.kq_id && !D.kq.some(k => k.id === v.kq_id) ? html`<option value="${v.kq_id}" selected>${v.kq_ten}</option>` : ''}${quy.flatMap(q => [...new Set(D.kq.filter(k => k.quy === q).map(k => k.mt_ten))].map(t => html`<optgroup label="${quy.length > 1 ? MT.chuQuy(q) + ': ' : ''}${t}">${D.kq.filter(k => k.quy === q && k.mt_ten === t).map(k => html`<option value="${k.id}" ${k.id === (v ? v.kq_id : kq_id) ? 'selected' : ''}>${k.ten}</option>`)}</optgroup>`))}</select>`;
    const d = App.modal({
      tieuDe: v ? 'Sửa việc' : nhieu ? 'Giao việc' : 'Thêm việc của tôi', nut: v ? 'Lưu' : nhieu ? 'Giao việc' : 'Thêm việc',
      than: html`<div class="luoi">${o('Việc cần làm', html`<input name="ten" maxlength="120" autocomplete="off" value="${v?.ten || ''}" placeholder="Ví dụ: Gọi lại 40 khách mua cách đây 60 ngày">`, { ca: true, bat: true })}
        ${v || !nhieu ? '' : o('Giao cho', chon('ai', D.nguoi.map(n => [n.id, n.id === minh ? `${n.ten} (tôi)` : n.ten + (n.chuc ? `, ${n.chuc}` : '')]), D.nguoi.some(n => n.id === ai) ? ai : '', { rong: 'Chọn người' }), { bat: true })}${o('Hạn', oNgay('han', han0, { min: v && v.han < D.nay ? v.han : D.nay }), { bat: true, ca: !!v || !nhieu })}
        ${o('Thế nào là xong', html`<textarea name="xong_khi" maxlength="200" rows="2" placeholder="Điều nhìn vào là biết xong hay chưa">${v?.xong_khi || ''}</textarea>`, { ca: true, bat: true })}
        ${D.kq.length || v?.kq_id ? o('Phục vụ kết quả nào', chonKq, { ca: true }) : ''}
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="uu" ${v?.uu ? 'checked' : ''}><span>Ưu tiên của tuần<small class="mo" data-uu></small></span></label>
        <label class="cong-tac ca mt-ct"><input type="checkbox" name="duyet" ${v ? v.duyet ? 'checked' : '' : 'checked'}><span data-duyet>Xong thì chờ duyệt<small class="mo"></small></span></label></div>`,
      luu: async f => {
        const lam_ = v ? v.ai.id : nhieu ? +f.ai : minh; if (!lam_) throw new Error('Chọn người làm');
        await api.post(U, { ...(v ? { id: v.id } : { ai: lam_ }), ten: f.ten, xong_khi: f.xong_khi, han: f.han, uu: f.uu, duyet: f.duyet, kq_id: f.kq_id ? +f.kq_id : null });
        App.toast(v ? 'Đã lưu việc' : lam_ === minh ? 'Đã thêm vào việc của bạn' : 'Đã giao, người làm nhận được chuông'); App.demViec(); App.lamMoi();
      },
    });
    const nhac = () => {
      const f = $('form', d), i = v ? v.ai.id : nhieu ? +f.ai.value : minh, n = D.nguoi.find(x => x.id === i), g = $('[data-uu]', d), t = f.han.value && thu2(f.han.value), co = (n?.uu[t] || 0) - (v?.uu && t === thu2(v.han < D.nay ? D.nay : v.han) ? 1 : 0), du = co >= D.uu_tien;
      g.textContent = !n || !t ? `Mỗi người tối đa ${D.uu_tien} việc ưu tiên mỗi tuần` : du ? `Tuần đó ${i === minh ? 'bạn' : n.ten} đã đủ ${D.uu_tien} việc ưu tiên` : `Tuần đó ${i === minh ? 'bạn' : n.ten} đang có ${co}/${D.uu_tien} việc ưu tiên`; g.classList.toggle('mt-tre', du); f.uu.disabled = du && !f.uu.checked;
      const tu = i === minh && !App.la('chu'); $('[data-duyet]', d).parentElement.hidden = tu; /* việc của chính mình thì luôn chờ duyệt */
      $('[data-duyet] small', d).textContent = !f.duyet.checked ? 'Tắt: người làm tự đánh dấu xong' : 'Người giao xem kết quả rồi duyệt hoặc trả lại';
    };
    d.addEventListener('change', nhac); d.addEventListener('input', nhac); nhac();
  };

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

  /* ---------- Tab Giao việc: bốn cột, điện thoại xem từng cột ---------- */
  MT.veGiao = async (el, q) => {
    const [D, G] = await Promise.all([api.get(U, q.ai ? { ai: q.ai } : {}), api.get(U + '/giao')]), cot = D.cot, dau = cot.findIndex(c => c.tong && c.tt !== 0); let dang = cot[2].tong ? 2 : cot[0].tong ? 0 : Math.max(dau, 0);
    const veCot = c => html`${c.ds.map(v => the(v))}${c.ds.length < c.tong ? html`<button type="button" class="nut" data-them-cot="${c.tt}">Xem thêm ${Math.min(20, c.tong - c.ds.length)} việc</button>` : ''}${c.tong ? '' : html`<p class="mo nho-chu">Chưa có việc</p>`}`;
    ve(el, html`<div class="loc">${chon('ai', G.nguoi.map(n => [n.id, n.id === App.me.id ? `${n.ten} (tôi)` : n.ten]), +q.ai || '', { rong: 'Mọi người', nhan: 'Lọc theo người làm' })}</div>
      <div class="tab mt-chon-cot" role="group" aria-label="Bước">${cot.map(c => html`<button type="button" data-cot="${c.tt}" aria-pressed="${String(c.tt === dang)}">${TT[c.tt][0]} ${c.tong ? dem(c.tong) : ''}</button>`)}</div>
      <div class="mt-cot" data-dang="${dang}">${cot.map(c => html`<section data-c="${c.tt}"><h3>${TT[c.tt][0]} ${dem(c.tong)}</h3><div>${veCot(c)}</div></section>`)}</div>`);
    gan(el, id => cot.flatMap(c => c.ds).find(v => v.id === id));
    on(el, 'change', '[name=ai]', s => App.diToi('muc-tieu', { tab: 'giao', ...(s.value ? { ai: s.value } : {}) }));
    on(el, 'click', '[data-cot]', b => { dang = +b.dataset.cot; $('.mt-cot', el).dataset.dang = dang; $$('[data-cot]', el).forEach(i => i.setAttribute('aria-pressed', String(i === b))); });
    on(el, 'click', '[data-them-cot]', b => App.lam(b, async () => { const c = cot[+b.dataset.themCot], r = await api.get(U, { ...(q.ai ? { ai: q.ai } : {}), cot: c.tt, tu: c.ds.length }); c.ds.push(...r.cot[0].ds.filter(v => !c.ds.some(i => i.id === v.id))); c.tong = r.cot[0].ds.length ? r.cot[0].tong : c.ds.length; ve($(`[data-c="${c.tt}"] > div`, el), veCot(c)); }));
  };
})();
