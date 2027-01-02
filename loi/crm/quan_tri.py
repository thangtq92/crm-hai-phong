"""Phần Quản trị trên Dashboard: hiệu quả từng sale, đơn nợ chưa đi hàng, tiến độ tháng; quảng cáo và hoa hồng do luật dự án trả. Chỉ đọc.

Không có cách đếm mới: sale lấy của báo cáo Nhân sự, đơn nợ lấy của màn Đơn hàng, doanh số tháng lấy của so_ngay. Chỉ người xem được cả đội mới nhận."""
import calendar
import json

from . import bc_nhan_su as ns
from . import don_no, don_so, du_an, quyen, rules
from .core import cong_ngay, hom_nay

CHO = (('Dưới 3 ngày', 0, 2), ('3 tới 6 ngày', 3, 6), ('Từ 7 ngày', 7, 10**6))
NGAY_DU_NHIP = 5  # từ từng này ngày trọn vẹn mới ước tính cả tháng


def no_hang(db, l):
    """(báo cáo đơn nợ của mọi ngày, {người bán: số đơn}). l: kết quả loc_don khi bấm Nợ hàng, mọi ngày."""
    nay, nguoi = hom_nay(), {}
    kq = don_no.bao_cao(db, l.dk, l.a, l.nhom)
    cho, hen = [dict(ten=t, don=0, tien=0) for t, *_ in CHO], 0
    dk, a = [*l.dk, 'o.nhom IN(SELECT value FROM json_each(?))'], [*l.a, json.dumps(l.nhom)]
    for ai, tien, ngay, h in db.execute(f"""SELECT t.user_id, t.total, CAST(julianday(?)-julianday(substr(t.created,1,10)) AS INTEGER), COALESCE(x.no_hen,'')
            FROM orders t LEFT JOIN don_xl x ON x.order_id=t.id WHERE t.id IN(SELECT o.id {don_so.bang(dk)})""", [nay, *a]):
        nguoi[ai or 0] = nguoi.get(ai or 0, 0) + 1
        hen += bool(h) and h[:10] < nay
        o = next((cho[i] for i, (_, _, den) in enumerate(CHO) if ngay <= den), cho[-1])
        o['don'] += 1
        o['tien'] += tien
    return {**kq, 'cho': cho, 'qua_hen': hen}, nguoi


def sale(db, tu, den, truoc, no):
    """Mỗi người bán một dòng; cấp quản lý và phần chưa rõ người bán mỗi loại một dòng, cộng lại bằng doanh thu của kỳ. no: {người: số đơn nợ}."""
    (nay, chua), (cu, chua_cu) = ns._so(db, tu, den), ns._so(db, *truoc)
    ten = {r['id']: r for r in db.execute('SELECT id,name,role,active FROM users')}
    han = {r[0]: r[1] for r in db.execute(f"SELECT owner_id, COUNT(*) FROM tasks WHERE status='cho' AND due<? AND owner_id IS NOT NULL AND NOT ({rules.MOC_GOP}) GROUP BY 1", (hom_nay(),) * 3)}
    ql, ban = quyen.ds_quan_ly(db), {i for i, u in ten.items() if u['active'] and quyen.la_sale(db, u['role'])}

    def dong(ids, **them):
        d = {c: sum((nay.get(i) or {}).get(c, 0) for i in ids) for c in ns.SO}
        return dict(them, **{c: d[c] for c in ('doanh_thu', 'so_don', 'nhan', 'chot', 'lien_he', 'viec_han', 'dung_hen')}, **{c: ns._ty_le(d)[c] for c in ('ty_le', 'tb_don', 'dung')},
                    truoc=sum((cu.get(i) or {}).get('doanh_thu', 0) for i in ids), qua_han=sum(han.get(i, 0) for i in ids), no=sum(no.get(i, 0) for i in ids))
    ds = [dong([i], id=i, ten=ten[i]['name'] if i in ten else 'Không rõ') for i in {*ban, *nay, *han, *(i for i in no if i)} if i not in ql]
    ds = sorted((d for d in ds if d['id'] in ban or any(d[c] for c in ('doanh_thu', 'nhan', 'lien_he', 'qua_han', 'no'))), key=lambda d: (-d['doanh_thu'], -d['chot'], -d['nhan'], d['ten']))
    gom = dong(ql, id=-1, ten='Quản lý')
    tong = {c: sum(d[c] for d in (*ds, gom)) for c in ('so_don', 'nhan', 'chot', 'lien_he', 'qua_han', 'viec_han', 'dung_hen')}
    tong.update(doanh_thu=sum(d['doanh_thu'] for d in (*ds, gom)) + chua['doanh_thu'], so_don=tong['so_don'] + chua['so_don'])
    tong['truoc'] = sum(d.get('doanh_thu', 0) for d in cu.values()) + chua_cu['doanh_thu']
    tong.update(ty_le=ns._chia(tong['chot'], tong['nhan'], 100), dung=ns._chia(tong['dung_hen'], tong['viec_han'], 100), tb_don=ns._chia(tong['doanh_thu'], tong['so_don'], 1, True))
    return dict(ds=ds, quan_ly=gom if any(gom[c] for c in ('doanh_thu', 'nhan', 'lien_he', 'no')) else None,
                chua_ro=dict(chua, truoc=chua_cu['doanh_thu'], no=no.get(0, 0)) if chua['doanh_thu'] or no.get(0) else None, tong=tong)


def thang(db, den):
    """Doanh số từ đầu tháng của ngày den. tron: các ngày đã trọn so với đúng từng ấy ngày của tháng trước, để hôm nay đang dở không thành giảm.
    Dự án có doanh_so_chot thì lấy số đó, để ô tháng và ô doanh số kỳ cùng một cách đếm.
    uoc: cả tháng theo nhịp các ngày đã trọn, chưa đủ NGAY_DU_NHIP ngày thì None."""
    luat, dau, nay = du_an.luat(), den[:8] + '01', hom_nay()

    def cong(a, b):
        chot = luat.doanh_so_chot(db, a, b)
        ngay, cot = (luat.so_ngay(db, a, b, ca_mau=True)['ngay'], ('doanh_so', 'don_moi')) if chot is None else (chot, ('tien', 'don'))
        return [sum(n[k] for n in ngay.values()) for k in cot]
    cuoi_truoc = cong_ngay(dau, -1)
    tien, don = cong(dau, den)
    so = calendar.monthrange(int(den[:4]), int(den[5:7]))[1]
    tron = min(den, cong_ngay(nay, -1))
    n = int(tron[8:]) if tron >= dau else 0
    xong = cong(dau, tron)[0] if n else 0
    cu = cong(cuoi_truoc[:8] + '01', min(cuoi_truoc, cuoi_truoc[:8] + tron[8:]))[0] if n else 0
    uoc = round(xong / n * so) if n >= NGAY_DU_NHIP and den[:7] == nay[:7] else None
    return dict(tu=dau, den=den, tien=tien, don=don, tron=dict(ngay=n, tien=xong, truoc=cu), ngay=int(den[8:]), so_ngay=so, uoc=uoc)
