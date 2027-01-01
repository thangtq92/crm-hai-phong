"""Việc giao cho agent đội Marketing, Media, Quảng cáo chạy ở Trợ lý chuyên môn của dự án, không đi đường đội phần mềm. Tệp này là lớp dưới: bảng nối yêu cầu với dự án và phép lọc cho các màn, lịch của đội phần mềm. Phần mở việc, hỏi trạng thái ở yc_tro_ly.py.

Nối theo yc_muc.khoa (không dùng lại), không theo số YC."""
import json
import logging
import os

from . import kho_sao, nen
from .nen import Loi, bay_gio, rows

DAU = 'tay:tl'  # phần đầu khóa của việc người duyệt tự giao trong nhóm: xóa thì giữ dấu, kẻo số YC dùng lại trùng với việc đã mở ở dự án

CHUA_RO = 'Chưa rõ dự án đã nhận chưa. Chờ dự án chạy lại, hoặc xóa rồi tạo việc mới'

MOC = 'yc_tro_ly_moc'  # dòng trong bảng rieng: lúc bản có phần này chạy lần đầu. Việc duyệt từ trước đó không tự mở, vì mở là tốn tiền AI
# Điều kiện SQL, t là yc_tro_ly, m là yc_muc: việc duyệt từ trước mốc hoặc không rõ ai giao, chưa ai bấm mở. Thiếu mốc thì coi là việc cũ
CU = f"(t.tt='cho' AND t.bam IS NULL AND m.tt='hang' AND (t.tk IS NULL OR m.doi<=COALESCE((SELECT gia_tri FROM rieng WHERE khoa='{MOC}'),'9')))"


TU_GIAO = 'yc_giao_tu'  # dòng trong bảng rieng: công tắc tự giao đội (yc_tu_giao.py)
VUA_PHUC = 'Dữ liệu vừa được khôi phục. Xem claude.ai/code rồi bật lại'


def khoi_tao():
    nen.db().executescript("""
-- tt: cho (chưa mở được) | mo (đang chạy ở dự án) | xong. tk: người giao. da: mã dự án, trống là chưa chọn được. moc: trạng thái đã báo trong chủ đề. ly: lý do đã báo. thu_luc: sớm nhất thử lại lúc nào. doi: lúc duyệt của lần thử trước. bam: người bấm mở việc không tự mở. da_gui: lúc gửi sang dự án mà chưa rõ kết quả, còn chữ này thì khóa sửa đề
CREATE TABLE IF NOT EXISTS yc_tro_ly(khoa TEXT PRIMARY KEY, ma TEXT NOT NULL, da TEXT NOT NULL DEFAULT '', tk INTEGER, phong INTEGER, goc INTEGER, tt TEXT NOT NULL DEFAULT 'cho', moc TEXT NOT NULL DEFAULT '', ly TEXT NOT NULL DEFAULT '',
  lan INTEGER NOT NULL DEFAULT 0, thu_luc TEXT NOT NULL DEFAULT '', doi TEXT NOT NULL DEFAULT '', luot INTEGER, duong TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, bam INTEGER, da_gui TEXT NOT NULL DEFAULT '') WITHOUT ROWID;""")
    co_moc = not nen.db().execute('INSERT OR IGNORE INTO rieng VALUES(?,?)', (MOC, bay_gio())).rowcount
    dau = kho_sao.doc(_tep()).get('ls')  # đọc dấu trước, lịch sử sau: tiến trình khác vừa ghi thêm thì dấu không lớn hơn
    # dữ liệu cũ hơn dấu ở ngoài: vừa khôi phục, kể cả bản sao từ trước khi có mốc. Có mốc mà mất dấu: chép sang máy khác. Chưa có cả hai: lần đầu chạy
    if co_moc if dau is None else dau > _ls():
        dat_moc()
    ghi_dau()


def _tep():
    """Dấu nằm ngoài CSDL, không vào gói sao lưu (kho_sao.goi_du_lieu chỉ lấy tệp .db), nên khôi phục bản cũ là thấy lệch. Trung tâm chưa có lệnh khôi phục, người phụ trách chép tệp bằng tay, nên phải tự nhận ra lúc mở máy."""
    return os.path.join(os.path.dirname(nen.DB_PATH), 'yc-tro-ly-dau.json')


def _ls():
    """Số dòng lịch sử duyệt lớn nhất: duyệt, bỏ duyệt, mở việc đều làm số này tăng."""
    return nen.db().execute('SELECT COALESCE(MAX(id),0) FROM yc_ls').fetchone()[0]


def dat_moc():
    """Vừa khôi phục bản sao lưu: việc duyệt trước lúc này có thể đã làm rồi, hoặc đã bị bỏ sau bản sao. Không tự chạy lại, kể cả việc đã bấm mở.
    Tự giao đội cũng tắt: bản cũ không nhớ việc nào đã giao sau lúc sao lưu, để bật thì giao lần hai."""
    from . import thong_bao, yc_bao  # lớp trên, chỉ cần lúc khôi phục
    luc = bay_gio()
    with nen.ghi() as d:
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (MOC, luc))
        d.execute("UPDATE yc_tro_ly SET bam=NULL WHERE tt='cho'")
        r = d.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (TU_GIAO,)).fetchone()
        d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (TU_GIAO, json.dumps((json.loads(r[0]) if r else {}) | {'bat': False, 'dung': {'ly': VUA_PHUC, 'luc': luc}}, ensure_ascii=False)))
    logging.warning('Dữ liệu Trung tâm vừa được khôi phục: việc giao nhân sự AI duyệt từ trước chờ người bấm mở, tự giao đội đã tắt')
    thong_bao.bao('he_thong', yc_bao.nguoi_giao(), 'CRM đã dừng tự giao việc cho đội', VUA_PHUC, 'so-yeu-cau?tab=duyet&ngan=hang', 'Xem và bật lại', 'Sổ yêu cầu', khoa=f'tu-giao:{luc}')


def ghi_dau():
    try:
        if (n := _ls()) != kho_sao.doc(_tep()).get('ls'):
            kho_sao.ghi(_tep(), {'ls': n})
    except OSError:  # không ghi được dấu thì lần mở sau coi như vừa khôi phục: chỉ phải bấm tay, không tốn tiền
        logging.exception('Chưa ghi được dấu dữ liệu của việc giao nhân sự AI')


def chuyen_cu(vai):
    """Việc đã giao trong nhóm từ bản trước mà chưa ai nhận. Người giao chỉ lấy từ yc_muc.nguoi; người viết tin gốc của chủ đề có thể là người khác nên không dùng. vai: mã các agent làm việc ở dự án."""
    nen.db().execute("""INSERT OR IGNORE INTO yc_tro_ly(khoa,ma,tk,phong,goc,luc) SELECT m.khoa,c.ma,CASE m.nguon WHEN 'nv' THEN m.nguoi END,c.phong,c.tin,m.luc FROM ai_ca c JOIN yc_muc m ON 'yc:'||m.id=c.khoa
        WHERE c.doi='yc' AND c.tt='lam' AND m.tt IN('moi','hang','tam') AND m.phien='' AND c.ma IN(SELECT value FROM json_each(?))""", (json.dumps(sorted(vai)),))


def ids():
    """Số YC của mọi việc thuộc dự án, kể cả đã xong."""
    return {r[0] for r in nen.db().execute("SELECT m.id FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE m.tt<>'xoa'")}


def da_xong():
    return {r[0] for r in nen.db().execute("SELECT m.id FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE t.tt='xong'")}


def cua_du_an(ds):
    return ids() & set(ds)


def cho_bam():
    """Số YC của các việc duyệt từ trước mốc, chờ người duyệt bấm mở từng việc."""
    return {r[0] for r in nen.db().execute(f'SELECT m.id FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE {CU}')}


def chan(ds):
    """Nơi giao việc cho đội phần mềm gọi trước khi giao."""
    if co := sorted(cua_du_an(ds)):
        raise Loi(f"{', '.join(f'YC-{i}' for i in co[:5])}: việc này nhân sự AI làm ở dự án, không giao đội phần mềm", 409)


def gan(ds):
    """Gắn tl = {da, tt, duong, ly, thu: gọi dự án chưa được, CRM thử lại lúc này, trống là không có gì chờ, cu: chờ người duyệt bấm mở, duoi_ban: người giao chưa có hồ sơ ở dự án nên việc sẽ chạy dưới tên người duyệt} vào từng dòng đang hiện ở Duyệt việc, việc khác là None."""
    from .phong_marketing import NHA
    co = {r['id']: r for r in rows(nen.db().execute(f"SELECT m.id,{CU} cu,t.tt='cho' AND NOT EXISTS(SELECT 1 FROM thanh_vien v JOIN du_an a ON a.id=v.du_an_id WHERE v.tai_khoan_id=t.tk AND v.nguoi_id IS NOT NULL AND a.ma=COALESCE(NULLIF(t.da,''),?)) duoi,t.da,t.tt,t.duong,t.ly,CASE WHEN t.tt='cho' AND m.tt='hang' AND t.lan>0 AND t.doi=m.doi THEN t.thu_luc ELSE '' END thu,COALESCE(d.ten,'') ten FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa LEFT JOIN du_an d ON d.ma=t.da WHERE m.id IN(SELECT value FROM json_each(?))", (NHA, json.dumps([r['id'] for r in ds]))))}
    for r in ds:
        v = co.get(r['id'])
        r['tl'] = v and {'da': v['ten'] or v['da'], 'tt': v['tt'], 'duong': f"/{v['da']}/{v['duong']}" if v['duong'] else '', 'ly': v['ly'], 'thu': '' if v['cu'] else v['thu'], 'cu': bool(v['cu']), 'duoi_ban': bool(v['duoi'])}
    return ds
