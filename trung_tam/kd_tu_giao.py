"""CRM tự giao việc sửa lỗi sau đêm soi (kiem_dem.py gọi). Chủ dự án yêu cầu 31/12/2026: lỗi đã soát đạt thì tự thành việc cho đội agent mỗi ngày, không đợi bấm duyệt.

Lỗi nào được tự giao, câu việc viết gì: kd_soan.py. Ở đây là công tắc, trần mỗi đêm, tạo việc và khép vòng.
Việc tự giao dừng ở nhánh, chủ dự án duyệt mới gộp, mới lên bản. Đã xong mà ba ngày không gặp lại, và chỗ đó có người dùng, thì lỗi ở Sổ lỗi tự thành Đã sửa."""
import json
import re

from . import goi_thue, kd_soan, kd_soi as K, nen, pl_git, so_loi, su_dung, suc_khoe, tep as tep_web, yc_duyet as Y, yc_sua
from .nen import Loi, bay_gio, ghi, lui_ngay, nhat_ky, one, rows

MOI_DEM, DANG_MO, IM = 5, 10, 3  # việc giao mỗi đêm; việc tự giao chưa xong tới mức này thì thôi giao thêm; số ngày không gặp lại mới đóng lỗi
DAU, CONG_TAC, DEM, GOI = 'tay:kd', 'kd_tu_giao', 'kd_tu_giao_dem', 'kd_goi'  # đầu khóa của việc tự giao trong yc_muc; ba dòng trong bảng rieng
MOT_NGUOI, GIU_GOI = 1, 60  # số việc mỗi đêm cho lỗi chỉ một người gặp; số gói giao diện gần nhất còn nhớ
UU = {'nguy': 1, 'canh': 2}
VIEC = 'Kiểm soát lỗi ban đêm'


def khoi_tao():
    """Chạy sau khi có bảng kd_muc. tu_khoa: khóa yc_muc của việc CRM tự giao; tu_ly: vì sao không tự giao; xong: lúc máy chủ này thấy sổ ghi việc đã xong; len_luc: lúc chủ dự án cho việc tự giao lên bản."""
    co = {r['name'] for r in nen.db().execute('PRAGMA table_info(kd_muc)')}
    for cot in ('tu_khoa', 'tu_ly', 'xong', 'len_luc'):
        if cot not in co:
            nen.db().execute(f"ALTER TABLE kd_muc ADD COLUMN {cot} TEXT NOT NULL DEFAULT ''")


# ---------- Công tắc ----------
def _rieng(khoa):
    r = one(nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa,)))
    return r['gia_tri'] if r else ''


def bat():
    return _rieng(CONG_TAC) != '0'  # chưa ai đổi thì đang bật, theo lời chủ dự án


def duoc_chay():
    """Máy chủ thật của nhà mình. Máy thử, bài kiểm, khách thuê thì không."""
    return bool(so_loi.BAN) and not goi_thue.LA_KHACH


def dat(uid, v):
    if type(v) is not bool:
        raise Loi('Chọn bật hoặc tắt')
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (CONG_TAC, '1' if v else '0'))
        if not v:
            d.execute("UPDATE kd_muc SET tu_ly='' WHERE tu_ly<>''")
        nhat_ky(uid, VIEC, 'Bật tự giao việc sửa lỗi' if v else 'Tắt tự giao việc sửa lỗi')
    return {'bat': v}


def dem_qua():
    """{ngay, viec:[YC-số]} của lần tự giao gần nhất."""
    return json.loads(_rieng(DEM) or '{"ngay": "", "viec": []}')


def _dang_mo(d):
    return d.execute(f"SELECT COUNT(*) FROM yc_muc WHERE khoa LIKE '{DAU}#%' AND tt IN('moi','hang','gui','tam') AND id NOT IN(SELECT value FROM json_each(?))", (json.dumps(sorted(Y._da_xong())),)).fetchone()[0]


def tinh_trang():
    return {'bat': bat(), 'chay': duoc_chay(), 'moi_dem': MOI_DEM, 'toi_da': DANG_MO, 'mo': _dang_mo(nen.db()), **dem_qua()}


# ---------- Tạo việc, dùng chung cho duyệt tay và tự giao ----------
def viec_mo(d):
    """Việc chưa xong ở Duyệt việc, để so trùng."""
    return rows(d.execute("SELECT id,tieu,hoi FROM yc_muc WHERE tt IN('moi','hang','gui','tam') AND id NOT IN(SELECT value FROM json_each(?))", (json.dumps(sorted(Y._da_xong())),)))


def tao_viec(d, r, uid, hoi, tieu, tu=False, cung=()):
    """Gọi trong ghi(): việc và ngăn của mục đổi cùng nhau hoặc không đổi gì. uid None là hệ thống. cung: các mục khác cùng một chỗ, vào chung việc này."""
    v = yc_sua.them(uid, hoi, UU[r['muc']], 'hang', dau=DAU if tu else 'tay', tieu=tieu, loai='sua')
    d.execute("UPDATE kd_muc SET tt='viec',yc=?,ly='',tu_ly='',xong='',len_luc='',doi=?,doi_boi=?,tu_khoa=CASE WHEN ? THEN (SELECT khoa FROM yc_muc WHERE id=?) ELSE '' END WHERE id IN(SELECT value FROM json_each(?))", (v['id'], bay_gio(), uid, tu, v['id'], json.dumps([r['id'], *(k['id'] for k in cung)])))
    return v


def len_duoc(d, ids):
    """{số mục: '' là cho lên bản được, hoặc chữ nói vì sao chưa} của các việc tự giao chưa được cho lên. Đội báo đã sửa xong khi Sổ yêu cầu trên nhánh có dòng Chờ lên bản mang mã của việc."""
    xong = pl_git.bao_xong() | Y._da_xong()
    chua = 'Chưa đọc được đủ các nhánh trên GitHub nên chưa biết đội đã sửa xong chưa. Vài phút nữa xem lại' if pl_git.chua_doc() else 'Đội chưa báo đã sửa xong ở Sổ yêu cầu'
    return {r['id']: 'Việc này đã bị xóa ở Sổ yêu cầu' if r['tt'] in (None, 'xoa') else f"Việc này đang ở ngăn {Y.TT.get(r['tt'], 'khác')} nên chưa cho lên được" if r['tt'] not in ('hang', 'gui')
            else '' if r['yc'] in xong else chua
            for r in d.execute("""SELECT k.id,k.yc,m.tt FROM kd_muc k LEFT JOIN yc_muc m ON m.id=k.yc AND m.khoa=k.tu_khoa
                                  WHERE k.tt='viec' AND k.tu_khoa<>'' AND k.len_luc='' AND k.id IN(SELECT value FROM json_each(?))""", (json.dumps(ids),)).fetchall()}


def cho_len(uid, ids):
    """Chủ dự án duyệt lần hai: việc tự giao đã sửa xong ở nhánh được gộp và lên bản."""
    with ghi() as d:
        ly = len_duoc(d, ids)
        if len(ly) != len(ids):
            raise Loi('Danh sách vừa đổi. Tải lại rồi chọn lại')
        if chua := next(filter(None, ly.values()), ''):
            raise Loi(chua)
        ds = rows(d.execute('SELECT id,yc FROM kd_muc WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(ids),)))
        d.executemany('UPDATE kd_muc SET len_luc=? WHERE id=?', [(bay_gio(), r['id']) for r in ds])
        nhat_ky(uid, VIEC, 'Cho lên bản việc tự giao: ' + ', '.join(Y.ma(r['yc']) for r in ds))
    return {'so': len(ds)}


def lo_giao(ids):
    """ids: số các việc giao được, đã xếp thứ tự. -> (lô cho nút Giao khi chưa chọn gì, [số việc CRM tự tạo không nằm trong lô]). Việc CRM tự tạo phải giao riêng, chỉ còn loại đó thì mới lấy."""
    tu = {r['id'] for r in nen.db().execute(f"SELECT id FROM yc_muc WHERE khoa LIKE '{DAU}#%' AND tt IN('hang','gui') AND id IN(SELECT value FROM json_each(?))", (json.dumps(ids),))}
    co = [i for i in ids if i not in tu]
    return (co or ids)[:Y.MOI_LAN], [i for i in ids if i in tu] if co else []


def chua_cho_len():
    """Mã các việc tự giao chưa xong mà chủ dự án chưa cho lên bản, kể cả việc đã lưu tạm, loại trừ, xóa. ban-cat/chan_tu_giao.py dựa vào đây."""
    return [Y.ma(r['id']) for r in nen.db().execute(f"""SELECT id FROM yc_muc m WHERE khoa LIKE '{DAU}#%' AND id NOT IN(SELECT value FROM json_each(?))
        AND NOT EXISTS(SELECT 1 FROM kd_muc k WHERE k.tu_khoa=m.khoa AND k.len_luc<>'') ORDER BY id""", (json.dumps(sorted(Y._da_xong())),))]


# ---------- Mỗi đêm một lần ----------
def ghi_xong():
    """Sổ yêu cầu chỉ đổi khi lên bản, máy chủ mở lại: gọi lúc mở là biết việc xong từ lúc nào. Dòng chờ lên bản không tự có giờ xong."""
    xong = json.dumps(sorted(Y._da_xong()))
    goi = re.search(rb'src="[^"]*/goi/(\w+)', tep_web.trang())
    goi, ds = goi[1].decode() if goi else '', _cac_goi()
    with ghi() as d:
        if goi and (not ds or ds[-1][1] != goi):
            d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (GOI, json.dumps([*ds, [bay_gio(), goi]][-GIU_GOI:])))
        # mã YC của việc đã xóa có thể được dùng lại, nên việc tự giao phải khớp cả khóa
        d.execute("""UPDATE kd_muc SET xong=? WHERE tt='viec' AND xong='' AND yc IN(SELECT value FROM json_each(?))
                     AND (tu_khoa='' OR EXISTS(SELECT 1 FROM yc_muc m WHERE m.id=kd_muc.yc AND m.khoa=kd_muc.tu_khoa))""", (bay_gio(), xong))


def _cac_goi():
    """[[lúc bắt đầu dùng, mã gói giao diện của Trung tâm]], cũ trước."""
    return json.loads(_rieng(GOI) or '[]')


def gap_lai(luc, goi, xong):
    """Số đo lúc luc có đáng soát, giao lại sau khi việc xong không. Chỉ dùng cho việc đó, không dùng để đóng lỗi. Trang mở từ trước, còn chạy gói cũ hơn lúc xong, thì chưa tính. Không rõ gói nào thì tính."""
    if not luc or not xong:
        return True
    ds = _cac_goi()
    cu = max((i for i, (_, g) in enumerate(ds) if g == goi), default=None) if goi else None
    return luc > xong and not (cu is not None and any(tu <= xong for tu, _ in ds[cu + 1:]))


def _co_dung(ma, noi, xong):
    """Đường (không rõ đường thì màn) đó có người dùng sau lúc việc xong chưa. Không ai mở thì im lặng chưa chứng minh được gì."""
    duong, man = kd_soan.duong_trong(noi)[0], re.match(r'Màn ([a-z0-9-]+)', noi)
    if duong:
        c = suc_khoe.mo()
        try:
            suc_khoe.ghi(c)
            return bool(c.execute('SELECT 1 FROM duong WHERE ma=? AND gio>? AND lan>hong AND substr(duong,instr(duong,\' \')+1) IN(SELECT value FROM json_each(?)) LIMIT 1', (ma, xong[:13], json.dumps(sorted(duong)))).fetchone())
        finally:
            c.close()
    if not man:
        return False
    c = su_dung.mo()
    try:
        return bool(c.execute('SELECT 1 FROM dung WHERE ma=? AND man=? AND (ngay>? OR ngay=? AND gio>?) LIMIT 1', ('tt' if ma == 'trung-tam' else ma, man[1], xong[:10], xong[:10], int(xong[11:13]))).fetchone())
    finally:
        c.close()


def dong_loi():
    """Việc tự giao đã xong, IM ngày không gặp lại: đánh dấu Đã sửa. Trả các số Sổ lỗi vừa đóng."""
    ds = rows(nen.db().execute("""SELECT k.khoa,k.xong,m.id yc FROM kd_muc k JOIN yc_muc m ON m.khoa=k.tu_khoa AND m.id=k.yc WHERE k.tu_khoa<>'' AND k.tt='viec' AND k.khoa LIKE 'su_co-%' AND k.xong<>'' AND k.xong<=?
                                  AND m.id IN(SELECT value FROM json_each(?))""", (lui_ngay(IM), json.dumps(sorted(Y._da_xong())))))
    if not ds:
        return []
    ra, s = [], so_loi.mo()
    try:
        xong = {int(r['khoa'][6:]): r['xong'] for r in ds}
        dung = {r['id'] for r in s.execute('SELECT id,ma,noi FROM su_co WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(list(xong)),)).fetchall() if _co_dung(r['ma'], r['noi'], xong[r['id']])}
        s.execute('BEGIN IMMEDIATE')  # lỗi gặp lại đúng lúc này phải chờ, để thành Tái phát chứ không bị đè
        try:
            con = {r['id']: r['cuoi'] for r in s.execute("SELECT id,cuoi FROM su_co WHERE tt IN('moi','tai_phat') AND id IN(SELECT value FROM json_each(?))", (json.dumps([int(r['khoa'][6:]) for r in ds]),))}
            for r in ds:
                i = int(r['khoa'][6:])
                if i in dung and i in con and con[i] <= r['xong']:  # có gặp là không đóng, kể cả từ trang còn gói cũ
                    so_loi.danh_dau(s, i, 'da_sua', '', f"Chưa gặp lại {IM} ngày sau khi sửa ({Y.ma(r['yc'])})", giu_goi=False)
                    ra.append(i)
            s.execute('COMMIT')
        except BaseException:
            s.execute('ROLLBACK')
            raise
    finally:
        s.close()
    if ra:
        nhat_ky(None, VIEC, 'Chưa gặp lại nên tự đánh dấu Đã sửa ở Sổ lỗi, số ' + ', '.join(map(str, ra)))
    return ra


def chay(ngay, cac_ma):
    """cac_ma: các dự án đã xong lượt hai của đêm ngay. Trả các mã YC vừa tạo, None là không chạy. Dấu của đêm ghi cùng lần với việc nên chạy lại không giao thêm."""
    if not duoc_chay() or not bat() or dem_qua()['ngay'] == ngay:
        return None
    ghi_xong()
    dong_loi()
    ds = rows(nen.db().execute("SELECT * FROM kd_muc WHERE tt='chu'"))
    that = kd_soan.ma_that()
    if not that[0]:
        with ghi() as d:
            d.execute("UPDATE kd_muc SET tu_ly=? WHERE tt='chu' AND tu_ly<>?", (kd_soan.CHUA_DOC,) * 2)
        return None
    so = kd_soan.so_lieu(ds)
    kq = {r['id']: kd_soan.soan(r, cac_ma, that, so) if r['soat_luc'][:10] == ngay else 'Đêm nay chưa soi được dự án này, đêm sau xét tiếp' for r in ds}
    lam = sorted((r for r in ds if isinstance(kq[r['id']], dict)), key=lambda r: (kq[r['id']]['web'], r['muc'] != 'nguy', -kq[r['id']]['nguoi'], -kq[r['id']]['lan'], r['id']))
    mot, ra, ly = 0, [], {i: v for i, v in kq.items() if isinstance(v, str)}
    with ghi() as d:
        if not bat() or dem_qua()['ngay'] == ngay:
            return None
        con, mo = {r['id'] for r in d.execute("SELECT id FROM kd_muc WHERE tt='chu'")}, viec_mo(d)  # trong lúc soạn có người vừa duyệt tay, bỏ qua
        cho = max(0, DANG_MO - _dang_mo(d))
        for r in lam:
            v = kq[r['id']]
            if r['id'] not in con:
                continue
            if trung := K.trung({'khoa': r['khoa'], 'tieu': r['tieu'], 'cho': {'duong': v['duong']}}, mo):
                ly[r['id']] = f'Cùng chỗ với {trung} nên chưa giao thêm'
            elif len(ra) >= MOI_DEM:
                ly[r['id']] = f'Đêm qua đã tự giao đủ {MOI_DEM} việc, đêm sau xét tiếp'
            elif len(ra) >= cho:
                ly[r['id']] = f'Đang có {DANG_MO} việc tự giao chưa xong, xong bớt thì giao tiếp'
            elif v['nguoi'] == 1 and mot >= MOT_NGUOI:
                ly[r['id']] = f'Lỗi chỉ một người gặp thì mỗi đêm giao {MOT_NGUOI} việc, đêm sau xét tiếp'
            else:
                mot += v['nguoi'] == 1
                moi = tao_viec(d, r, None, v['hoi'], v['tieu'], True)
                mo.append({'id': moi['id'], 'tieu': v['tieu'], 'hoi': v['hoi']})
                ra.append(moi['ma'])
        d.executemany("UPDATE kd_muc SET tu_ly=? WHERE id=? AND tt='chu'", [(v, i) for i, v in ly.items()])
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (DEM, json.dumps({'ngay': ngay, 'viec': ra})))
        if ra:
            nhat_ky(None, VIEC, 'CRM tự giao: ' + ', '.join(ra))
    return ra
