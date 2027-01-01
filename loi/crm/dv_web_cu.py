"""Đổi website: bỏ theo dõi các bài còn gắn với website nối trước đây, để đưa lên website đang nối. Chỉ Chủ hệ thống, gõ lại mật khẩu.

Chỉ đổi sổ của CRM. Không gọi sang website cũ: bài đang ở đó để nguyên, bài đã hẹn giờ ở đó vẫn tự đăng. Bài đã ghi Đã đăng thì vẫn là Đã đăng, kèm ngày đăng thật, vì đó là chuyện đã xảy ra và báo cáo đang tính; trang_cu giữ địa chỉ cũ để bài được đưa lên lần nữa.
Giữ nguyên mã riêng của bài: website mới chép từ website cũ sang thì CRM tìm ra đúng bài đó, và hỏi trước khi thay."""
import time

from . import dv_web as V, dv_web_gui as G
from .core import Loi, bay_gio, nhat_ky, rows
from .nguon import can_chu, can_mk

# Website một bài đang gắn: nơi bài nằm, hoặc nơi lệnh chưa rõ kết quả được gửi tới
NOI = "CASE WHEN w.wp_id IS NOT NULL THEN w.trang ELSE substr(w.y_dinh,instr(w.y_dinh,' ')+1) END"
TU = f"FROM dv_web w JOIN dv_bai b ON b.id=w.bai_id AND b.bo=0 WHERE (w.wp_id IS NOT NULL OR w.y_dinh<>'') AND {NOI}<>?"
DEM = "COUNT(*) so,COALESCE(SUM(w.y_dinh<>''),0) chua_ro,COALESCE(SUM(w.tt='hen' OR w.y_dinh LIKE 'hen %'),0) hen"
DAT = dict(trang='', wp_id=None, tt='', link='', hen='', loi='', nhac='', y_dinh='', cho=0, cm_goc='[]', cm_gui='[]', dd_gui=0, hen_lan=0, hen_toi=0, hen_bao='', luot='', dau_web=G.KHAC)


def dem(db, dia_chi):
    """[{dia_chi, so, chua_ro, hen}] các website cũ còn bài gắn vào. [] khi chưa nối website nào."""
    return rows(db.execute(f'SELECT {NOI} dia_chi,{DEM} {TU} GROUP BY 1 ORDER BY 2 DESC LIMIT 20', (dia_chi,))) if dia_chi else []


def cua_bai(w, dia_chi):
    """{dia_chi, chua_ro, hen} của website cũ mà bài này đang gắn, None khi không gắn."""
    if not dia_chi or not V.noi_cu(w, dia_chi):
        return None
    return dict(dia_chi=w['trang'] if w['wp_id'] else w['y_dinh'].split(' ')[1], chua_ro=bool(w['y_dinh']), hen=w['tt'] == 'hen' or w['y_dinh'].startswith('hen '))


def bo(x, b):
    """{id, mat_khau} một bài, hoặc {trang, mat_khau} mọi bài của website cũ đó -> {so, chu}."""
    can_chu(x)
    if not V.kho_that(x.db):
        raise Loi(V.CHAN_MAU, 403)
    can_mk(x)
    d = V.can_noi(x.db)['dia_chi']
    db, nay = x.db, time.time()
    if b.get('id') is not None:
        h, w = V.lay(x, b['id'])
        if not (cu := cua_bai(w, d)):
            raise Loi('Bài này không gắn với website cũ nào', 409)
        dk, a, cu = 'w.bai_id=?', (d, h['id']), cu['dia_chi']
    elif isinstance(b.get('trang'), str) and any(t['dia_chi'] == b['trang'] for t in dem(db, d)):
        cu = b['trang']
        dk, a = f'{NOI}=?', (d, cu)
    else:
        raise Loi('Không còn bài nào gắn với website này', 409)
    so = dict(db.execute(f'SELECT {DEM},COALESCE(SUM(w.chay>?),0) dang {TU} AND {dk}', (nay, *a)).fetchone())
    if so['dang'] == so['so']:
        raise Loi('Bài đang được gửi lên website. Chờ ít giây rồi làm lại', 409)
    chon = f'SELECT w.bai_id {TU} AND {dk} AND w.chay<=?'
    db.execute(f"INSERT INTO dv_nk(loai,doi_id,user_id,viec,nd,luc) SELECT 'bai',w.bai_id,?,'Bỏ theo dõi ở website cũ',?||CASE WHEN w.y_dinh<>'' THEN '. Lệnh cuối chưa rõ kết quả, website đó có thể đã có bài' ELSE '' END,? {TU} AND {dk} AND w.chay<=?", (x.user['id'], f'Bài ở {cu} để nguyên', bay_gio(), *a, nay))
    n = db.execute(f"UPDATE dv_web SET {','.join(k + '=?' for k in DAT)},trang_cu=?,updated=? WHERE bai_id IN({chon})", (*DAT.values(), cu, V._luc(), *a, nay)).rowcount
    nhat_ky(db, x.user['id'], 'Bỏ theo dõi ở website cũ', f"{cu}: {n} bài" + (f", {so['chua_ro']} bài chưa rõ kết quả" if so['chua_ro'] else ''))
    return dict(so=n, chu=f'Đã bỏ theo dõi {n} bài ở {cu}. Bài ở website đó vẫn giữ nguyên' + (f". Còn {so['dang']} bài đang gửi dở, chờ ít giây rồi làm lại" if so['dang'] else ''))
