'use strict';
/* Khách chờ hàng về: hộp ghi khách cần màu, size đang hết, và danh sách gọi khi hàng về (thẻ Khách chờ của màn Tồn kho) */
(() => {
  const BT = () => App.meta.du_an.bien_the || [], TEN = { mau_sac: 'Màu', size: 'Size' };
  const loaiCua = m => [m.mau_sac, m.size].filter(Boolean).join(', ');
  const bang_ = (a, b) => String(a || '').trim().toLowerCase() === String(b || '').trim().toLowerCase();

  /* khach = {id, name, ...}. mon = {ma, mau_sac, size, so_luong, ghi}: món đã biết sẵn, thiếu mã thì cho chọn */
  App.choHang = async (khach, mon = {}, xong) => {
    await App.taiMeta();
    const sp = App.meta.san_pham, tim = v => sp.find(s => bang_(s.ma, v) || bang_(s.ten, v)), m = { so_luong: 1, ghi: '', ...mon }, sua = !!mon.id;
    let ton = null, luot = 0;
    App.modal({
      tieuDe: sua ? 'Sửa món khách chờ' : 'Ghi khách chờ hàng', rong: 'nho', nut: 'Lưu', huongDan: 'pos-kho.cho',
      than: html`<div class="luoi mot"><p class="ch-khach">${ddKhach(khach)}<span><b>${khach.name}</b>${khach.phone ? html`<small class="so">${fmt.sdt(khach.phone)}</small>` : ''}</span></p>
        ${mon.ma ? html`<p class="ch-mon">${anhSP(m.ma)}<span><b>${tim(m.ma)?.ten || m.ma}</b><small>${loaiCua(m)}</small></span></p>`
          : o('Sản phẩm', html`<input name="sp" list="ch-sp" maxlength="120" autocomplete="off" placeholder="Gõ mã hoặc tên"><datalist id="ch-sp">${sp.map(s => html`<option value="${s.ma}">${s.ten}</option>`)}</datalist>`, { bat: true })}
        <div class="ch-bt" data-bt-cho></div><p class="ch-ton" data-ton-cho role="status" hidden></p>
        ${o('Số lượng', html`<input name="so_luong" type="number" inputmode="numeric" min="1" max="100" value="${m.so_luong}">`, { bat: true })}
        ${o('Ghi chú', html`<input name="ghi" maxlength="300" autocomplete="off" value="${m.ghi}" placeholder="Cần trước ngày nào, lấy màu khác được không">`)}
        <p class="mo">Hàng về, CRM báo người phụ trách và xếp vào danh sách gọi. Ai chờ trước đứng trước.</p><p class="nhac do" data-loi role="alert" hidden></p></div>`,
      mo: dlg => {
        const veBt = () => ve($('[data-bt-cho]', dlg), mon.ma ? '' : BT().filter(k => tim(m.ma)?.[k].length).map(k => o(TEN[k], chon(k, tim(m.ma)[k], m[k], { rong: `Chọn ${TEN[k].toLowerCase()}` }), { bat: true })));
        const veTon = () => {
          const e = $('[data-ton-cho]', dlg), s = tim(m.ma), du = s && BT().every(k => m[k] || !s[k].length);
          const ds = du && ton?.co ? ton.o.filter(b => b.ban != null && (!m.mau_sac || bang_(b.mau, m.mau_sac)) && (!m.size || bang_(b.size, m.size))) : [];
          e.hidden = !ds.length; if (!ds.length) return;
          const con = ds.reduce((a, b) => a + b.ban, 0);
          e.classList.toggle('con', con > 0); e.textContent = con > 0 ? `Đang còn bán được ${fmt.so(con)}, có thể lên đơn luôn` : 'Đang hết hàng';
        };
        const layTon = () => { ton = null; veTon(); const l = ++luot; if (m.ma) api.get('/api/pos/kho/ton', { ma: m.ma }).then(r => { if (l === luot && dlg.open) { ton = r; veTon(); } }).catch(() => { }); };
        on(dlg, 'input', '[name=sp]', i => { const ma = tim(i.value)?.ma || ''; if (ma === (m.ma || '')) return; Object.assign(m, { ma, mau_sac: '', size: '' }); for (const k of BT()) if (tim(ma)?.[k].length === 1) m[k] = tim(ma)[k][0]; veBt(); layTon(); });
        on(dlg, 'change', '[data-bt-cho] select', s => { m[s.name] = s.value; veTon(); });
        dlg.addEventListener('input', () => { $('[data-loi]', dlg).hidden = true; });
        veBt(); layTon();
      },
      luu: async (d, dlg) => {
        try {
          if (!m.ma) throw new Error('Chọn sản phẩm trong danh sách');
          const thieu = BT().find(k => tim(m.ma)?.[k].length && !m[k]);
          if (thieu) throw new Error(`Chọn ${TEN[thieu].toLowerCase()} khách cần`);
          const r = await api.post('/api/cho-hang/luu', { customer_id: khach.id, ma: m.ma, mau_sac: m.mau_sac || '', size: m.size || '', so_luong: d.so_luong, ghi: d.ghi });
          App.toast(r.cu && !sua ? 'Khách đang chờ món này rồi, đã sửa theo số mới' : sua ? 'Đã sửa' : 'Đã ghi khách chờ hàng');
        } catch (e) { const l = $('[data-loi]', dlg); l.textContent = e.message; l.hidden = false; throw e; }
        await (xong || App.lamMoi)();
      },
    });
  };

  /* Khách không chờ nữa: hỏi lại, vì bỏ rồi ghi lại thì phải xếp từ cuối hàng */
  App.boChoHang = async (w, xong) => {
    if (!await App.hoi(`Bỏ ${[w.ten, loaiCua(w)].filter(Boolean).join(', ')} khỏi danh sách chờ?`, { nut: 'Khách không chờ nữa', huy: 'Giữ lại', giaiThich: 'Muốn chờ lại thì khách xếp từ cuối hàng.' })) return;
    try { await api.post('/api/cho-hang/goi', { id: w.id, kq: 'bo' }); App.toast('Đã bỏ khỏi danh sách chờ'); await xong(); } catch (e) { App.toast(e.message, 'loi'); }
  };

  /* Thẻ Khách chờ của màn Tồn kho. bao(d): dòng giờ lấy số và lời nhắc số cũ */
  App.veChoHang = async (el, q, bao) => {
    const S = { tt: q.tt === 'cho' ? 'cho' : 'goi', q: q.q || '', trang: +q.trang || 1 }, het = App.co('xem_het'), ghi = App.co('ghi');
    let d, moi = soDong(), luot = 0;
    ve(el, html`<div class="ch-thanh"><div class="tab" role="group" aria-label="Tình trạng" data-tt-tab></div><input type="search" name="q" value="${S.q}" placeholder="Tìm khách, mã hàng" aria-label="Tìm khách chờ" enterkeyhint="search"></div><div data-bang></div>`);
    const bang = $('[data-bang]', el);
    const veHang = w => w.duoc ? html`<b class="ch-ve">${w.duoc < w.so_luong ? `Có ${fmt.so(w.duoc)} trên ${fmt.so(w.so_luong)}` : `Đủ ${fmt.so(w.so_luong)}`}</b>`
      : w.chan ? html`<span class="mo">${w.chan}</span>` : w.ban == null ? html`<span class="mo">Chưa rõ số tồn</span>` : w.ban > 0 ? html`Còn ${fmt.so(w.ban)}, đã dành cho khách trước` : html`<span class="mo">Đang hết</span>`;
    const dong = w => html`<tr data-id="${w.id}"><td class="dau-the"><button type="button" class="ch-ten" data-ho-so>${ddKhach(w)}<span><b>${w.name}</b><small class="so">${soMang(w.phone)}</small></span></button></td>
      <td data-nhan="Món chờ"><b>${w.ten}</b><small>${[loaiCua(w), `cần ${fmt.so(w.so_luong)}`].filter(Boolean).join(', ')}</small>${w.ghi ? html`<small>${w.ghi}</small>` : ''}</td>
      <td data-nhan="Hàng">${veHang(w)}</td>
      <td data-nhan="Chờ từ" class="so">${fmt.ngay(w.created)}${w.truoc ? html`<small>sau ${fmt.so(w.truoc)} khách</small>` : ''}${w.goi_lan ? html`<small>đã gọi ${fmt.so(w.goi_lan)} lần, gần nhất ${fmt.ngayNgan(w.goi_luc)}</small>` : ''}</td>
      ${het ? html`<td data-nhan="Phụ trách">${w.owner_name ? html`<span class="ten-nguoi">${w.owner_name}</span>` : html`<span class="mo">Chưa giao</span>`}</td>` : ''}
      <td class="ch-nut">${w.duoc ? html`<button class="nut" ${nutBamGoi(w.phone, { ten: w.name, id: w.customer_id })}>${icon('goi')}Gọi</button>${App.lenDon() ? html`<button type="button" class="nut chinh" data-len>Lên đơn</button>` : ''}` : ''}<button type="button" class="nut-icon" data-khac aria-label="Việc khác với ${w.name}" title="Việc khác" aria-haspopup="menu">${icon('ba_cham')}</button></td></tr>`;
    const tai = async () => {
      const l = ++luot, kq = await App.nap(bang, () => api.get('/api/cho-hang', { ...S, moi_trang: moi }));
      if (l !== luot) return;
      d = kq; S.trang = d.trang; bao(d);
      ve($('[data-tt-tab]', el), [['goi', 'Gọi được'], ['cho', 'Chưa có hàng']].map(([k, t]) => html`<button type="button" data-tt="${k}" aria-pressed="${String(k === S.tt)}">${t} <span class="so">${fmt.so(d.dem[k])}</span></button>`));
      ve(bang, d.ds.length ? html`<div class="bang the ch-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Khách</th><th>Món chờ</th><th>Hàng</th><th>Chờ từ</th>${het ? html`<th>Phụ trách</th>` : ''}<th></th></tr></thead><tbody>${d.ds.map(dong)}</tbody></table></div>`
        : html`<div class="bang">${S.q ? trong('Không có khách nào khớp') : S.tt === 'goi' ? trong('Chưa có khách nào cần gọi', d.dem.cho ? 'Hàng về thì khách đang chờ tự chuyển sang đây.' : 'Gặp món đang hết, ghi khách chờ từ hồ sơ khách hoặc lúc lên đơn.') : trong('Không có khách nào đang chờ', 'Ghi khách chờ từ hồ sơ khách hoặc lúc lên đơn gặp món đang hết.')}</div>`);
    };
    const doi = them => { Object.assign(S, { trang: 1 }, them); return tai().then(() => { if (el.isConnected && location.hash.startsWith('#pos-kho')) history.replaceState(null, '', '#pos-kho?' + new URLSearchParams(Object.entries({ tab: 'cho', tt: S.tt === 'cho' ? 'cho' : '', q: S.q, trang: S.trang > 1 ? S.trang : '' }).filter(x => x[1]))); }).catch(e => App.toast(e.message, 'loi')); };
    const cua = b => d.ds.find(w => w.id === +b.closest('[data-id]').dataset.id), khachCua = w => ({ ...w, id: w.customer_id });
    const khongNghe = async w => { try { await api.post('/api/cho-hang/goi', { id: w.id, kq: 'khong_nghe' }); App.toast('Đã ghi không nghe máy, khách vẫn giữ chỗ'); await tai(); } catch (e) { App.toast(e.message, 'loi'); } };
    on(el, 'input', '[name=q]', tre(i => { if (S.q !== i.value.trim()) doi({ q: i.value.trim() }); }));
    on(el, 'click', '[data-tt]', b => doi({ tt: b.dataset.tt }));
    on(el, 'click', '[data-trang]', b => doi({ trang: +b.dataset.trang }));
    on(el, 'change', '[name=moi]', s => { moi = +s.value; doi(); });
    on(el, 'click', '[data-ho-so]', b => App.moKhach(cua(b).customer_id));
    on(el, 'click', '[data-len]', b => { const w = cua(b); App.taoDon(khachCua(w), tai, undefined, { dong: [{ ma: w.ma, mau_sac: w.mau_sac, size: w.size, so_luong: w.duoc }] }); });
    on(el, 'click', '[data-khac]', b => {
      const w = cua(b);
      App.menu(b, [ghi && w.duoc && { ten: 'Không nghe máy', icon: 'goi', lam: () => khongNghe(w) }, ghi && !w.chan && { ten: 'Sửa số lượng, ghi chú', icon: 'sua', lam: () => App.choHang(khachCua(w), w, tai) },
        { ten: 'Mở hồ sơ khách', icon: 'nguoi', lam: () => App.moKhach(w.customer_id) }, ghi && { ten: 'Khách không chờ nữa', icon: 'dong', lam: () => App.boChoHang(w, tai) }].filter(Boolean));
    });
    await tai();
  };
})();
