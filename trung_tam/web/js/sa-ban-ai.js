'use strict';
/* Phòng AI trong sa bàn Sức khỏe hệ thống: một nút gom Sổ yêu cầu, Phòng Claude, Golive. Số lấy từ nhip.ai (phong_ai.py), cùng nguồn với ba màn đó nên luôn khớp.
   Chỉ người giao việc cho Claude nhận được phần này; người khác thì trạm phía trước không sáng và không có nhãn. */
window.SaBanAi = (() => {
  const TT = { vuong: 'nguy', dang: 'tot', gui: 'tot', cho_len: 'canh', hang: 'xanh', moi: 'canh', cho_ban: 'canh' }, O = { duyet: '#so-yeu-cau?tab=duyet', claude: '#phong-claude', golive: '#suc-khoe?the=golive', cho_ban: '#so-yeu-cau?tt=cho_ban' };
  /* Năm chặng của một yêu cầu, từ lúc gửi tới lúc lên trang chính: [tên, tên ngắn trên màn, số, màu, mở đâu]. Số null là Claude chưa báo, hiện gạch ngang chứ không phải 0 */
  const chang = a => [['Chờ duyệt', 'Chờ', a.moi, 'canh', O.duyet], ['Đã duyệt', 'Duyệt', a.duyet, 'tim', O.duyet], ['Đang làm', 'Làm', a.dang, 'tot', O.claude], ['Đang kiểm', 'Kiểm', a.kiem.co ? a.kiem.dang : null, 'tot', O.claude], ['Chờ lên', 'Lên', a.cho_len, 'canh', O.golive]];
  const vuong = a => a.golive.tt === 'vuong';
  return {
    nut: (a, hep) => ({ k: 'ai', loai: 'ai', ten: 'Phòng AI', muc: vuong(a) ? 'canh' : 'tot', song: vuong(a), viec: vuong(a) ? 'Bản mới chưa lên được' : a.moi ? `${a.moi} yêu cầu chờ duyệt` : '', phut: a.cu ? 0 : a.lam * 12, byte: 0, den: a.den, a,
      dong: !a.cu && a.lam ? `Claude đang chạy ${fmt.so(a.lam)} luồng` : a.duyet ? `${a.duyet} việc chờ Claude` : a.dang ? `${a.dang} việc đang làm` : hep ? 'Đang rảnh' : 'Không có việc chờ', man: chang(a).map(([, t, n, m]) => [t, String(n ?? '–'), m]) }),
    kiem: a => vuong(a) ? [{ muc: 'canh', ten: 'Bản mới chưa lên được', lam: 'Mở Golive để xem vì sao', man: 'suc-khoe?the=golive' }] : [],
    /* Phần giữa của thẻ: chuỗi chặng, bản đang chạy, các việc trong sổ. Việc chờ duyệt có nút duyệt ngay */
    the: a => html`<ol class="sb-chuoi">${chang(a).map(([t, , n, m, u]) => html`<li class="${!n ? 'khong' : m === 'tim' ? 'tia' : m}"><a href="${u}"><b class="so">${n ?? '–'}</b><span>${t}</span></a></li>`)}</ol>
      <dl><div><dt>Trang chính</dt><dd class="so">${a.golive.ban ? `Bản ${a.golive.ban}` : 'Chưa rõ'}</dd></div>${a.golive.cho ? html`<div><dt>Chờ bạn duyệt lên</dt><dd class="so"><a href="${O.golive}">Bản ${a.golive.cho}</a></dd></div>` : ''}<div><dt>Claude</dt><dd>${a.cu ? a.bao_luc ? `Báo lần cuối ${a.bao_luc.slice(11, 16)} ${fmt.ngayNgan(a.bao_luc)}` : 'Chưa nối báo tiến độ' : a.lam ? `${a.lam} luồng, ${a.phien} phiên` : 'Đang nghỉ'}</dd></div>${a.kiem.dat + a.kiem.hong ? html`<div><dt>Kiểm</dt><dd class="so">${a.kiem.dat} đạt, ${a.kiem.hong} hỏng</dd></div>` : ''}${a.ban ? html`<div><dt>Chờ bạn trả lời</dt><dd><a href="${O.cho_ban}">${a.ban} việc</a></dd></div>` : ''}</dl>
      ${a.viec.length ? html`<h4>Trong Sổ yêu cầu</h4><ul class="sb-yc">${a.viec.map(v => html`<li class="${TT[v.tt]}"><span><i>${v.ten_tt}</i>${v.gap ? html`<i class="gap">Gấp</i>` : ''}</span><p title="${v.chu}">${v.chu}</p>${v.id ? html`<button type="button" class="nut be" data-ai-duyet="${v.id}">Duyệt</button>` : v.dau ? html`<a class="nut be" href="${O.duyet}&ma=${v.ma}">Mở để trả lời</a>` : ''}</li>`)}</ul>` : html`<p class="mo">Sổ yêu cầu không còn việc chờ.</p>`}`,
    sang: [[O.duyet, 'Sổ yêu cầu'], [O.claude, 'Phòng Claude'], [O.golive, 'Golive']],
    duyet: id => api.post('/tt/api/so-yeu-cau/duyet', { viec: 'dat', ids: [id], tt: 'hang' }),
    /* Từ lần hỏi trước có gì mới: [[câu bay lên, chấm chạy về hay đi]] */
    moi: (cu, a) => !cu ? [] : [a.moi > cu.moi && ['Yêu cầu mới', true], a.duyet > cu.duyet && ['Vừa duyệt', true], !a.cu && a.lam > cu.lam && ['Claude nhận việc', false], a.golive.ban !== cu.golive.ban && a.golive.ban && [`Lên bản ${a.golive.ban}`, false]].filter(Boolean),
  };
})();
