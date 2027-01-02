'use strict';
/* Hai bước cuối của Phòng Công nghệ (pl_bao_cao.py): Báo cáo là từng tài khoản, từng agent đã làm gì, vướng gì, xử lý ra sao; Kinh nghiệm là bài học rút ra và chỗ đang chặn để không lặp lại. Không có số nhập tay: đọc từ Sổ yêu cầu, GitHub và sổ kinh nghiệm */
const PLB = '/tt/api/phong-lap-trinh', PLB_KY = [['1', '1 ngày'], ['7', '7 ngày'], ['30', '30 ngày'], ['0', 'Từ đầu']], PLB_CHI = [['', 'Tất cả'], ['mo', 'Đang mở'], ['vuong', 'Có vướng'], ['bai', 'Có rút kinh nghiệm']];
const PLB_CHAN = { chua: ['canh', 'do', 'xau'], quy_tac: ['viec', 'cam', 'chu-y'], kiem: ['khoa', 'la', 'tot'] };
const plbMau = tk => ['qt', 'lc', 'th'].includes(tk) ? tk : 'khac', plbCo = s => !!s && !['không có', 'khong co', 'chưa có'].includes(s.trim().replace(/\.$/, '').toLowerCase());
const plbDi = (q, bo = []) => them => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ ...q, ...Object.fromEntries(bo.map(k => [k, ''])), trang: '', ...them }).filter(([, v]) => v !== '' && v != null)));
const plbTab = (thuoc, ds, dang, nhan) => html`<div class="tab" role="group" aria-label="${nhan}">${ds.map(([k, t]) => html`<button type="button" ${new An(thuoc)}="${k}" aria-pressed="${String(k === dang)}">${t}</button>`)}</div>`;

/* Thẻ một tài khoản: vạch đậm là đã xong hẳn, vạch nhạt là làm xong đang chờ lên bản */
const plbNguoi = (t, dang) => html`<button type="button" class="plb-ai ${plbMau(t.ma)}" data-plb-tk="${t.ma}" aria-pressed="${String(dang === t.ma)}"><span class="plb-ten"><i>${t.ma === 'chua' ? '?' : t.ma}</i><b>${t.ten}</b></span>
  <span class="plb-so"><strong class="so">${fmt.so(t.xong + t.cho_len)}</strong> làm xong trong ${fmt.so(t.viec)} việc</span><span class="plb-vach" aria-hidden="true"><i style="width:${t.viec ? 100 * t.xong / t.viec : 0}%"></i><i class="cho" style="width:${t.viec ? 100 * t.cho_len / t.viec : 0}%"></i></span>
  <span class="plb-o"><span><b class="so">${fmt.so(t.cho_len)}</b>chờ lên bản</span><span><b class="so">${fmt.so(t.mo)}</b>đang mở</span><span><b class="so">${fmt.so(t.vuong)}</b>có vướng</span><span><b class="so">${ycLau(t.phut)}</b>thường mất</span>${t.ma === 'chua' ? '' : html`<span><b class="so">${t.kiem ? `${fmt.so(t.kiem - t.hong)}/${fmt.so(t.kiem)}` : '–'}</b>lượt kiểm đạt</span><span><b class="so">${fmt.so(t.bai)}</b>có bài học</span>`}</span>
  ${t.thieu && t.ma !== 'chua' ? html`<small class="plb-thieu">${fmt.so(t.thieu)} việc xong chưa ghi rút kinh nghiệm</small>` : ''}</button>`;
const plbPhan = (i, ten, chu, lop = '') => plbCo(chu) ? html`<section class="${lop}"><h3>${icon(i)}${ten}</h3><p>${chu}</p></section>` : '';
const plbViec = (d, ten) => html`<details class="plb-viec"><summary><i class="plb-hieu ${plbMau(d.tk)}">${d.tk || '?'}</i><span class="plb-hoi"><b>${d.hoi}</b><small>${fmt.gio(d.luc)}, ${ten.nhom[d.nhom]}${d.phut != null ? `, mất ${ycLau(d.phut)}` : ''}${d.ban ? `, bản ${d.ban}` : ''}</small></span><span class="plb-dau">${d.co_vd ? html`<span class="tt chu-y">Có vướng</span>` : ''}${plbCo(d.bai_hoc) ? html`<span class="tt dang">Có bài học</span>` : ''}${ycNhan(d, ten)}</span></summary>
  <div class="plb-than">${plbPhan('xong', 'Kết quả', d.ket_qua)}${plbPhan('canh', 'Khó khăn', d.van_de, 'vuong')}${plbPhan('them', 'Việc phát sinh', d.phat_sinh)}${plbPhan('dich', 'Cách xử lý', d.giai_phap)}${plbPhan('lap', 'Rút kinh nghiệm', d.bai_hoc, 'bai')}${d.agent.length ? html`<section class="plb-dt"><h3>${icon('nguoi')}Agent đã làm</h3><ul>${d.agent.map(a => html`<li>${plMat(a)}<span><b>${a.ten}</b>${a.viec}<small>${a.ket_qua}</small></span></li>`)}</ul></section>` : ''}
    <a class="mo" href="#so-yeu-cau?ma=${encodeURIComponent(d.id)}&ky=het">Xem dòng này trong Sổ yêu cầu</a></div></details>`;

const veBaoCao = async (el, q) => {
  const ngay = q.ngay || '7', d = await api.get(PLB + '/bao-cao', { ngay, tk: q.tk, agent: q.agent, chi: q.chi, tim: q.tim, trang: q.trang, moi: soDong() }), di = plbDi(q), coAgent = d.agent.some(a => a.so), ten = { ...d.ten };
  ve(el, html`${plThe('phong-lap-trinh', 'bao-cao')}<div class="dau"><div><h1>Báo cáo công việc</h1><p>Việc ghi trong bản đang chạy. Việc đang làm dở xem ở <a href="#phong-lap-trinh?the=dieu-phoi">Điều phối</a>.</p></div>${plbTab('data-plb-ky', PLB_KY, ngay, 'Khoảng thời gian')}</div>
    <div class="plb-doi">${d.tk.filter(t => t.ma !== 'chua' || t.viec).map(t => plbNguoi(t, q.tk))}</div>
    <div class="plb-hai"><section class="khoi"><div class="khoi-dau"><h2>Đội agent đã làm</h2></div>${coAgent ? html`<ul class="plb-agent">${d.agent.filter(a => a.so).sort((x, y) => y.so - x.so).map(a => html`<li><button type="button" data-plb-agent="${a.ma}" aria-pressed="${String(q.agent === a.ma)}">${plMat(a)}<b>${a.ten}</b><small>${fmt.so(a.so)} việc, gần nhất ${fmt.gio(a.gan)}</small></button></li>`)}</ul>` : html`<p class="mo">Chưa có việc nào ghi agent đã làm trong khoảng này. Từ 31/12/2026, phiên nào gọi agent thì phải ghi agent đó làm gì, ra kết quả gì.</p>`}</section>
      <section class="khoi"><div class="khoi-dau"><h2>Hay vướng vì đâu</h2></div>${d.hay_vuong.length ? html`<ol class="plb-vd">${d.hay_vuong.slice(0, 6).map(v => html`<li><span>${v.ten}</span><i style="width:${Math.max(4, Math.round(100 * v.so / d.hay_vuong[0].so))}%"></i><b class="so">${fmt.so(v.so)}</b></li>`)}</ol>` : html`<p class="mo">Không có việc nào ghi vướng.</p>`}</section></div>
    <section class="khoi"><div class="plb-loc">${plbTab('data-plb-chi', PLB_CHI, q.chi || '', 'Lọc việc')}<input type="search" name="tim" placeholder="Tìm việc, lỗi, cách xử lý" aria-label="Tìm trong báo cáo" value="${q.tim || ''}">${q.tk || q.agent ? html`<button type="button" class="nut be" data-plb-bo>Bỏ lọc ${q.agent ? d.agent.find(a => a.ma === q.agent)?.ten || '' : q.tk === 'chua' ? 'chưa ghi ai làm' : q.tk}</button>` : ''}</div>
      ${d.ds.length ? html`${d.ds.map(r => plbViec(r, ten))}${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi })}` : trong('Không có việc nào khớp')}</section>`);
  on(el, 'click', '[data-plb-ky]', b => di({ ngay: b.dataset.plbKy }));
  on(el, 'click', '[data-plb-chi]', b => di({ chi: b.dataset.plbChi }));
  on(el, 'click', '[data-plb-tk]', b => di({ tk: q.tk === b.dataset.plbTk ? '' : b.dataset.plbTk }));
  on(el, 'click', '[data-plb-agent]', b => di({ agent: q.agent === b.dataset.plbAgent ? '' : b.dataset.plbAgent }));
  on(el, 'click', '[data-plb-bo]', () => di({ tk: '', agent: '' }));
  on(el, 'change', '[name=tim]', i => di({ tim: i.value.trim() }));
  on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
};

const plbBai = (d, r) => html`<article class="plb-bai ${d.chan.loai}"><header><span class="tt ${PLB_CHAN[d.chan.loai][2]}">${r.ten_chan[d.chan.loai]}</span>${d.lan.length > 1 ? html`<span class="tt xau">Lặp ${d.lan.length} lần</span>` : ''}<small class="mo">${r.mang.find(m => m.k === d.mang)?.ten}</small></header>
  <h3>${d.ten}</h3><dl><dt>Đã gặp</dt><dd>${d.loi}</dd><dt>Vì sao</dt><dd>${d.goc}</dd><dt>Lần sau</dt><dd><b>${d.lam}</b></dd>${d.chan.noi ? html`<dt>Chặn ở</dt><dd class="mo">${d.chan.noi}</dd>` : ''}<dt>Dành cho</dt><dd class="mo">${d.cho.map(c => r.cho.find(x => x.k === c).ten).join('; ')}</dd></dl><footer class="mo"><i class="plb-hieu ${plbMau(d.tk)}">${d.tk}</i>gặp ngày ${d.lan.map(n => fmt.ngay(n)).join(', ')}</footer></article>`;
const veKinhNghiem = async (el, q) => {
  const r = await api.get(PLB + '/kinh-nghiem', { chan: q.chan, mang: q.mang, cho: q.cho, tim: q.tim }), di = plbDi(q), tong = Object.values(r.dem).reduce((a, b) => a + b, 0);
  ve(el, html`${plThe('phong-lap-trinh', 'kinh-nghiem')}<div class="dau"><div><h1>Kinh nghiệm</h1><p>Lỗi đã gặp và cách để không lặp lại. Phiên nào sắp sửa tệp có trong bài thì máy tự đưa bài đó ra trước khi sửa.</p></div></div>
    ${Tam.nhom({ thuoc: 'data-plb-chan', dang: q.chan || '', nhan: 'Đang được chặn thế nào', ds: [{ khoa: '', ten: 'Tất cả bài học', icon: 'chep', mau: 'xanh', so: tong }, ...['chua', 'quy_tac', 'kiem'].map(k => ({ khoa: k, ten: r.ten_chan[k], icon: PLB_CHAN[k][0], mau: PLB_CHAN[k][1], so: r.dem[k] })), { khoa: 'lap', ten: 'Đã lặp lại', icon: 'lap', mau: 'tim', so: r.lap }] })}
    <div class="plb-loc">${chon('mang', r.mang.map(m => [m.k, `${m.ten} (${m.so})`]), q.mang, { rong: 'Tất cả mảng', nhan: 'Mảng' })}${chon('cho', r.cho.map(m => [m.k, `${m.ten} (${m.so})`]), q.cho, { rong: 'Mọi người đọc', nhan: 'Dành cho' })}<input type="search" name="tim" placeholder="Tìm lỗi, tệp, cách làm" aria-label="Tìm bài học" value="${q.tim || ''}"></div>
    ${r.ds.length ? html`<div class="plb-luoi">${r.ds.map(d => plbBai(d, r))}</div>` : trong(tong ? 'Không có bài nào khớp' : 'Chưa có bài học nào')}`);
  on(el, 'click', '[data-plb-chan]', b => di({ chan: b.dataset.plbChan }));
  on(el, 'change', '[name=mang]', s => di({ mang: s.value })); on(el, 'change', '[name=cho]', s => di({ cho: s.value }));
  on(el, 'change', '[name=tim]', i => di({ tim: i.value.trim() }));
};
