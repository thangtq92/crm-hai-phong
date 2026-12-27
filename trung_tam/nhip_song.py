"""Nhịp sống của hệ thống cho sa bàn điều hành ở màn Sức khỏe: từng 5 giây có bao nhiêu lượt gọi, chờ bao lâu, gửi đi bao nhiêu, ở dự án nào.

Đếm trong bộ nhớ (giữ 6 phút, không ghi đĩa). Lượt gọi không gồm ảnh và tệp giao diện, byte thì gồm. Phần phải đọc tệp (người đang dùng, bản sao lưu, cảnh báo, sự kiện, POS Cake) do một luồng nền
làm, và chỉ làm khi có người đang mở màn; API luôn trả ngay số gần nhất. Lượt gọi của chính sa bàn không tính vào số đo nào, để hệ thống yên thì thấy yên."""
import collections
import ctypes
import datetime as dt
import logging
import os
import shutil
import sqlite3
import threading
import time

from . import du_an, giam_sat, golive, nen, su_dung, suc_khoe
from .nen import Loi, bay_gio, hom_nay, lui_ngay, route

DUONG = '/tt/api/suc-khoe/nhip'
O = 5  # giây một ô đếm
SO_O = 60  # số ô đưa ra màn: 5 phút
CU = 10  # giây: phần đọc tệp cũ hơn thì nhờ luồng nền lấy lại
CU_POS = 300
TOI_DA_TIN = 16
_khoa = threading.Lock()
_o = {}  # ô thời gian -> {mã nơi: [lượt, hỏng, từ chối, byte, lượt có đo giờ, tổng ms]}
_may = collections.deque(maxlen=3)  # (lúc đo, CPU, RAM, ổ đĩa)
_cpu_truoc = (0, None)
_nen = {'luc': 0, 'luc_pos': 0, 'kq': None, 'pos': {}}  # kết quả của luồng nền
_goi_nen, _luong = threading.Event(), None


# ---------- Đếm ----------
def dem(duong, code, ms, byte):
    """Gọi sau mỗi yêu cầu, chỉ cộng số."""
    if duong == '/healthz':
        return
    ma, _, sau = (duong or '')[1:].partition('/')
    if ma in du_an._khai:
        do_gio = sau.startswith('api/') or not sau
    else:
        ma, do_gio = 'trung-tam', (duong or '').startswith('/tt/api/') or duong in ('/', '/admin')
    i = int(time.time() // O)
    with _khoa:
        if i not in _o:
            for k in [k for k in _o if k < i - SO_O - 12]:
                del _o[k]
            _o[i] = {}
        r = _o[i].setdefault(ma, [0] * 6)
        r[3] += byte
        if not do_gio and code < 400:  # mở một màn kéo theo vài chục ảnh và tệp giao diện: chỉ tính byte, đếm vào thì một người mở trang cũng thành đông
            return
        r[0] += 1
        r[1] += code >= 500
        r[2] += 400 <= code < 500
        if do_gio and code < 400:  # lượt bị từ chối ở cửa rất nhanh, gộp vào sẽ che chỗ chậm
            r[4] += 1
            r[5] += ms


def _gop(o, tu, den, ma=None):
    kq = [0] * 6
    for i in range(tu, den):
        for k, r in o.get(i, {}).items():
            if ma is None or k == ma:
                kq = [a + b for a, b in zip(kq, r)]
    return kq


def _tb(r):
    return round(r[5] / r[4]) if r[4] else None


# ---------- Sức máy ngay lúc này ----------
def _do_may():
    """CPU tính từ lần hỏi trước, nên giữ mốc riêng, không đụng mốc của vòng đo mỗi phút."""
    global _cpu_truoc
    with _khoa:
        nay = time.monotonic()
        if _may and nay - _may[-1][0] < O - 1:
            return _may[-1][1:]
        c, (luc, cu) = suc_khoe._cpu(), _cpu_truoc
        cpu = round(100 * (1 - (c[0] - cu[0]) / (c[1] - cu[1])), 1) if cu and nay - luc < 60 and c[1] > cu[1] else None
        _cpu_truoc = (nay, c)
        if os.name == 'nt':
            m = suc_khoe._Nho(dai=ctypes.sizeof(suc_khoe._Nho))
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            ram = 100 - m.con * 100 / m.tong
        else:
            with open('/proc/meminfo') as f:
                i = {a[0]: int(a[1].split()[0]) for a in (d.split(':') for d in f)}
            ram = 100 - i['MemAvailable'] * 100 / i['MemTotal']
        d = shutil.disk_usage(nen.DU_LIEU)
        _may.append((nay, cpu, round(ram, 1), round(100 - d.free * 100 / d.total, 1)))
        return _may[-1][1:]


# ---------- Luồng nền ----------
def _kho(ma):
    """Tệp dữ liệu nặng bao nhiêu, ghi lần cuối lúc nào, bản sao lưu mới nhất."""
    goc = os.path.join(nen.DU_LIEU, ma)
    try:
        s = os.stat(os.path.join(goc, 'crm.db'))
    except OSError:
        return None
    ghi = s.st_mtime
    try:
        ghi = max(ghi, os.stat(os.path.join(goc, 'crm.db-wal')).st_mtime)
    except OSError:
        pass
    sao = None
    try:
        ds = [t.stat() for t in os.scandir(os.path.join(goc, 'sao-luu')) if t.name.endswith(('.db', '.db.gz'))]
        sao = max(ds, key=lambda t: t.st_mtime, default=None)
    except OSError:
        pass
    return dict(byte=s.st_size, ghi=round(ghi), sao=sao and round(sao.st_mtime), sao_byte=sao and sao.st_size)


def _nguoi():
    """({mã nơi: số người đang dùng}, số người, [sự kiện đã gộp, không có tên ai])."""
    c = su_dung.mo()
    try:
        dang = {}
        for r in c.execute('SELECT p.tk_id,m.ma FROM phien p LEFT JOIN mo m ON m.id=(SELECT MAX(id) FROM mo WHERE phien=p.id) WHERE p.cuoi>=? ORDER BY p.cuoi DESC', (lui_ngay(su_dung.DANG / 1440),)):
            dang.setdefault(r['tk_id'], r['ma'])
        mo = c.execute('SELECT ma,man,COUNT(DISTINCT tk_id) n,MAX(luc) luc FROM mo WHERE luc>=? GROUP BY 1,2 ORDER BY 4 DESC LIMIT 8', (lui_ngay(1 / 24),)).fetchall()
    finally:
        c.close()
    ten = {'tt': 'Trung tâm', **{k: v['ten'] for k, v in du_an._khai.items()}}
    dem_ = collections.Counter('trung-tam' if m in (None, 'tt') else m for m in dang.values())
    return dem_, len(dang), [dict(luc=r['luc'], loai='mo', muc='', chu=f"{r['n']} người mở {su_dung._goi_ten(r['ma'], r['man'])}", noi=ten.get(r['ma'], r['ma'])) for r in mo]


def _ban_len():
    """Hai bản đưa lên gần nhất."""
    p, kq = golive.tep_nguon(), []
    if not p:
        return kq
    with open(p, encoding='utf-8') as f:
        ds = golive.doc_chu(f.read())
    for b in ds[:2]:
        try:
            luc = dt.datetime.strptime(b['luc'][:16], '%d/%m/%Y %H:%M').isoformat()
        except ValueError:
            continue
        kq.append(dict(luc=luc, loai='ban', muc='', chu=f"Lên bản {b['so']}", noi=b['tom'][:90]))
    return kq


GAN = {'mk': 'nguoi', 'sao': 'sao', 'hong': 'kho'}  # cảnh báo nằm ở nút nào trên sa bàn; không có ở đây thì ở máy chủ


def _doc_nen():
    c = suc_khoe.mo()
    try:
        cb = [dict(r) for r in c.execute("SELECT khoa,muc,tieu,mo,dong FROM canh_bao WHERE dong='' OR dong>=? ORDER BY mo DESC LIMIT 30", (lui_ngay(2),))]
        sap = [dict(r) for r in c.execute('SELECT tu,den,vi FROM sap WHERE den>=? ORDER BY tu DESC LIMIT 5', (lui_ngay(2),))]
        song = [[r['cpu'], r['ram'], r['dia']] for r in c.execute('SELECT cpu,ram,dia FROM may WHERE luc>=? ORDER BY luc DESC LIMIT 60', (lui_ngay(1 / 24)[:16],))][::-1]
    finally:
        c.close()
    kho = {m: k for m in ('trung-tam', *du_an._khai) if (k := _kho(m))}
    ten = {'trung-tam': 'Trung tâm', **{k: v['ten'] for k, v in du_an._khai.items()}}
    dang, tong, tin = _nguoi()
    tin += [dict(luc=dt.datetime.fromtimestamp(k['sao']).isoformat(timespec='seconds'), loai='sao', muc='tot', chu='Đã sao lưu', noi=ten[m]) for m, k in kho.items() if k['sao']]
    for r in cb:
        tin.append(dict(luc=r['mo'], loai='cb', muc=r['muc'], chu=r['tieu'], noi=''))
        if r['dong']:
            tin.append(dict(luc=r['dong'], loai='on', muc='tot', chu='Đã ổn lại: ' + r['tieu'], noi=''))
    tin += [dict(luc=r['den'], loai='cb', muc='canh', chu=f"Web dừng từ {r['tu'][11:16]}", noi=r['vi']) for r in sap] + _ban_len()
    mo = [dict(muc=r['muc'], tieu=r['tieu'], mo=r['mo'], nut=GAN.get(r['khoa'].partition('-')[0], 'may')) for r in cb if not r['dong']]
    return dict(cb=mo, song=song, kho=kho, dang=dict(dang), nguoi=tong, tin=sorted(tin, key=lambda t: t['luc'], reverse=True))


def _doc_pos():
    """Lần lấy đơn POS Cake gần nhất của từng dự án có nối. Hỏi thưa, dùng chung bộ nhớ với Tổng quan 360."""
    from . import toan_canh
    kq = {}
    for ma in list(du_an._khai):
        if du_an.dang_chay(ma):
            try:
                p = toan_canh._hoi(ma, hom_nay(), hom_nay()).get('pos')
                if p:
                    if p.get('luc'):
                        dt.datetime.fromisoformat(p['luc'])  # giờ sai dạng thì hỏng ở đây, không hỏng lúc trả số cho màn
                    kq[ma] = dict(luc=str(p.get('luc') or ''), loi=bool(p.get('loi')))
            except Loi:
                pass  # đang mở, đang chậm, bản cũ: lượt sau hỏi lại
    return kq


def _vong():
    while True:
        _goi_nen.wait()
        _goi_nen.clear()
        try:
            _nen['kq'], _nen['luc'] = _doc_nen(), time.monotonic()
            if not _nen['luc_pos'] or time.monotonic() - _nen['luc_pos'] > CU_POS:
                _nen['pos'], _nen['luc_pos'] = _doc_pos(), time.monotonic()
        except (OSError, sqlite3.Error, KeyError, ValueError):
            logging.warning('Chưa đọc được số cho sa bàn điều hành', exc_info=True)
            time.sleep(CU)


def _so_nen():
    """Số gần nhất của luồng nền. Lần mở đầu tiên chưa có gì thì chờ một nhịp rất ngắn, chưa xong thì lượt sau có."""
    global _luong
    if not _nen['kq'] or time.monotonic() - _nen['luc'] > CU:
        with _khoa:
            if not _luong:
                _luong = threading.Thread(target=_vong, daemon=True, name='nhip-song')
                _luong.start()
        _goi_nen.set()
    return _nen['kq'] or dict(cb=[], song=[], kho={}, dang={}, nguoi=None, tin=[])


# ---------- Cho màn hình ----------
def _tinh_trang(d, r, chay):
    """(mức, câu ngắn) của một dự án. d: dòng của du_an.danh_sach, r: số một phút qua."""
    if d['trang_thai'] == 'dang_mo':
        return 'canh', 'Đang mở'
    if not chay:
        return ('nguy', 'Đang không chạy') if d['bat'] else ('tat', 'Đang tắt')
    if r[1]:
        return 'nguy' if giam_sat.muc('loi', r[1]) == 'nguy' else 'canh', f'{r[1]} lượt hỏng'
    ms = _tb(r)
    if ms and r[4] >= 3 and ms > suc_khoe.CHAM:
        return 'nguy' if ms > suc_khoe.RAT_CHAM else 'canh', f'Chậm {ms / 1000:.1f} giây'.replace('.', ',')
    return 'tot', ''


def _pos(ds):
    if not ds:
        return None
    luc = max((p['luc'] for p in ds.values()), default='')
    phut = max((time.time() - dt.datetime.fromisoformat(p['luc']).timestamp()) / 60 if p['luc'] else 1e6 for p in ds.values())
    loi = any(p['loi'] for p in ds.values())
    return dict(luc=luc, ma=sorted(ds), muc='nguy' if phut > 1440 else 'canh' if loi or phut > 60 else 'tot', chu='Lâu chưa lấy đơn' if phut > 60 else 'Báo lỗi' if loi else '')


def so_lieu(chu):
    with _khoa:
        o = {i: {k: list(r) for k, r in v.items()} for i, v in _o.items()}
    nay, cpu_ram, n = int(time.time() // O), _do_may(), _so_nen()
    ds = du_an.danh_sach()
    noi = []
    for d in [dict(ma='trung-tam', ten='Trung tâm', bat=1, trang_thai='chay'), *(d for d in ds if d['trang_thai'] != 'thieu')]:
        p1 = _gop(o, nay - 12, nay, d['ma'])
        muc, chu_ = _tinh_trang(d, p1, d['trang_thai'] == 'chay')
        k = n['kho'].get(d['ma']) or {}
        noi.append(dict(ma=d['ma'], ten=d['ten'], logo=f"/tt/logo/{d['ma']}" if d['ma'] != 'trung-tam' and du_an.logo(d['ma']) else '', muc=muc, chu=chu_, phut=p1[0], hong=p1[1], ms=_tb(p1), byte=p1[3],
                        nam=_gop(o, nay - SO_O, nay, d['ma'])[0], nguoi=n['dang'].get(d['ma'], 0), o=[o.get(i, {}).get(d['ma'], [0] * 6) for i in range(nay - 3, nay)],
                        ghi=k.get('ghi'), sao=k.get('sao'), db=k.get('byte') if chu else None, sao_byte=k.get('sao_byte') if chu else None))
    tong = [_gop(o, i, i + 1) for i in range(nay - SO_O, nay)]
    p1, ng = _gop(o, nay - 12, nay), giam_sat.nguong()
    tin = n['tin'] if chu else [t for t in n['tin'] if t['loai'] not in ('mo', 'ban')]
    return dict(luc=bay_gio(), gio=round(time.time()), o=nay - 1, giay=O, chu=chu, noi=noi, phut=p1[0], chan=p1[2], hong=p1[1], ms=_tb(p1), byte=p1[3], vong=[r[:3] for r in tong], song_ms=[_tb(r) for r in tong],
                may=[dict(so=v, muc=giam_sat.muc(k, v, ng) if v is not None else 'tot') for k, v in zip(('cpu', 'ram', 'dia'), cpu_ram)], song=n['song'], nguoi=n['nguoi'], cb=n['cb'], tin=tin[:TOI_DA_TIN], pos=_pos(_nen['pos']), cham=suc_khoe.CHAM)


@route('GET', DUONG, vai=('chu', 'lanh_dao'))
def xem(x):
    """Lãnh đạo thấy như Chủ hệ thống, trừ dung lượng tệp dữ liệu, ai mở chức năng nào và các bản đã đưa lên."""
    return so_lieu(x.la('chu'))
