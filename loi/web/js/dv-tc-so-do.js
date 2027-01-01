'use strict';
/* Trợ lý chuyên môn: sơ đồ luồng của một lượt. Người làm, hai người kiểm song song, Bản chốt, Máy soi, Người duyệt.
   Tc.nutCua(r, v) danh sách ô của vòng v theo thứ tự; Tc.soDo(r, v, đang chọn) html. Vẽ lại bằng veEm nên chỉ ô vừa đổi mới động. */
(() => {
  /* Ô duyệt và ô máy soi không phải bước của AI: suy từ trạng thái lượt */
  Tc.nutCua = (r, v) => {
    const l = r.luot, cuoi = v.so === r.vong.at(-1).so, co = k => v.buoc.find(b => b.k === k), soi = v.buoc.filter(b => String(b.k).startsWith('soi')), rong = (k, cong) => ({ k, tt: 'cho', cong });
    const kiem = soi.length ? soi : l.so_luong === 2 ? [rong('soi', l.cong_kiem)] : [rong('soi_so', l.cong_kiem), rong('soi_loi', l.cong_kiem)], chot = co('chot') || rong('chot', l.cong_lam);
    const sau = r.vong[r.vong.indexOf(v) + 1], duyet = !cuoi ? { tt: 'xong', tra: true, gop_y: sau?.gop_y } : l.tt === 'cho_duyet' ? { tt: 'dang' } : l.tt === 'dat' ? { tt: 'xong' } : l.tt === 'tra_lai' ? { tt: 'xong', tra: true } : { tt: 'cho' };
    return { lam: co('lam') || rong('lam', l.cong_lam), kiem, chot, may: { k: 'may', cong: 'may', tt: v.may ? 'xong' : 'cho', may: v.may }, duyet: { k: 'duyet', ...duyet } };
  };
  Tc.soMay = m => m ? Tc.so(m.tu_cam) + Tc.so(m.so_la) + (m.can_xn || 0) : 0;
  const chuTt = (b, r) => {
    const t = Tc.ttBuoc(b.tt), l = r.luot;
    if (b.k === 'duyet') return t === 'dang' ? 'Chờ quyết định' : t === 'xong' ? b.tra ? 'Đã trả lại' : 'Đã duyệt đạt' : 'Chưa tới lượt';
    if (b.k === 'may') return t === 'xong' ? Tc.soMay(b.may) ? `${Tc.soMay(b.may)} chỗ cần xem` : 'Không thấy vấn đề' : 'Chưa tới lượt';
    if (t === 'dang') return html`Đang làm ${Tc.dongHo(b)}`; if (t === 'hong') return b.thu_luc ? `Chờ thử lại ${b.thu_luc.slice(11, 16)}` : 'Bị hỏng'; if (t === 'bo') return 'Đã dừng';
    if (t === 'xong') { const g = Tc.thoiGian(b); return g ? (['chep', 'phien'].includes(b.cong) ? 'Đã nhận kết quả' : `Xong ${g}`) : 'Xong'; }
    return Tc.dangChay(l) && Tc.choTay?.(b) ? (b.cong === 'phien' ? r.gui?.song ? r.gui.nhan ? 'Claude đang làm' : 'Đã gửi Claude' : 'Chờ gửi Claude' : 'Chờ bạn dán kết quả') : 'Chưa tới lượt';
  };
  const o1 = (b, r, chon) => {
    const [ten, , hinh] = Tc.buoc(b.k), t = Tc.ttBuoc(b.tt), k = b.kiem, xau = t === 'xong' && (k ? !k.dat : b.k === 'may' ? Tc.soMay(b.may) : b.tra);
    return html`<button type="button" class="tc-o ${t} ${xau ? 'xau' : ''}" data-nut="${b.k}" data-khoa="o-${b.k}" aria-pressed="${String(chon === b.k)}"><i>${icon(t === 'xong' && !xau ? 'xong' : t === 'hong' || xau ? 'canh' : hinh)}</i><span><b>${ten}</b><small title="${b.model || ''}">${b.k === 'duyet' ? 'Người thật' : b.k === 'may' ? 'Không tốn tiền' : [Tc.tenCong(b.cong), b.model].filter(Boolean).join(', ') || 'Chưa chọn AI'}</small><em>${chuTt(b, r)}</em></span>${k?.diem != null && t === 'xong' ? Tc.diem(k.diem, { nang: Tc.so((k.loi || []).filter(x => x.muc === 'nang')) }) : ''}</button>`;
  };
  /* Đường nối: d theo chiều ngang (máy tính) và chiều dọc (điện thoại). Đoạn đã qua thì chạy đầy một lần */
  const NOI = { thang: [['M0 50H100'], ['M50 0V100']], tach: [['M0 50C50 50 50 25 100 25', 'M0 50C50 50 50 75 100 75'], ['M50 0C50 50 25 50 25 100', 'M50 0C50 50 75 50 75 100']], gop: [['M0 25C50 25 50 50 100 50', 'M0 75C50 75 50 50 100 50'], ['M25 0C25 50 50 50 50 100', 'M75 0C75 50 50 50 50 100']] };
  const noi = (kieu, qua) => html`<li class="tc-noi" aria-hidden="true">${NOI[kieu].map((ds, i) => html`<svg class="${i ? 'doc' : 'ngang'}" viewBox="0 0 100 100" preserveAspectRatio="none">${ds.map((p, j) => new An(`<path d="${p}"/><path class="qua ${qua[j] ? 'co' : ''}" pathLength="1" d="${p}"/>`))}</svg>`)}</li>`;
  Tc.soDo = (r, v, chon) => {
    const n = Tc.nutCua(r, v), x = b => Tc.ttBuoc(b.tt) === 'xong', toi = b => x(b) || Tc.ttBuoc(b.tt) === 'dang', hai = n.kiem.length > 1, o = b => o1(b, r, chon);
    return html`<ol class="tc-so ${hai ? 'hai' : ''}" aria-label="Sơ đồ luồng, bấm một ô để xem nội dung"><li>${o(n.lam)}</li>${noi(hai ? 'tach' : 'thang', n.kiem.map(b => x(n.lam) && toi(b)))}<li class="tc-kiem">${hai ? html`<p>Làm cùng lúc, không thấy bài của nhau</p>` : ''}${n.kiem.map(o)}</li>${noi(hai ? 'gop' : 'thang', n.kiem.map(b => x(b)))}<li>${o(n.chot)}</li>${noi('thang', [x(n.chot)])}<li>${o(n.may)}</li>${noi('thang', [x(n.may)])}<li>${o(n.duyet)}</li></ol>`;
  };
})();
