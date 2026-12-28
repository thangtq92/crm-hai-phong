'use strict';
/* Phòng Media, một mẫu: ô nhập (link, lời, tệp lời, soi video), xem mẫu, sửa mẫu. Phần soi ở media-soi.js, chỉ tải khi bấm */
(() => {
  const s1 = n => String(Math.round(n * 10) / 10).replace('.', ','), phut = n => n >= 90 ? `${Math.floor(n / 60)} phút ${Math.round(n % 60)} giây` : `${s1(n)} giây`;
  const anhMa = ma => `${GOC}/api/media/anh?ma=${encodeURIComponent(ma)}`;

  /* Nhịp cắt nhìn bằng mắt: mỗi khúc là một cảnh, vạch vàng là đoạn lặng. khung: [{giay, src}] */
  const nhip = (d, khung) => {
    const moc = [0, ...d.cat, d.giay], canh = moc.slice(1).map((b, i) => b - moc[i]);
    return html`<div class="md-nhip"><ul class="md-chi-so">${[[phut(d.giay), 'thời lượng'], [canh.length, 'cảnh'], [`${s1(d.giay / canh.length)} giây`, 'trung bình một cảnh'], [`${s1(canh[0])} giây`, 'cảnh đầu'], [d.am?.length ? 'Có' : 'Chưa đo', 'tiếng']].map(([g, t]) => html`<li><b class="so">${g}</b><small>${t}</small></li>`)}</ul>
      <div class="md-vach" role="img" aria-label="${canh.length} cảnh trong ${phut(d.giay)}"><div>${canh.map((c, i) => html`<i style="flex:${c.toFixed(2)}" title="Cảnh ${i + 1}: ${s1(c)} giây"></i>`)}</div>${(d.lang || []).map(([a, b]) => html`<u style="left:${(a / d.giay * 100).toFixed(1)}%;width:${((b - a) / d.giay * 100).toFixed(1)}%" title="Lặng ${s1(b - a)} giây"></u>`)}</div>
      ${khung.length ? html`<div class="md-khung">${khung.map(k => html`<figure><img src="${k.src}" alt="Khung ở giây ${s1(k.giay)}" loading="lazy"><figcaption class="so">${s1(k.giay)} giây</figcaption></figure>`)}</div>` : ''}
      ${d.thua ? html`<p class="mo">Video dài nên phần mềm xem thưa, có thể sót cảnh rất ngắn.</p>` : ''}</div>`;
  };

  /* Nút Soi tab chỉ hiện ở trình duyệt làm được: Chrome, Edge trên máy tính */
  const coTab = () => !dienThoai() && !!navigator.mediaDevices?.getDisplayMedia && 'MediaStreamTrackProcessor' in window;
  Md.oMau = (m = {}) => html`<div class="md-dua ca"><div class="md-nuts"><label class="nut" tabindex="0">${icon('len')}<span>Soi video trên máy</span><input type="file" accept="video/*" hidden data-tep-video></label>${coTab() ? html`<button type="button" class="nut" data-soi-tab>${icon('may')}Soi tab đang phát</button>` : ''}<label class="nut" tabindex="0">${icon('len')}<span>Tệp lời .srt, .txt, .docx</span><input type="file" accept=".srt,.txt,.docx" hidden data-tep-loi></label></div>
      <p class="mo">Video chỉ đọc trên máy của bạn, không gửi lên CRM. Phần mềm chỉ giữ nhịp cắt và vài ảnh nhỏ.</p><div data-soi aria-live="polite"></div></div>
    ${o('Link video', html`<input type="url" name="link" inputmode="url" autocomplete="off" value="${m.link || ''}" placeholder="Dán link TikTok, Facebook, YouTube">`, { ca: true })}
    ${o('Lời hoặc kịch bản của video đó', html`<textarea name="loi" rows="4" maxlength="30000" placeholder="Dán lời nói trong video, mỗi câu một dòng">${m.loi || ''}</textarea>`, { ca: true, goi: 'Có lời thì phần mềm mới tách được cách họ mở đầu và kêu gọi' })}
    ${o('Của ai', chon('cua', Object.entries(Md.D.cua), m.cua || 'doi_thu'))}${o('Tên đối thủ hoặc trang', html`<input name="doi_thu" maxlength="120" value="${m.doi_thu || ''}">`)}`;

  /* Gắn ba nút soi vào một hộp. Kết quả nằm ở d._soi, Md.luuMau gửi kèm */
  Md.ganMau = d => {
    let tt = null; const noi = () => $('[data-soi]', d), bao = (p, chu) => { const n = noi(); if (!n) return; if (!$('progress', n)) ve(n, html`<div class="md-dang-soi"><progress max="1" value="0"></progress><span></span><button type="button" class="nut" data-dung-soi></button></div>`); $('progress', n).value = p; $('span', n).textContent = chu; $('[data-dung-soi]', n).textContent = tt.tab ? 'Xong, lấy kết quả' : 'Dừng'; };
    const chay = async (tab, f) => {
      if (tt) return; tt = { tab, tien: bao }; d._soi = null; bao(0, tab ? 'Chọn tab có video, rồi bấm phát từ đầu' : 'Đang mở video');
      try { const r = await App.soiVideo(tt, tab ? null : f); if (!d.open || !noi()) return; if (!r) return ve(noi(), ''); d._soi = r; ve(noi(), html`${nhip(r.do, r.khung.map(k => ({ giay: k.giay, src: k.anh })))}${r.bo ? html`<p class="mo">${r.bo}.</p>` : ''}`); d.dispatchEvent(new Event('doi-anh')); }
      catch (e) { if (noi()) ve(noi(), e.huy ? '' : html`<p class="nhac vang">${e.message}</p>`); } finally { tt = null; }
    };
    d.addEventListener('close', () => { if (tt) tt.huy = true; });
    on(d, 'change', '[data-tep-video]', i => { const f = i.files[0]; i.value = ''; if (f) chay(false, f); });
    on(d, 'click', '[data-soi-tab]', () => chay(true)); on(d, 'click', '[data-dung-soi]', () => { if (tt) tt[tt.tab ? 'dung' : 'huy'] = true; });
    on(d, 'change', '[data-tep-loi]', i => { const f = i.files[0]; i.value = ''; if (f) App.lam(null, async () => { const r = await api.upload('/api/media/mau/tep', f), c = $('[name=loi]', d); c.value = r.chu; d.dispatchEvent(new Event('doi-anh')); App.toast(`Đã đọc ${r.cau} câu từ tệp`); }); });
    on(d, 'keydown', 'label.nut', (l, e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('input', l).click(); } });
  };
  Md.coMau = (f, d) => !!(f.link || f.loi?.trim() || d._soi);
  Md.luuMau = async (f, d, cu) => { const s = d._soi, r = await api.post('/api/media/mau', { ...cu && { id: cu.id, v: cu.v, dang: cu.dang, nganh: cu.nganh }, loai: f.link ? 'link' : s || cu?.loai === 'tep' ? 'tep' : 'kich_ban', ...f, ...s && { do: s.do, khung: s.khung } }); d._soi = null; return r.id; };

  Md.suaMau = async (cu = null) => {
    await Md.nap();
    App.modal({ tieuDe: cu ? 'Sửa mẫu' : 'Thêm mẫu', nut: 'Lưu', rong: 'rong', mo: Md.ganMau, than: html`<div class="luoi">${o('Tên mẫu', html`<input name="ten" maxlength="200" value="${cu?.ten || ''}" placeholder="Bỏ trống thì tự đặt">`, { ca: true })}${Md.oMau(cu || {})}
      ${o('Điểm học được', html`<textarea name="hoc" rows="3" placeholder="Mỗi dòng một ý">${(cu?.hoc || []).join('\n')}</textarea>`)}${o('Điều không được chép', html`<textarea name="khong_chep" rows="3" placeholder="Mỗi dòng một ý">${(cu?.khong_chep || []).join('\n')}</textarea>`)}
      <details class="ca" ${cu?.xem != null ? 'open' : ''}><summary>Số công khai của video này</summary><div class="luoi">${[['xem', 'Lượt xem'], ['tim', 'Lượt tim'], ['binh_luan', 'Bình luận']].map(([k, t]) => o(t, html`<input name="${k}" inputmode="numeric" autocomplete="off" value="${cu?.[k] ?? ''}">`))}${o('Xem số ngày nào', oNgay('ngay_xem', cu?.ngay_xem || '', { max: homNay() }))}</div></details></div>`,
      luu: async (f, d) => { if (!cu && !Md.coMau(f, d)) throw new Error('Dán link, dán lời, hoặc soi một video'); await Md.luuMau(f, d, cu); App.toast('Đã lưu mẫu'); App.lamMoi(); } });
  };

  Md.xemMau = async id => {
    const D = await Md.nap(), m = await api.get('/api/media/mau/xem', { id });
    const so = [['xem', 'lượt xem'], ['tim', 'lượt tim'], ['binh_luan', 'bình luận']].filter(([k]) => m[k] != null).map(([k, t]) => `${fmt.so(m[k])} ${t}`).join(', ');
    const d = App.modal({ tieuDe: m.ten, keo: true, than: html`<div class="md-xem"><p><em class="md-tag">${m.doi_thu || D.cua[m.cua]}</em> ${Md.link(m.link)}</p>${so ? html`<p class="mo">${so}${m.ngay_xem ? `, xem ngày ${fmt.ngay(m.ngay_xem)}` : ''}</p>` : ''}
      ${m.nghi.length ? html`<p class="nhac vang">Lời mẫu có đoạn trông như ra lệnh cho AI. Đọc lại trước khi dùng: ${m.nghi[0].doan ?? m.nghi[0]}</p>` : ''}
      ${m.do.cat ? html`<h3>Nhịp cắt</h3>${nhip({ ...m.do, giay: m.giay }, m.khung.map(k => ({ giay: k.giay, src: anhMa(k.ma) })))}` : ''}
      ${m.chang.length ? html`<h3>Cách họ dẫn dắt</h3><ol class="md-chang">${m.chang.map(c => html`<li class="v-${c.chang}"><b>${c.ten_chang}</b><span>${c.loi}</span></li>`)}</ol><p class="mo">Phần mềm tự đoán chặng theo chữ, có thể nhầm.</p>` : ''}
      ${m.hoc.length ? html`<h3>Điểm học được</h3><ul>${m.hoc.map(h => html`<li>${h}</li>`)}</ul>` : ''}${m.khong_chep.length ? html`<h3>Không được chép</h3><ul>${m.khong_chep.map(h => html`<li>${h}</li>`)}</ul>` : ''}
      ${m.duoc_sua ? html`<div class="md-nuts"><button type="button" class="nut" data-sua>${icon('sua')}Sửa mẫu</button><button type="button" class="nut" data-bo>${icon('xoa')}Bỏ khỏi kho</button></div>` : ''}</div>` });
    on(d, 'click', '[data-sua]', () => { d.dong(); Md.suaMau(m); });
    on(d, 'click', '[data-bo]', async b => { if (await App.hoi('Bỏ mẫu này khỏi kho?', { nut: 'Bỏ', nguy: true, giaiThich: 'Video đã làm theo mẫu này vẫn giữ nguyên.' })) App.lam(b, async () => { await api.post('/api/media/mau/bo', { id }); d.dong(); App.lamMoi(); }, 'Đã bỏ mẫu'); });
  };
})();
