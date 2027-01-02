"""Đội đã đọc việc vừa giao chưa. Claude báo mở được phiên chưa có nghĩa là đội đọc được việc: khóa đọc có thể bị từ chối, lịch có thể dừng giữa chừng.

Cột yc_muc.nhan, chỉ có nghĩa ở ngăn 'gui': '' chờ đội đọc; giờ ISO là lúc đúng phiên đó đọc; 'mo' có máy không khai phiên đã đọc; 'la' đã báo chuông là chưa rõ; 'bo' không theo dõi (việc chép lệnh tay, việc giao từ bản trước).
Cột theo: link phiên mà bản mã có phần này đã giao; khác phien là do bản cũ giao, yc_duyet.khoi_tao đổi thành 'bo'. Cột ve: '<giờ> <link>' của phiên vừa bị đưa về vì không đọc, để nhận ra khi nó đọc trễ.
Mã phiên do máy gọi tự khai, nhưng chỉ tính khi khóa đọc đúng. Quá HAN phút không ai đọc thì việc về Chờ đội nhận. Mỗi lần giao là một phiên tốn tiền nên phần tự giao (yc_tu_giao.py) chỉ giao lại đúng một lần, xem TU_GIAO; lần sau nữa chờ người bấm."""
import datetime as dt
import json
import logging
import sqlite3

from . import goi_thue, khoa_noi_dung, nen, yc_bao, yc_duyet as Y, yc_ls_ghi as G, yc_phien_mo
from .nen import bay_gio, ghi, nhat_ky, rows

HAN = 15  # phút chờ đội đọc việc. Câu trong js/yc-giao-doi.js ghi cùng số này
LINK = 'https://claude.ai/code/'  # yc_giao_doi.py luôn ghi link dạng LINK + session_<mã>; không biết mã thì chỉ có phần trước dấu gạch chéo cuối

O, GIU_PHIEN = 'yc_nhan_phien', 50  # ô trong bảng rieng: {link phiên: giờ đọc} của phiên đọc trước khi có việc mang link đó

# Câu điều kiện SQL trên yc_muc: máy còn được tự giao việc này. Chưa giao lần nào, hoặc mới giao đúng một lần rồi chính CRM đưa về vì không ai đọc.
# Câu của sổ mà đội hỏi lại thì lượt giao trước lần hỏi đó không tính. Một tham số: việc bị đưa về trước giờ này mới tính, để phiên đọc trễ kịp lấy lại việc
_LUOT = "(SELECT COUNT(*) FROM yc_ls l WHERE l.khoa=yc_muc.khoa AND l.den='gui' AND NOT (l.nguon='so' AND l.id<(SELECT COALESCE(MAX(x.id),0) FROM yc_ls x WHERE x.khoa=l.khoa AND x.den='moi')))"
_TU_VE = "(SELECT l.tu='gui' AND l.den='hang' AND l.boi IS NULL FROM yc_ls l WHERE l.khoa=yc_muc.khoa ORDER BY l.id DESC LIMIT 1)"
TU_GIAO = f"({_LUOT}=0 OR ve<>'' AND substr(ve,1,19)<=? AND {_LUOT}=1 AND {_TU_VE})"


def link(khai):
    return LINK + khai['phien'] if khai.get('phien') else ''


def phien_cu(r):
    return r['ve'][20:]


def da_doc(khai, ids):
    """Một máy cầm đúng khóa vừa đọc các việc ids. khai: khoa_noi_dung.khai. Ghi hỏng thì bỏ qua, lượt đọc việc vẫn phải chạy."""
    cua, so = link(khai), json.dumps(ids)
    try:
        if cua:
            _dung_phien(cua, so)
        elif khai.get('may') != 'may':  # 'may' là máy của người, không phải phiên trên cloud
            _khong_khai(so)
    except sqlite3.Error:
        logging.warning('Không ghi được lúc đội đọc việc', exc_info=True)


def _khong_khai(so):
    dk = "tt='gui' AND phien<>'' AND nhan='' AND id IN(SELECT value FROM json_each(?))"
    if nen.db().execute(f'SELECT 1 FROM yc_muc WHERE {dk} LIMIT 1', (so,)).fetchone():
        with ghi() as c:
            c.execute(f"UPDATE yc_muc SET nhan='mo' WHERE {dk}", (so,))


def _dung_phien(cua, so):
    """Việc của phiên này thì ghi giờ đọc. Việc đã bị đưa về vì phiên này đọc trễ: chưa ai đụng tới thì trả lại cho phiên, không thì chỉ báo để khỏi làm trùng."""
    from . import yc_giao_doi  # tệp đó nạp yc_tu_xa, yc_tu_xa gọi vào đây
    cau = """SELECT id,khoa,nguon,tt,doi,sua,ve,hoi,uu FROM yc_muc WHERE id IN(SELECT value FROM json_each(?)) AND (tt='gui' AND phien=? AND nhan IN('','mo','la') OR tt IN('hang','gui') AND ve<>'' AND substr(ve,21)=?)"""
    if not nen.db().execute(cau, (so, cua, cua)).fetchone():
        return _nho(cua)
    luc, ma = bay_gio(), lambda ds: [Y.ma(r['id']) for r in ds]
    with ghi() as c:
        ds = rows(c.execute(cau, (so, cua, cua)))
        tre = [r for r in ds if phien_cu(r) == cua]
        giu = yc_giao_doi.dang_giao([r['id'] for r in tre])
        lai = [r for r in tre if r['tt'] == 'hang' and max(r['doi'], r['sua']) < r['ve'][:19] and r['id'] not in giu]
        trung = [r for r in tre if r not in lai]
        c.execute("UPDATE yc_muc SET nhan=? WHERE tt='gui' AND phien=? AND nhan IN('','mo','la') AND id IN(SELECT value FROM json_each(?))", (luc, cua, so))
        c.execute("UPDATE yc_muc SET tt='gui',gui=?,phien=?,theo=?,nhan=? WHERE id IN(SELECT value FROM json_each(?))", (luc, cua, cua, luc, json.dumps([r['id'] for r in lai])))
        c.execute("UPDATE yc_muc SET ve='' WHERE id IN(SELECT value FROM json_each(?))", (json.dumps([r['id'] for r in tre]),))
        G.ghi_doi(c, lai, 'gui', None, luc)
        if trung:  # phiên cũ vẫn sống và đã thấy việc: giữ chỗ lại, để không mở thêm phiên chồng lên nó
            yc_phien_mo.them(cua, luc, trung)
        if lai:
            nhat_ky(None, 'Sổ yêu cầu', 'Đội đọc trễ, trở lại Đã giao đội: ' + ', '.join(ma(lai)))
    giu = yc_giao_doi.dang_giao([r['id'] for r in lai])  # có người bấm Giao đúng lúc đang ghi
    trung += [r for r in lai if r['id'] in giu]
    if lai := [r for r in lai if r['id'] not in giu]:
        yc_bao.doi_doc_tre(ma(lai))
    if trung:
        yc_bao.phien_cu_doc(ma(trung), cua, 'hang' if all(r['tt'] == 'hang' for r in trung) else 'gui')


def _da_nho(c):
    r = c.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (O,)).fetchone()
    try:
        d = json.loads(r[0]) if r else {}
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def _nho(cua):
    """Phiên đọc mà chưa việc nào mang link của nó: có thể CRM chưa kịp ghi link. Nhớ lại để soi() không coi là chưa đọc."""
    d = nen.db()
    if cua in _da_nho(d) or d.execute('SELECT 1 FROM yc_muc WHERE phien=? LIMIT 1', (cua,)).fetchone():
        return
    with ghi() as c:
        moi = sorted((_da_nho(c) | {cua: bay_gio()}).items(), key=lambda v: str(v[1]))[-GIU_PHIEN:]
        c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (O, json.dumps(dict(moi))))


def _qua_han(c, xong):
    """Việc đã giao quá HAN phút mà chưa biết đội đọc chưa. bao: phiên đó đã báo tiến độ về Phòng Claude."""
    moc = (dt.datetime.now() - dt.timedelta(minutes=HAN)).isoformat(timespec='seconds')
    return rows(c.execute("""SELECT id,khoa,nguon,tt,gui,phien,nhan,EXISTS(SELECT 1 FROM pc_phien p WHERE m.phien IN(?||p.ma,?||replace(p.ma,'cse_','session_'))) bao
        FROM yc_muc m WHERE tt='gui' AND gui<>'' AND gui<=? AND nhan IN('','mo') AND phien<>'' AND id NOT IN(SELECT value FROM json_each(?)) ORDER BY id""", (LINK, LINK, moc, xong)))


def rut(uid, ids, thay):
    """Người bấm đưa việc về Chờ đội nhận. thay: {id: (gui, phien, nhan)} lúc xét, dòng nào đổi từ đó thì bỏ qua. Nhả chỗ của phiên cũ và ghi ve như soi(), nên giao lại được và phiên đó đọc trễ thì nhận ra. Trả số việc."""
    from . import yc_giao_doi
    luc, giu = bay_gio(), yc_giao_doi.dang_giao(ids)
    with ghi() as c:
        ds = [r for r in rows(c.execute("SELECT id,khoa,nguon,tt,gui,phien,nhan FROM yc_muc WHERE tt='gui' AND id IN(SELECT value FROM json_each(?)) ORDER BY id", (json.dumps(ids),)))
              if (r['gui'], r['phien'], r['nhan']) == thay.get(r['id']) and r['id'] not in giu]
        if ds:
            c.execute("UPDATE yc_muc SET tt='hang',gui='',ve=CASE WHEN phien LIKE ? THEN ?||' '||phien ELSE '' END,phien='',nhan='' WHERE id IN(SELECT value FROM json_each(?))", (LINK + '_%', luc, json.dumps([r['id'] for r in ds])))
            G.ghi_doi(c, ds, 'hang', uid, luc)
            yc_phien_mo.nha({(r['phien'], r['id']) for r in ds})
            nhat_ky(uid, 'Sổ yêu cầu', 'Đưa việc chưa ai làm về Chờ đội nhận: ' + ', '.join(Y.ma(r['id']) for r in ds))
    return len(ds)


def soi():
    """Vòng của thong_bao gọi mỗi phút. Không ai đọc: về Chờ đội nhận. Không chắc: giữ ngăn, báo một lần để người giao tự xem."""
    if goi_thue.LA_KHACH:
        return
    from . import yc_tu_giao, yc_tu_xa  # các tệp đó gọi lại tệp này
    xong = json.dumps(sorted(Y._da_xong()))
    if not _qua_han(nen.db(), xong):  # phần lớn các phút: không giữ khóa ghi
        return
    noi = khoa_noi_dung.cua(yc_tu_xa.DOC.o)['noi']
    # Phiên đã dùng được khóa mà việc chưa có giờ đọc (đọc trước lúc CRM ghi xong link, hoặc lần ghi đó hỏng): không chắc là chưa đọc, không được đưa về
    da_vao = {LINK + r['phien'] for r in noi if r['kq'] == khoa_noi_dung.TOT and r.get('phien')} | set(_da_nho(nen.db()))
    tu_choi = max((r['luc'] for r in noi if r['kq'] != khoa_noi_dung.TOT and not r['la']), default='')  # máy lạ gửi khóa bậy thì không đổ cho khóa của đội
    chua_gan = max((r['luc'] for r in noi if r['kq'] == 'giu_cho' and r.get('may')), default='')  # môi trường chưa gắn khóa là ca hay gặp nhất. Chữ giữ chỗ công khai trong mã nên chuông ghi rõ là chưa xác minh
    ve, la, doc, luc = [], [], [], bay_gio()
    with ghi() as c:
        for r in _qua_han(c, xong):  # xem lại khi đã giữ khóa ghi, để không đè lên việc người vừa đổi
            (doc if r['bao'] else ve if r['nhan'] == '' and r['phien'].startswith(LINK) and r['phien'] not in da_vao else la).append(r)
        so = lambda ds: json.dumps([r['id'] for r in ds])  # noqa: E731
        c.execute('UPDATE yc_muc SET nhan=? WHERE id IN(SELECT value FROM json_each(?))', (luc, so(doc)))
        c.execute("UPDATE yc_muc SET nhan='la' WHERE id IN(SELECT value FROM json_each(?))", (so(la),))
        c.execute("UPDATE yc_muc SET tt='hang',gui='',ve=?||' '||phien,phien='',nhan='' WHERE id IN(SELECT value FROM json_each(?))", (luc, so(ve)))  # giữ doi để việc không mất chỗ trong hàng
        G.ghi_doi(c, ve, 'hang', None, luc)
        if ve:
            yc_phien_mo.nha({(r['phien'], r['id']) for r in ve})
            nhat_ky(None, 'Sổ yêu cầu', f'Quá {HAN} phút đội không đọc việc, tự đưa về Chờ đội nhận: ' + ', '.join(Y.ma(r['id']) for r in ve))
    if ve:
        con = {r['id'] for r in nen.db().execute(f'SELECT id FROM yc_muc WHERE {TU_GIAO} AND id IN(SELECT value FROM json_each(?))', (luc, so(ve)))}
        tu = yc_tu_giao.dang_bat() and not yc_tu_giao.vuong()  # đang vướng khóa thì nhịp tới tự giao tắt, không hứa
        for lai in (True, False):  # việc máy còn được giao lại và việc phải chờ người: hai câu dặn khác nhau
            if ds := [r for r in ve if (r['id'] in con) is lai]:
                yc_bao.doi_khong_doc([Y.ma(r['id']) for r in ds], HAN, [Y.ma(r['id']) for r in ds if tu_choi >= r['gui']], not lai, lai and tu, [Y.ma(r['id']) for r in ds if tu_choi < r['gui'] <= chua_gan])
    if la:
        yc_bao.doi_chua_ro([Y.ma(r['id']) for r in la])
