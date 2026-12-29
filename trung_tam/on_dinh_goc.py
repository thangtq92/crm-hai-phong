"""Tìm nguyên nhân của một vụ việc từ số đã đo: bản vừa lên, đường API chiếm nhiều thời gian, lượt gọi tăng vọt, lỗi mới xuất hiện, chương trình giữ RAM. Chỉ đọc.
Chỉ nêu điều có số chứng minh. 'ro' là số đo chỉ thẳng vào, 'ngo' là trùng lúc, cần người xem lại."""
import datetime as dt
import json
import re
import statistics

from . import golive, nen
from .cau_truc_da import _ten_do

GAN = 120  # phút: bản lên trong khoảng này trước vụ việc thì đáng ngờ
CHIEM, VOT, IT = .3, 3, 20  # phần thời gian một đường phải chiếm; gấp mấy lần ngày thường là tăng vọt; dưới ngần này lượt thì chưa kết luận
CHAM, NANG = 800, 300_000  # ms: một lượt thế này là chậm; một giờ tốn ngần này là việc nặng
SAT_TRAN = 8000  # ms: Trung tâm chờ dự án tối đa 10 giây
LAP_LAN, LAP_GAP, LAP_GIO = 300, 5, 6  # một giờ từ 300 lượt và gấp 5 lần mức giữa của ít nhất 6 giờ khác
TAI = {'cpu', 'ram', 'web', 'tat', 'loi', 'tep', 'sap', 'lap'}  # loại liên quan tới lượt dùng
TINH = 'Tệp giao diện, ảnh'


def gio(s):
    return dt.datetime.fromisoformat(s[:19])


def giay(ms):
    return f'{ms / 1000:.1f} giây'.replace('.', ',') if ms >= 1000 else f'{ms:.0f} ms'


def so(n):
    return f'{n:,.0f}'.replace(',', '.')


def cac_ban():
    """[(giờ lên, số bản, tóm tắt)]"""
    p, ra = golive.tep_nguon(), []
    if p:
        with open(p, encoding='utf-8') as f:
            for b in golive.doc_chu(f.read()):
                m = re.search(r'(\d+)/(\d+)/(\d{4})\D+(\d+):(\d+)', b['luc'])
                if m:
                    ng, th, nam, g, ph = map(int, m.groups())
                    ra.append((dt.datetime(nam, th, ng, g, ph), b['so'], b['tom']))
    return ra


def ban_do(d):
    """{(vùng, 'GET /api/x'): (tệp, dòng)} từ thẻ Cấu trúc mã; chưa đọc xong thì trống."""
    return {(k.split(' ', 1)[0], _ten_do(k)): (v['tep'], v['dong']) for k, v in d['chay'].items()} if d else {}


def cho_ma(kho, ma, duong):
    """Đường API này viết ở tệp nào, tệp đó đang có điểm yếu gì."""
    v = next((kho['do'][k] for k in ((ma, duong), ('tt' if ma == 'trung-tam' else 'loi', duong)) if k in kho['do']), None)
    if not v:
        return {}
    yeu = [f"{p['ten']}: {r['ct'] or r['so']}" for p in kho['d']['phep'] if p['k'] in ('lap', 'ham_dai', 'chua_kiem', 'vong') for r in p['ds'] if r['tep'] == v[0]]
    return dict(tep=v[0], dong=v[1], yeu=yeu[:3])


def nang_nhat(c, tu, den):
    """Đường tốn thời gian nhất trong khoảng đó, so với trung bình một giờ của bảy ngày trước. None nếu ít số."""
    a, b = tu.strftime('%Y-%m-%dT%H'), den.strftime('%Y-%m-%dT%H')
    ds = c.execute('SELECT ma,duong,SUM(lan) lan,SUM(tong) tong,MAX(lau) lau,SUM(hong) hong,COUNT(*) gio FROM duong WHERE gio>=? AND gio<=? AND duong NOT LIKE ? GROUP BY ma,duong ORDER BY tong DESC', (a, b, '%' + TINH)).fetchall()
    tong = sum(r['tong'] for r in ds)
    if not ds or not tong:
        return None, ds
    r = ds[0]
    truoc = c.execute('SELECT SUM(lan) lan,COUNT(*) gio FROM duong WHERE ma=? AND duong=? AND gio>=? AND gio<?', (r['ma'], r['duong'], (tu - dt.timedelta(days=7)).strftime('%Y-%m-%dT%H'), a)).fetchone()
    thuong = truoc['lan'] / truoc['gio'] if truoc['gio'] and truoc['gio'] >= 3 else None
    return dict(ma=r['ma'], duong=r['duong'], lan=r['lan'], tb=r['tong'] / r['lan'], phan=r['tong'] / tong, nang=r['tong'] / r['lan'] >= CHAM or r['tong'] / r['gio'] >= NANG, gap=r['lan'] / r['gio'] / thuong if thuong else None), ds


def tim(c, s, kho, loai, tu, den):
    """[{chu, chac: ro|ngo, tep?, dong?, yeu?}] cho một vụ việc. s: Sổ lỗi đang mở; tu, den: datetime."""
    ra = []
    for luc, ban, tom in kho['ban']:
        p = (tu - luc).total_seconds() / 60
        if -1 <= p <= GAN and loai not in ('ssl', 'mk', 'dia'):
            ra.append(dict(chac='ngo', chu=f"Bản {ban} vừa lên lúc {luc:%H:%M}, {'ngay lúc đó' if p < 1 else f'trước đó {p:.0f} phút'}" + (f': {tom[:120]}' if tom else '')))
    if loai in TAI:
        n, ds = nang_nhat(c, tu, den)
        vot = n and n['gap'] and n['gap'] >= VOT
        if n and n['lan'] >= IT and n['phan'] >= CHIEM and (vot or n['nang']):  # chiếm phần lớn mà vẫn nhẹ, vẫn như ngày thường thì không phải thủ phạm
            ra.append(dict(chac='ro' if vot else 'ngo', duong=n['duong'], ma=n['ma'], **cho_ma(kho, n['ma'], n['duong']),
                           chu=f"{n['duong']} ({kho['ten'].get(n['ma'], n['ma'])}) chiếm {n['phan'] * 100:.0f}% thời gian xử lý: {so(n['lan'])} lượt, mỗi lượt {giay(n['tb'])}" + (f", số lượt gấp {n['gap']:.0f} lần ngày thường" if vot else '')))
        h = max(ds, key=lambda r: r['hong'], default=None)
        if h and h['hong'] and loai != 'lap':
            ra.append(dict(chac='ro' if loai == 'loi' else 'ngo', duong=h['duong'], ma=h['ma'], **cho_ma(kho, h['ma'], h['duong']), chu=f"{h['duong']} ({kho['ten'].get(h['ma'], h['ma'])}) hỏng {so(h['hong'])} trong {so(h['lan'])} lượt"))
        for r in s.execute('SELECT id,loai,noi,dau_tien FROM su_co WHERE dau_tien>=? AND dau_tien<=? ORDER BY lan DESC LIMIT 2', ((tu - dt.timedelta(minutes=30)).isoformat()[:19], den.isoformat()[:19])):
            ra.append(dict(chac='ngo', chu=f"Lỗi mới {r['loai']} ở {r['noi'][:80]}, gặp lần đầu lúc {r['dau_tien'][11:16]}", su_co=r['id']))
    if loai in ('ram', 'ram_tang', 'tat'):
        r = c.execute('SELECT them FROM may WHERE luc<=? ORDER BY luc DESC LIMIT 1', (den.isoformat()[:19],)).fetchone()
        rieng = {k: v for k, v in (json.loads(r['them']).get('rieng') or {}).items() if v} if r else {}
        if rieng:
            k = max(rieng, key=rieng.get)
            ra.append(dict(chac='ngo', chu=f"{kho['ten'].get(k, k)} giữ nhiều RAM nhất: {so(rieng[k])} MB trong {so(sum(rieng.values()))} MB của cả CRM"))
    if loai == 'dia' and kho['nang']:
        ten = dict(db='dữ liệu', media='ảnh, tệp tải lên', sao='bản sao lưu', log='nhật ký')
        o, k = max(((o, k) for o in kho['nang'] for k in ten), key=lambda r: r[0].get(r[1]) or 0)
        ra.append(dict(chac='ro', chu=f"Nặng nhất là {ten[k]} của {kho['ten'].get(o['ma'], o['ma'])}: {(o.get(k) or 0) / 2**30:.1f} GB".replace('.', ',')))
    return ra


def them_nang(c, kho, loai, tu, den):
    """Yếu tố làm vụ việc nặng thêm: chỉ nêu cái đo được trong lúc đó."""
    if loai not in TAI | {'ram_tang'}:
        return []
    ra, ng = [], kho['nguong']
    r = c.execute('SELECT MAX(cpu) cpu,MAX(ram) ram,MAX(dia) dia,MAX(trao) trao FROM may WHERE luc>=? AND luc<=?', ((tu - dt.timedelta(minutes=10)).isoformat()[:19], den.isoformat()[:19])).fetchone()
    for k, chu in (('cpu', 'CPU lên tới {}%, việc khác phải chờ'), ('ram', 'RAM lên tới {}%'), ('dia', 'Ổ đĩa đã dùng {}%, ghi chậm và dễ hỏng')):
        if r[k] is not None and k != loai and r[k] >= ng[k][0]:
            ra.append(chu.format(round(r[k])))
    if (r['trao'] or 0) >= 20:
        ra.append(f"Đang dùng ổ đĩa thay RAM ({r['trao']:.0f}%), chậm hơn RAM nhiều lần")
    if kho['nhan'] and kho['nhan'] <= 2:
        ra.append(f"Máy chủ chỉ có {kho['nhan']} nhân: vài việc nặng cùng lúc là hết sức")
    n = c.execute('SELECT COUNT(DISTINCT ma||duong) FROM duong WHERE gio>=? AND gio<=? AND lau>=?', (tu.strftime('%Y-%m-%dT%H'), den.strftime('%Y-%m-%dT%H'), SAT_TRAN)).fetchone()[0]
    if n:
        ra.append(f'{n} đường có lượt chờ quá {SAT_TRAN // 1000} giây, mỗi lượt giữ một chỗ xử lý')
    return ra


def goi_don(c, nay):
    """Đường bị gọi dồn trong 24 giờ qua: [{ma, duong, gio, lan, thuong}]. So với mức giữa các giờ có dùng của chính nó trong bảy ngày."""
    dau, hom = (nay - dt.timedelta(days=7)).strftime('%Y-%m-%dT%H'), (nay - dt.timedelta(days=1)).strftime('%Y-%m-%dT%H')
    ra = []
    for r in c.execute('SELECT ma,duong,MAX(lan) lan FROM duong WHERE gio>=? AND lan>=? AND duong NOT LIKE ? GROUP BY ma,duong ORDER BY lan DESC LIMIT 20', (hom, LAP_LAN, '%' + TINH)).fetchall():
        v = [(x['gio'], x['lan']) for x in c.execute('SELECT gio,lan FROM duong WHERE gio>=? AND ma=? AND duong=?', (dau, r['ma'], r['duong']))]
        g = max((x for x in v if x[0] >= hom), key=lambda x: x[1])[0]
        khac = [n for k, n in v if k != g]
        if len(khac) >= LAP_GIO and r['lan'] >= LAP_GAP * (giua := statistics.median(khac)):
            ra.append(dict(ma=r['ma'], duong=r['duong'], gio=g, lan=r['lan'], thuong=round(giua)))
    return ra[:5]


def day_o(c, tran):
    """Số ngày nữa ổ đĩa tới mức `tran` phần trăm, theo đà 14 ngày. None nếu chưa đủ số hoặc không tăng."""
    v = [r[0] for r in c.execute('SELECT MAX(dia) FROM may WHERE luc>=? AND dia IS NOT NULL GROUP BY substr(luc,1,10) ORDER BY substr(luc,1,10)', (nen.lui_ngay(14),))]
    if len(v) < 4:
        return None
    n, tx, ty = len(v), sum(range(len(v))), sum(v)
    doc = (n * sum(i * x for i, x in enumerate(v)) - tx * ty) / (n * sum(i * i for i in range(n)) - tx * tx)
    return max(0, round((tran - v[-1]) / doc)) if doc > .02 else None
