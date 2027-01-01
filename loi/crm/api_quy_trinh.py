"""API mục Quy trình chăm lại trong Cài đặt, và số khách đang nằm ngoài quy trình."""
from . import khach_cu, quy_trinh, rules
from .core import cong_ngay, hom_nay, nhat_ky, nho, phien_ban_cai_dat, route, rows


def nhip_mua_lai(db):
    """Khoảng cách thật giữa hai lần mua liền nhau, để chọn mốc mời mua lại theo khách của mình chứ không đoán."""
    truoc, cach = {}, []
    for k, n in db.execute(f"""SELECT DISTINCT customer_id,{khach_cu.NGAY_MUA} n FROM orders WHERE status='Giao thành công' AND loai='Bán' ORDER BY customer_id,n"""):
        if k in truoc:
            cach.append(khach_cu.cach(truoc[k], n))
        truoc[k] = n
    cach.sort()
    return dict(so=len(cach), **{f'p{p}': cach[(len(cach) - 1) * p // 100] if cach else None for p in (25, 50, 75)})


def ngoai_quy_trinh(db):
    """Khách đang rơi khỏi quy trình, mỗi khách một dòng: chưa giao ai mà chưa có lịch, đã giao mà trống lịch, việc quá hạn."""
    def tinh():
        ds, nay = khach_cu.doc(db), khach_cu.ngay_nay()
        da_mua = sum(khach_cu.nhom(c, nay) not in ('chua_mua', 'cho') for c in ds)
        mot = lambda s, *a: db.execute(s, a).fetchone()[0]  # noqa: E731
        han = f"""FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE t.status='cho' AND t.kind IN({khach_cu.LIEN_HE}) AND t.due<?"""
        return dict(cho_chia=len(ds), da_mua=da_mua, nguoi=len([u for u in khach_cu.nguoi_nhan(db) if u['chinh']]), moi_ngay=khach_cu.MOI_NGAY,
                    trong_lich=mot(f'SELECT COUNT(*) FROM customers c WHERE {rules.CHUA_LICH} AND c.owner_id IS NOT NULL'),
                    qua_han=mot(f'SELECT COUNT(DISTINCT t.customer_id) {han}', hom_nay()),
                    tre_lau=mot(f'SELECT COUNT(DISTINCT t.customer_id) {han}', cong_ngay(hom_nay(), -rules.TRE_LAU)))
    return nho(db, 'ngoai_quy_trinh', (hom_nay(), repr(quy_trinh.cho_giao_dien())), tinh)


@route('GET', '/api/quy_trinh', quyen='cd_gia', nho_ca=True)
def xem(x):
    cho = {}
    for r in rows(x.db.execute("SELECT kind,milestone,COUNT(*) so FROM tasks WHERE status IN('cho','tam_dung') AND kind IN('follow','cskh') GROUP BY 1,2")):
        cho.setdefault(r['kind'], {})[r['milestone']] = r['so']
    ra = {bo: [dict(n=n, ten=t, loi=quy_trinh.loi_nhan(bo).get(n, ''), cho=cho.get(bo, {}).get(n, 0)) for n, t in sorted(moc.items())] for bo, moc in quy_trinh.BO.items()}
    return {**ra, **quy_trinh.cho_giao_dien(), 'phien': quy_trinh.phien(), 'dang_cho': sum(sum(v.values()) for v in cho.values()),
            'nhip': nho(x.db, 'nhip_mua_lai', hom_nay(), lambda: nhip_mua_lai(x.db)),
            'ngoai': ngoai_quy_trinh(x.db) if x.co('xem_het') else None}


@route('POST', '/api/quy_trinh/luu', quyen='cd_gia')
def luu(x):
    doi = quy_trinh.luu(x.body)
    if doi:
        nhat_ky(x.db, x.user['id'], 'Đổi quy trình chăm lại', doi)
    return {'ok': True, 'doi': bool(doi), 'cd_v': phien_ban_cai_dat(x.db)}


@route('GET', '/api/quy_trinh/ngoai', quyen=('cham-lai', 'khach_giao'), nho_ca=True)
def ngoai(x):
    return ngoai_quy_trinh(x.db) if x.co('xem_het') else None
