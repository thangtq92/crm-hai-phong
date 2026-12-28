'use strict';
/* Phần trên của màn Sức khỏe hệ thống: một câu kết luận, việc cần làm xếp theo mức nặng, và các nhóm số đo gập mở có nhớ lựa chọn (suc-khoe.js gọi) */
const SK_MUC = { nguy: ['Cần xử lý ngay', 'canh'], canh: ['Nên xem', 'canh'], tot: ['Tốt', 'xong'] }, SK_BAC = { nguy: 0, canh: 1, tot: 2 };
const SK_NHOM = [['toc_do', 'Tốc độ', 'dong_ho'], ['bao_mat', 'Bảo mật', 'khoa'], ['du_lieu', 'Dữ liệu', 'kho'], ['may_chu', 'Máy chủ', 'hop'], ['van_hanh', 'Vận hành', 'caidat']];
/* Cảnh báo thuộc nhóm nào, theo khóa của giam_sat.py */
const SK_CB = { cpu: 'may_chu', ram: 'may_chu', dia: 'may_chu', inode: 'may_chu', tep: 'may_chu', ram_tang: 'may_chu', sao: 'du_lieu', hong: 'du_lieu', ssl: 'bao_mat', mk: 'bao_mat', loi: 'toc_do' };
/* Cảnh báo đang mở và mục kiểm chưa tốt hay nói cùng một chuyện: gộp làm một dòng, lấy mức nặng hơn, giữ cách xử lý của mục kiểm và nút nhận việc của cảnh báo */
const skGopViec = (kiem, cb) => {
  const xau = kiem.filter(k => k.muc !== 'tot'), dung = new Set();
  const ds = cb.map(c => {
    /* Hai dự án tên bắt đầu giống nhau thì lấy mục có tên dài nhất, kể cả mục đang tốt, để không nuốt mất việc của dự án kia */
    const m = kiem.filter(x => c.tieu.startsWith(x.ten) || x.ten === 'Dự án đang chạy' && c.tieu.endsWith('đang không chạy')).sort((a, b) => b.ten.length - a.ten.length)[0];
    const k = m && m.muc !== 'tot' && !dung.has(m) ? m : null; if (k) dung.add(k);
    return { cb: c, nhom: k?.nhom || SK_CB[(c.khoa || '').split('-')[0]] || 'van_hanh', ten: c.tieu, ct: k?.ct || '', lam: k?.lam || c.ct, man: k?.man || '', muc: k && SK_BAC[k.muc] < SK_BAC[c.muc] ? k.muc : c.muc };
  });
  return [...ds, ...xau.filter(k => !dung.has(k))].sort((a, b) => SK_BAC[a.muc] - SK_BAC[b.muc]);
};
/* Có cảnh báo gấp nào chưa nằm trên màn không. Số trong tên đổi theo phút nên bỏ ra khi so */
const skNguyMoi = (cu, moi) => { const dau = c => c.mo + c.tieu.replace(/\d+/g, ''), co = new Set(cu.filter(c => c.muc === 'nguy').map(dau)); return moi.some(c => c.muc === 'nguy' && !co.has(dau(c))); };
/* Câu kết luận: [mức, câu chính, câu phụ] */
const skKetLuan = (viec, kiem) => {
  const nguy = viec.filter(x => x.muc === 'nguy').length, xem = viec.length - nguy, tot = `${kiem.filter(x => x.muc === 'tot').length} trong ${kiem.length} mục kiểm đang tốt`;
  return nguy ? ['nguy', `Có ${nguy} việc cần xử lý ngay`, `${xem ? `Thêm ${xem} việc nên xem. ` : ''}${tot}`] : xem ? ['canh', `Hệ thống đang chạy, có ${xem} việc nên xem`, tot] : ['tot', 'Hệ thống đang ổn', `Cả ${kiem.length} mục kiểm đều tốt, không có việc phải làm`];
};
/* x: {viec, ket, xong: cảnh báo đã ổn lại, xemXong, chu, luc, khi: giờ viết gọn, dai: khoảng phút viết gọn, phut} */
const skViec = x => {
  const nguy = x.viec.filter(v => v.muc === 'nguy'), nhe = x.viec.length - nguy.length, an = nho.lay('sk-an-nhe') === '1';
  const dong = v => { const c = v.cb, ic = SK_NHOM.find(n => n[0] === v.nhom)?.[2] || 'canh';
    return html`<li class="${v.muc}"><i>${icon(ic)}</i><div><b>${v.ten}</b><p>${SK_MUC[v.muc][0]}${v.ct ? `. ${v.ct}` : ''}</p>${c ? html`<small class="mo">${`Từ ${x.khi(c.mo)}, đã ${x.dai(x.phut(c.mo, x.luc))}. ${c.nhan ? `${c.nhan} đang lo` : 'Chưa ai nhận'}`}</small>${c.ghi ? html`<small>Ghi chú: ${c.ghi}</small>` : ''}` : ''}</div>
      <p class="sk-lam">${v.lam}</p><span class="sk-bam">${v.man ? html`<a class="nut be" href="#${v.man}">Mở</a>` : ''}${c && x.chu ? html`<button type="button" class="nut be" data-nhan-cb="${c.id}">${c.nhan ? 'Sửa ghi chú' : 'Tôi lo việc này'}</button>` : ''}</span></li>`; };
  const nut = html`<div class="sk-ket-nut">${!x.xemXong && nhe ? html`<button type="button" class="nut" data-an-nhe aria-expanded="${String(!an)}">${an ? `Hiện ${nhe} việc nên xem` : 'Ẩn việc nên xem'}</button>` : ''}</div>`;
  return html`<section class="khoi sk-viec sk-ket ${x.ket[0]} ${an ? 'an-nhe' : ''}" data-nhe="${nhe}"><header><i>${icon(SK_MUC[x.ket[0]][1])}</i><div><h2>${x.ket[1]}</h2><p>${x.ket[2]}</p></div>${nut}</header>
    ${x.xemXong ? html`<div class="sk-xong">${x.xong.length ? html`<div class="bang the" data-bang-cb></div>` : html`<p class="mo">Chưa có cảnh báo nào đã ổn lại.</p>`}</div>` : x.viec.length ? html`<ol>${x.viec.map(dong)}</ol>` : ''}
    <footer class="sk-cb"><button type="button" class="nut be" data-cb="${x.xemXong ? 'mo' : 'xong'}">${x.xemXong ? 'Về việc cần làm' : `Đã ổn lại (${x.xong.length})`}</button>${x.chu ? html`<button type="button" class="nut be" data-nguong>${icon('caidat')}Mức cảnh báo</button>` : ''}<small class="mo">CRM tự kiểm mỗi phút, việc gấp báo ở chuông.</small></footer></section>`;
};
/* Ẩn, hiện việc nên xem. Việc cần xử lý ngay luôn hiện */
const skAnNhe = (el, b) => {
  const k = $('.sk-ket', el), an = k.classList.toggle('an-nhe'); nho.dat('sk-an-nhe', an ? '1' : ''); b.setAttribute('aria-expanded', String(!an)); b.textContent = an ? `Hiện ${k.dataset.nhe} việc nên xem` : 'Ẩn việc nên xem';
};
/* Một nhóm gập mở. g: {k, ten, icon, muc, so: dòng số chính, nhan: chữ trên nhãn, mo: mặc định mở} */
const skNhom = (g, than) => { const n = nho.lay('sk-mo-' + g.k);
  return html`<details class="sk-g ${g.muc || ''}" data-g="${g.k}" data-sk-noi="${g.k}" ${(n ? n === '1' : g.mo) ? 'open' : ''}><summary><i>${icon(g.icon)}</i><b>${g.ten}</b><span class="sk-g-so so" data-g-so>${g.so}</span>${g.nhan ? html`<em>${g.nhan}</em>` : ''}${icon('xuong')}</summary><div class="sk-g-than">${than}</div></details>`; };
/* Phần phải hỏi thêm máy chủ chỉ hỏi khi nhóm được mở. nap: {mã nhóm: hàm}. Trả hàm mở hết mọi nhóm để in, trả lại như cũ khi in xong */
const skGanNhom = (el, nap) => {
  const xong = {}, tai = k => xong[k] ||= Promise.resolve(nap[k]?.()); let dangIn = false;
  for (const g of $$('.sk-g', el)) { if (g.open) tai(g.dataset.g); g.addEventListener('toggle', () => { if (g.open) tai(g.dataset.g); if (!dangIn && g.open !== g._mo) nho.dat('sk-mo-' + g.dataset.g, g.open ? '1' : '0'); g._mo = g.open; }); g._mo = g.open; }
  return async () => {
    const dong = $$('.sk-g', el).filter(g => !g.open && g.dataset.g !== 'phong'); dangIn = true;
    for (const g of dong) g.open = true; await Promise.all(dong.map(g => tai(g.dataset.g))); await new Promise(r => setTimeout(r, 500)); print();
    for (const g of dong) g.open = false; setTimeout(() => { dangIn = false; }, 300);
  };
};
