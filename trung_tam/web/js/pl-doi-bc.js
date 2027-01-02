'use strict';
/* Báo cáo của đội nhân sự AI theo ngày, tuần, tháng, quý, năm (nv_ai_bc.py), và nhóm chat đội đang nhắn (nv_ai_chat.py). Chỉ Chủ dự án thấy */
const PDB_KY = { ngay: 'Ngày', tuan: 'Tuần', thang: 'Tháng', quy: 'Quý', nam: 'Năm' };
const PDB_PHAN = [['xong', 'Đã xong', 'xong', 'la'], ['giup', 'Duyệt giúp', 'hai_chieu', 'xanh'], ['duyet', 'Chờ duyệt', 'len', 'cam'], ['lam', 'Đang làm', 'viec', 'xanh'], ['vuong', 'Vướng', 'canh', 'do'], ['im', 'Mất tin', 'dong_ho', 'cam'], ['toi', 'Việc sắp tới', 'lich', 'xam']];
const PDB_NAY = ['duyet', 'lam', 'vuong', 'im', 'toi']; /* tình trạng lúc này, không theo kỳ */

const veDoiBC = async (el, q) => {
  const d = await api.get('/tt/api/doi-ai/bao-cao', { ky: q.ky || 'ngay', ngay: q.ngay }), kn = PDB_KY[d.ky], tenKy = kn.toLowerCase(), nayKy = d.den >= d.nay, ngan = s => fmt.ngay(s).slice(0, 5), [nam, th] = d.tu.split('-');
  const ky = { ngay: fmt.ngay(d.tu), tuan: `${ngan(d.tu)} đến ${fmt.ngay(d.den)}`, thang: `${+th}/${nam}`, quy: `${(+th + 2) / 3}/${nam}`, nam }[d.ky];
  const di = them => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ the: 'doi-bc', ky: d.ky, ngay: q.ngay, loc: q.loc, ...them }).filter(([, v]) => v)));
  const ten = Object.fromEntries(d.nguoi.map(n => [n.ma, n.nguoi])), tong = k => d.nguoi.reduce((t, n) => t + n.phan[k].so, 0), loc = PDB_PHAN.some(p => p[0] === q.loc) ? q.loc : '';
  const phan = PDB_PHAN.filter(([k]) => !loc || k === loc), co = n => phan.some(([k]) => n.phan[k].so), xem = d.nguoi.filter(co), trongTay = d.nguoi.filter(n => !co(n)), diem = n => ['vuong', 'im', 'duyet', 'lam', 'xong', 'giup', 'toi'].reduce((t, k, i) => t + n.phan[k].so * (i < 2 ? 1000 : 1), 0);
  const gioViec = v => v.luc ? v.luc.slice(0, 10) === d.nay ? v.luc.slice(11, 16) : ngan(v.luc.slice(0, 10)) : '';
  const the = n => html`<section class="khoi pdb"><header>${plMat(n)}<div><h2>${n.nguoi}</h2><small class="mo">${n.ten}. ${n.duyet ? `Người duyệt: ${ten[n.duyet]}` : 'Nộp thẳng cho Chủ hệ thống'}${n.luot ? `, chạy ${fmt.so(n.luot)} lượt trong ${tenKy}` : ''}</small></div></header>
    ${phan.filter(([k]) => n.phan[k].so).map(([k, t, i]) => html`<div class="pdb-phan ${k}"><h3>${icon(i)}${t}<b class="so">${fmt.so(n.phan[k].so)}</b></h3><ul>${n.phan[k].ds.map((v, j) => html`<li ${j > 4 ? 'hidden' : ''}><span>${v.yc && !v.ten.includes(v.yc) ? html`<a href="#so-yeu-cau?tab=duyet&ma=${v.yc}">${v.yc}</a> ` : ''}${v.ten}${v.phu ? html`<small>${v.phu}</small>` : ''}</span><small class="so">${gioViec(v)}</small></li>`)}</ul>${n.phan[k].ds.length > 5 ? html`<button type="button" class="nut be" data-het>Xem thêm ${n.phan[k].ds.length - 5} việc</button>` : ''}${n.phan[k].so > n.phan[k].ds.length ? html`<p class="mo">Chỉ liệt kê ${n.phan[k].ds.length} việc gần nhất.</p>` : ''}</div>`)}</section>`;
  const nh = d.nhom, chonNhom = nh.chon.map(p => [p.id, p.ten]);
  ve(el, html`${plThe('phong-lap-trinh', 'doi-bc')}<div class="dau"><div><h1>Báo cáo đội AI</h1><p>${kn} ${ky}${nayKy ? d.ky === 'ngay' ? ', hôm nay' : `, ${tenKy} này` : ''}</p></div><div class="nhom-nut"><button type="button" class="nut-icon" data-lui="-1" aria-label="${kn} trước">${icon('trai')}</button><button type="button" class="nut-icon" data-lui="1" aria-label="${kn} sau" ${nayKy ? 'disabled' : ''}>${icon('phai')}</button></div></div>
    <div class="tab gach" role="group" aria-label="Kỳ báo cáo">${Object.entries(PDB_KY).map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${String(k === d.ky)}">${t}</button>`)}</div>
    ${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Tổng cả đội', ds: PDB_PHAN.map(([k, t, i, mau]) => ({ khoa: k, ten: t, so: k === 'toi' ? d.toi : tong(k), icon: i, mau: tong(k) ? mau : 'xam', phu: k === 'toi' ? tong(k) ? `chia ${fmt.so(tong(k))} phần cho các vai` : 'lúc này' : `phần việc, ${PDB_NAY.includes(k) ? 'lúc này' : `trong ${tenKy}`}` })) })}
    <section class="khoi pdb-nhom"><div><h2>${icon('chat')}Nhóm chat của đội</h2><p class="mo">${nh.dang ? html`Đang nhắn vào <a href="#chat-nb?p=${nh.dang.id}">${nh.dang.ten}</a>. Ai trong nhóm cũng thấy việc đội đang làm, chỗ đang kẹt và người phụ trách.` : 'Chưa có nhóm nên đội chưa nhắn cho ai. Chọn nhóm thì cả 15 nhân sự AI vào nhóm đó.'}</p></div>
      <div class="nhom-nut">${chonNhom.length ? html`${chon('nhom', chonNhom, nh.dang?.id || '', { rong: 'Chọn nhóm', nhan: 'Nhóm chat' })}<button type="button" class="nut" data-nhom>Dùng nhóm này</button>` : html`<small class="mo">Chỉ chọn được nhóm chung mà bạn làm trưởng nhóm</small>`}${nh.dang ? html`<button type="button" class="nut" data-tat>Rời nhóm</button>` : ''}</div></section>
    <section class="khoi pdb-pt" data-phu-trach aria-live="polite"></section>
    <section class="khoi pdb-nhom" data-ai-noi aria-live="polite"></section>
    ${xem.length ? html`<div class="pdb-luoi">${[...xem].sort((a, b) => diem(b) - diem(a)).map(the)}</div>` : trong('Chưa có việc nào trong kỳ này', d.tu_dau ? `Sổ việc của đội ghi từ ngày ${fmt.ngay(d.tu_dau)}.` : 'Sổ việc bắt đầu ghi từ lần tới đội báo tiến độ.')}
    ${xem.length && trongTay.length ? html`<p class="mo">Chưa có việc${loc ? ' ở mục này' : ''}: ${trongTay.map(n => n.goi).join(', ')}.</p>` : ''}${nayKy ? '' : html`<p class="mo">Chờ duyệt, đang làm, vướng, sắp tới là tình trạng lúc này, không phải của ${tenKy} đang xem.</p>`}`);
  veAiNoi($('[data-ai-noi]', el)); vePhuTrach($('[data-phu-trach]', el), q.khoi === 'phu-trach');
  on(el, 'click', '[data-lui]', b => di({ ngay: +b.dataset.lui < 0 ? congNgay(d.tu, -1) : congNgay(d.den, 1) }));
  on(el, 'click', '[data-ky]', b => di({ ky: b.dataset.ky, ngay: nayKy ? '' : q.ngay }));
  on(el, 'click', '[data-loc]', b => di({ loc: b.dataset.loc === loc ? '' : b.dataset.loc }));
  on(el, 'click', '[data-het]', b => { $$('li', b.closest('.pdb-phan')).forEach(l => { l.hidden = false; }); b.remove(); });
  const dat = async (id, chu) => { await api.post('/tt/api/doi-ai/nhom', { id }); App.toast(chu); await App.lamMoi(); };
  on(el, 'click', '[data-nhom]', b => { const id = +$('[name=nhom]', el).value; if (!id) return App.toast('Chọn một nhóm trước', 'loi'); return App.lam(b, () => dat(id, 'Đội AI đã vào nhóm')); });
  on(el, 'click', '[data-tat]', async b => { if (await App.hoi('Cho đội AI rời nhóm?', { nut: 'Rời nhóm', giaiThich: 'Đội vẫn làm việc và vẫn có báo cáo ở màn này, chỉ thôi nhắn vào nhóm.' })) App.lam(b, () => dat(0, 'Đội AI đã rời nhóm')); });
};
