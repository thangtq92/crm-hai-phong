'use strict';
/* Nút Giao Claude sửa: chỉ cho chức năng đang lỗi hoặc chậm (trung_tam/ct_sua.py). Tái cấu trúc thì không giao lẻ, chỗ nào cũng dẫn về đợt của nó trong kế hoạch tổng thể */
let _ctDot = {};
const ctDot = cacPhep => { const s = [...new Set(cacPhep.map(k => _ctDot[k]).filter(Boolean))].sort(); return html`<a class="ctm-dot" href="#cau-truc?xem=ke-hoach" title="Xem trong kế hoạch tổng thể">${s.length ? `Đợt ${s.join(', ')}` : 'Xem kế hoạch'}</a>`; };
let _ctGiao = false, _ctDa = {};
const ctTaiDa = async () => { try { const r = await api.get(CTM + '/sua'); _ctGiao = r.giao; _ctDa = r.da; } catch { _ctGiao = false; _ctDa = {}; } };
const ctNut = (loai, muc, chu = 'Giao Claude sửa', lop = 'be') => { const k = `${loai}:${muc}`, da = _ctDa[k]; return !_ctGiao ? '' : da && da.tt !== 'xong' ? html`<a class="tt ${da.tt === 'moi' ? 'chu-y' : 'dang'} ctm-da-giao" data-ctm-k="${k}" href="#so-yeu-cau?tab=duyet&ngan=${da.tt}" title="${da.ten_tt}">Đã giao ${da.ma}</a>` : html`<button type="button" class="nut ${lop} ctm-giao" data-ctm-k="${k}" data-ctm-sua="${loai}|${muc}">${chu}</button>`; };
/* Sau khi giao: nói thật việc đang ở đâu, và cho chép lệnh nếu muốn chạy ngay */
const ctGiaoXong = r => App.modal({ tieuDe: `Đã giao, mã ${r.ma}`, huongDan: 'suc-khoe', huy: 'Đóng', nut: 'Chép lệnh để chạy ngay',
  than: html`<p>Việc đã duyệt và nằm ở Sổ yêu cầu, ngăn Chờ đội nhận.</p><p>${r.khoa_doc ? 'Đội tự nhận theo lịch, việc Gấp trước, không cần bấm gì. Muốn chạy ngay thì bấm nút dưới, dán vào phiên Claude. Chép lệnh rồi thì việc chuyển sang Đã giao đội và lịch không nhận nữa.' : 'Đội chưa tự nhận được vì chưa có khóa đọc yêu cầu. Bấm nút dưới, dán vào phiên Claude là chạy.'}</p>`,
  luu: async () => { const l = await api.post('/tt/api/so-yeu-cau/duyet', { viec: 'gui', ids: r.ids || [r.id] }); await App.chep(l.chu, `Đã chép lệnh ${r.ma}, dán vào Claude`); } });
const ctMoSua = async (loai, muc) => {
  const r = await api.get(CTM + '/sua', { loai, muc });
  if (!r.viec.length) return App.modal({ tieuDe: r.tieu, huongDan: 'suc-khoe', than: html`<p>Chưa thấy chỗ nào cần sửa ở đây.</p>` });
  App.modal({ tieuDe: 'Giao Claude sửa', rong: 'rong', huongDan: 'suc-khoe', nut: 'Duyệt và giao Claude', keo: true,
    than: html`<h3 class="ctm-st">${r.tieu}</h3>${r.hien.map(t => html`<p class="mo ctm-sh">${t}</p>`)}
      <div class="ctm-s2"><section><h4>Hướng xử lý</h4><ol>${r.viec.map(v => html`<li><b>${v.ten}${v.cho.length > 1 ? ` (${v.cho.length} chỗ)` : ''}</b><p>${v.lam}</p><small class="mo">${v.cho.slice(0, 3).join('; ')}${v.cho.length > 3 ? `; và ${v.cho.length - 3} chỗ nữa` : ''}</small></li>`)}</ol></section>
        <section><h4>Rủi ro khi sửa</h4><p><span class="tt ${{ cao: 'xau', vua: 'chu-y', thap: 'tot' }[r.rui]}">${r.ten_rui}</span></p><p>${r.vi_rui}</p><h4>Sửa xong thử lại</h4><p>${r.thu_lai.length ? `${r.thu_lai.join(', ')}${r.so_thu > r.thu_lai.length ? ` và ${r.so_thu - r.thu_lai.length} chức năng nữa` : ''}` : 'Không màn nào dùng trực tiếp'}</p></section></div>
      <label class="o"><span>Câu giao việc, sửa được</span><textarea name="hoi" rows="8" maxlength="2000" required>${r.hoi}</textarea></label><label class="o"><span>Mức ưu tiên</span>${chon('uu', [[1, 'Gấp'], [2, 'Cao'], [3, 'Thường'], [4, 'Khi rảnh']], r.uu)}</label>`,
    luu: async f => { const k = await api.post(CTM + '/sua', { loai, muc, hoi: f.hoi, uu: +f.uu });
      _ctDa[r.khoa] = { id: k.id, ma: k.ma, tt: 'hang', ten_tt: 'Chờ đội nhận' }; $$('[data-ctm-k]').filter(b => b.dataset.ctmK === r.khoa).forEach(b => { const o = document.createElement('span'); ve(o, ctNut(loai, muc)); b.replaceWith(...o.childNodes); });
      setTimeout(() => ctGiaoXong(k)); } });
};
const ctGanSua = goc => on(goc, 'click', '[data-ctm-sua]', b => { const [loai, ...m] = b.dataset.ctmSua.split('|'); return App.lam(b, () => ctMoSua(loai, m.join('|'))); });
