'use strict';
/* Rà mục tiêu hằng tuần: phiếu ba câu của người đứng tên, và bảng Theo tuần để họp đầu tuần (đỏ, chưa rà đứng trước). Dữ liệu: mt_ra.py */
(() => {
  const U = '/tt/api/muc-tieu';
  MT.ra = async () => {
    let D; try { D = await api.get(U + '/ra'); } catch (e) { return App.toast(e.message, 'loi'); }
    const ds = D.ds.filter(m => m.chinh).sort((a, b) => !!a.nay - !!b.nay); if (!ds.length) return App.toast('Quý này bạn chưa chịu trách nhiệm mục tiêu nào');
    const mot = m => html`<fieldset class="mt-ra-o" data-id="${m.id}" data-ten="${m.ten}"><legend>${m.ten}${m.nay ? html` <em>đã rà</em>` : ''}</legend>
      <div class="mt-ra-tin" role="radiogroup" aria-label="Mức tự tin">${[3, 2, 1].map(t => html`<label class="${MT.TIN[t][2]}"><input type="radio" name="tin${m.id}" value="${t}" ${m.nay?.tin === t ? 'checked' : ''}><i></i><span><b>${MT.TIN[t][0]}</b><small>${MT.TIN[t][1]}</small></span></label>`)}</div>
      ${m.truoc && !m.nay ? html`<p class="nho-chu mo">Tuần trước bạn định: ${m.truoc.toi}</p>` : ''}
      <div data-vuong ${m.nay && m.nay.tin < 3 ? '' : 'hidden'}>${o('Đang vướng gì, cần ai giúp', html`<textarea name="vuong${m.id}" rows="2" maxlength="500">${m.nay?.vuong || ''}</textarea>`)}</div>${o('Tuần tới làm gì', html`<textarea name="toi${m.id}" rows="2" maxlength="500" placeholder="Một, hai việc quan trọng nhất">${m.nay?.toi || ''}</textarea>`)}</fieldset>`;
    const d = App.modal({ tieuDe: `Rà mục tiêu tuần ${fmt.ngayNgan(D.tuan)}`, nut: 'Gửi phiếu rà', than: html`${ds.map(mot)}<p class="nho-chu mo">Báo đỏ là để được giúp sớm. Quản lý trực tiếp thấy ngay khi có mục tiêu đỏ.</p>`,
      luu: async () => {
        const gui = $$('.mt-ra-o', d).map(h => ({ h, id: +h.dataset.id, tin: +($('[type=radio]:checked', h)?.value || 0), vuong: $('[name^=vuong]', h).value.trim(), toi: $('[name^=toi]', h).value.trim() })).filter(i => i.tin || i.toi || i.vuong);
        if (!gui.length) throw new Error('Chọn mức tự tin cho ít nhất một mục tiêu');
        for (const { h, tin, vuong, toi } of gui) { const ten = h.dataset.ten; if (!tin) throw new Error(`Chọn mức tự tin cho "${ten}"`); if (tin < 3 && vuong.length < 3) throw new Error(`"${ten}": ghi đang vướng gì`); if (toi.length < 3) throw new Error(`"${ten}": ghi tuần tới làm gì`); }
        const r = await api.post(U + '/ra', { ds: gui.map(({ id, tin, vuong, toi }) => ({ id, tin, vuong: tin === 3 ? '' : vuong, toi })) }); App.toast(r.con ? `Đã gửi, còn ${r.con} mục tiêu chưa rà` : 'Đã rà xong tuần này'); App.lamMoi();
      } });
    on(d, 'change', '[type=radio]', i => { $('[data-vuong]', i.closest('.mt-ra-o')).hidden = i.value === '3'; });
  };
  const xep = (m, p) => p?.tin === 1 ? 0 : m.muc === 'nguy' ? 1 : m.chua_ra ? 2 : p?.tin === 2 || m.muc === 'cham' ? 3 : 5;
  MT.veTuan = async (h, D, loc) => {
    ve(h, html`<div class="khoi"><p class="mo">Đang lấy phiếu rà…</p></div>`); let T; try { T = await api.get(U + '/theo-sat', { quy: D.quy }); } catch (e) { return ve(h, html`<div class="khoi"><p>${e.message}</p></div>`); }
    if (!h.isConnected) return; const theo = new Map(T.ds.map(i => [i.id, i])), ds = D.ds.filter(m => m.quy === D.quy && (!loc || loc(m))).map(m => ({ m, ...(theo.get(m.id) || { bao: {} }) })).sort((a, b) => xep(a.m, a.phieu) - xep(b.m, b.phieu)), chuaRa = ds.filter(i => i.m.chua_ra);
    ve(h, html`<section class="khoi mt-tuan"><header><div><h2>Tuần ${fmt.ngayNgan(T.tuan)}</h2><p class="mo">${chuaRa.length ? `${T.qua ? 'Quá hạn, chưa rà' : `Hạn ${T.han}, chưa rà`}: ${[...new Set(chuaRa.map(i => i.m.ai?.ten))].slice(0, 5).join(', ')}` : `Đã rà ${ds.filter(i => i.phieu?.tuan === T.tuan).length} trên ${ds.length} mục tiêu, hạn ${T.han}`}</p></div>${D.ds.some(m => m.ai?.id === App.me.id && m.quy === D.nay) ? html`<button type="button" class="nut chinh" data-ra>${icon('xong')}Rà của tôi</button>` : ''}</header>
      <ul>${ds.map(({ m, phieu: p, bao }) => { const k = m.kq.find(i => !i.giu && !i.an && bao[i.id]) || m.kq.find(i => !i.giu) || m.kq[0], b = bao[k?.id]; return html`<li class="mt-t ${p && p.tuan === T.tuan ? MT.TIN[p.tin][2] : ''}"><button type="button" data-chon="${m.id}"><span>${MT.nhanCap(m)}${MT.chamTin(m.ra)}</span><b>${m.ten}</b><small>${MT.mat(m.ai)}${m.ai?.ten || ''}</small></button>
        <div class="mt-t-so">${MT.thanh(m.p, m.muc, k?.nhip ?? D.nhip)}<p><strong class="so">${m.p == null ? '–' : m.p + '%'}</strong>${MT.nhan(m.muc)}</p>${b?.can && k.nay != null ? html`<small>Mỗi ngày cần ${MT.so(b.can, k.dv)}${b.moi != null ? `, đang ${MT.so(b.moi, k.dv)}` : ''}</small>` : ''}${b?.du_p != null ? html`<small>Ước tính cuối kỳ ${b.du_p}% đích</small>` : ''}</div>
        <div class="mt-t-loi">${!p ? html`<p class="mo">${m.chua_ra ? 'Chưa rà tuần này' : 'Chưa có phiếu rà'}</p>` : html`${p.tuan < T.tuan ? html`<small class="mo">Phiếu tuần trước</small>` : ''}${p.an ? html`<p class="mo">Lời ghi chỉ người của dự án thấy</p>` : html`${p.vuong ? html`<p><b>Vướng:</b> ${p.vuong}</p>` : ''}<p><b>Tuần tới:</b> ${p.toi}</p>`}`}</div></li>`; })}</ul>${ds.length ? '' : html`<p class="mo">Không có mục tiêu nào khớp ô đang chọn.</p>`}</section>`);
    on($('.mt-tuan', h), 'click', '[data-ra]', () => MT.ra());
  };
})();
