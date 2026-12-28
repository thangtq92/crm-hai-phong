'use strict';
/* Thêm video đi bốn bước: Mẫu, Đề bài, Cách làm, Kịch bản. Xong bước nào lưu nháp bước đó, đóng giữa chừng vẫn còn */
(() => {
  const BUOC = ['Mẫu', 'Đề bài', 'Cách làm', 'Kịch bản'], ten1 = s => s ? s[0].toUpperCase() + s.slice(1) : s;
  const oMau = (m = {}) => html`${o('Link video', html`<input type="url" name="link" inputmode="url" autocomplete="off" value="${m.link || ''}" placeholder="Dán link TikTok, Facebook, YouTube">`, { ca: true })}
    ${o('Lời hoặc kịch bản của video đó', html`<textarea name="loi" rows="5" maxlength="30000" placeholder="Dán lời nói trong video, mỗi câu một dòng">${m.loi || ''}</textarea>`, { ca: true, goi: 'Có lời thì phần mềm mới tách được cách họ mở đầu và kêu gọi' })}
    ${o('Của ai', chon('cua', Object.entries(Md.D.cua), m.cua || 'doi_thu'))}${o('Tên đối thủ hoặc trang', html`<input name="doi_thu" maxlength="120" value="${m.doi_thu || ''}">`)}`;
  const luuMau = async (f, cu) => (await api.post('/api/media/mau', { ...cu && { id: cu.id, v: cu.v, dang: cu.dang, nganh: cu.nganh }, loai: f.link ? 'link' : 'kich_ban', ...f })).id;

  Md.suaMau = async (cu = null) => {
    await Md.nap();
    App.modal({ tieuDe: cu ? 'Sửa mẫu' : 'Thêm mẫu', nut: 'Lưu', than: html`<div class="luoi">${o('Tên mẫu', html`<input name="ten" maxlength="200" value="${cu?.ten || ''}" placeholder="Bỏ trống thì tự đặt">`, { ca: true })}${oMau(cu || {})}
      ${o('Điểm học được', html`<textarea name="hoc" rows="3" placeholder="Mỗi dòng một ý">${(cu?.hoc || []).join('\n')}</textarea>`, { ca: true })}${o('Điều không được chép', html`<textarea name="khong_chep" rows="2" placeholder="Mỗi dòng một ý">${(cu?.khong_chep || []).join('\n')}</textarea>`, { ca: true })}</div>`,
      luu: async f => { if (!f.link && !f.loi.trim()) throw new Error('Dán link video hoặc lời kịch bản'); await luuMau(f, cu); App.toast('Đã lưu mẫu'); App.lamMoi(); } });
  };

  Md.them = async (bai = null, buoc = 0) => {
    const D = await Md.nap(), kho = (await api.get('/api/media/mau', { moi: 12 })).ds;
    let b = bai, i = buoc, mau = bai?.mau?.map(m => m.id) || [], gy = null;
    const m = App.modal({ tieuDe: 'Thêm video', rong: 'rong md-hop', than: html`<ol class="md-buoc"></ol><div data-b></div><div class="md-nut-buoc"><button type="button" class="nut" data-lui>Quay lại</button><span class="mo" data-ghi></span><button type="button" class="nut chinh" data-toi>Tiếp</button></div>` });
    const host = $('[data-b]', m), nut = $('[data-toi]', m), ghi = t => { $('[data-ghi]', m).textContent = t; };
    m.addEventListener('close', () => App.lamMoi());

    const ve0 = () => ve(host, html`<p class="mo">Dán một video hay kịch bản muốn học theo. Không có thì bỏ qua.</p><div class="luoi">${oMau()}</div>${kho.length ? html`<h3>Hoặc chọn mẫu đã có</h3><div class="md-chon-mau">${kho.map(k => html`<label><input type="checkbox" data-mau-co value="${k.id}" ${mau.includes(k.id) ? 'checked' : ''}><span><b>${k.ten}</b><small>${D.cua[k.cua]}</small></span></label>`)}</div>` : ''}`);
    const ve1 = () => ve(host, html`<div class="luoi">
      ${o('Sản phẩm hoặc gói', html`<input name="san_pham" maxlength="200" value="${b?.san_pham || ''}">`, { bat: true })}${o('Mục tiêu', chon('muc_tieu', D.muc_tieu, b?.muc_tieu || 'tin_nhan'), { bat: true })}
      ${o('Khách là ai', html`<input name="khach" maxlength="500" value="${b?.khach || ''}" placeholder="Ví dụ: mẹ bỉm 25 đến 35 tuổi, xem lúc tối">`, { bat: true, ca: true })}
      ${o('Một nỗi đau', html`<input name="noi_dau" maxlength="500" value="${b?.noi_dau || ''}" placeholder="Một câu khách hay than, giữ nguyên lời họ">`, { bat: true, ca: true })}
      ${o('Một thông điệp', html`<input name="thong_diep" maxlength="500" value="${b?.thong_diep || ''}" placeholder="Xem xong khách phải nhớ điều gì">`, { bat: true, ca: true })}
      ${o('Bằng chứng', html`<input name="bang_chung" maxlength="1000" value="${b?.bang_chung || ''}" placeholder="Hình thật, giấy tờ, lời khách đã cho phép dùng">`, { ca: true, goi: 'Chỉ ghi điều có thật và có nguồn' })}
      ${o('Kênh đăng', chon('kenh', Object.entries(D.kenh).map(([k, v]) => [k, v.ten]), b?.kenh || 'tiktok'), { bat: true })}${o('Thời lượng (giây)', html`<input name="giay" inputmode="numeric" value="${b?.giay || 30}">`, { bat: true })}
      ${o('Hạn đăng', oNgay('han', b?.han || congNgay(homNay(), 10), { min: homNay() }), { goi: 'Kế hoạch tính lùi từ ngày này' })}${o('Được chi tối đa (đồng)', html`<input name="tran_chi" inputmode="numeric" value="${b?.tran_chi ?? ''}" placeholder="0 là không tốn đồng nào">`)}
      ${o('Ngành', chon('nganh', D.nganh, b?.nganh || D.nganh_rieng, { rong: 'Theo dự án' }))}${o('Người giữ', nvChon('giu_id', b?.giu_id || App.me.id))}</div>
      <fieldset class="md-lieu"><legend>Đang có sẵn gì</legend>${D.nguyen_lieu.map(([k, t]) => html`<label><input type="checkbox" data-lieu value="${k}" ${(b?.nguyen_lieu || []).includes(k) ? 'checked' : ''}><span>${t}</span></label>`)}</fieldset>`);
    const ve2 = async () => {
      gy = await api.get('/api/media/bai/goi_y', { id: b.id });
      const dang = gy.ds.findIndex(g => g.dang === b.dang && g.skill_dung === b.skill);
      ve(host, html`${gy.thieu.length ? html`<p class="nhac vang">${gy.thieu.join('. ')}</p>` : ''}<div class="md-goi-y">${gy.ds.map((g, n) => html`<label class="md-gy"><input type="radio" name="gy" value="${n}" ${n === Math.max(0, dang) ? 'checked' : ''}><span class="md-gy-dau"><b>${g.ten_dang}</b><em class="so">${g.diem}<small>/100</small></em></span>
        <span class="md-gy-skill">${icon('may')}Dựng: ${D.skill[g.skill_dung]?.ten}${D.skill[g.skill_dung]?.ton_tien ? html`<em class="md-tag vang">Tốn tiền, phải duyệt chi</em>` : html`<em class="md-tag la">Không tốn thêm tiền</em>`}${g.skill !== g.skill_dung ? html`<small class="mo">Viết kịch bản: ${g.ten_skill}</small>` : ''}</span>
        <ul>${g.ly_do.slice(0, 3).map(l => html`<li>${ten1(l)}</li>`)}</ul>${g.thieu.length ? html`<small class="md-thieu">Còn thiếu: ${g.thieu.join(', ')}</small>` : ''}</label>`)}</div>`);
    };
    const mo = async () => {
      ve($('.md-buoc', m), html`${BUOC.map((t, n) => html`<li class="${n < i ? 'xong' : n === i ? 'dang' : ''}" ${n === i ? html`aria-current="step"` : ''}><i>${n + 1}</i>${t}</li>`)}`);
      $('[data-lui]', m).hidden = i === 0; nut.textContent = ['Tiếp: ra đề bài', 'Tiếp: gợi ý cách làm', 'Dựng khung kịch bản'][i]; ghi(b ? 'Đã lưu nháp' : '');
      if (i === 2) await ve2(); else [ve0, ve1][i](); $('.than', m).scrollTop = 0;
    };
    const tiep = [
      async () => {
        const f = App.form(host), co = $$('[data-mau-co]:checked', host).map(x => +x.value);
        if (f.link || f.loi.trim()) { co.push(await luuMau(f)); kho.splice(0, kho.length, ...(await api.get('/api/media/mau', { moi: 12 })).ds); }
        mau = co;
      },
      async () => {
        const f = App.form(host), id = (await api.post('/api/media/bai', { ...f, id: b?.id, v: b?.v, nguyen_lieu: $$('[data-lieu]:checked', host).map(x => x.value), mau })).id, r = await api.get('/api/media/bai', { id });
        b = r.bai; const thieu = r.bai.thieu; if (thieu.length) throw new Error(`Đã lưu nháp. Còn thiếu ${thieu.join(', ')}`);
      },
      async () => {
        const g = gy.ds[+$('[name=gy]:checked', host)?.value]; if (!g) throw new Error('Chọn một cách làm');
        await api.post('/api/media/bai', { id: b.id, v: b.v, dang: g.dang, skill: g.skill_dung, kho: g.kho });
        const r = await api.get('/api/media/bai', { id: b.id }); if (!r.kb.length) await api.post('/api/media/kb/tao', { id: b.id, kieu: 'khung' });
        m.dong(); Md.xem(b.id, 'kb');
      },
    ];
    on(m, 'click', '[data-toi]', x => App.lam(x, async () => { await tiep[i](); if (i < 2) { i++; await mo(); } }));
    on(m, 'click', '[data-lui]', x => App.lam(x, async () => { i--; await mo(); }));
    await mo();
  };
})();
