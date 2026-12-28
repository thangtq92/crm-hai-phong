'use strict';
/* Báo cáo sáng: nhiều nhất 3 việc cần quyết, mỗi việc một câu, một con số, một nút. Máy chủ chọn và kiểm quyền (bao_cao_sang.py), ở đây chỉ vẽ */
App.page('bao-sang', {
  ten: 'Báo cáo sáng', icon: 'dich',
  async render(el) {
    const A = '/tt/api/bao-sang';
    let D = await api.get(A);
    const congTac = (ten, bat, ma) => html`<label class="cong-tac"><input type="checkbox" role="switch" data-da="${ma}" ${bat ? 'checked' : ''}><span>${ten}</span></label>`;
    const viec = v => html`<li class="${v.da_bam ? 'da' : ''}"><i class="so" aria-hidden="true">${v.stt}</i>
      <div><small>${v.ten_da}</small><b>${v.cau}</b>${v.chua_chot ? html`<span class="tt chu-y">Chưa chốt: ${v.chua_chot}</span>` : ''}</div>
      <p><b class="so" title="${fmt.tien(v.tien)}">${BD.tienGon(v.tien)}</b><small>${v.chu}</small></p>
      <a class="nut ${v.da_bam ? '' : 'chinh'}" href="${v.duong}" data-so="${v.so}">${v.nut}</a></li>`;
    const RONG = {
      tat: ['Báo cáo sáng đang tắt', App.la('chu') ? 'Chọn Soạn sẵn để xem ở khung bên dưới để bật lại.' : 'Chủ hệ thống bật thì báo cáo mới hiện ở đây.'],
      nghi: ['Hôm nay là ngày nghỉ của bạn', 'Báo cáo chỉ soạn vào ngày làm việc.'],
      cho: ['Báo cáo hôm nay chưa soạn xong', `Máy soạn từ ${D.tu} mỗi ngày làm việc. Quay lại sau ít phút.`],
      xong: D.thieu.length || D.an ? ['Chưa đủ số để nói có việc nào cần quyết', ''] : ['Sáng nay không có việc nào cần quyết', 'Không có khoản lệch nào từ 1 triệu trở lên.'],
    };
    const do_ = k => k.dua ? html`<p>Hai tuần qua đưa ra <b class="so">${k.dua}</b> việc, <b class="so">${k.bam}</b> việc được bấm trong ngày.</p>${k.yeu ? html`<p class="nhac vang">${icon('canh')}<span>Dưới 1 trên 3 suốt hai tuần. Nên sửa cách chọn việc.</span></p>` : ''}` : html`<p class="mo">Hai tuần qua chưa có báo cáo nào được gửi hoặc mở.</p>`;
    const hien = () => ve(el, html`<div class="dau"><div><h1>Báo cáo sáng</h1><p>${fmt.ngay(D.ngay)}${D.luc ? `, soạn lúc ${D.luc.slice(11, 16)}` : ''}. Xếp theo số tiền ảnh hưởng.</p></div></div>
      ${D.thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>Chưa lấy đủ số của ${D.thieu.join(', ')}, có thể còn thiếu việc.</span></p>` : ''}
      ${D.an ? html`<p class="nhac vang">${icon('khoa')}<span>Đang ẩn ${D.an} việc vì dự án chưa trả lời quyền xem của bạn. Tải lại sau ít phút.</span></p>` : ''}
      <section class="khoi bs-ds">${D.viec.length ? html`<ol>${D.viec.map((v, i) => viec({ ...v, stt: i + 1 }))}</ol>` : trong(...RONG[D.tt])}</section>
      ${D.cai ? html`<section class="khoi bs-cai"><div><h2>Cách gửi</h2>${chon('muc', D.cai.cac_muc, D.cai.muc, { nhan: 'Cách gửi báo cáo sáng' })}<small class="mo">Tự gửi: từ 7:30 mỗi ngày làm việc, một tin chuông cho Chủ hệ thống và từng Giám đốc. Không gửi ra ngoài CRM.</small></div>
        <div><h2>Dự án được xét</h2><div class="bs-da">${D.cai.du_an.map(d => congTac(d.ten, d.bat, d.ma))}</div></div>
        <div><h2>Có được dùng không</h2>${do_(D.do)}</div></section>` : ''}`);
    hien();
    /* Vừa bấm là rời màn, nên gửi kiểu giữ lại sau khi trang đóng. Không ghi được thì vẫn mở màn bình thường */
    on(el, 'click', 'a[data-so]', a => { api.post(A + '/bam', { ngay: D.ngay, so: +a.dataset.so }, { keepalive: true }).catch(() => { }); });
    const dat = async (than, chu) => { await App.lam(null, async () => { D.cai = await api.post(A + '/cai', than); D = await api.get(A); return true; }, chu); hien(); };
    on(el, 'change', '[name=muc]', s => dat({ muc: s.value }, 'Đã lưu'));
    on(el, 'change', '[data-da]', c => dat({ ma: c.dataset.da, bat: c.checked }, c.checked ? 'Đã bật' : 'Đã tắt'));
  },
});
