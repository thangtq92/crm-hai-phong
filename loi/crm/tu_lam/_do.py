"""Số đo của từng việc tự làm, điều kiện nâng mức, tự hạ mức khi sai nhiều, đo phút làm tay. Con số ngưỡng lấy từ bảng mục 1 của TU-LAM-THAY.md."""
import datetime as dt

from ..core import Loi, bay_gio, chen, cong_ngay, hom_nay, nhat_ky, one, rows
from . import LOAI, SO, TAT_CA, CamLam, co_dong, duoc, ghi_hong, muc, rao, tat
from ._chay import _doc

NGAY = {2: 14, 3: 30}      # số ngày phải ở mức ngay dưới
IT_NHAT = 100              # số lần ở mức ngay dưới, ít hơn thì chưa kết luận được
GIU = .95                  # lên mức 2: người giữ nguyên từ ngần này
SAI = .01                  # lên mức 3: sai dưới ngần này
HA = {2: .05, 3: .01}      # sai quá ngần này trong 100 lần tự chạy gần nhất ở mức đang đứng thì tự về mức 1
DO_DU = 20                 # số lần đo thật trước khi tính giờ đỡ được
DO_LAU = 120               # phút: đo lâu hơn coi như quên bấm xong
BAO = 3                    # ngày: tin tự hạ mức còn nằm trên chuông
TEN_MUC = {1: 'Soạn sẵn', 2: 'Trong khung', 3: 'Tự làm hẳn'}


def _pt(a, b):
    return round(a / b * 100, 1) if b else None


def _dong(db):
    return {r['ma']: dict(r) for r in db.execute('SELECT * FROM tu_lam_viec')}


# ---------- Phút làm tay ----------
def phut_tay(db, ma):
    """Trung bình số phút làm tay, None khi chưa đo đủ."""
    n, tb = db.execute('SELECT COUNT(phut),AVG(phut) FROM tu_lam_gio WHERE viec=?', (ma,)).fetchone()
    return round(tb, 2) if n >= DO_DU else None


def bam_gio(db, v, uid, buoc):
    """buoc: bat_dau, xong, bo. Giờ do máy chủ tính. Trả {phut, bo}: bo là lý do lần đo này không được tính."""
    mo = one(db.execute('SELECT * FROM tu_lam_gio WHERE viec=? AND nguoi=? AND phut IS NULL', (v.ma, uid)))
    if buoc == 'bat_dau':
        if mo:
            raise Loi('Bạn đang đo dở một lần của việc này', 409)
        if phut_tay(db, v.ma) is not None:
            raise Loi(f'Đã đo đủ {DO_DU} lần, không cần đo thêm')
        chen(db, 'tu_lam_gio', dict(viec=v.ma, nguoi=uid, bat_dau=bay_gio()))
        return {'phut': None, 'bo': ''}
    if not mo:
        raise Loi('Bạn chưa bấm bắt đầu', 409)
    phut = (dt.datetime.now() - dt.datetime.fromisoformat(mo['bat_dau'])).total_seconds() / 60
    bo = 'Đã bỏ lần đo này' if buoc == 'bo' else f'Quá {DO_LAU} phút, có vẻ quên bấm xong nên không tính' if phut > DO_LAU else 'Đã đủ số lần đo' if phut_tay(db, v.ma) is not None else ''
    if bo:
        db.execute('DELETE FROM tu_lam_gio WHERE id=?', (mo['id'],))
        return {'phut': None, 'bo': bo}
    db.execute('UPDATE tu_lam_gio SET phut=? WHERE id=?', (round(phut, 2), mo['id']))
    if (tb := phut_tay(db, v.ma)) is not None:  # vừa đủ số: tính luôn cho các lần đã chạy trước đó
        db.execute("UPDATE tu_lam_dx SET phut=? WHERE viec=? AND phut IS NULL AND kq IN('giu','sua','tu_chay')", (tb, v.ma))
    return {'phut': round(phut, 2), 'bo': ''}


# ---------- Số đo, điều kiện ----------
def _o_muc(db, ma, m, tu):
    """Số của riêng thời gian đứng ở mức này: (lần người trả lời, lần giữ nguyên mà không sai, lần tự chạy, lần tự chạy bị sai)."""
    r = db.execute("""SELECT SUM(kq IN('giu','sua','bo')), SUM(kq='giu' AND sai=0), SUM(kq='tu_chay'), SUM(kq='tu_chay' AND sai=1)
        FROM tu_lam_dx WHERE viec=? AND muc=? AND luc>=? AND kq IN('giu','sua','bo','tu_chay')""", (ma, m, tu)).fetchone()
    return [i or 0 for i in r]


def dieu_kien(db, v, d=None):
    """Điều kiện lên mức kế: {toi, dat, ds:[{ten, nay, dat}]}. toi=None khi việc này không lên được nữa."""
    m, d = muc(db, v), d or one(db.execute('SELECT * FROM tu_lam_viec WHERE ma=?', (v.ma,)))
    if m >= v.toi_da:
        return {'toi': None, 'dat': False, 'ds': []}
    tu = d['muc_tu'] if d and d['muc_tu'] else ''
    ngay = (dt.datetime.now() - dt.datetime.fromisoformat(tu)).days if tu else 0
    lan, giu, chay, sai = _o_muc(db, v.ma, m, tu) if tu else (0, 0, 0, 0)
    ds = [dict(ten=f'Đủ {NGAY[m + 1]} ngày ở mức {m}', nay=f'{ngay} ngày', dat=ngay >= NGAY[m + 1])]
    if m == 1:
        ds += [dict(ten=f'Ít nhất {IT_NHAT} đề xuất đã có người trả lời', nay=f'{lan} lần', dat=lan >= IT_NHAT),
               dict(ten=f'Người giữ nguyên từ {GIU:.0%}', nay='Chưa có số' if not lan else f'{_pt(giu, lan):g}%'.replace('.', ','), dat=bool(lan) and giu / lan >= GIU)]
    else:
        ds += [dict(ten=f'Ít nhất {IT_NHAT} lần tự chạy', nay=f'{chay} lần', dat=chay >= IT_NHAT),
               dict(ten=f'Sai dưới {SAI:.0%}', nay='Chưa có số' if not chay else f'{_pt(sai, chay):g}%'.replace('.', ','), dat=bool(chay) and sai / chay < SAI),
               dict(ten='Sai thì hoàn lại được', nay='Có' if v.hoan else 'Chưa có', dat=bool(v.hoan))]
    return {'toi': m + 1, 'dat': all(x['dat'] for x in ds), 'ds': ds}


def tong_quan(db, u):
    """Mỗi việc người này có quyền một dòng số đo."""
    so = {r['viec']: dict(r) for r in db.execute("""SELECT viec, COUNT(*) de_xuat, SUM(kq='giu' AND sai=0) giu, SUM(kq IN('giu','sua','bo')) tra_loi, SUM(kq IN('giu','sua','tu_chay')) chay,
        SUM(kq='tu_chay') tu_chay, SUM(sai) sai, SUM(kq='hong') hong, SUM(kq='cho') cho, SUM(phut) phut FROM tu_lam_dx GROUP BY viec""")}
    do = {r['viec']: r['n'] for r in db.execute('SELECT viec, COUNT(phut) n FROM tu_lam_gio GROUP BY viec')}
    dang_do = {r[0] for r in db.execute('SELECT viec FROM tu_lam_gio WHERE nguoi=? AND phut IS NULL', (u['id'],))}
    dong, ra = _dong(db), []
    for v in SO.values():
        if not duoc(u, v):
            continue
        s, d, n = so.get(v.ma, {}), dong.get(v.ma), do.get(v.ma, 0)
        du = n >= DO_DU
        ra.append(dict(ma=v.ma, ten=v.ten, loai=LOAI[v.loai], muc=min(d['muc'], v.toi_da) if d else 1, toi_da=v.toi_da, tat=bool(d and d['tat']), ha_luc=d['ha_luc'] if d else '', ha_ly_do=d['ha_ly_do'] if d else '',
                       **{k: s.get(k) or 0 for k in ('de_xuat', 'giu', 'tra_loi', 'chay', 'tu_chay', 'sai', 'hong', 'cho')},
                       giu_pt=_pt(s.get('giu') or 0, s.get('tra_loi')), sai_pt=_pt(s.get('sai') or 0, s.get('chay')),
                       do=min(n, DO_DU), do_du=DO_DU, dang_do=v.ma in dang_do, gio=round((s.get('phut') or 0) / 60, 1) if du else None, quet=bool(v.tim), dk=dieu_kien(db, v, d)))
    return ra


# ---------- Đổi mức, tắt ----------
def nang(db, v, len_muc, uid):
    """Nơi gọi đã kiểm đây là chủ dự án."""
    m, dk = muc(db, v), dieu_kien(db, v)
    if dk['toi'] is None:
        raise Loi(f'Việc này chỉ được tới mức {v.toi_da}')
    if len_muc != m + 1:
        raise Loi('Mỗi lần chỉ lên một mức')
    if not dk['dat']:
        raise Loi('Chưa đủ điều kiện: ' + ', '.join(f"{x['ten'].lower()} (đang {x['nay'].lower()})" for x in dk['ds'] if not x['dat']))
    db.execute("UPDATE tu_lam_viec SET muc=?,muc_tu=?,ha_luc='',ha_ly_do='' WHERE ma=?", (len_muc, bay_gio(), v.ma))
    nhat_ky(db, uid, 'Nâng mức việc tự làm', f'{v.ten}: lên mức {len_muc}, {TEN_MUC[len_muc]}')


def ve_mot(db, v, uid, ly_do=''):
    """Về mức 1, số đo để lên mức tính lại từ đầu. uid=None là CRM tự hạ: ghi lại để báo chuông."""
    if muc(db, v) == 1:
        raise Loi('Việc này đang ở mức 1')
    db.execute('UPDATE tu_lam_viec SET muc=1,muc_tu=?,ha_luc=?,ha_ly_do=? WHERE ma=?', (bay_gio(), '' if uid else bay_gio(), '' if uid else ly_do, v.ma))
    nhat_ky(db, uid, 'Hạ mức việc tự làm', f"{v.ten}: về mức 1{', ' + ly_do if ly_do else ''}")


def dat_tat(db, ma, co, uid):
    co_dong(db, ma)
    if co == tat(db, ma) and ma == TAT_CA:
        return
    db.execute('UPDATE tu_lam_viec SET tat=?,tat_boi=?,tat_luc=? WHERE ma=?', (int(co), uid, bay_gio(), ma))
    nhat_ky(db, uid, 'Tắt việc tự làm' if co else 'Bật việc tự làm', 'Tất cả' if ma == TAT_CA else SO[ma].ten)


# ---------- Báo sai ----------
def _tu_ha(db, v):
    """Sai vượt ngưỡng thì về mức 1 ngay. Số lần còn ít cũng xét, vì hạ nhầm chỉ tốn công người bấm."""
    m = muc(db, v)
    if m == 1:
        return False
    tu = db.execute('SELECT muc_tu FROM tu_lam_viec WHERE ma=?', (v.ma,)).fetchone()[0]
    n, sai = db.execute("""SELECT COUNT(*), COALESCE(SUM(sai),0) FROM (SELECT sai FROM tu_lam_dx WHERE viec=? AND muc=? AND kq='tu_chay' AND luc>=? ORDER BY luc DESC, id DESC LIMIT ?)""", (v.ma, m, tu, IT_NHAT)).fetchone()
    if not n or sai / n <= HA[m]:
        return False
    ve_mot(db, v, None, f'sai {sai} trong {n} lần tự chạy gần nhất')
    return True


def bao_sai(db, v, r, uid, ly_do, hoan=False):
    """Ghi một lần chạy là sai, kèm hoàn lại nếu việc có cách hoàn. Trả {hoan, hoan_loi, ha}."""
    if db.execute("UPDATE tu_lam_dx SET sai=1,sai_ly_do=?,sai_boi=? WHERE id=? AND sai=0 AND kq IN('giu','sua','tu_chay')", (ly_do, uid, r['id'])).rowcount != 1:
        raise Loi('Chỉ báo sai được một lần, và chỉ với đề xuất đã chạy', 409)
    loi = ''
    if hoan and not v.hoan:
        loi = 'Việc này không hoàn lại được, phải sửa tay'
    elif hoan:
        db.execute('SAVEPOINT tu_lam')
        try:
            with rao(db):
                v.hoan(db, _doc(r))
            db.execute('UPDATE tu_lam_dx SET hoan=1 WHERE id=?', (r['id'],))
        except Exception as e:  # noqa: BLE001  hoàn không được thì vẫn giữ dấu sai
            db.execute('ROLLBACK TO tu_lam')
            loi = e.msg if isinstance(e, Loi) else str(e) if isinstance(e, CamLam) else 'Hoàn lại bị lỗi, phải sửa tay'
            if not isinstance(e, Loi):
                ghi_hong(v.ma, e)
        db.execute('RELEASE tu_lam')
    return {'hoan': hoan and not loi, 'hoan_loi': loi, 'ha': _tu_ha(db, v)}


def vua_ha(db):
    """Việc CRM vừa tự hạ mức, để đưa lên chuông: [{ma, ten, ha_luc, ha_ly_do}]."""
    ds = rows(db.execute("SELECT ma,ha_luc,ha_ly_do FROM tu_lam_viec WHERE ha_luc>=? AND ha_luc<>''", (cong_ngay(hom_nay(), -BAO),)))
    return [d | {'ten': SO[d['ma']].ten} for d in ds if d['ma'] in SO]
