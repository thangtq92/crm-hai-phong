'use strict';
/* Website, tab Bài lên web: danh sách theo trạng thái và ngăn một bài. Màn khác mở ngăn bằng App.moBaiWeb(id). */
(() => {
  const LOC = [['', 'Tất cả', 'cot', 'xanh'], ['cho', 'Chờ đưa lên', 'dong_ho', 'cam'], ['nhap', 'Bản nháp', 'sua', 'tim'], ['hen', 'Đã hẹn giờ', 'lich', 'troi'], ['dang', 'Đang hiện', 'xong', 'la'], ['loi', 'Bị lỗi', 'canh', 'do']];
  const ngayGio = b => b.ngay ? `${fmt.ngay(b.ngay)}${b.gio ? `, ${b.gio}` : ''}` : 'Chưa đặt';
  const diem = d => d?.tong ? html`<span class="wb-dat ${d.dat >= d.tong ? 'la' : ''}"><b class="so">${d.dat}/${d.tong}</b> mục đạt</span>` : '';
  const nhan = b => b.tt < 4 && !b.web.tt ? Mk.ttBai(b) : Wb.nhan(b.web);
  const dong = b => html`<tr data-mo="${b.id}"><td class="dau-the"><button type="button" class="dv-ten">${b.ten}</button>${b.web.loi ? html`<small class="wb-do">${b.web.loi}</small>` : ''}</td><td data-nhan="Ngày đăng" class="so">${ngayGio(b)}</td><td data-nhan="Trên web">${nhan(b)}</td><td data-nhan="Chấm bài">${diem(b.diem)}</td><td class="wb-mo">${b.web.link && b.web.tt === 'dang' ? html`<a href="${b.web.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Xem trên web</a>` : ''}</td></tr>`;

  Wb.TAB.bai = {
    ten: 'Bài lên web',
    async dung(k, q) {
      const L = { q: '', tt: LOC.some(x => x[0] === q.tt) ? q.tt : '', trang: 1, moi_trang: soDong() }; let d, luot = 0;
      ve(k, html`<div class="dv-tt-dau" data-o></div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên bài" aria-label="Tìm tên bài" enterkeyhint="search"><div class="cho-pt" data-cho-pt></div></div><div data-noi-ds></div>`);
      const noi = $('[data-noi-ds]', k);
      const rong = () => L.q || L.tt ? trong('Không có bài nào khớp', 'Bỏ bớt bộ lọc để thấy thêm.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`) : trong('Chưa có bài nào cho website', 'Ở Lịch nội dung, thêm bài kênh Website rồi gửi duyệt. Duyệt xong thì bài hiện ở đây để đưa lên web.', html`<a class="nut" href="#lich-noi-dung?xem=ds">Mở Lịch nội dung</a>`);
      const tai = async () => {
        const l = ++luot, r = await Wb.cho(noi, 5, () => App.nap(noi, () => api.get(Wb.G + '/ds', L))); if (l !== luot) return; d = r; const s = { '': Object.values(d.so || {}).reduce((t, n) => t + n, 0), ...d.so };
        veEm($('[data-o]', k), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Trên website', ds: LOC.filter(x => x[0] !== 'loi' || s.loi || L.tt === 'loi').map(([khoa, ten, i, m]) => ({ khoa, ten, so: d.so?.tong != null && !khoa ? d.so.tong : s[khoa] || 0, icon: i, mau: s[khoa] || !khoa ? m : 'xam' })) }));
        veEm($('[data-cho-pt]', k), phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi || L.moi_trang }));
        veEm(noi, d.ds.length ? html`<div class="bang the"><table class="dv-bang wb-bang"><thead><tr><th>Bài</th><th>Ngày đăng</th><th>Trên web</th><th>Chấm bài</th><th><span class="an-chu">Mở</span></th></tr></thead><tbody>${d.ds.map(dong)}</tbody></table></div>` : html`<div class="khoi">${rong()}</div>`);
      };
      const taiLai = Mk.taiBao(k, noi, tai), dat = Mk.ganLoc(k, L, taiLai);
      k._loc = x => { $('[name=q]', k).value = ''; return dat({ tt: x, q: '' }); }; k._tai = taiLai;
      on(k, 'click', '[data-bo-loc]', () => k._loc(''));
      on(k, 'click', '[data-mo]', (b, e) => { if (!e.target.closest('a')) moNgan(+b.dataset.mo); });
      await tai();
    },
    hien: (k, q) => q.tt != null ? k._loc(q.tt) : null, lai: k => k._tai?.(),
  };

  /* ---------- Ngăn một bài ---------- */
  const TDE = [30, 65], MTA = [110, 165]; /* khớp mốc chấm ở crm/dv_web_chu.py */
  const dem = (n, [it, nhieu]) => n === 0 ? ['', `Chưa có. Nên từ ${it} đến ${nhieu} ký tự`] : n < it ? ['ngan', `${n} ký tự, hơi ngắn. Nên từ ${it} đến ${nhieu}`] : n > nhieu ? ['dai', `${n} ký tự, dài hơn ${nhieu} nên Google sẽ cắt bớt`] : ['vua', `${n} ký tự, vừa đủ`];
  const catChu = (s, n) => s.length > n ? s.slice(0, n).replace(/\s+\S*$/, '') + '…' : s;
  const tenMien = r => Wb.mien(r.web.link || Wb.T()?.noi.dia_chi) || 'website-cua-ban.vn';
  const google = (r, f) => html`<div class="wb-gg"><p class="wb-gg-dc"><i>${tenMien(r)[0].toUpperCase()}</i><span>${tenMien(r)}<small>${tenMien(r)}${f.duong_dan ? ` › ${f.duong_dan}` : ''}</small></span></p><p class="wb-gg-ten">${catChu(f.tieu_de || r.bai.ten, 60)}</p><p class="wb-gg-mo">${f.mo_ta ? catChu(f.mo_ta, 160) : html`<em>Chưa có mô tả, Google sẽ tự lấy một đoạn trong bài.</em>`}</p></div>`;
  /* Bài từ máy chủ trả về dạng HTML: đặt trong khung cách ly, không cho chạy mã, chỉ tải ảnh của chính bài từ CRM. allow-same-origin chỉ để đo chiều cao */
  const khungBai = r => `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src ${location.origin}; style-src 'unsafe-inline'"><style>body{margin:0;padding:18px 20px;font:17px/1.65 Georgia,'Times New Roman',serif;color:#1c2a41;overflow-wrap:anywhere}h1{font:700 26px/1.3 system-ui,sans-serif;margin:0 0 14px}h2{font:700 21px/1.35 system-ui,sans-serif;margin:26px 0 8px}h3{font:650 18px/1.4 system-ui,sans-serif;margin:20px 0 6px}p{margin:0 0 14px}ul,ol{margin:0 0 14px;padding-left:22px}blockquote{margin:0 0 14px;padding:10px 16px;background:#f3f6fa;border-radius:8px}table{display:block;overflow-x:auto;border-collapse:collapse;margin:0 0 14px}td,th{padding:6px 10px;border:1px solid #c2ccdb;text-align:left}a{pointer-events:none}figure{margin:0 0 14px}img{max-width:100%;height:auto}</style></head><body><h1>${esc(r.bai.ten)}</h1>${(r.html || '').replace(/src="anh:([0-9a-f]{24})"/g, (_, ma) => `src="${esc(location.origin + Wb.anhSrc(r.bai.id, ma))}"`)}</body></html>`;
  const NHOM = { seo: 'Để Google hiểu', ai: 'Để AI nhắc tới', doc: 'Để người đọc dễ xem' };
  const cham = c => {
    if (!c?.tong) return ''; const hong = c.ds.filter(x => !x.dat).sort((a, b) => (b.muc === 'chan') - (a.muc === 'chan')), dat = c.ds.filter(x => x.dat);
    return html`<section><h3>Chấm bài <small class="mo so">${c.dat}/${c.tong} mục đạt</small></h3>${hong.length ? html`<ul class="wb-cham">${hong.map(x => html`<li class="${x.muc}"><i>${icon(x.muc === 'chan' ? 'dong' : 'canh')}</i><div><b>${x.ten}</b><p>${x.cach}</p></div><span class="tc-chip ${x.muc === 'chan' ? 'do' : 'cam'}">${x.muc === 'chan' ? 'Bắt buộc' : 'Nên sửa'}</span></li>`)}</ul>` : html`<p class="wb-het-loi">${icon('xong')}Bài đạt mọi mục.</p>`}
      ${dat.length ? html`<details class="wb-gap"><summary>${dat.length} mục đã đạt${icon('xuong')}</summary><div class="wb-dat-ds">${Object.entries(NHOM).map(([ma, ten]) => { const ds = dat.filter(x => x.nhom === ma); return ds.length ? html`<div><small class="mo">${ten}</small><ul>${ds.map(x => html`<li>${icon('xong')}${x.ten}</li>`)}</ul></div>` : ''; })}</div></details>` : ''}</section>`;
  };
  const NUT = { dang: ['Đăng ngay', 'ra'], hen: ['Hẹn đăng', 'lich'], nhap: ['Đưa bản nháp lên', 'len'], doc_lai: ['Kiểm lại', 'lap'], go: ['Gỡ khỏi website', 'lui'] };
  const tinhTrang = r => {
    const { bai: b, web: w } = r;
    if (w.tt === 'loi' || w.loi && !w.tt) return ''; /* đã có khung lỗi riêng */
    if (w.tt === 'dang') return ['la', 'xong', 'Bài đang hiện trên website', w.luc ? `CRM cập nhật lúc ${fmt.gio(w.luc)}` : ''];
    const daKiem = r.hen_tu?.lan ? `Đã tự kiểm ${r.hen_tu.lan} lần${r.hen_tu.toi ? `, lần tới ${fmt.gio(r.hen_tu.toi)}` : ', không tự kiểm nữa'}. ` : '';
    if (w.tt === 'hen' && r.hen_tu?.qua) return ['vang', 'dong_ho', `Giờ hẹn đăng là ${ngayGio(b)}, đã qua`, `CRM chưa ghi nhận bài lên website. ${daKiem || 'CRM sắp tự hỏi website. '}Muốn biết ngay thì bấm Kiểm lại.`];
    if (w.tt === 'hen') return ['', 'lich', `Website sẽ tự đăng lúc ${ngayGio(b)}`, `Không cần mở máy. Qua giờ hẹn CRM tự hỏi website rồi ghi Đã đăng, chưa lên thì báo ở chuông. ${daKiem}Muốn sửa bài thì gỡ trước rồi mới mở lại.`];
    if (w.tt === 'nhap') return ['', 'sua', 'Bản nháp đã nằm trong WordPress', 'Chưa ai bên ngoài thấy. Xem xong thì hẹn giờ hoặc đăng.'];
    if (w.tt === 'go') return ['vang', 'lui', 'Bài đã gỡ khỏi website', `Bản nháp vẫn còn trong WordPress. Ở CRM bài vẫn là ${Mk.TT_BAI[b.tt]}, muốn sửa thì mở lại trong Lịch nội dung.`];
    if (b.tt === 5 && w.trang_cu) return ['vang', 'dong_ho', 'Bài từng đăng ở website cũ, chưa lên website mới', `Bài ở ${Wb.mien(w.trang_cu)} vẫn giữ nguyên.`];
    if (b.tt === 5) return ['vang', 'canh', 'Bài này đã đăng tay', 'CRM không đưa lên nữa, vì đưa thêm sẽ thành hai bài giống nhau trên website.'];
    return b.tt < 4 ? ['vang', 'dong_ho', `Bài đang ở bước ${Mk.TT_BAI[b.tt]}`, 'Duyệt xong trong Lịch nội dung mới đưa lên web được. Giờ điền trước phần cho Google cũng được.'] : ['', 'dong_ho', 'Bài đã duyệt, chưa lên website', b.ngay ? `Ngày đăng đã duyệt: ${ngayGio(b)}` : ''];
  };
  const than = (r, cm, vuong) => {
    const { bai: b, web: w } = r, co = v => r.nut.includes(v), chan = (r.cham?.ds || []).filter(x => !x.dat && x.muc === 'chan'), sua = co('sua'), ro = sua ? '' : html`readonly`, noi = Wb.T()?.noi.co;
    const chinh = w.tt !== 'dang' && ['hen', 'dang', 'nhap'].find(co), [cT, mT] = [dem(w.tieu_de.length, TDE), dem(w.mo_ta.length, MTA)], day = v => ['nhap', 'hen', 'dang'].includes(v);
    /* Lệnh đã gửi mà chưa biết website nhận chưa: hỏi lại website trước mọi việc khác */
    const moHo = co('doc_lai') && !!w.loi && (co('go') && !['hen', 'dang'].includes(w.tt) || /chưa rõ|dừng giữa chừng/i.test(w.loi)), dau = moHo ? 'doc_lai' : chinh, tt = moHo ? '' : tinhTrang(r); /* chưa rõ thì không nói chắc bài đang ở đâu */
    const nhac = tt && r.hen_tu?.qua ? w.nhac.replace(/(\. )?Đã qua giờ hẹn mà WordPress[^]*$/, '') : w.nhac; /* khung tình trạng đã nói ý này */
    return html`${moHo ? html`<div class="nhac vang" role="alert" data-loi>${icon('dong_ho')}<div><b>${/đang được gửi/.test(vuong || '') ? 'Đang gửi lên website' : 'Chưa rõ kết quả'}</b><p>${vuong && vuong !== w.loi ? vuong : w.loi}</p>${/Kiểm lại/.test(vuong || w.loi) ? '' : html`<p>Bấm Kiểm lại để xem website đang có gì.</p>`}</div></div>` : vuong ? html`<div class="nhac do" role="alert" data-loi>${icon('canh')}<div><b>${/đang được gửi/.test(vuong) ? 'Đang gửi lên website' : 'Chưa làm được'}</b><p>${vuong}</p>${/duyệt lại/.test(vuong) ? html`<p>Bấm Mở trong Lịch nội dung, chọn Mở lại, xem lại phần này rồi gửi duyệt.</p>` : ''}</div></div>` : ''}${vuong || moHo ? '' : w.tt === 'loi' || w.loi ? html`<div class="nhac do" role="alert">${icon('canh')}<div><b>Lần đưa lên gần nhất bị lỗi</b><p>${w.loi || 'Chưa rõ lý do.'}</p><p>Trên website hiện giờ: ${(Wb.TT[w.tt] || Wb.TT[''])[0].toLowerCase()}. Nếu vừa mất mạng thì chờ một phút rồi bấm lại. Bài không bị đăng hai lần, CRM tìm đúng bài cũ.</p></div></div>` : ''}
      ${tt ? html`<div class="nhac wb-tt ${tt[0]}">${icon(tt[1])}<div><b>${tt[2]}</b>${tt[3] ? html`<p>${tt[3]}</p>` : ''}</div></div>` : ''}
      ${r.cu ? html`<div class="nhac vang" data-cu>${icon('hai_chieu')}<div><b>Bài đang gắn với website cũ ${Wb.mien(r.cu.dia_chi)}</b><p>Muốn đưa bài lên website đang nối thì bỏ theo dõi ở website cũ trước.</p><button type="button" class="nut be" data-bo-cu>Bỏ theo dõi ở website cũ</button></div></div>` : ''}${{ tre: 1, hong: 1, mat: 1 }[r.hen_tu?.bao] && !moHo ? html`<div class="nhac do">${icon('dong_ho')}<div><b>Quá giờ hẹn mà bài chưa lên website</b><p>${{ tre: 'WordPress chưa tự đăng. Cần gấp thì bấm Đăng ngay.', hong: 'CRM chưa hỏi được website. Xem website có mở được không rồi bấm Kiểm lại.', mat: 'Trên website bài không còn được hẹn giờ. Bấm Kiểm lại, rồi hẹn lại hoặc đăng ngay.' }[r.hen_tu.bao]}</p></div></div>` : ''}
      ${nhac ? html`<div class="nhac vang">${icon('canh')}<div><b>Cần để ý</b><p>${nhac}</p>${w.mo_ta && /mô tả/i.test(nhac) ? html`<button type="button" class="nut be" data-chep-mo>${icon('chep')}Chép mô tả</button>` : ''}</div></div>` : ''}
      ${!noi ? html`<p class="nhac">${icon('hai_chieu')}<span>Chưa nối website nên chưa đưa bài lên được. ${App.laChu() ? html`<a href="#website">Nối website</a>` : 'Nhờ Chủ hệ thống nối.'}</span></p>` : ''}
      ${noi && chan.length && ['nhap', 'hen', 'dang'].some(co) ? html`<p class="wb-do wb-thieu">${icon('canh')}<span>Chưa đưa lên được vì chưa đạt: ${chan.map(x => x.ten.toLowerCase()).join('; ')}. ${r.khoa ? 'Bài đã duyệt nên phải mở lại trong Lịch nội dung, điền cho đủ rồi gửi duyệt lại.' : 'Cách sửa ở phần Chấm bài bên dưới.'}</span></p>` : ''}
      ${noi && b.tt === 4 && !['nhap', 'hen', 'dang'].some(co) ? html`<p class="mo">Bạn xem được nhưng không đưa bài lên được. Nhờ quản lý dự án hoặc người duyệt.</p>` : ''}
      <div class="dv-viec wb-nut">${noi ? [...(moHo ? ['doc_lai'] : []), 'hen', 'dang', 'nhap', ...(moHo ? [] : ['doc_lai']), 'go'].filter(co).map(v => html`<button type="button" class="nut ${v === dau ? 'chinh' : ''}" data-viec="${v}" ${day(v) && chan.length ? 'disabled' : ''}>${icon(NUT[v][1])}${w.tt === 'dang' && v === 'dang' ? 'Cập nhật bài trên web' : w.tt === 'hen' && v === 'hen' ? 'Gửi lại giờ hẹn' : NUT[v][0]}</button>`) : ''}${w.link && w.tt === 'dang' ? html`<a class="nut" href="${w.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Xem trên web</a>` : ''}${w.sua_link ? html`<a class="nut" href="${w.sua_link}" target="_blank" rel="noopener noreferrer">${icon('sua')}Mở trong WordPress</a>` : ''}<button type="button" class="nut" data-bai-goc>${icon('lich')}Mở trong Lịch nội dung</button></div>
      <section><h3>Hiện trên Google</h3>${r.khoa ? html`<p class="nhac">${icon('khoa')}<span>Bài đã gửi duyệt nên phần này khóa cùng nội dung. Muốn sửa thì mở bài trong Lịch nội dung, bấm Rút về hoặc Mở lại.</span></p>` : ''}
        <div data-gg>${google(r, w)}</div>
        <div class="luoi mot wb-o">${o('Tiêu đề trên Google', html`<input name="tieu_de" maxlength="120" autocomplete="off" value="${w.tieu_de}" placeholder="${b.ten}" ${ro}>`)}<p class="wb-dem ${cT[0]}" data-dem="tieu_de" aria-live="polite">${cT[1]}</p>
          ${o('Mô tả', html`<textarea name="mo_ta" rows="3" maxlength="320" placeholder="Một, hai câu nói bài giúp người đọc được gì" ${ro}>${w.mo_ta}</textarea>`)}<p class="wb-dem ${mT[0]}" data-dem="mo_ta" aria-live="polite">${mT[1]}</p>
          ${o('Đường dẫn', html`<span class="wb-duong"><em>${tenMien(r)}/</em><input name="duong_dan" maxlength="200" autocomplete="off" autocapitalize="none" spellcheck="false" value="${w.duong_dan}" placeholder="chu-thuong-khong-dau" ${ro}></span>`, { goi: w.tt === 'dang' ? 'Bài đang hiện: đổi đường dẫn thì link cũ hỏng' : '' })}
          ${o('Từ khóa chính', html`<input name="tu_khoa" maxlength="100" autocomplete="off" value="${w.tu_khoa}" placeholder="Khách gõ gì để tìm ra bài này" ${ro}>`)}
          ${cm.loi ? html`<p class="mo">${cm.loi}</p>` : cm.ds.length ? html`<fieldset class="mk-chon wb-cm" ${sua ? '' : 'disabled'}><legend>Chuyên mục</legend>${cm.ds.map(c => html`<label><input type="checkbox" name="chuyen_muc" data-ds value="${c.id}" ${w.chuyen_muc.includes(c.id) ? 'checked' : ''}><span>${c.ten}</span></label>`)}</fieldset>` : ''}</div>
        ${sua ? html`<div class="wb-luu"><button type="submit" class="nut" data-luu>Lưu phần này</button><span class="mo" data-ban hidden>Chưa lưu</span></div>` : ''}</section>
      ${Wb.oAnh(r)}
      ${cham(r.cham)}
      <section><h3>Xem trước bài</h3>${r.html ? html`<iframe class="wb-khung" title="Xem trước bài ${b.ten}" sandbox="allow-same-origin" referrerpolicy="no-referrer"></iframe>` : html`<p class="mo">Bài chưa có nội dung. Viết trong Lịch nội dung trước.</p>`}</section>`;
  };
  const HOI = {
    dang: r => r.web.tt === 'dang' ? ['Cập nhật bài đang hiện?', { nut: 'Cập nhật', giaiThich: 'Người đọc thấy bản mới ngay. Bản đang hiện bị thay, WordPress vẫn giữ bản cũ trong lịch sử bài.' }]
      : ['Đăng thật lên website?', { nut: 'Đăng ngay', giaiThich: `Bài hiện công khai ngay tại ${tenMien(r)}, ai cũng đọc được và Google có thể ghi nhận. Bài chuyển sang Đã đăng. Muốn rút lại thì phải bấm Gỡ khỏi website.` }],
    hen: r => ['Hẹn giờ đăng?', { nut: 'Hẹn đăng', giaiThich: `Website tự đăng lúc ${ngayGio(r.bai)}, giờ Việt Nam, không cần ai bấm nữa. Muốn đổi giờ thì sửa ngày giờ đăng trong Lịch nội dung rồi hẹn lại.` }],
    go: r => ['Gỡ bài khỏi website?', { nut: 'Gỡ bài', nguy: true, giaiThich: r.web.tt === 'dang' ? 'Link bài sẽ báo không tìm thấy, kể cả với người đã lưu hay bấm từ Google, Facebook. Thứ hạng trên Google có thể mất. Bài về bản nháp trong WordPress, không bị xóa.' : 'Bài về bản nháp trong WordPress và không tự đăng nữa. Không bị xóa.' }],
  };
  const XONG = { nhap: 'Đã đưa bản nháp lên WordPress', hen: 'Đã hẹn giờ', dang: 'Bài đã lên website', go: 'Đã gỡ bài khỏi website' };
  const moNgan = async id => {
    let r, ban = false, vuong = '', cm = { ds: [] }; const ma = {};
    /* that: trạng thái thật trên website, còn tt thành loi khi lượt đưa gần nhất hỏng */
    const lay = async () => { const x = await api.get(Wb.G + '/bai', { id }); if (x.web.that != null) x.web.tt = x.web.that; return x; };
    try { [r] = await Promise.all([lay(), Wb.T() ? null : Wb.nap()]); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: r.bai.ten, keo: true, rong: 'wb-ngan', than: html`<div class="wb-ct"></div>` }), noi = $('.wb-ct', d), f = $('form', d);
    const doc = () => { const x = App.form(f); return { ...x, chuyen_muc: cm.ds.length && !cm.loi ? (x.chuyen_muc || []).map(Number) : r.web.chuyen_muc }; };
    const datBan = v => { ban = v; const b = $('[data-ban]', d); if (b) { b.hidden = !v; $('[data-luu]', d).classList.toggle('chinh', v); } };
    const xem = () => {
      $('h2', d).textContent = r.bai.ten; ve(noi, than(r, cm, vuong)); datBan(false);
      const k = $('.wb-khung', d); if (k) { k.addEventListener('load', () => { const c = k.contentDocument?.documentElement; if (c) k.style.height = Math.min(c.scrollHeight + 2, 12000) + 'px'; }); k.srcdoc = khungBai(r); }
    };
    const tai = async () => { r = await lay(); xem(); Wb.lai().catch(() => { }); };
    const O = [['tieu_de', /tiêu đề/i], ['mo_ta', /mô tả/i], ['duong_dan', /đường dẫn/i], ['tu_khoa', /từ khóa/i]];
    const boLoi = () => { $('.wb-loi-o', d)?.remove(); $('[aria-invalid]', d)?.removeAttribute('aria-invalid'); };
    const luu = async () => {
      const x = doc(); boLoi();
      try { await api.post(Wb.G + '/bai', { id, tieu_de: x.tieu_de, mo_ta: x.mo_ta, duong_dan: x.duong_dan, tu_khoa: x.tu_khoa, chuyen_muc: x.chuyen_muc, updated: r.updated }); }
      catch (e) { /* lỗi của ô nào thì nói ngay dưới ô đó */
        const k = e.ma === 400 && O.find(m => m[1].test(e.message)), i = k && $(`[name=${k[0]}]`, d);
        if (i) { const p = document.createElement('p'); p.className = 'wb-loi-o'; p.dataset.loi = ''; p.setAttribute('role', 'alert'); p.textContent = e.message; (i.closest('.o') || i).after(p); i.setAttribute('aria-invalid', 'true'); i.focus(); }
        throw e;
      }
      await tai();
    };
    /* Đang gõ dở mà đóng thì hỏi, và trang cũng biết để không tự tải lại */
    let dangHoi = false; d.dangBan = () => ban; d.thuDong = async () => { if (dangHoi) return; if (ban) { dangHoi = true; const bo = await App.hoi('Bỏ phần đang nhập?', { nut: 'Bỏ, không lưu', huy: 'Nhập tiếp', nguy: true, giaiThich: 'Phần cho Google vừa nhập chưa được lưu.' }); dangHoi = false; if (!bo) return; } d.dong(); };
    on(d, 'input', '[name]', i => { datBan(true); if (i.getAttribute('aria-invalid')) boLoi(); const x = doc(), c = { tieu_de: TDE, mo_ta: MTA }[i.name]; if (c) { const [lop, chu] = dem(i.value.trim().length, c), e = $(`[data-dem="${i.name}"]`, d); e.className = 'wb-dem ' + lop; e.textContent = chu; } ve($('[data-gg]', d), google(r, x)); });
    f.addEventListener('submit', () => { if ($('[data-luu]', d)) App.lam($('[data-luu]', d), luu, 'Đã lưu'); });
    on(d, 'click', '[data-viec]', async n => {
      const v = n.dataset.viec; if (v === 'doc_lai') return App.lam(n, async () => { const k = await api.post(Wb.G + '/doc-lai', { id }); vuong = ''; await tai(); App.toast(`Trên website: ${(Wb.TT[k.tt || ''] || ['chưa rõ'])[0].toLowerCase()}${k.nhac ? '. Có chỗ cần để ý, xem trong bài' : ''}`); });
      if (ban && !await App.lam(n, luu)) return; /* sửa dở thì lưu trước, rồi mới hỏi và gửi đúng bản vừa lưu */
      if (HOI[v] && !await App.hoi(...HOI[v](r))) return;
      vuong = '';
      const gui = async van_gui => {
        ma[v] ||= Dv.maMoi(); /* mất mạng rồi bấm lại thì gửi đúng mã cũ, máy chủ không làm hai lần */
        try { const k = await api.post(Wb.G + '/dua', { id, viec: v, ma_gui: ma[v], ...(van_gui ? { van_gui } : {}) }); for (const c of Object.keys(ma)) delete ma[c]; /* xong một việc thì việc nào sau đó cũng là lượt mới */ App.toast(k.tt !== v ? 'Website chưa làm đúng như yêu cầu, xem trong bài' : k.nhac ? `${XONG[v]}. Có chỗ cần để ý, xem trong bài` : XONG[v], k.tt !== v ? 'loi' : undefined); }
        catch (e) {
          if (!e.ma) throw e; delete ma[v];
          /* Bài bị sửa tay trong WordPress: hỏi riêng rồi mới được thay */
          if (!van_gui && e.ma === 409 && /sửa tay trong WordPress/.test(e.message)) { if (await App.hoi('Thay phần đã sửa tay trong WordPress?', { nut: 'Thay bằng bản CRM', nguy: true, giaiThich: 'Có người đã sửa bài này ngay trong WordPress. Đưa tiếp thì phần sửa đó bị thay bằng bản đã duyệt ở CRM. Muốn giữ thì chép chỗ sửa vào Lịch nội dung trước.' })) return gui(true); await tai(); return; }
          vuong = e.message; await tai().catch(() => { }); $('.than', d).scrollTop = 0; return; /* lý do nằm lại trong khung đầu ngăn, không bật thêm thông báo */
        }
        await tai();
      };
      await App.lam($(`[data-viec="${v}"]`, d), () => gui());
    });
    Wb.ganAnh(d, { id, r: () => r, truoc: async () => { if (ban) await luu(); }, tai });
    on(d, 'click', '[data-bo-cu]', () => Wb.boCu({ id }, { ...r.cu, so: 1 }, tai));
    on(d, 'click', '[data-chep-mo]', () => App.chep(r.web.mo_ta, 'Đã chép mô tả'));
    on(d, 'click', '[data-bai-goc]', async () => { await d.thuDong(); if (!d.open) App.moBai(id); });
    on(d, 'click', 'a[href="#website"]', () => d.dong());
    xem();
    if (Wb.T().noi.co) { try { cm = await api.get(Wb.G + '/chuyen-muc'); } catch { cm = { ds: [], loi: 'Chưa lấy được danh sách chuyên mục từ website. Mở lại bài để thử lại.' }; } if (!ban && d.open) { const y = $('.than', d).scrollTop; xem(); $('.than', d).scrollTop = y; } }
  };
  App.moBaiWeb = moNgan;
})();
