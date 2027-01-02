'use strict';
/* Cả đội agent: thẻ từng agent tự chuyển động theo việc đang làm, cấp bậc, huy hiệu, và hộp hồ sơ kể việc như một người báo cáo.
   Số nào cũng từ Sổ yêu cầu (pl_hang.py) và phần Claude báo về; chưa có thì nói chưa có, không bịa */
const PLH_BUOC = [['doc', 'Đọc'], ['viet', 'Viết'], ['kiem', 'Kiểm'], ['soat', 'Soát'], ['day', 'Gửi lên']];
const PLH_HUY = { mo_hang: ['xong', 'm-la'], chay_may: ['bieudo', 'm-do'], deu_tay: ['lich', 'm-xanh'], muot: ['diem', 'm-ngoc'], chia_se: ['chat', 'm-tim'], tram_tran: ['dich', 'm-vang'] };
const plhPhut = p => p < 60 ? `${p} phút` : `${Math.floor(p / 60)} giờ ${p % 60} phút`, plhGon = (s, n) => s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s;
/* Chắc đang làm: luồng ghi rõ agent của phiên còn báo. Phần đoán và phần máy ghi chưa có tin xong thì nói riêng, không gọi là đang làm */
const plhChac = n => n.dang - n.doan - n.may, plhPhan = n => [[plhChac(n), 'tot', 'đang làm'], [n.may, '', 'chưa có tin xong'], [n.doan, '', 'máy đoán'], [n.hong, 'xau', 'hỏng'], [n.cho, 'chu-y', 'chờ'], [n.im, '', 'mất tin']].filter(x => x[0]);
const plhTT = v => plhChac(v.nay) ? 'dang' : v.nay.hong ? 'loi' : v.nay.cho ? 'cho' : 'ranh';
/* Bằng chứng làm thật (pl_bang_chung.py). Không có thì nói chưa có ghi nhận, không vẽ như đang có người trực */
const PLH_NGUON = { may: 'máy tự ghi', so: 'theo Sổ yêu cầu', bao: 'theo tin Claude báo' };
const plhLan = v => v.that ? `Lần gần nhất ${fmt.gio(v.that.cuoi)}` : 'Chưa có ghi nhận';
const plhLam7 = v => { const t = v.that; return !t ? '' : [t.viec && `${fmt.so(t.viec)} việc xong`, t.luot && `${fmt.so(t.luot)} lượt chạy`].filter(Boolean).join(', ') || (plhChac(v.nay) ? 'Đang làm, Sổ chưa ghi việc xong' : 'Sổ chưa ghi việc xong'); };
const plhViec = r => r.may ? `Bắt đầu chạy ${fmt.gio(r.tu)}, chưa có tin xong` : r.suy ? `Máy đoán, chưa chắc: ${r.ten}` : r.ten;
/* Câu nói của agent, ngôi thứ nhất, chỉ nói điều có số */
const plhNoi = v => {
  const t = plhTT(v), ds = v.nay.ds, r = ds.find(x => x.loai === (t === 'loi' ? 'hong' : t) && !x.suy && !x.may) || ds.find(x => x.may) || ds.find(x => x.suy && x.loai !== 'im'), h = v.ho_so;
  if (r?.may || r?.suy) return plhViec(r);
  if (r) return `${{ dang: 'Đang làm', loi: 'Đang gỡ lỗi', cho: 'Đang chờ' }[t]}: ${r.ten}`;
  if (v.ca?.mo) return `Được giao trong nhóm: ${v.ca.ten.split('. ')[0]}`;
  if (h?.gan[0] && h.gan[0].tt === 'xong') return `Vừa xong: ${h.gan[0].viec}`;
  return v.ca?.xong ? `Xong ${fmt.so(v.ca.xong)} việc giao trong nhóm, 7 ngày qua` : v.ca?.bao ? `Đã báo ${fmt.so(v.ca.bao)} chỗ kẹt trong 7 ngày` : plhLan(v);
};
const plhMat = (v, lop = '') => html`<span class="plh-san ${plhTT(v)} c${v.ho_so?.cap.so || 0} ${lop}" style="--tre:${-(v.so * .37).toFixed(2)}s"><i class="plh-vong"></i><i class="plh-bong"></i>${plMat(v)}${plhChac(v.nay) ? html`<i class="plh-go"><u></u><u></u><u></u></i>` : ''}</span>`;
const plhCap = v => v.ho_so ? html`<span class="plh-cap c${v.ho_so.cap.so}"><b>${v.ho_so.cap.so}</b>${v.ho_so.cap.ten}</span>` : html`<span class="plh-cap truong">${icon('ghim')}Leader</span>`;
const plhThanh = h => { const k = h.cap.ke, p = k ? (h.diem - h.cap.tu) / (k.tu - h.cap.tu) : 1; return html`<span class="plh-thanh" role="img" aria-label="${k ? `${h.diem} trên ${k.tu} điểm để lên ${k.ten}` : 'Đã ở cấp cao nhất'}"><i style="transform:scaleX(${p.toFixed(3)})"></i></span>`; };
const plhHuy = (h, i = 0) => html`<i class="plh-huy ${PLH_HUY[h.ma][1]} ${h.dat ? '' : 'chua'}" style="--i:${i}" title="${h.ten}: ${h.mo}">${icon(PLH_HUY[h.ma][0])}</i>`;

/* Thẻ cả đội: Leader dự án đứng đầu, rồi ai nhiều điểm hơn đứng trước */
const plhDoi = d => [...d.vai].sort((a, b) => !!a.ho_so - !!b.ho_so || (b.ho_so?.diem || 0) - (a.ho_so?.diem || 0) || a.so - b.so).map(v => {
  const h = v.ho_so, huy = h?.huy.filter(x => x.dat) || [];
  return html`<li><button type="button" class="plh-the ${plhTT(v)}" data-ho-so="${v.ma}" aria-label="Xem hồ sơ ${v.nguoi}, ${v.ten}">${h?.hang && h.hang <= 3 ? html`<em class="plh-hang h${h.hang}">Hạng ${h.hang}</em>` : ''}${plhMat(v)}<b class="plh-ten">${v.nguoi}</b><small class="mo">${v.ngan}</small>${plhCap(v)}
    ${h ? html`${plhThanh(h)}<span class="plh-huys">${huy.length ? huy.map(plhHuy) : html`<small class="mo">Chưa có huy hiệu</small>`}</span>` : ''}<span class="plh-noi">${plhGon(plhNoi(v), 70)}</span></button></li>`;
});
const plhLuat = d => { const l = d.luat_hang; return html`<details class="plh-luat"><summary>Cấp bậc tính thế nào</summary><p>Điểm lấy từ việc ghi trong Sổ yêu cầu, không ai chấm tay. Việc đã lên bản ${l.diem.xong} điểm, làm xong chờ lên bản ${l.diem.cho_len} điểm, có ghi bài học thêm ${l.diem.bai} điểm. Việc không ghi agent nào làm thì không tính cho ai.</p><ol>${l.cap.map(c => html`<li><span class="plh-cap c${c.so}"><b>${c.so}</b>${c.ten}</span><small class="so">từ ${fmt.so(c.tu)} điểm</small></li>`)}</ol></details>`; };

/* Báo cáo của agent: tuần này làm gì, còn gì, cần gì ở bạn */
const plhBaoCao = v => {
  const h = v.ho_so, n = v.nay, cau = [];
  if (!h) cau.push('Tôi chia việc, gọi đúng agent và ghép kết quả. Điểm chỉ tính cho người trực tiếp làm nên tôi không xếp hạng.');
  else if (!h.viec) cau.push('Sổ yêu cầu chưa ghi việc nào của tôi, nên tôi chưa có điểm.');
  else cau.push(`7 ngày qua tôi xong ${fmt.so(h.tuan)} việc ghi trong Sổ yêu cầu. Tính từ đầu là ${fmt.so(h.xong + h.cho_len)} việc${h.cho_len ? `, trong đó ${fmt.so(h.cho_len)} việc đang chờ lên bản` : ''}.`);
  const chac = plhChac(n);
  cau.push(chac ? `Tôi đang làm ${fmt.so(chac)} việc${n.cho ? `, ${fmt.so(n.cho)} việc chờ tới lượt` : ''}.` : n.cho ? `${fmt.so(n.cho)} việc của tôi đang chờ.` : n.may || n.doan ? '' : v.ca?.mo ? '' : 'Lúc này không có việc nào của tôi đang chạy.');
  if (n.may) cau.push(`${fmt.so(n.may)} lượt chạy của tôi chưa có tin xong.`);
  if (n.doan) cau.push(`${fmt.so(n.doan)} việc có thể là của tôi, máy đoán theo tên việc.`);
  cau.push(v.that ? `${plhLan(v)}, ${PLH_NGUON[v.that.nguon]}.${v.that.luot ? ` Máy ghi ${fmt.so(v.that.luot)} lượt tôi chạy trong 7 ngày.` : ''}` : v.ca ? '' : 'Chưa có ghi nhận nào là tôi đã làm việc.');
  if (v.ca?.mo || v.ca?.xong) cau.push(`Việc giao cho tôi trong nhóm chat: đang mở ${fmt.so(v.ca.mo)}, xong ${fmt.so(v.ca.xong)} trong 7 ngày.${v.ca.mo ? ` Gần nhất: ${v.ca.ten}.` : ''} Phần này không tính điểm.`);
  if (v.ca?.bao) cau.push(`7 ngày qua tôi báo ${fmt.so(v.ca.bao)} chỗ kẹt cho người phụ trách. Người đó làm, không tính là tôi xong việc.`);
  if (n.im) cau.push(`${fmt.so(n.im)} việc mất tin vì phiên đã im, chưa biết xong hay chưa.`);
  if (n.hong) cau.push(`${fmt.so(n.hong)} việc đang hỏng, tôi cần gỡ trước khi nhận thêm.`);
  if (h?.cap.ke && h.viec) cau.push(`Thêm ${fmt.so(h.cap.ke.tu - h.diem)} điểm nữa là lên ${h.cap.ke.ten}.`);
  return cau.filter(Boolean);
};
const plhTienDo = r => { const i = r.may ? -1 : PLH_BUOC.findIndex(b => b[0] === r.buoc); return html`<li class="${r.loai}"><b>${r.may ? `Lượt chạy từ ${fmt.gio(r.tu)}` : r.ten}</b><small class="mo">${r.loai === 'hong' ? 'Đang hỏng' : r.loai === 'cho' ? 'Đang chờ' : r.loai === 'im' ? `Mất tin từ ${fmt.gio(r.luc)}` : r.may ? 'Chưa có tin xong, máy tự ghi' : `${r.suy ? 'Máy đoán người làm. Việc' : 'Đang'} ở bước ${PLH_BUOC[i]?.[1].toLowerCase() || 'làm'}`}, đã ${plhPhut(r.phut)}${r.ghi ? `. ${r.ghi}` : ''}</small>
  ${i < 0 ? '' : html`<ol class="plh-buoc">${PLH_BUOC.map(([, t], k) => html`<li class="${k < i ? 'xong' : k === i ? 'nay' : ''}">${t}</li>`)}</ol>`}</li>`; };

/* Bảng Việc của từng agent */
const plhGiu = v => { const n = v.nay, o = plhPhan(n);
  return html`${o.length ? o.map(([so, mau, t]) => html`<span class="tt ${mau}">${fmt.so(so)} ${t}</span> `) : html`<span class="mo">Không có</span>`}${n.suy > n.doan ? html`<small class="mo plh-suy">${fmt.so(n.suy)} máy đoán người làm</small>` : ''}`; };
/* Leader, Phó chưa giữ việc nào mà ghi đang cần 1 người thì trái với cột bên cạnh, nên nói đúng vai trò của họ */
const plhCan = v => { const n = v.nay, giu = n.dang + n.hong + n.cho, noi = giu ? '' : v.ma === 'truong' ? 'Luôn có mặt' : v.ma.startsWith('pho-') && v.quan.nguoi ? 'Vào khi giao việc' : ''; return noi || !v.quan.nguoi ? html`<span class="mo">${noi || 'Chưa cần'}</span>` : html`<b class="so">${fmt.so(v.quan.nguoi)}</b> người`; };
const plhBang = d => html`<div class="bang the pl-bang"><table><thead><tr><th>Agent</th><th>Việc chính</th><th>Đang giữ</th><th>7 ngày qua làm thật</th><th>Đang cần</th></tr></thead><tbody>${d.vai.map(v => html`<tr>
  <td class="dau-the"><button type="button" class="pl-ten" data-vai="${v.ma}">${plMat(v)}<span><b>${v.nguoi}</b><small class="mo plh-suy">${v.so ? v.so + '. ' : ''}${v.ten}</small></span></button></td><td data-nhan="Việc chính" class="ca-dong">${v.viec}</td><td class="goc-the">${plhGiu(v)}</td>
  <td data-nhan="7 ngày qua làm thật">${v.that ? html`<b>${plhLam7(v)}</b><small class="mo plh-suy">${plhLan(v)}, ${PLH_NGUON[v.that.nguon]}</small>` : html`<span class="mo">Chưa có ghi nhận</span>`}</td><td data-nhan="Đang cần" class="plh-can">${plhCan(v)}</td></tr>`)}</tbody></table></div>${d.vai.some(v => v.nay.suy) ? html`<p class="mo">Máy đoán: tin báo về không ghi ai làm, nên máy suy theo bước và tên việc, có thể sai.</p>` : ''}`;
/* Cả đội 7 ngày: bao nhiêu việc biết ai làm, và việc đang chờ mà chưa ghi ai nhận */
const PLH_IT = 5;  /* điện thoại hiện chừng này việc rồi mới tới nút Xem thêm */
const plhChua = (d, mo, het) => { const b = d.bang_chung, c = d.chua_giao, them = c.ds.length - PLH_IT;
  return html`<p class="plh-doi7">7 ngày qua xong <b class="so">${fmt.so(b.viec)}</b> việc viết mã (tính năng, sửa lỗi): <b class="so">${fmt.so(b.co)}</b> việc có ghi agent làm, <b class="so">${fmt.so(b.khong)}</b> việc Sổ không ghi agent nào. ${b.luot ? `Máy ghi được ${fmt.so(b.luot)} lượt agent chạy${b.khong_ro ? `, ${fmt.so(b.khong_ro)} lượt chưa rõ vai` : ''}.` : 'Máy chưa ghi được lượt agent nào chạy.'}</p>
  ${c.so ? html`<details class="plh-chua${het ? ' het' : ''}" ${mo ? 'open' : ''}><summary><b>Chưa giao cho ai: ${fmt.so(c.so)} việc</b>${c.im ? html`<small>${c.im === c.so ? 'Tất cả' : fmt.so(c.im) + ' việc'} thuộc phiên đã im, có thể đã xong mà chưa báo</small>` : ''}</summary><ul>${c.ds.map((r, i) => html`<li${i < PLH_IT ? '' : html` class="them"`}><a href="${r.dich}"><b>${r.ten}</b></a>${r.ghi ? html`<span>${r.ghi}</span>` : ''}<small class="mo">${r.phien}, chờ từ ${fmt.gio(r.luc)}${r.im ? ', phiên đã im' : ''}</small></li>`)}</ul>${them > 0 ? html`<button type="button" class="nut" data-chua-them>Xem thêm ${fmt.so(them)} việc</button>` : ''}${c.so > c.ds.length ? html`<p><a class="plh-cu" href="#phong-claude">Còn ${fmt.so(c.so - c.ds.length)} việc cũ hơn, xem ở Phòng Claude</a></p>` : ''}</details>` : ''}`; };

const plhHoSo = (d, ma, { moPhong }) => {
  const v = d.vai.find(x => x.ma === ma), h = v.ho_so;
  const dlg = App.modal({ tieuDe: `${v.nguoi}, ${v.ten}`, rong: 'plh-hop', than: html`<div class="plh-dau">${plhMat(v, 'to')}<div><p class="plh-loi">${plhNoi(v)}</p><p class="plh-hang-cap">${plhCap(v)}${h?.hang ? html`<span class="mo">Hạng ${h.hang} trong đội, <b class="so">${fmt.so(h.diem)}</b> điểm</span>` : h ? html`<span class="mo">Chưa có điểm nên chưa xếp hạng</span>` : ''}</p>${h ? plhThanh(h) : ''}</div></div>
    <section><h3>Báo cáo</h3>${plhBaoCao(v).map(c => html`<p>${c}</p>`)}</section>
    <section><h3>Việc đang giữ</h3>${v.nay.ds.length ? html`<ul class="plh-giu">${v.nay.ds.map(plhTienDo)}</ul>${v.nay.ds.some(r => r.suy) ? html`<p class="mo">Người làm được suy ra từ bước và tên việc.</p>` : ''}` : v.ca?.mo ? '' : html`<p class="mo">Không giữ việc nào.</p>`}${v.ca?.mo ? html`<p><b>${fmt.so(v.ca.mo)} việc giao trong nhóm chat.</b> ${v.ca.ten}</p>` : ''}</section>
    ${h ? html`<section><h3>Chất lượng</h3><p>${h.chat.chu}.</p><p class="mo">Chỉ tính việc mà người kiểm có ghi đạt hay trả lại trong Sổ yêu cầu.</p></section>
    <section><h3>Huy hiệu</h3><ul class="plh-ds-huy">${h.huy.map((x, i) => html`<li class="${x.dat ? '' : 'chua'}">${plhHuy(x, i)}<span><b>${x.ten}</b><small>${x.mo}</small></span><em class="so">${x.dat ? 'Đã đạt' : `${fmt.so(x.co)}/${fmt.so(x.can)}`}</em></li>`)}</ul></section>
    <section><h3>Việc gần đây</h3>${h.gan.length ? html`<ul class="plh-gan">${h.gan.map(g => html`<li><a href="#so-yeu-cau?ma=${encodeURIComponent(g.id)}&ky=het"><b>${g.viec}</b></a><p>${g.ket_qua}</p><small class="mo">${fmt.gio(g.luc)}, ${{ xong: `đã lên bản${g.ban ? ' ' + g.ban : ''}`, cho_len: 'chờ lên bản' }[g.tt] || 'chưa xong'}</small></li>`)}</ul>` : html`<p class="mo">Chưa có việc nào ghi tên agent này.</p>`}</section>` : ''}
    <section><h3>Phụ trách</h3><p>${v.viec}.</p><p class="mo">Nhận: ${v.nhan}. Trả: ${v.tra}.</p></section>
    <div class="plh-nut"><button type="button" class="nut" data-mo-phong>Xem trong phòng 3D</button><button type="button" class="nut chinh" data-giao>${icon('them')}Giao việc</button></div>` });
  on(dlg, 'click', '[data-mo-phong]', () => { dlg.dong(); moPhong(ma); });
  on(dlg, 'click', '[data-giao]', b => App.lam(b, () => { dlg.dong(); return ycSoan(d.yc, null, { mo: `Giao cho agent ${v.ten}.\n` }); }));
  on(dlg, 'click', 'a[href^="#"]', () => dlg.dong());
};
