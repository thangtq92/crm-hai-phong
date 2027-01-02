"""Việc vượt phạm vi hợp đồng ở dự án Dịch vụ, và kết quả đã giao để mời gia hạn. API ở api_dv_hd.py.

Hai loại: 'ky' là cam kết đã giao nhiều hơn số hai bên chốt trong một kỳ; 'hm' là hạng mục đang mở không gắn điều khoản nào còn hiệu lực.
Mỗi việc cần một quyết định: nhận làm thêm, từ chối, hoặc báo phí. CRM chỉ ghi lại quyết định, không tự bỏ việc, không tự báo giá. Phần vượt tăng thêm sau khi quyết thì phải quyết lại."""
import json

from . import dich_vu as dv, dv_hd_ky as K, dv_ht as H, dv_mkt as M, nhan
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, ngay_vn, nhat_ky, rows

QUYET = {'nhan': 'Nhận làm thêm', 'tu_choi': 'Từ chối', 'bao_phi': 'Báo phí'}
LOC = ('cho', *QUYET)


def _ky(d):
    """Các ô đã qua và ô kỳ này, mỗi ô một lần."""
    return d['qua'] + ([d['o_nay']] if d['o_nay'] and d['o_nay'] not in d['qua'] else [])


def tat(db, tinh=None):
    """Mọi việc vượt phạm vi, việc mới trước. tinh: kết quả K.tat(db) nơi gọi đã có sẵn, khỏi tính lại. Chưa có điều khoản phạm vi nào hiệu lực thì chưa có gì để so nên không kể hạng mục."""
    ds, theo = (tinh or K.tat(db))[:2]
    ra = [dict(loai='ky', doi_id=o['dk_id'], ky=o['ky'], ma=d['id'], ten=d['ten'], so=o['vuot'], han='', lam_id=d['lam_id'], tu_khach=False,
               chu=f"{H.ten_ky(o['ky'])}: giao {K.gon(o['giao'])}, cam kết {K.gon(o['cam'])}, vượt {K.gon(o['vuot'])} {d['don_vi']}".strip())
          for d in ds if d['ben'] != 'khach' for o in _ky(d)[::-1] if o['vuot'] > 0]
    pv = [d for d in ds if d['nhom'] == 'pham_vi' and d['ben'] != 'khach']
    if pv:
        con = {c['id'] for d in ds for c in K.chuoi_ban(d, theo, True)}
        # yêu cầu đã nhận là ngoài phạm vi thì lúc nhận đã có người duyệt quyết kèm lý do
        # lọc ngay ở câu đọc nên không cần cắt số dòng: trên 1.000 hạng mục mở vẫn đếm đủ
        for h in rows(db.execute("""SELECT h.id,h.ten,h.dk_id,h.lam_id,h.han,h.yc_id FROM dv_hm h LEFT JOIN dv_yc y ON y.id=h.yc_id AND y.bo=0
                WHERE h.bo=0 AND h.tt<3 AND h.ben='hp' AND COALESCE(y.pham_vi,'')<>'ngoai' AND (h.dk_id IS NULL OR h.dk_id NOT IN(SELECT value FROM json_each(?))) ORDER BY h.yc_id IS NULL,h.id DESC""", (json.dumps(sorted(con)),))):
            ra.append(dict(loai='hm', doi_id=h['id'], ky='', ma=h['id'], ten=h['ten'], so=0, han=h['han'], lam_id=h['lam_id'], tu_khach=bool(h['yc_id']),
                           chu='Điều khoản đang gắn không còn hiệu lực' if h['dk_id'] else 'Khách yêu cầu, chưa gắn điều khoản nào' if h['yc_id'] else 'Chưa gắn điều khoản nào'))
    da = {(r['loai'], r['doi_id'], r['ky']): r for r in rows(db.execute('SELECT loai,doi_id,ky,quyet,ly_do,so,boi,luc FROM dv_vuot'))}
    for v in ra:
        q = da.get((v['loai'], v['doi_id'], v['ky']))
        q = q if q and v['so'] <= q['so'] else None
        v |= {k: q[k] if q else '' for k in ('quyet', 'ly_do', 'boi', 'luc')}
    return ra


def ds(x):
    het, loc = tat(x.db), x.q.get('loc') or 'cho'
    M.doc_chon(loc, LOC, 'Bộ lọc')
    if loai := x.q.get('loai') or '':
        M.doc_chon(loai, ('ky', 'hm'), 'Loại việc')
        het = [v for v in het if v['loai'] == loai]
    chon, (moi, trang) = [v for v in het if (v['quyet'] or 'cho') == loc], M.trang(x.q)
    return {'ds': chon[(trang - 1) * moi:trang * moi], 'tong': len(chon), 'trang': trang, 'moi': moi, 'so': {k: sum((v['quyet'] or 'cho') == k for v in het) for k in LOC}, 'sua': x.co('hm_duyet') and x.co('ghi')}


def quyet(x, b):
    khoa = (chuoi(b.get('loai'), 5), doc_int(b.get('doi_id'), 'Mã'), chuoi(b.get('ky'), 10))
    v = next((v for v in tat(x.db) if (v['loai'], v['doi_id'], v['ky']) == khoa), None)
    if not v:
        raise Loi('Việc này không còn vượt phạm vi, tải lại để xem bản mới', 404)
    if 'luc' in b and chuoi(b['luc'], 30) != v['luc'] or 'so' in b and b['so'] != v['so']:  # luc, so: bản màn đang hiện
        raise Loi('Việc này vừa có người quyết, hoặc phần vượt vừa đổi. Tải lại để xem bản mới', 409)
    if b.get('quyet') in (None, ''):
        x.db.execute('DELETE FROM dv_vuot WHERE loai=? AND doi_id=? AND ky=?', khoa)
        ten, ly_do = 'Bỏ quyết định về phần vượt phạm vi', ''
    else:
        q, ly_do = M.doc_chon(b['quyet'], QUYET, 'Quyết định'), chuoi(b.get('ly_do'), 500)
        if len(ly_do) < 5:
            raise Loi('Ghi lý do, hoặc đã báo khách thế nào')
        x.db.execute('INSERT OR REPLACE INTO dv_vuot(loai,doi_id,ky,quyet,ly_do,so,boi,luc) VALUES(?,?,?,?,?,?,?,?)', (*khoa, q, ly_do, v['so'], x.user['id'], bay_gio()))
        ten = f'Vượt phạm vi: {QUYET[q].lower()}'
    if v['loai'] == 'ky':
        M.nk(x.db, 'dk', v['ma'], x.user['id'], ten, '. '.join(t for t in (H.ten_ky(v['ky']), ly_do) if t))
    else:
        dv.ghi_buoc(x.db, v['doi_id'], x.user['id'], ten, ly_do)
    nhat_ky(x.db, x.user['id'], ten, v['ten'])


def can_nhac(db, tinh=None):
    """Mã việc cần báo người duyệt: cam kết làm vượt, và việc khách yêu cầu mà chưa gắn điều khoản. Hạng mục mình tự đặt ra chỉ hiện trên màn, không kêu chuông."""
    return [f"{v['loai']}{v['doi_id']}" + (f":{v['ky']}:{K.gon(v['so'])}" if v['ky'] else '') for v in tat(db, tinh) if not v['quyet'] and (v['loai'] == 'ky' or v['tu_khach'])]


# ---------- Mời gia hạn ----------
def gia_han(db, h):
    """{con, bao, ds: [{ten, don_vi, cam, giao, nhan, trong}], tin}: phần đã giao, đã nghiệm thu của các kỳ đã qua. trong là số kỳ chưa ghi, không coi là 0."""
    ra = []
    for d in K.tat(db, True)[0]:
        o = [o for o in (d['qua'] if d['chu_ky'] else _ky(d)) if o['cam']]
        if d['goc_id'] == h['id'] and d['ben'] != 'khach' and o:
            ra.append(dict(id=d['id'], ten=d['ten'], don_vi=d['don_vi'], trong=sum(v['giao'] is None for v in o), **{k: sum(v[k] or 0 for v in o) for k in ('cam', 'giao', 'nhan')}))
    bao = cong_ngay(h['den'], -h['bao_truoc'])
    kq = '\n'.join(f"{n}. {r['ten']}: đã giao {K.gon(r['giao'])} {r['don_vi']}".rstrip() + f", đã nghiệm thu {K.gon(r['nhan'])}" for n, r in enumerate((r for r in ra if r['giao']), 1))
    tin = f"Kính gửi anh/chị,\n\nHợp đồng {h['so'] or h['ten']} {'đã hết' if h['con_het'] < 0 else 'sẽ hết'} vào ngày {ngay_vn(h['den'])}." + (f'\n\nTới nay hai bên đã làm được:\n{kq}' if kq else '')
    tin += '\n\nBên em mong được tiếp tục đồng hành. Nhờ anh/chị cho bên em một buổi trao đổi về việc gia hạn' + (f' trước ngày {ngay_vn(bao)}' if h['con'] > 0 else '') + f'.\n\nCảm ơn anh/chị.\n{nhan.TEN}'
    return dict(con=h['con_het'], bao=bao, ds=ra, tin=tin)
