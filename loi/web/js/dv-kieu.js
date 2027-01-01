'use strict';
/* Hai kiểu xem của Kế hoạch: Thẻ (DvXem.the) và Cây việc (DvXem.cay). Kiểu Theo người ở dv-nguoi.js. Máy chủ: /api/dv/the, /api/dv/cay.
   DvXem.loc[kiểu](L) trả phần tham số riêng của kiểu đó, dv-ke-hoach.js ghép vào bộ lọc chung. Bấm một việc do Dv.gan lo. */
DvXem.loc = {};
/* Hàng tab dài hơn màn: đưa tab vừa bấm vào giữa */
DvXem.giuaTab = b => { const t = b.closest('.tab'); if (t && t.scrollWidth > t.clientWidth) t.scrollTo({ left: b.offsetLeft - t.offsetLeft - (t.clientWidth - b.offsetWidth) / 2, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
(() => {
  const thanh = (x, n) => html`<span class="kk-thanh" aria-hidden="true"><i style="width:${n ? Math.round(x / n * 100) : 0}%"></i></span>`;
  const nguoi = h => html`<span class="kv-ai ${h.lam_id || h.lam_ngoai || Dv.khachLam(h) ? '' : 'dv-chua'}" title="${DvCung.meo(h)}">${h.lam_id ? ddNV(h.lam_id) : html`<i class="o-icon xam">${icon(Dv.khachLam(h) ? 'khach' : h.ai ? 'nao' : 'nguoi')}</i>`}<span>${Dv.khachLam(h) ? h.lam_ngoai || `Phía ${Dv.khach()}` : DvCung.chu({ ...h, cung: [] })}</span>${h.cung.length ? html`<b class="cl-them so">+${h.cung.length}</b>` : ''}</span>`;
  const trongLoc = loc => { const co = Object.values(loc).some(Boolean); return trong(co ? 'Không có hạng mục nào khớp' : App.co('xem_het') ? 'Chưa có hạng mục nào' : 'Bạn chưa được giao hạng mục nào', co ? 'Đổi hoặc bỏ bớt bộ lọc.' : '', co ? html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` : ''); };

  /* ---------- Thẻ ---------- */
  const NUT_CHINH = ['duyet', 'khach_duyet', 'gui', 'giao'];
  const motThe = h => {
    const nut = NUT_CHINH.find(v => h.nut.includes(v)), [ten, xong, tong] = h.con ? ['Việc con', h.con_xong, h.con] : h.muc ? ['Việc cần làm', h.muc_xong, h.muc] : [];
    return html`<article class="tm-the kv-the" data-dv-mo="${h.id}"><header>${Dv.nhan(h)}${h.uu ? html`<em class="dv-uu u${h.uu}">${Dv.UU[h.uu]}</em>` : ''}</header>
      <button type="button" class="dv-ten">${h.ten}</button><span class="dv-dau">${Dv.dau(h, true)}</span>${h.gd || h.nhom ? html`<small class="mo cat">${[h.gd, h.nhom].filter(Boolean).join(', ')}</small>` : ''}
      ${tong ? html`<div class="kv-con"><small class="so">${ten} ${xong}/${tong} xong</small>${thanh(xong, tong)}</div>` : ''}
      <footer>${nguoi(h)}<span class="kv-han">${h.khach_tre ? html`<span class="dv-tra">${Dv.khachGiu(h)}</span>` : Dv.han(h)}</span></footer>${nut ? html`<div class="kv-nut">${Dv.nutViec(h, [nut])}</div>` : ''}</article>`;
  };
  DvXem.loc.the = ({ trang, moi }) => ({ trang, moi_trang: moi });
  DvXem.the = (el, d, { loc }) => {
    DvXem.dat(d.ds);
    ve(el, d.ds.length ? html`<div class="kv-pt">${phanTrang(d)}</div><div class="kv-luoi">${d.ds.map(motThe)}</div>` : trongLoc(loc));
  };

  /* ---------- Cây việc: nhánh gốc là danh mục hoặc giai đoạn, dưới là việc và việc con tới 5 tầng. Mở gập chỉ ẩn hiện, không vẽ lại ---------- */
  const THEO = [['nhom', 'Danh mục'], ['gd', 'Giai đoạn']], MO_SAN = 2; /* mở sẵn tới việc con đầu tiên */
  let theo = nho.lay('dv-cay-theo') === 'gd' ? 'gd' : 'nhom', doi;
  try { doi = new Map(JSON.parse(nho.lay('dv-cay') || '[]')); } catch { doi = new Map(); } /* chỉ nhớ nhánh khác lúc đầu: khóa → đang mở */
  const luu = () => nho.dat('dv-cay', JSON.stringify([...doi].slice(-300)));
  const nutGap = (khoa, ten, san) => { const mo = doi.get(khoa) ?? san; return html`<button type="button" class="cv-gap" data-cv="${khoa}" data-san="${+san}" aria-expanded="${String(mo)}" aria-label="Việc con của ${ten}">${icon('xuong')}</button>`; };
  DvXem.loc.cay = () => ({ theo });
  DvXem.cay = (el, d, { loc, tai }) => {
    DvXem.dat(d.ds);
    let i = 0; const ds = d.ds;
    /* ds đã xếp theo thứ tự cây nên đọc một lượt: dòng sau sâu hơn là việc con */
    const cum = (ng, bac) => {
      const ra = [];
      while (i < ds.length && ds[i].ng === ng && ds[i].bac >= bac) {
        const h = ds[i++], con = i < ds.length && ds[i].ng === ng && ds[i].bac > h.bac ? cum(ng, h.bac + 1) : null, san = h.bac < MO_SAN;
        ra.push(html`<li><div class="cv-dong ${h.nen ? 'cv-nen' : ''}" data-dv-mo="${h.id}">${con ? nutGap(String(h.id), h.ten, san) : html`<i class="cv-cham"></i>`}<div class="cv-ten"><button type="button" class="dv-ten">${h.ten}</button><span class="dv-dau">${Dv.dau(h, true)}</span>${h.nen ? html`<small class="mo">Không khớp bộ lọc, không đếm</small>` : ''}</div>
          ${h.con ? html`<span class="cv-so so" title="Mọi việc nằm dưới việc này">${h.con_xong}/${h.con} xong</span>` : ''}${nguoi(h)}<span class="cv-han">${h.han ? html`<span class="so ${h.tre ? 'qua-han' : ''}" title="${h.tre ? 'Đã trễ hạn' : 'Hạn'}">${fmt.ngay(h.han)}</span>` : html`<span class="mo">Chưa có hạn</span>`}</span>${Dv.nhan(h)}</div>
          ${con ? html`<ul ${doi.get(String(h.id)) ?? san ? '' : 'hidden'}>${con}</ul>` : ''}</li>`);
      }
      return ra;
    };
    const nhanh = d.nhanh.map(n => {
      const dau = i, con = cum(n.id, 1), thieu = n.tong - ds.slice(dau, i).filter(h => !h.nen).length, khoa = `${d.theo}:${n.id}`, ten = n.ten ? (n.cha ? `${n.cha} / ${n.ten}` : n.ten) : d.theo === 'gd' ? 'Chưa xếp giai đoạn' : 'Chưa xếp danh mục';
      return html`<li class="cv-nhanh"><div class="cv-goc" data-cv-goc>${nutGap(khoa, ten, true)}<b>${ten}</b>${thanh(n.xong, n.tong)}<small class="so">${n.xong}/${n.tong} xong${n.tre ? html`, <b class="qua-han">${n.tre} trễ</b>` : ''}</small></div><ul ${doi.get(khoa) ?? true ? '' : 'hidden'}>${con}${thieu > 0 ? html`<li class="mo cv-thieu">Còn ${thieu} việc chưa hiện ở nhánh này</li>` : ''}</ul></li>`;
    });
    ve(el, html`<div class="cv"><div class="cv-dau"><label><span>Chia theo</span>${chon('cv_theo', THEO, d.theo)}</label><span class="mo so">${d.tong} hạng mục</span>${ds.length ? html`<div class="nhom-nut"><button type="button" class="nut" data-cv-het="1">Mở hết</button><button type="button" class="nut" data-cv-het="">Gập hết</button></div>` : ''}</div>
      ${d.thieu ? html`<p class="nhac">${icon('canh')}<span>Còn ${d.thieu} việc chưa hiện vì quá dài. Lọc bớt để xem đủ. Số xong, số trễ vẫn đếm đủ.</span></p>` : ''}${ds.length ? html`<ul class="cv-cay">${nhanh}</ul>` : trongLoc(loc)}</div>`);
    const cv = $('.cv', el);
    const dat = (b, mo) => { b.setAttribute('aria-expanded', String(mo)); b.closest('li').querySelector(':scope > ul').hidden = !mo; if (mo === (b.dataset.san === '1')) doi.delete(b.dataset.cv); else doi.set(b.dataset.cv, mo); };
    on(cv, 'click', '[data-cv], [data-cv-goc]', (x, e) => { e.stopPropagation(); const b = x.matches('[data-cv]') ? x : $('[data-cv]', x); dat(b, b.getAttribute('aria-expanded') !== 'true'); luu(); });
    on(cv, 'click', '[data-cv-het]', n => { $$('[data-cv]', cv).forEach(b => dat(b, !!n.dataset.cvHet)); luu(); });
    on(cv, 'change', '[name=cv_theo]', s => { theo = s.value; nho.dat('dv-cay-theo', theo); return tai(); });
  };
})();
