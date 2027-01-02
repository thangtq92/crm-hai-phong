"""Hàng hoàn: danh sách đơn cần gọi cứu và tỷ lệ hoàn theo mã, Page, tài khoản, tỉnh."""
import json
import re

from crm import quyen
from crm.core import Loi, bay_gio, bo_dau, chuan_sdt, chuoi, doc_ngay, hom_nay, nhat_ky, one, route, rows

from . import ads

CUU_TT = ('Đã gọi, giao lại', 'Khách không nhận', 'Không nghe máy', '')
# Trạng thái gốc của hãng vận chuyển, so không dấu. Còn kịp gọi khách: đang quay đầu hoặc giao chưa được
CAN_CUU = ('dang chuyen hoan', 'dang ky chuyen hoan', 'kien van de', 'giao khong thanh cong', 'giao that bai', 'giao loi', 'phat khong thanh cong')
SO_NGAY = 45  # chỉ gọi cứu đơn trong 45 ngày tính tới vận đơn mới nhất
_SO_DT = re.compile(r'\+?\d(?:[ .\-]?\d){8,}')

_LAY = f"""SELECT v.ma_vd, substr(v.ngay,1,10) ngay, v.noi_dung, v.ma, v.tinh, v.cod, COALESCE(NULLIF(v.tt_goc,''), v.tt) tt,
    v.cuu_tt, v.cuu_ghi, v.cuu_luc, v.cuu_boi, u.name cuu_ten, v.customer_id, COALESCE(NULLIF(d.ten,''), v.ten_nhan) ds_ten, COALESCE(NULLIF(d.sdt,''), v.sdt) ds_sdt
  FROM van_don v LEFT JOIN users u ON u.id=v.cuu_boi LEFT JOIN ds_dong d ON d.id=v.ds_id
  WHERE bo_dau(COALESCE(NULLIF(v.tt_goc,''), v.tt)) IN ({','.join('?' * len(CAN_CUU))})"""


def _ghep_khach(db, r, user):
    """Gắn khách vào một vận đơn. Trả False nếu khách do sale khác phụ trách (sale này không được thấy)."""
    cid, goc = r.pop('customer_id'), r.pop('ds_sdt') or ''
    sdt = chuan_sdt(goc)
    ten = r.pop('ds_ten') or ''
    c = cid and one(db.execute('SELECT id,name,phone,owner_id,anh,xung_ho FROM customers WHERE id=?', (cid,)))
    if not c and sdt:  # vận đơn nạp trước khi khách có trong CRM
        c = one(db.execute('SELECT id,name,phone,owner_id,anh,xung_ho FROM customers WHERE phone=?', (sdt,)))
    r['khach'], r['ten'], r['sdt'] = None, '', ''
    if not quyen.co(user, 'khach', 'don'):
        # Không tên, không số; ghi chú cuộc gọi là chữ tự do của sale nên cũng không trả
        r['cuu_ghi'] = ''
        r['noi_dung'] = _SO_DT.sub('…', r['noi_dung'])
        return True
    if c and not quyen.co(user, 'xem_het') and c['owner_id'] not in (None, user['id']):
        return False
    if c and (quyen.co(user, 'xem_het') or c['owner_id'] == user['id']):
        r['khach'] = {k: c[k] for k in ('id', 'name', 'phone', 'anh', 'xung_ho')}
    # Khách chưa giao cho ai thì sale vẫn có tên, số để gọi kịp, nhưng chưa mở được hồ sơ
    r['ten'], r['sdt'] = (c['name'], c['phone']) if c else (ten, sdt or goc)
    return True


@route('GET', '/api/hoan/can_cuu', quyen='ms_hoan')
def can_cuu(x):
    moc = x.db.execute('SELECT date(MAX(ngay), ?) FROM van_don', (f'-{SO_NGAY} days',)).fetchone()[0] or ''
    ds = rows(x.db.execute(_LAY + ' AND v.ngay>=? ORDER BY v.ngay DESC, v.ma_vd', (*CAN_CUU, moc)))
    ds = [r for r in ds if _ghep_khach(x.db, r, x.user)]
    so = json.dumps([r['sdt'] for r in ds])
    chan = {r[0] for r in x.db.execute('SELECT phone FROM chan_so WHERE phone IN(SELECT value FROM json_each(?)) UNION SELECT phone FROM customers WHERE dnc=1 AND phone IN(SELECT value FROM json_each(?))', (so, so))}
    for r in ds:
        r['khong_goi'] = r['sdt'] in chan  # khách đã từ chối liên hệ: thấy số nhưng không bấm gọi được
    # Chưa gọi trước, rồi không nghe máy, đã có kết quả xuống cuối; cùng nhóm thì tiền lớn trước
    ds.sort(key=lambda r: ({'': 0, 'Không nghe máy': 1}.get(r['cuu_tt'], 2), -r['cod']))
    return {'ds': ds, 'so_ngay': SO_NGAY}


@route('POST', '/api/hoan/cuu', quyen='ms_hoan')
def cuu(x):
    if not x.co('khach', 'don'):
        raise Loi('Tài khoản của bạn chỉ xem được danh sách này', 403)
    ma, tt, ghi = chuoi(x.body.get('ma_vd'), 60), chuoi(x.body.get('cuu_tt'), 40), chuoi(x.body.get('cuu_ghi'), 500)
    if tt not in CUU_TT:
        raise Loi('Kết quả gọi chưa đúng')
    if not one(x.db.execute('SELECT 1 FROM van_don WHERE ma_vd=?', (ma,))):
        raise Loi('Không tìm thấy vận đơn này', 404)
    r = one(x.db.execute(_LAY + ' AND v.ma_vd=?', (*CAN_CUU, ma)))
    if not r:
        raise Loi('Đơn này đã đổi trạng thái, không còn trong danh sách cần gọi. Hãy tải lại', 409)
    if not _ghep_khach(x.db, r, x.user):
        raise Loi('Không tìm thấy vận đơn, hoặc khách do người khác phụ trách', 404)
    co = bool(tt or ghi)
    luc = bay_gio() if co else ''
    x.db.execute('UPDATE van_don SET cuu_tt=?, cuu_ghi=?, cuu_boi=?, cuu_luc=? WHERE ma_vd=?', (tt, ghi, x.user['id'] if co else None, luc, ma))
    nhat_ky(x.db, x.user['id'], 'Gọi cứu đơn hoàn', f"{ma}: {tt or ('Ghi chú' if ghi else 'Bỏ kết quả')}", (r['khach'] or {}).get('id'))
    return {'ok': True, 'cuu_tt': tt, 'cuu_ghi': ghi, 'cuu_ten': x.user['name'] if co else None, 'cuu_boi': x.user['id'] if co else None, 'cuu_luc': luc}


def _dong(khoa, don, cod, thuc_thu, pt):
    return dict(khoa=khoa or 'Chưa rõ', don=don, cod=cod, chenh=cod - thuc_thu, pt=pt, mau_nho=don < ads.MAU_NHO)


def _xep(ds):
    """Đủ mẫu đứng trước, tỷ lệ cao trước."""
    return sorted(ds, key=lambda d: (d['mau_nho'], -(d['pt'] or 0), -d['don'], d['khoa']))


@route('GET', '/api/hoan/tong', quyen='ms_hoan_ty_le')
def tong(x):
    """Theo ngày gửi hàng. moi_nhat = ngày gửi gần nhất đã có đơn ra kết quả."""
    den = doc_ngay(x.q.get('den'), 'Đến ngày', False) or hom_nay()
    tu = doc_ngay(x.q.get('tu'), 'Từ ngày', False) or den
    if tu > den:
        raise Loi('Từ ngày phải trước hoặc bằng đến ngày')
    db, trong, ts = x.db, 'substr(ngay,1,10) BETWEEN ? AND ?', (tu, den)
    t = one(db.execute(f"""SELECT COUNT(*) don, COALESCE(SUM(cod),0) cod, COALESCE(SUM({ads.TIEN_HOAN}),0) chenh,
          COALESCE(SUM({ads.BOM}),0) bom, COALESCE(SUM({ads.TRA_HET}),0) tra_het,
          COALESCE(SUM(bo_dau(tt_goc)='giao thanh cong' AND thuc_thu<cod AND NOT {ads.TRA_HET}),0) mot_phan,
          COALESCE(SUM(CASE WHEN bo_dau(tt_goc)='giao thanh cong' AND NOT {ads.TRA_HET} THEN cod-thuc_thu END),0) tra_bot
        FROM van_don WHERE tinh_hoan=1 AND {trong}""", ts))
    t['thuc_thu'] = t['cod'] - t['chenh']
    t['pt'] = ads.ty_le_hoan(t['cod'], t['thuc_thu'], t['bom'])
    t['mau_nho'] = t['don'] < ads.MAU_NHO
    t['dang_di'] = db.execute(f"SELECT COUNT(*) FROM van_don WHERE bo_dau(CASE WHEN tt_goc='' THEN tt ELSE tt_goc END) IN('dang van chuyen','da lay hang','doi lay hang','dang giao hang','kien van de') AND {trong}", ts).fetchone()[0]
    t['doi'] = db.execute(f"SELECT COUNT(*) FROM van_don WHERE tinh_hoan=0 AND (bo_dau(tt_goc)='giao thanh cong' OR {ads.BOM}) AND {trong}", ts).fetchone()[0]
    theo = {c: _xep(_dong(khoa, d['don'], d['cod'], d['thuc_thu'], d['pt']) for khoa, d in ads.hoan(db, c, tu, den, het=True).items()) for c in ('ma', 'page', 'tk')}
    tinh = _xep(_dong(*r[:4], ads.ty_le_hoan(*r[2:])) for r in db.execute(f"""SELECT tinh, COUNT(*), SUM(cod), SUM(cod-{ads.TIEN_HOAN}), SUM({ads.BOM})
        FROM van_don WHERE tinh_hoan=1 AND {trong} GROUP BY tinh""", ts))
    tt = rows(db.execute(f"""SELECT COALESCE(NULLIF(tt_goc,''), NULLIF(tt,''), 'Chưa rõ') ten, COUNT(*) so
        FROM van_don WHERE {trong} GROUP BY 1 ORDER BY so DESC, ten""", ts))
    return {'tu': tu, 'den': den, 'tong': t, 'theo_ma': theo['ma'], 'theo_page': theo['page'], 'theo_tk': theo['tk'], 'theo_tinh': tinh, 'theo_tt': tt,
            'moi_nhat': db.execute('SELECT substr(MAX(ngay),1,10) FROM van_don WHERE tinh_hoan=1').fetchone()[0] or ''}
