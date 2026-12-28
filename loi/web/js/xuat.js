'use strict';
/* Hộp Xuất ra Excel: chọn cột, xếp thứ tự, nhớ cho lần sau, đặt mặc định cho cả dự án. Máy chủ: crm/api_xuat.py
   App.xuatDon(bộ lọc của màn Đơn hàng, số đơn)                  máy chủ tự lấy đơn theo bộ lọc
   App.xuatGiao(các mã đơn)                                       danh sách giao hàng
   App.xuatBang({ ma, ky, cot: [{ ten, v, csv }], ds })          bảng báo cáo đang xem */
(() => {
  /* Cột đã nhớ ghép với danh sách cột hiện có: cột mới thêm sau này theo mặc định của chính nó, cột không còn thì bỏ */
  const ghep = (cot, nho1) => {
    const co = new Map(cot.map(c => [c.k, c])); if (!nho1) return cot.filter(c => c.san).map(c => c.k);
    const chon = nho1.chon.filter(k => co.has(k)), biet = new Set([...nho1.chon, ...nho1.bo]);
    return [...chon, ...cot.filter(c => c.san && !biet.has(c.k)).map(c => c.k)];
  };
  const luuTep = async (r, ten) => {
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).loi || 'Chưa xuất được tệp');
    const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = ten + '.xlsx'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    App.toast(`Đã tải ${ten}.xlsx`);
  };
  const tenTep = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-');
  const goi = (duong, them) => fetch(GOC + duong, them).catch(() => { throw new Error('Mất kết nối với máy chủ CRM'); });

  /* bang: tên bảng để nhớ cột. cot: [{ k, ten, nhom, san }]. phu: một dòng nói tệp gồm gì. tai(các khóa cột theo thứ tự) tải tệp về */
  function hop({ bang, cot, nho: nho1, phu, tai }) {
    let chon = ghep(cot, nho1.rieng || nho1.chung);
    const ten = new Map(cot.map(c => [c.k, c.ten])), nhom = [...new Set(cot.map(c => c.nhom))], goc = JSON.stringify(chon);
    const h = App.modal({
      tieuDe: 'Xuất ra Excel', rong: 'rong', nut: 'Tải tệp .xlsx',
      than: html`<p class="mo xuat-phu">${phu}</p><div class="xuat-nhanh"><b data-dem></b><button type="button" class="nut be phu" data-het>Chọn hết</button><button type="button" class="nut be phu" data-ve>Về mặc định</button></div>
        ${nhom.map(n => html`<fieldset class="xuat-nhom">${n ? html`<legend>${n}</legend>` : ''}<div class="cac-chon">${cot.filter(c => c.nhom === n).map(c => html`<label class="the-chon"><input type="checkbox" data-cot value="${c.k}">${c.ten}</label>`)}</div></fieldset>`)}
        <fieldset class="xuat-nhom"><legend>Thứ tự cột trong tệp</legend><ol class="xuat-thu-tu" data-thu-tu></ol></fieldset>
        ${nho1.dat_chung ? html`<label class="cong-tac xuat-chung"><span>Đặt làm cột mặc định cho cả dự án</span><input type="checkbox" role="switch" data-chung></label>` : ''}`,
      luu: async () => {
        if (!chon.length) throw new Error('Chọn ít nhất một cột');
        const chung = !!$('[data-chung]', h)?.checked;
        await tai(chon);
        /* Tệp đã về tay rồi mới nhớ cột; nhớ không được thì chỉ báo, không coi là xuất hỏng */
        if (chung || JSON.stringify(chon) !== goc) await api.post('/api/xuat/cot', { bang, chon, bo: cot.map(c => c.k).filter(k => !chon.includes(k)), chung }).catch(e => App.toast(`Đã tải tệp nhưng chưa nhớ được cột: ${e.message}`, 'loi'));
      },
    });
    const veLai = () => {
      for (const i of $$('[data-cot]', h)) i.checked = chon.includes(i.value);
      $('[data-dem]', h).textContent = `${chon.length}/${cot.length} cột`;
      ve($('[data-thu-tu]', h), chon.length ? html`${chon.map((k, i) => html`<li draggable="true" data-k="${k}"><button type="button" data-doi="-1" ${i ? '' : 'disabled'} aria-label="Đưa ${ten.get(k)} lên trước" title="Lên trước">‹</button><span>${ten.get(k)}</span><button type="button" data-doi="1" ${i < chon.length - 1 ? '' : 'disabled'} aria-label="Đưa ${ten.get(k)} ra sau" title="Ra sau">›</button></li>`)}` : html`<li class="mo">Chưa chọn cột nào</li>`);
    };
    on(h, 'change', '[data-cot]', i => { chon = i.checked ? [...chon, i.value] : chon.filter(k => k !== i.value); veLai(); });
    on(h, 'click', '[data-het]', () => { chon = [...chon, ...cot.map(c => c.k).filter(k => !chon.includes(k))]; veLai(); });
    on(h, 'click', '[data-ve]', () => { chon = ghep(cot, nho1.chung); veLai(); });
    on(h, 'click', '[data-doi]', b => {
      const k = b.closest('li').dataset.k, i = chon.indexOf(k), n = +b.dataset.doi; [chon[i], chon[i + n]] = [chon[i + n], chon[i]]; veLai();
      const li = $$('[data-thu-tu] li', h)[i + n]; ($(`[data-doi="${n}"]:not(:disabled)`, li) || $('button:not(:disabled)', li))?.focus();
    });
    let keo = null;
    on(h, 'dragstart', '[data-k]', li => { keo = li.dataset.k; });
    on(h, 'dragover', '[data-k]', (li, e) => { if (keo) e.preventDefault(); });
    on(h, 'drop', '[data-k]', (li, e) => { e.preventDefault(); const den = li.dataset.k; if (!keo || keo === den) return; const toi = chon.indexOf(den); chon = chon.filter(k => k !== keo); chon.splice(toi, 0, keo); keo = null; veLai(); });
    veLai();
  }

  App.xuatDon = async (loc, tong) => {
    try {
      const d = await api.get('/api/xuat/cot', { bang: 'don' });
      hop({
        bang: 'don', cot: d.cot, nho: d,
        phu: `${fmt.so(tong)} đơn đang lọc trên màn, đúng thứ tự đang xếp.${tong > d.toi_da ? ` Mỗi tệp tối đa ${fmt.so(d.toi_da)} đơn, hãy chọn khoảng ngày ngắn hơn.` : ''}${App.co('khach_xuat') ? ' Tệp có thể chứa số điện thoại khách, hãy giữ kín.' : ''}`,
        tai: async chon => luuTep(await goi('/api/don/xuat_bang?' + new URLSearchParams({ ...loc, cot: chon.join(',') })), `don-hang-${App.meta.du_an.ma}-${homNay()}`),
      });
    } catch (e) { App.toast(e.message, 'loi'); }
  };

  /* Danh sách giao hàng của các đơn đang tích, mẫu cột cố định */
  App.xuatGiao = async ids => {
    try { await luuTep(await goi('/api/don/xuat?ids=' + ids.join(',')), `giao-hang-${homNay()}`); } catch (e) { App.toast(e.message, 'loi'); }
  };

  App.xuatBang = async ({ ma, ky, cot, ds }) => {
    if (!ds.length) return App.toast('Chưa có số để xuất', 'loi');
    try {
      const d = await api.get('/api/xuat/cot', { bang: ma }), lay = new Map();
      /* Hai cột trùng tên (hai chiến dịch cùng tên) thì đánh số, không để cột sau đè mất cột trước */
      for (const c of cot) { const goc = c.ten || 'Mục'; let ten = goc; for (let i = 2; lay.has(ten); i++) ten = `${goc} (${i})`; lay.set(ten, c.csv || c.v); }
      const o = v => typeof v === 'number' || v == null ? v : String(v);
      hop({
        bang: ma, cot: [...lay.keys()].map(k => ({ k, ten: k, nhom: '', san: 1 })), nho: d, phu: `${fmt.so(ds.length)} dòng của bảng đang xem.`,
        tai: async chon => luuTep(await goi('/api/xuat/bang', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ten: ma, cot: chon, dong: ds.map(r => chon.map(k => o(lay.get(k)(r)))) }) }), tenTep(`${ma}-${ky}`)),
      });
    } catch (e) { App.toast(e.message, 'loi'); }
  };
})();
