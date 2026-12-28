'use strict';
/* Thẻ Ai lo mảng nào của màn Phối hợp: mỗi mảng việc có ai hai bên tham gia, đang chờ bên nào, chỗ nào chưa rõ ai. Suy từ hạng mục đang mở (dv_phoi_mang.py) */
const PhoiMang = (() => {
  const VUA = 4; // số người hiện sẵn mỗi bên trong một ô, còn lại gom vào nút
  const ten = n => n.k[0] === 'u' ? App.tenNV(+n.k.slice(2)) : n.ten;
  const nguoi = (n, m) => html`<button type="button" class="pm-nguoi" data-ai="${n.k}" data-cua="${m.ten}" title="${ten(n)}: có phần trong ${n.so} việc, đang giữ ${n.giu}">${n.k[0] === 'u' ? ddNV(+n.k.slice(2)) : chuDau(n.ten, 'be')}<span>${ten(n)}</span><b class="so ${n.giu ? 'co' : ''}">${n.giu}</b></button>`;
  const o1 = (ds, m, het) => ds.length ? html`<div class="pm-ds">${(het ? ds : ds.slice(0, VUA)).map(n => nguoi(n, m))}${!het && ds.length > VUA ? html`<button type="button" class="pm-them" data-them="${m.ten}">và ${ds.length - VUA} người</button>` : ''}</div>` : html`<span class="ph-trong">Chưa có ai</span>`;
  const cho = m => html`<span class="pm-thanh" role="img" aria-label="Phía mình ${m.hp}, khách ${m.khach}"><i class="hp" style="flex:${m.hp}"></i><i class="khach" style="flex:${m.khach}"></i></span><small>mình ${m.hp}, khách ${m.khach}</small>`;
  const canh = m => html`${m.qua ? html`<b class="qua-han">${m.qua} quá hạn</b>` : ''}${m.trong ? html`<b class="ph-trong">${m.trong} chưa rõ ai</b>` : ''}${m.thieu.map(k => html`<small class="mo" title="Theo màn Nguồn lực">${k.tt === 'mot' ? 'Một người làm được' : 'Chưa ai làm được'}: ${k.ten}</small>`)}`;
  const ve1 = async noi => {
    const d = await App.nap(noi, () => api.get('/api/dv/phoi/mang')), mo = new Set();
    if (!d.ds.length) return void ve(noi, trong('Chưa có việc nào đang mở', 'Có hạng mục ghi loại và người làm thì bảng này tự hiện, không phải nhập riêng.', App.duocVao('ke-hoach') ? html`<a class="nut" href="#ke-hoach">Sang Kế hoạch</a>` : ''));
    const bang = ds => html`<table class="pm-bang"><thead><tr><th>Mảng việc</th><th>Phía Hải Phong</th><th>Phía ${Dv.khach()}</th><th>Đang chờ</th><th>Cần để ý</th></tr></thead><tbody>${ds.map(m => { const het = mo.has(m.ten); return html`<tr>
      <td class="dau-the"><button type="button" class="dv-ten" data-mang="${m.ten}">${m.ten || 'Chưa ghi loại'}</button><small class="mo so">${m.so} việc đang mở</small>${m.thue.length ? html`<small class="mo">Thuê ngoài: ${m.thue.join(', ')}</small>` : ''}</td>
      <td class="ca-dong" data-nhan="Phía Hải Phong">${o1(m.minh, m, het)}</td><td class="ca-dong" data-nhan="Phía ${Dv.khach()}">${m.doi.length || m.khach ? o1(m.doi, m, het) : html`<span class="mo">Không tham gia</span>`}</td>
      <td class="pm-cho" data-nhan="Đang chờ">${cho(m)}</td><td class="pm-canh ${m.qua || m.trong || m.thieu.length ? '' : 'bo-dd'}" data-nhan="Cần để ý">${m.qua || m.trong || m.thieu.length ? canh(m) : html`<span class="mo">Ổn</span>`}</td></tr>`; })}</tbody></table>`;
    ve(noi, html`<p class="mo pm-giai">Số cạnh tên là việc đang nằm ở người đó. Bấm tên người hoặc tên mảng để xem từng việc.</p><div class="bang the" data-bang></div>${d.rong.length ? html`<p class="mo ph-ghi">Chưa có việc nào: ${d.rong.join(', ')}.</p>` : ''}`);
    const lai = App.chiaTrang($('[data-bang]', noi), d.ds, bang);
    on(noi, 'click', '[data-them]', b => { mo.add(b.dataset.them); lai(d.ds); });
    on(noi, 'click', '[data-mang]', b => b.dataset.mang ? App.diToi('phoi-hop', { nhom: b.dataset.mang }) : App.diToi('ke-hoach', { tt: 'mo' }));
    on(noi, 'click', '[data-ai]', b => { const [k, m] = [b.dataset.ai, b.dataset.cua]; if (k[0] === 'n') return App.diToi('phoi-hop', { ...(m ? { nhom: m } : {}), q: k.slice(2) }); App.diToi('phoi-hop', { ai: k, ...(m ? { nhom: m } : {}) }); });
  };
  return { ve: ve1 };
})();
