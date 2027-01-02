"""Phiên Claude nào đang giữ chỗ, cho phần tự giao (yc_tu_giao.py): đếm vào trần cùng lúc và để không giao việc trùng chỗ sửa. Danh sách phiên đã mở: yc_phien_mo.py."""
import datetime as dt
import json
import re

from . import nen, phong_claude as P, pl_git, pl_luong as L, thong_bao, yc_bao, yc_duyet as Y, yc_giao_doi as G, yc_phien_mo as M
from .nen import ghi, rows
from .yc_phien_mo import HAN


def cac_yc(nhanh):
    """Mọi số YC trong tên nhánh."""
    return {int(m[1]) for m in re.finditer(r'(?:^|[/-])yc-(\d{1,9})(?=-|$)', nhanh)}


def don():
    """Bỏ phiên đã xong hoặc im quá GIU_NGAY ngày, thêm phiên giao từ bản trước chưa có trong danh sách. Không có gì đổi thì không ghi."""
    def con():
        return [{'phien': k[0], 'gui': k[1], 'viec': ds} for k, ds in sorted((k, ds) for nhom in tim() for k, ds in nhom.items()) if k[0] != 'treo']
    if con() != M.doc():
        with ghi():
            M.luu(con())


def tim():
    """({(phiên, lúc giao): [{id, hoi, uu}]} các phiên đang giữ chỗ, như vậy nhưng đã im quá HAN). Tính theo phiên, không theo ngăn: việc đang vướng, vừa xong hay đã rút về mà phiên chưa xong thì vẫn giữ chỗ. Riêng việc CRM tự đưa về vì phiên không đọc thì yc_nhan.py đã gỡ khỏi danh sách. Phiên người bấm tay mở cũng tính.
    Chỉ phiên tự báo xong, hoặc mọi việc của nó sổ đã ghi xong, mới trả chỗ ngay. Còn lại, kể cả phiên báo đang nghỉ hay chưa báo lần nào, thì coi như còn chạy tới khi im quá HAN.
    Việc đã gọi mà chưa rõ kết quả cũng giữ chỗ tới khi người giao xử lý; đã rút việc đó về thì giữ tới HAN."""
    d, treo, song, im = nen.db(), G.treo(), {}, {}
    nhip = {r['ma']: r for r in d.execute('SELECT ma,tt,nhan FROM pc_phien')}
    day = {}
    for ten, luc in (L._phan_ma() or {}).items():
        for i in cac_yc(ten):
            day[i] = max(day.get(i, ''), luc)
    cu = lambda **k: (dt.datetime.now() - dt.timedelta(**k)).isoformat(timespec='seconds')  # noqa: E731
    het, bo = cu(hours=HAN), cu(days=P.GIU_NGAY)
    theo = {(p['phien'], p['gui']): list(p['viec']) for p in M.doc()}
    for r in rows(d.execute("SELECT id,hoi,uu,phien,gui FROM yc_muc WHERE tt='gui' AND phien<>'' AND gui>=? ORDER BY id", (bo,))):
        ds = theo.setdefault((r['phien'], r['gui']), [])
        if all(v['id'] != r['id'] for v in ds):
            ds.append({k: r[k] for k in ('id', 'hoi', 'uu')})
    goi = {int(i): v['luc'] for i, v in G._dau().items() if int(i) in treo or v['luc'] >= het}
    chu = {r['id']: r for r in rows(d.execute('SELECT id,hoi,uu FROM yc_muc WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(list(goi)),)))}
    for i, luc in goi.items():
        song.setdefault(('treo', luc), []).append(chu.get(i) or {'id': i, 'hoi': '', 'uu': 3})
    xong = Y._da_xong()
    for k, ds in theo.items():
        p = nhip.get(k[0].rsplit('/', 1)[-1])
        if p and p['tt'] == 'xong' or all(r['id'] in xong for r in ds):
            continue
        tin = max([k[1], p['nhan'] if p else '', *(day.get(r['id'], '') for r in ds)])
        if tin >= bo:
            (song if tin >= het else im)[k] = ds
    return song, im


def bao_im(im, tu):
    """Mỗi phiên im một tin chuông. tu: lúc bật tự giao, phiên mở trước đó thì thôi."""
    biet = pl_git.bao_xong()
    for (phien, gui), ds in im.items():
        if gui >= tu and not all(r['id'] in biet for r in ds):
            ma = ', '.join(Y.ma(r['id']) for r in ds)
            thong_bao.bao('he_thong', yc_bao.nguoi_giao(), f'Phiên làm {ma[:80]} im quá {HAN} giờ', 'CRM không chờ phiên này nữa và giao việc tiếp theo. Mở phiên xem còn chạy không. Cần làm lại thì tự bấm Giao', 'so-yeu-cau?tab=duyet&ngan=gui', 'Xem việc', 'Sổ yêu cầu', khoa=f'tu-giao-im:{phien}:{gui}')
