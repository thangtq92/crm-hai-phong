"""Báo cáo Hiệu quả chăm lại. Dấu nhóm, đợt và đơn thuộc lần chăm nào do cham_lai.py ghi sẵn; ở đây chỉ cộng.

Kỳ tính theo NGÀY CHĂM, không theo ngày lên đơn: tử số luôn nằm trong mẫu số nên tỷ lệ không vượt 100%.
"""
from . import quy_trinh
from .api_bao_cao import _ky, _ky_truoc
from .cham_lai import DA_NOI, NGUOI, TINH_DON, xep_nhieu
from .core import LY_DO, cong_ngay, hom_nay, route, rows
from .doanh_so import CON_HIEU_LUC, nhap

NHOM = {'A': 'Đang theo', 'B': 'Data nguội', 'C': 'Khách cũ', 'M': 'Data mới'}
IT_MAU = 30  # dưới số khách này thì tỷ lệ chỉ để tham khảo
TUOI = ((30, '30–59 ngày'), (60, '60–89 ngày'), (90, 'Từ 90 ngày'))


def _doc(db, tu, den, nhom=''):
    """Các lần liên hệ có đánh dấu trong kỳ (nhom: chỉ một nhóm), kèm đơn mà từng lần mang lại."""
    ds = rows(db.execute(f"""SELECT a.id,a.customer_id kh,COALESCE(a.user_id,0) nv,a.nhom,a.moc,a.dot,a.nghi,a.created luc,substr(a.created,1,10) ngay,
          {DA_NOI.replace('result', 'a.result')} noi, a.result LIKE '%: Từ chối liên hệ' tu_choi,
          COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon, TRIM(COALESCE(c.lost_reason,'')) ly_do, TRIM(COALESCE(c.concern,'')) ban_khoan
        FROM activities a JOIN customers c ON c.id=a.customer_id
        WHERE a.type='lien_he' AND a.nhom<>'' AND (?='' OR a.nhom=?) AND a.created>=? AND a.created<?""", (nhom, nhom, tu, cong_ngay(den, 1))))
    don = {}
    for o in db.execute(f"""SELECT o.cham_id,o.status,o.total,o.loai='Bán' ban FROM activities a JOIN orders o ON o.cham_id=a.id
        WHERE a.type='lien_he' AND a.created>=? AND a.created<? AND NOT {nhap()}""", (tu, cong_ngay(den, 1))):
        don.setdefault(o['cham_id'], []).append(o)
    for a in ds:
        a['don'] = don.get(a['id'], ())
        a['ly_do'] = a['ly_do'] or (a['ban_khoan'] if a['ban_khoan'] in LY_DO else 'Chưa ghi lý do')
    return ds


def _cong(ds):
    """Cộng một nhóm lần liên hệ. Mọi tỷ lệ tính theo khách, không theo số cuộc."""
    kh, noi, tc, chot = (set() for _ in range(4))
    r = dict(lan=len(ds), don=0, don_con=0, giao=0, dang_giao=0, doanh_thu=0)
    for a in ds:
        kh.add(a['kh'])
        if a['noi']:
            noi.add(a['kh'])
        if a['tu_choi']:
            tc.add(a['kh'])
        for o in a['don']:
            r['don'] += o['ban']
            if o['status'] in ('Hủy đơn', 'Hoàn hàng'):
                continue
            r['don_con'] += o['ban']
            if o['ban']:
                chot.add(a['kh'])
            if o['status'] == 'Giao thành công':
                r['giao'] += o['ban']
                r['doanh_thu'] += o['total']
            else:
                r['dang_giao'] += o['ban']
    return dict(khach=len(kh), noi=len(noi), tu_choi=len(tc), chot=len(chot), **r)


def _bang(ds, khoa, ten=None, thu_tu=None):
    """Chia theo khoa(a) rồi cộng từng phần. thu_tu: danh sách khóa luôn có mặt, đúng thứ tự."""
    kho = {k: [] for k in thu_tu or ()}
    for a in ds:
        kho.setdefault(khoa(a), []).append(a)
    kq = [dict(khoa=k, name=ten(k) if ten else k, **_cong(v)) for k, v in kho.items()]
    return kq if thu_tu else sorted(kq, key=lambda d: (-d['khach'], str(d['name'])))


def _den_han(db, tu, den, ds):
    """Theo nhóm: khách và việc tới hạn trong kỳ, bao nhiêu khách đã được chăm từ ngày hẹn, bao nhiêu việc làm đúng hẹn.
    Việc hẹn hôm nay chưa làm thì chưa tính. Việc quá hạn rồi mới dời, hủy hoặc gộp là không đúng hẹn."""
    nay = hom_nay()
    kq = {n: dict(kh=set(), cham=set(), viec=0, dung=0, doi=0) for n in NHOM}
    cuoi = {}
    for a in ds:
        cuoi[a['nhom'], a['kh']] = max(cuoi.get((a['nhom'], a['kh']), ''), a['ngay'])
    # Dấu + để tìm theo ngày hẹn, không đọc mọi việc đã xong từ trước tới nay
    viec = db.execute("""SELECT id,customer_id,kind,milestone,due,status,done_at,nhom,so_lan_doi,tre FROM tasks
        WHERE due BETWEEN ? AND ? AND kind IN('goi','follow','cskh','khac') AND NOT (kind='cskh' AND milestone=0)
        AND (+status='xong' OR (+status='cho' AND due<?) OR (+status='huy' AND (tre=1 OR result='Gộp vào mốc sau')))""", (tu, min(den, nay), nay)).fetchall()
    chua = [v for v in viec if v['status'] != 'xong' or v['nhom'] is None]  # chưa có dấu nhóm thì xét theo lúc làm, hoặc cuối ngày hẹn
    dau = dict(zip((v['id'] for v in chua), xep_nhieu(db, [(v['customer_id'], (v['done_at'] if v['status'] == 'xong' else '') or v['due'] + 'T23:59:59', v) for v in chua])))
    for v in viec:
        xong, kh = v['status'] == 'xong', v['customer_id']
        ngay_lam = (v['done_at'] or '')[:10] if xong else ''
        n = dau[v['id']][0] if v['id'] in dau else v['nhom']
        if n:
            k = kq[n]
            k['kh'].add(kh)
            if (xong and ngay_lam <= den) or cuoi.get((n, kh), '') >= v['due']:
                k['cham'].add(kh)
            k['viec'] += 1
            k['doi'] += v['so_lan_doi'] > 0
            k['dung'] += xong and ngay_lam <= v['due'] and not v['tre']
    return {n: dict(den_han=len(k['kh']), da_cham_han=len(k['cham']), viec=k['viec'], dung_hen=k['dung'], da_doi=k['doi']) for n, k in kq.items()}


def _chua_du(ds):
    """Theo nhóm: khách mà lần nói chuyện cuối chưa quá TINH_DON ngày, chưa có đơn và không từ chối, tức là còn có thể ra đơn."""
    moc, cuoi, bo = cong_ngay(hom_nay(), -TINH_DON), {}, {a['kh'] for a in ds if a['tu_choi']}
    for a in ds:
        if a['noi'] and (a['kh'] not in cuoi or (a['luc'], a['id']) > (cuoi[a['kh']]['luc'], cuoi[a['kh']]['id'])):
            cuoi[a['kh']] = a
    kq = dict.fromkeys(NHOM, 0)
    for k, a in cuoi.items():
        kq[a['nhom']] += a['ngay'] >= moc and k not in bo and all(o['status'] in ('Hủy đơn', 'Hoàn hàng') or not o['ban'] for o in a['don'])
    return kq


def _tong(db, tu, den):
    ds = _doc(db, tu, den)
    han, cho = _den_han(db, tu, den, ds), _chua_du(ds)
    return ds, {n: dict(khoa=n, name=NHOM[n], **_cong([a for a in ds if a['nhom'] == n]), **han[n], chua_du=cho[n]) for n in NHOM}


def _theo_ngay(ds):
    """Theo nhóm khách rồi theo ngày chăm: tiền và đơn nhờ lần chăm của ngày đó. Cộng lại đúng bằng số của nhóm."""
    kho = {}
    for a in ds:
        kho.setdefault((a['nhom'], a['ngay']), []).append(a)
    kq = {n: [] for n in NHOM}
    for (n, ngay), v in sorted(kho.items()):
        d = _cong(v)
        kq[n].append(dict(ngay=ngay, khach=d['khach'], don_con=d['don_con'], doanh_thu=d['doanh_thu']))
    return kq


def _tuoi(a):
    return max(t for t, _ in TUOI if a['nghi'] >= t)


@route('GET', '/api/cham_lai', quyen='cham-lai')
def bao_cao_cham_lai(x):
    tu, den, so_ngay = _ky(x.q)
    t2, d2 = _ky_truoc(tu, den, so_ngay)
    ds, tong = _tong(x.db, tu, den)
    nv = {r['id']: r['name'] for r in x.db.execute('SELECT id,name FROM users')}
    chi_tiet = {}
    for n, bo in (('A', 'follow'), ('B', 'follow'), ('C', 'cskh')):
        moc = [m for m in sorted(quy_trinh.BO[bo]) if m]
        cua = [a for a in ds if a['nhom'] == n]
        chi_tiet[n] = dict(
            theo_moc=_bang(cua, lambda a: a['moc'], lambda k: 'Ngoài các mốc' if k is None else f'Ngày {k}: {quy_trinh.ten_moc(bo, k)}'.rstrip(': '), [*moc, None]),
            theo_ly_do=_bang(cua, lambda a: a['ly_do']),
            theo_nguon=_bang(cua, lambda a: a['nguon']),
            theo_nv=_bang(cua, lambda a: a['nv'], lambda k: nv.get(k, 'Không rõ')))
    nguoi = [a for a in ds if a['nhom'] == 'B']
    chi_tiet['B'].update(theo_tuoi=_bang(nguoi, _tuoi, dict(TUOI).get, [t for t, _ in TUOI]),
                         theo_dot=sorted(_bang(nguoi, lambda a: min(a['dot'], 5), lambda k: 'Từ đợt 5' if k == 5 else f'Đợt {k}'), key=lambda d: d['khoa']))
    khac = x.db.execute(f"""SELECT COALESCE(SUM(loai='Bán'),0) so, COALESCE(SUM(total),0) tien FROM orders WHERE cu=0 AND cham_id IS NULL
        AND {CON_HIEU_LUC} AND NOT {nhap('')} AND created>=? AND created<?""", (tu, cong_ngay(den, 1))).fetchone()
    return {'tu': tu, 'den': den, 'tong': tong, 'truoc': dict(tu=t2, den=d2, tong=_tong(x.db, t2, d2)[1]), 'chi_tiet': chi_tiet, 'theo_ngay': _theo_ngay(ds),
            'tu_dat': dict(khac), 'co_mau': x.db.execute('SELECT 1 FROM customers WHERE mau=1').fetchone() is not None, 'quy_tac': dict(nguoi=NGUOI, tinh_don=TINH_DON, it_mau=IT_MAU)}
