"""Ghi điểm nhân sự: chỉnh, nhận xét, đề nghị xem lại, chốt và mở chốt tháng, xếp bậc, nhắc đầu tháng. Luật tính và quyền xem ở ns_diem.py."""
import datetime as dt
import json
import sqlite3

from . import goi_thue, nen, ns_diem_tc, thong_bao, trao_doi
from . import ns_nen as N
from .nen import Loi, chuoi, nhat_ky, one, rows
from .ns_diem import bac_cua, ban_chot, dang_mo, duoc_cham, len_bac, lich_su, luc, mot, nguoi, thang, thang_sau, tinh, xoa_nho
from .ns_diem_cai import cai, so

CHINH_TOI_DA, HOI_NGAY = 30, 7  # mức cộng trừ mỗi tiêu chí; số ngày được đề nghị xem lại sau khi chốt
_da_nhac = ['']


# ---------- Nhận xét nháp theo luật, không gọi AI ----------
def nhan_xet_nhap(D, r):
    co = sorted(((o['diem'], k) for k in D['tc'] if (o := r['tc'][k['ma']])['diem'] is not None), key=lambda i: -i[0])
    if not co:
        return ''
    manh, yeu = [k['ten'] for d, k in co[:2] if d >= 75], [(d, k) for d, k in reversed(co) if d < 70][:2]
    cau = [f'Mạnh ở {" và ".join(i.lower() for i in manh)}.'] if manh else []
    cau += [f'Cần nâng {" và ".join(k["ten"].lower() for _, k in yeu)}.'] if yeu else ['Các mặt đều ổn, giữ nhịp này.']
    nen_lam = [ns_diem_tc.TC[k['ma']][4] for _, k in yeu if k['ma'] in ns_diem_tc.TC]
    cau += ['Tháng tới: ' + ' '.join(nen_lam)] if nen_lam else []
    return ' '.join(cau)


# ---------- Ghi ----------
def chinh(u, t, nv_id, tc, diem, ly_do):
    """diem None: bỏ phần đã chỉnh. Tiêu chí máy đo: cộng trừ tối đa 30 và phải có lý do. Tiêu chí tự thêm: điểm 0 tới 100."""
    D, r = mot(u, t, nv_id, cham=True)
    dang_mo(D)
    k = next((k for k in D['tc'] if k['ma'] == tc), None)
    if not k:
        raise Loi('Tiêu chí này không dùng nữa, tải lại màn')
    ly_do, nv_id = chuoi(ly_do, 300), r['nv']['id']
    if diem is not None:
        diem = so(diem, 'Điểm' if k['tay'] else 'Mức chỉnh', 0 if k['tay'] else -CHINH_TOI_DA, 100 if k['tay'] else CHINH_TOI_DA)
        if not k['tay'] and r['tc'][tc]['may'] is None:
            raise Loi('Tiêu chí này chưa đủ dữ liệu nên không chỉnh được')
        if not k['tay'] and diem and len(ly_do) < 5:
            raise Loi('Chỉnh điểm phải ghi lý do, nhân viên sẽ đọc được')
    with N.ghi() as d:
        if d.execute("SELECT 1 FROM dg_chot WHERE thang=? AND mo=''", (t,)).fetchone():
            raise Loi('Tháng này vừa được chốt', 409)
        if diem is None or not diem and not k['tay']:
            d.execute('DELETE FROM dg_chinh WHERE thang=? AND nv_id=? AND tc=?', (t, nv_id, tc))
        else:
            d.execute('INSERT OR REPLACE INTO dg_chinh VALUES(?,?,?,?,?,?,?)', (t, nv_id, tc, diem, ly_do, u['id'], luc()))
    xoa_nho()
    nhat_ky(u['id'], 'Chỉnh điểm nhân sự', f"{r['nv']['ma']}, tháng {t}, {k['ten']}: {'bỏ chỉnh' if diem is None else diem}. {ly_do}")


def _ghi_phieu(t, nv_id, o):
    """o: cột là hằng trong mã."""
    with N.ghi() as d:
        d.execute('INSERT OR IGNORE INTO dg_phieu(thang,nv_id) VALUES(?,?)', (t, nv_id))
        d.execute(f"UPDATE dg_phieu SET {','.join(k + '=?' for k in o)} WHERE thang=? AND nv_id=?", (*o.values(), t, nv_id))


def phieu(t, nv_id):
    return one(N.db().execute('SELECT * FROM dg_phieu WHERE thang=? AND nv_id=?', (t, nv_id))) or dict.fromkeys(('nx', 'nx_luc', 'hoi', 'hoi_luc', 'tra', 'tra_luc'), '') | {'nx_boi': None, 'tra_boi': None}


def phieu_thang(t):
    return {r['nv_id']: r for r in N.db().execute('SELECT * FROM dg_phieu WHERE thang=?', (t,))}


def phieu_day(u, t, nv_id):
    """Một phiếu đủ phần để hiện. Nháp nhận xét chỉ đưa cho người được chấm."""
    D, r = mot(u, t, nv_id)
    i, c = r['nv']['id'], cai()
    toi, cham, p, su = N.cua(u), duoc_cham(u, i), phieu(t, i), lich_su()
    minh, b = bool(toi) and toi['id'] == i, bac_cua([i])[i]
    doi = rows(N.db().execute('SELECT bac,tu,ly_do FROM dg_bac WHERE nv_id=? ORDER BY id DESC LIMIT 12', (i,)))
    ten = trao_doi.ten_nguoi({v for v in (p['nx_boi'], p['tra_boi'], *(o.get('boi') for o in r['tc'].values())) if v})
    return {k: r[k] for k in ('nv', 'tong', 'du', 'phan', 'xep', 'hang')} | {
        'thang': t, 'so_hang': D['so_hang'], 'trong': D['trong'], 'chot': D['chot'] and D['chot']['luc'], 'tc': [k | r['tc'][k['ma']] | {'boi': ten.get(r['tc'][k['ma']].get('boi'), ''), 'goi_y': ns_diem_tc.TC[k['ma']][4] if k['ma'] in ns_diem_tc.TC else ''} for k in D['tc']],
        'bac': b, 'len': len_bac(i, b, su, c), 'doi': doi, 'su': [{'thang': m} | ds[i] for m, ds in su[:12] if i in ds],
        'phieu': {k: p[k] for k in ('nx', 'nx_luc', 'hoi', 'hoi_luc', 'tra', 'tra_luc')} | {'nx_ten': ten.get(p['nx_boi'], ''), 'tra_ten': ten.get(p['tra_boi'], '')},
        'nhap': nhan_xet_nhap(D, r) if cham else '', 'minh': minh, 'cham': cham and not D['chot'], 'viet': cham, 'hoi_duoc': minh and con_hoi(D), 'chinh_toi_da': CHINH_TOI_DA}


def nhan_xet(u, t, nv_id, nd):
    _, r = mot(u, t, nv_id, cham=True)
    nd = chuoi(nd, 1000)
    if len(nd) < 5:
        raise Loi('Viết nhận xét ít nhất một câu')
    _ghi_phieu(t, r['nv']['id'], {'nx': nd, 'nx_boi': u['id'], 'nx_luc': luc()})
    thong_bao.bao('diem', [r['tk']], f'Có nhận xét tháng {int(t[5:])} cho bạn', 'Mở phiếu điểm để đọc.', f'thu-hang?thang={t}', 'Xem phiếu điểm', 'Điểm và thứ hạng', gop=f'dg-nx:{t}')


def _nguoi_xet(ids):
    """{nv_id: [tài khoản quản lý trực tiếp]}, không có quản lý thì các Chủ hệ thống."""
    ql = {r[0]: [r[1]] for r in N.db().execute(f"""SELECT n.id,q.tai_khoan_id FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id JOIN nhan_vien q ON q.id=COALESCE(n.quan_ly_id,p.truong_id) AND q.id<>n.id
        WHERE q.tai_khoan_id IS NOT NULL AND n.id IN({','.join('?' * len(ids))})""", ids)}
    chu = _chu()
    return {i: ql.get(i, chu) for i in ids}


def _chu():
    return [r[0] for r in nen.db().execute("SELECT id FROM tai_khoan WHERE vai_he_thong='chu' AND hoat_dong=1")]


def con_hoi(D):
    """Còn gửi đề nghị xem lại được không: tháng chưa chốt, hoặc chốt chưa quá 7 ngày."""
    return not D['chot'] or luc() <= (dt.datetime.fromisoformat(D['chot']['luc']) + dt.timedelta(HOI_NGAY)).isoformat(timespec='seconds')


def hoi(u, t, nd):
    n = N.cua(u)
    if not n:
        raise Loi('Tài khoản của bạn chưa nối hồ sơ nhân viên', 404)
    D, r = mot(u, t, n['id'])
    nd = chuoi(nd, 1000)
    if not con_hoi(D):
        raise Loi(f'Đã quá {HOI_NGAY} ngày từ khi chốt, bạn trao đổi thẳng với quản lý nhé', 409)
    if len(nd) < 10:
        raise Loi('Ghi rõ mục nào chưa đúng, vì sao')
    _ghi_phieu(t, n['id'], {'hoi': nd, 'hoi_luc': luc(), 'tra': '', 'tra_boi': None, 'tra_luc': ''})
    thong_bao.bao('diem', _nguoi_xet([n['id']])[n['id']], f"{r['nv']['ten']} đề nghị xem lại điểm tháng {int(t[5:])}", 'Đọc lý do, chỉnh nếu đúng, rồi trả lời.', f"thu-hang?tab=ra&thang={t}&nv={n['id']}", 'Mở phiếu', 'Điểm và thứ hạng', gop=f"dg-hoi:{t}:{n['id']}")


def tra(u, t, nv_id, nd):
    _, r = mot(u, t, nv_id, cham=True)
    if not phieu(t, r['nv']['id'])['hoi']:
        raise Loi('Người này chưa gửi đề nghị nào', 409)
    nd = chuoi(nd, 1000)
    if len(nd) < 5:
        raise Loi('Viết câu trả lời')
    _ghi_phieu(t, r['nv']['id'], {'tra': nd, 'tra_boi': u['id'], 'tra_luc': luc()})
    thong_bao.bao('diem', [r['tk']], f'Quản lý đã trả lời đề nghị xem lại điểm tháng {int(t[5:])}', '', f'thu-hang?thang={t}', 'Xem câu trả lời', 'Điểm và thứ hạng')


def chot(u, t):
    if t >= N.nay()[:7]:
        raise Loi('Hết tháng mới chốt được điểm')
    if ban_chot(t)[0]:
        raise Loi('Tháng này đã chốt rồi', 409)
    try:
        with N.ghi() as d:  # tính trong khóa ghi: không ai chỉnh chen vào giữa lúc tính và lúc chụp
            D = tinh(t)
            if not D['so_hang']:
                raise Loi('Tháng này chưa ai đủ dữ liệu để xếp hạng')
            d.execute('INSERT INTO dg_chot(thang,luc,boi,du_lieu) VALUES(?,?,?,?)', (t, luc(), u['id'], json.dumps(D, ensure_ascii=False)))
    except sqlite3.IntegrityError:
        raise Loi('Tháng này đã chốt rồi', 409) from None
    xoa_nho()
    nhat_ky(u['id'], 'Chốt điểm nhân sự', f"Tháng {t}, {D['so_hang']} người có hạng")
    thong_bao.bao('diem', [r['tk'] for r in D['ds']], f'Điểm tháng {int(t[5:])} đã chốt', f'Xem phiếu điểm của bạn. Chỗ nào chưa đúng thì gửi đề nghị trong {HOI_NGAY} ngày.', f'thu-hang?thang={t}', 'Xem phiếu điểm', 'Điểm và thứ hạng', gop=f'dg-chot:{t}')


def mo_chot(u, t, ly_do):
    ly_do = chuoi(ly_do, 300)
    if len(ly_do) < 5:
        raise Loi('Ghi lý do mở chốt')
    with N.ghi() as d:
        if not d.execute("UPDATE dg_chot SET mo=?,mo_boi=?,mo_ly_do=? WHERE thang=? AND mo=''", (luc(), u['id'], ly_do, t)).rowcount:
            raise Loi('Tháng này chưa chốt', 409)
    xoa_nho()
    nhat_ky(u['id'], 'Mở chốt điểm nhân sự', f'Tháng {t}. {ly_do}')


def dat_bac(u, nv_id, bac, ly_do):
    n, c = N.nhan_vien(nv_id), cai()
    bac, ly_do = so(bac, 'Bậc', 1, len(c['bac'])), chuoi(ly_do, 300)
    if not any(i['id'] == n['id'] for i in nguoi(N.nay(), N.nay())):
        raise Loi('Người này không thuộc diện xếp bậc', 409)
    cu = bac_cua([n['id']])[n['id']]
    if cu['bac'] == bac and not cu['tam']:
        raise Loi('Người này đang ở bậc đó rồi', 409)
    if bac < cu['bac'] and len(ly_do) < 5:
        raise Loi('Xuống bậc phải ghi lý do')
    with N.ghi() as d:
        if bac_cua([n['id']])[n['id']] != cu:
            raise Loi('Bậc vừa được đổi, tải lại màn', 409)
        d.execute('INSERT INTO dg_bac(nv_id,bac,tu,ly_do,boi,luc) VALUES(?,?,?,?,?,?)', (n['id'], bac, N.nay(), ly_do, u['id'], luc()))
    nhat_ky(u['id'], 'Xếp bậc nhân sự', f"{n['ma']}: bậc {cu['bac']} thành {bac}. {ly_do}")
    if bac > cu['bac']:
        thong_bao.bao('diem', [n['tai_khoan_id']], f"Chúc mừng, bạn lên bậc {bac}: {c['bac'][bac - 1]['ten']}", ly_do, 'thu-hang', 'Xem thang bậc', 'Điểm và thứ hạng')
    else:
        thong_bao.bao('diem', [n['tai_khoan_id']], f"Bậc của bạn: {bac}, {c['bac'][bac - 1]['ten']}", ly_do, 'thu-hang', 'Xem thang bậc', 'Điểm và thứ hạng')


# ---------- Nhắc ----------
def soi():
    """Vòng chuông gọi. Từ 9 giờ: ngày 1 tới 5 nhắc quản lý rà tháng trước, từ ngày 4 nhắc Chủ hệ thống chốt. Mỗi người mỗi tháng một tin."""
    g, t = N.gio(), thang_sau(N.nay()[:7], -1)
    if _da_nhac[0] == N.nay() or g.hour < 9 or g.day > 10 or t < N.cai_dat()['dg_tu'] or ban_chot(t)[0] or goi_thue.loc_man(['thu-hang']) != ['thu-hang']:
        return
    _da_nhac[0] = N.nay()
    D = thang(t)
    if not D['so_hang']:
        return
    if g.day <= 5:
        ql, xet = {}, _nguoi_xet([r['nv']['id'] for r in D['ds']])
        for r in D['ds']:
            for i in xet[r['nv']['id']]:
                ql.setdefault(i, []).append(r)
        for i, ds in ql.items():
            thong_bao.bao('diem', [i], f'Rà điểm tháng {int(t[5:])} cho {len(ds)} người', 'CRM đã tính sẵn điểm và viết nháp nhận xét. Bạn xem, sửa chỗ chưa đúng.', f'thu-hang?tab=ra&thang={t}', 'Rà điểm', 'Điểm và thứ hạng', khoa=f'dg-ra:{t}')
    if g.day >= 4:
        thong_bao.bao('diem', _chu(), f'Chốt điểm tháng {int(t[5:])}', 'Các quản lý đã có thời gian rà. Xem bảng rồi bấm Chốt tháng.', f'thu-hang?tab=bang&thang={t}', 'Xem và chốt', 'Điểm và thứ hạng', khoa=f'dg-chot:{t}')
