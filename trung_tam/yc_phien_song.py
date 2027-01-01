"""Phiên Claude nào đang giữ chỗ, cho phần tự giao (yc_tu_giao.py): đếm vào trần cùng lúc và để không giao việc trùng chỗ sửa. Chỉ đọc, trừ bao_im gửi một tin chuông."""
import datetime as dt
import json
import re

from . import nen, phong_claude as P, pl_git, pl_luong as L, thong_bao, yc_bao, yc_duyet as Y, yc_giao_doi as G
from .nen import rows

HAN = 2  # giờ: phiên không báo nhịp, không đẩy mã quá bấy nhiêu thì thôi chờ, báo chuông một lần


def cac_yc(nhanh):
    """Mọi số YC trong tên nhánh."""
    return {int(m[1]) for m in re.finditer(r'(?:^|[/-])yc-(\d{1,9})(?=-|$)', nhanh)}


def tim():
    """({(phiên, lúc giao): [{id, hoi, uu}]} các phiên đang giữ chỗ, như vậy nhưng đã im quá HAN). Tính theo phiên, không theo ngăn: việc đang vướng hay vừa xong mà phiên còn báo thì vẫn giữ chỗ. Phiên người bấm tay mở cũng tính.
    Việc đã gọi mà chưa rõ kết quả cũng giữ chỗ, tới khi người giao xử lý."""
    d, treo, song, im = nen.db(), G.treo(), {}, {}
    nhip = {r['ma']: r for r in d.execute('SELECT ma,tt,nhan FROM pc_phien')}
    day = {}
    for ten, luc in (L._phan_ma() or {}).items():
        for i in cac_yc(ten):
            day[i] = max(day.get(i, ''), luc)
    cu = lambda **k: (dt.datetime.now() - dt.timedelta(**k)).isoformat(timespec='seconds')  # noqa: E731
    im_nhip, het = cu(minutes=P.IM), cu(hours=HAN)
    theo = {}
    for r in rows(d.execute("SELECT id,hoi,uu,phien,gui FROM yc_muc WHERE tt='gui' AND phien<>'' AND gui>=? OR id IN(SELECT value FROM json_each(?))", (cu(days=P.GIU_NGAY), json.dumps(list(treo))))):
        theo.setdefault((r['phien'], r['gui']) if r['phien'] else ('treo', treo[r['id']]), []).append(r)
    xong = Y._da_xong()
    for k, ds in theo.items():
        p = nhip.get(k[0].rsplit('/', 1)[-1])
        if k[0] != 'treo' and all(r['id'] in xong for r in ds):
            continue
        if k[0] == 'treo' or p and p['tt'] != 'xong' and p['nhan'] >= im_nhip:
            song[k] = ds
        elif not p or p['tt'] == 'chay':  # chưa báo lần nào, hoặc đang chạy mà mất tin
            (song if max([k[1], p['nhan'] if p else '', *(day.get(r['id'], '') for r in ds)]) >= het else im)[k] = ds
    return song, im


def bao_im(im, tu):
    """Mỗi phiên im một tin chuông. tu: lúc bật tự giao, phiên mở trước đó thì thôi."""
    biet = pl_git.bao_xong()
    for (phien, gui), ds in im.items():
        if gui >= tu and not all(r['id'] in biet for r in ds):
            ma = ', '.join(Y.ma(r['id']) for r in ds)
            thong_bao.bao('he_thong', yc_bao.nguoi_giao(), f'Phiên làm {ma[:80]} im quá {HAN} giờ', 'CRM không chờ phiên này nữa và giao việc tiếp theo. Mở phiên xem còn chạy không. Cần làm lại thì tự bấm Giao', 'so-yeu-cau?tab=duyet&ngan=gui', 'Xem việc', 'Sổ yêu cầu', khoa=f'tu-giao-im:{phien}:{gui}')
