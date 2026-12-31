'use strict';
/* Không gian 5D của thẻ Cấu trúc mã: chọn dự án, chọn phân cảnh, xoay, phóng, bấm vào vật để xem. Cảnh ở cau-truc-5d-canh.js, bộ vẽ ở cau-truc-5d-ve.js */
const ct5D = async (noi, d0, q, di) => {
  const d = await api.get(CTM + '/khong-gian', q.ma ? { ma: q.ma } : {}), k = C5_CANH[q.canh] ? q.canh : 'pho', C = C5_CANH[k], im = matchMedia('(prefers-reduced-motion: reduce)').matches, dem = [0, 0, 0, 0]; d.cn.forEach(c => dem[c[3]]++);
  ve(noi, html`<div class="ctm-da" role="group" aria-label="Dự án">${d.ds.map(([m, t]) => html`<button type="button" data-c5-ma="${m}" aria-pressed="${m === d.ma}">${t}</button>`)}</div>
    <section class="khoi c5"><div class="c5-dau"><div class="tab" role="group" aria-label="Phân cảnh">${Object.entries(C5_CANH).map(([m, c]) => html`<button type="button" data-c5-canh="${m}" aria-pressed="${m === k}">${c.ten}</button>`)}</div><p class="mo">${C.ta}</p></div>
      <div class="c5-khung ${C.chuToi ? 'c5-sang' : ''}" style="background:${C.nen}"><canvas tabindex="0" role="img" aria-label="${C.ten} của ${d.ten}: ${d.cn.length} chức năng, ${d.nut.length} tệp và bảng. Dùng phím mũi tên để xoay, cộng trừ để phóng."></canvas><div class="c5-nhan" aria-hidden="true"></div>
        <div class="c5-nut"><button type="button" data-c5="gan" aria-label="Lại gần">${icon('them')}</button><button type="button" data-c5="xa" aria-label="Ra xa"><span aria-hidden="true">−</span></button><button type="button" data-c5="xoay" aria-label="Tự xoay" aria-pressed="${!im}">${icon('lap')}</button><button type="button" data-c5="dau" aria-label="Về góc nhìn đầu">${icon('lui')}</button></div>
        <ul class="c5-chu">${C5_MUC.map(([t, m], i) => html`<li><i style="background:${m}"></i>${t}${k === 'sao' ? ` ${dem[i]}` : ''}</li>`)}</ul></div>
      <div class="c5-tin" data-c5-tin aria-live="polite"></div>
      <p class="mo">Năm chiều: ba chiều không gian là chỗ đứng và độ lớn, màu là tình trạng, hạt sáng chạy là lượt gọi thật trong ${d.ngay} ngày. Kéo để xoay, bấm vào một vật để chỉ sáng những gì nối với nó.${App.duocVao('phong-lap-trinh') ? html` <a href="#phong-lap-trinh?the=ban-do">Xem dữ liệu đi giữa các nơi ở Bản đồ 5D</a>` : ''}</p></section>`);
  on(noi, 'click', '[data-c5-ma]', b => di({ xem: '5d', ma: b.dataset.c5Ma, canh: k })); on(noi, 'click', '[data-c5-canh]', b => di({ xem: '5d', ma: d.ma, canh: b.dataset.c5Canh }));
  c5San(noi, {
    lam: chon => C.lam(d, chon),
    nhan: (canh, chon) => {
      const noiBat = chon ? [...(chon.cn != null ? d.cn[chon.cn][6] : c5Lien(d, chon))].sort((a, b) => d.nut[b][5] - d.nut[a][5]).slice(0, 14) : canh.dinh.map((_, i) => i).filter(i => canh.dinh[i]).sort((a, b) => d.nut[b][5] - d.nut[a][5]).slice(0, 10);
      return [...canh.nhan, ...noiBat.filter(i => canh.dinh[i]).map(i => ({ p: canh.dinh[i], chu: ctTen(d.nut[i][0]), cap: chon?.nut === i ? 0 : 2 })), ...(k === 'sao' ? canh.vat.filter(v => chon ? v.cn === chon.cn : d.cn[v.cn][3] === 3 || d.cn[v.cn][5] > 14).map(v => ({ v, chu: d.cn[v.cn][1], cap: chon ? 0 : 2 })) : [])];
    },
    tin: (tin, chon) => { if (!chon) return ve(tin, html`<p class="mo">Chưa chọn gì. ${d.cn.length} chức năng, ${fmt.so(d.nut.length)} tệp và bảng, ${fmt.so(d.tong_day)} mối nối.</p>`);
    if (chon.cn != null) { const c = d.cn[chon.cn]; return ve(tin, html`<p><b>${c[1]}</b> <span class="tt ${['', 'tot', 'chu-y', 'xau'][c[3]]}">${C5_MUC[c[3]][0]}</span><br>${fmt.so(c[4])} lượt gọi, ${c[5]} đường API, chạy qua ${c[6].length} tệp và bảng</p><button type="button" class="nut be" data-ctm-mocn="${d.ma}|${c[0]}">Xem đường đi</button>`); }
    const n = d.nut[chon.nut], cn = d.cn.filter(c => c[6].includes(chon.nut)); ve(tin, html`<p><b>${ctTen(n[0])}</b> <span class="tt ${['', 'tot', 'chu-y', 'xau'][n[4]]}">${C5_MUC[n[4]][0]}</span><br>${C5_LOP[n[1]]}, mảng ${d.mang[n[2]]}${n[3] ? `, ${fmt.so(n[3])} dòng` : ''}, ${fmt.so(n[5])} lượt gọi. ${cn.length ? `Dùng ở: ${cn.slice(0, 6).map(c => c[1]).join(', ')}${cn.length > 6 ? ` và ${cn.length - 6} chức năng khác` : ''}.` : ''}</p><button type="button" class="nut be" data-ctm-tep="${n[0]}">Mở tệp này</button>`); },
  });
};
