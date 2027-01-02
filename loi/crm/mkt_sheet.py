"""Nạp bảng bài đăng, bảng YouTube và chi quảng cáo từ Google Sheet. Tải và lịch tự lấy nằm ở google_sheet.py, ở đây chỉ đọc cột.

Nạp lại không nhân đôi: bài khớp theo chủ đề trước, số thứ tự sau (chèn thêm dòng làm STT xô lệch vẫn đúng). Mỗi ô nhớ giá trị lần trước lấy từ Sheet (cột goc);
trong CRM đã sửa khác đi thì giữ bản CRM. Bài ghi Đã duyệt, Đã đăng trong Sheet phải qua đúng luật duyệt ở màn (marketing.tu_duyet): người nạp không duyệt được bài đó thì vào CRM ở Chờ duyệt."""
import datetime as dt
import json
import re

from . import google_sheet, page_so, quyen
from . import marketing as mk
from .doc_xlsx import TOI_DA_COT, TOI_DA_DONG, cac_bang_xlsx, doc_ngay_o, sach
from .core import Loi, bay_gio, bo_dau_cau, chen, hom_nay, nhat_ky, rows, sua

CHUNG = {'stt': 'stt', 'giai doan': 'giai_doan', 'nhanh': 'nhanh', 'muc tieu': 'muc_tieu', 'chu de con': 'chu_de', 'chu de': 'chu_de', 'media chung': 'link', 'media': 'link', 'tu lieu': 'link', 'ghi chu': 'ghi_chu'}
YT = {'stt': 'stt', 'ngay gio dang': 'hen', 'tai video': 'link', 'loai': 'loai', 'tieu de': 'tieu_de', 'mo ta': 'caption', 'danh sach phat': 'dsp', 'cai dat khi dang': 'cai_dat', 'trang thai': 'tt'}
CHI = {'ngay': ('ngay', 'date', 'ngay bat dau', 'ngay bao cao', 'bat dau bao cao', 'reporting starts', 'day'),
       'camp': ('ma camp', 'ma yeu cau', 'camp', 'chien dich', 'ten chien dich', 'ten camp', 'campaign', 'campaign name'),
       'chi': ('chi', 'chi phi', 'so tien da chi tieu', 'so tien da chi tieu vnd', 'so tien chi tieu', 'chi tieu', 'amount spent', 'amount spent vnd', 'cost')}
URL = re.compile(r'https://[^\s<>"\'\\`]+')
O_BAI, O_DANG = ('chu_de', 'link', 'giai_doan', 'nhanh', 'muc_tieu', 'loai', 'ghi_chu'), ('caption', 'tieu_de', 'dsp', 'cai_dat', 'hen')


# ---------- Đọc Sheet ----------
def _bang(nguon):
    """Từng tab: [(số dòng, {cột: chữ})]."""
    if isinstance(nguon, dict):
        for b in nguon.values():
            yield [(i, o) for i, d in enumerate(b[:TOI_DA_DONG], 1) if (o := {c: s for c, v in enumerate(d[:TOI_DA_COT]) if (s := sach(v))})]
    else:
        yield from cac_bang_xlsx(nguon)


def _link(s):
    m = URL.search(s or '')
    try:
        return mk.link(m[0].rstrip('.,;)')) if m else ''
    except Loi:
        return ''


def _hen(s, gio='11:30'):
    """'25/12/2026 11:30', '11:30 25/12', '20h 25/12/2026' hoặc số ngày của Excel -> 'YYYY-MM-DDTHH:MM'. Thiếu giờ thì dùng giờ đăng đầu tiên của kênh."""
    s = str(s or '').strip()
    if not s:
        return ''
    if re.fullmatch(r'\d{5}(\.\d+)?', s):
        t = dt.datetime(1899, 12, 30) + dt.timedelta(minutes=round(float(s) * 1440))
        return t.isoformat(timespec='minutes') if t.time() != dt.time() else f'{t:%Y-%m-%d}T{gio}'
    m = re.search(r'(?<!\d)([01]?\d|2[0-3])\s*(?::|h|g)\s*([0-5]\d)?(?!\d)', s, re.I)
    con = s.replace(m[0], ' ', 1).strip() if m else s
    n = next((v for p in re.split(r'\s+', con) if (v := doc_ngay_o(p.strip(',')))), '')
    if not n and (k := re.search(r'(?<!\d)(\d{1,2})[/-](\d{1,2})(?!\d)', con)):
        n = doc_ngay_o(f'{k[1]}/{k[2]}/{hom_nay()[:4]}')
    return f"{n}T{int(m[1]):02d}:{m[2] or '00'}" if n and m else f'{n}T{gio}' if n else ''


def _tt(s):
    b = bo_dau_cau(s or '')
    return 'Đã đăng' if 'da dang' in b or b in ('true', 'xong') or URL.search(s or '') else 'Đã duyệt' if 'da duyet' in b else 'Chờ duyệt' if 'cho duyet' in b else 'Chưa đăng'


def _giai_doan(s):
    b = bo_dau_cau(s)
    return next((g for g in mk.GIAI_DOAN if b and (b == bo_dau_cau(g) or b == bo_dau_cau(g[3:]) or b == g[0])), '')


def _bai_dang(dong):
    """Bảng bài đăng, tiêu đề 2 dòng: dòng trên có tên trang, dòng dưới có Caption, Đã đăng, Lịch đăng."""
    for i, (_, o) in enumerate(dong[:15]):
        cap = sorted(c for c, v in o.items() if bo_dau_cau(v).startswith('caption'))
        if not cap:
            continue
        tren = dong[i - 1][1] if i else {}
        cot = {CHUNG[b]: c for h in (tren, o) for c, v in h.items() if (b := bo_dau_cau(v)) in CHUNG}
        if 'chu_de' not in cot:
            continue
        nhom = []
        for j, c in enumerate(cap):
            het = cap[j + 1] if j + 1 < len(cap) else c + 5
            ten = next((tren[k] for k in range(c, (cap[j - 1] if j else -1), -1) if k in tren and bo_dau_cau(tren[k]) not in CHUNG), '')
            phu = {('tt' if b == 'da dang' else 'hen'): k for k in range(c + 1, het) if (b := bo_dau_cau(o.get(k, ''))) in ('da dang', 'lich dang')}
            if ten:
                nhom.append((ten, c, phu))
        kq, giu = [], {}
        for so, d in dong[i + 1:]:
            b = {k: d.get(c, '') for k, c in cot.items()}
            if not b['chu_de'] and not any(d.get(c) for _, c, _ in nhom):
                continue
            for k in ('giai_doan', 'nhanh'):  # ô gộp dọc chỉ có chữ ở dòng đầu
                giu[k] = b[k] = b.get(k) or giu.get(k, '')
            b['chu_de'] = (b['chu_de'] or f"Bài {b.get('stt') or so}")[:300]
            kenh = [dict(ten=t, nen='facebook', caption=d.get(c, ''), hen=d.get(p.get('hen'), ''), tt=_tt(d.get(p.get('tt'), '')), dang=_link(d.get(p.get('tt'), ''))) for t, c, p in nhom]
            kq.append({**b, 'giai_doan': _giai_doan(b['giai_doan']), 'link_goc': b.get('link', ''), 'link': _link(b.get('link', '')), 'loai': '',
                       'kenh': [k for k in kenh if k['caption'] or k['hen'] or k['tt'] == 'Đã đăng']})
        return kq
    return None


def _youtube(dong):
    for i, (_, o) in enumerate(dong[:15]):
        cot = {}
        for c, v in o.items():
            b = bo_dau_cau(v)
            k = YT.get(b) or next((YT[t] for t in ('tai video', 'ngay gio dang', 'cai dat khi dang', 'trang thai') if b.startswith(t)), None)
            if k:
                cot.setdefault(k, c)
        if not {'tieu_de', 'link'} <= set(cot):
            continue
        kq = []
        for _, d in dong[i + 1:]:
            b = {k: d.get(c, '') for k, c in cot.items()}
            if not b['tieu_de']:
                continue
            kq.append(dict(stt=b.get('stt', ''), chu_de=b['tieu_de'][:300], link_goc=b['link'], link=_link(b['link']), loai=b.get('loai', ''), giai_doan='', nhanh='', muc_tieu='', ghi_chu='',
                           kenh=[dict(ten='YouTube', nen='youtube', tt=_tt(b.get('tt')), dang=_link(b.get('tt')), **{k: b.get(k, '') for k in ('caption', 'tieu_de', 'dsp', 'cai_dat', 'hen')})]))
        return kq
    return None


def doc(nguon):
    """{'bd': [...] | None, 'yt': [...] | None}. Tab nào đúng mẫu nào thì đọc mẫu đó."""
    dl = {'bd': None, 'yt': None}
    for dong in _bang(nguon):
        for k, f in (('bd', _bai_dang), ('yt', _youtube)):
            if (ds := f(dong)) is not None:
                dl[k] = (dl[k] or []) + ds
                break
    if dl['bd'] is None and dl['yt'] is None:
        raise Loi('Không thấy bảng bài đăng (cần cột Chủ đề con, và Caption dưới tên từng trang) hay bảng YouTube (cần cột Tải video, Tiêu đề)')
    return dl


# ---------- Ghép vào CRM ----------
def _ghep(co, ds):
    """Ghép từng dòng Sheet với bài đã nạp: đúng cả chủ đề và STT, rồi chủ đề kèm link, rồi chủ đề, sau cùng STT của bài chưa ai nhận."""
    kq, con = [None] * len(ds), {b['id']: b for b in co}
    khoa = [lambda c, s, l_: (c, s), lambda c, s, l_: (c, l_) if l_ else None, lambda c, s, l_: c, lambda c, s, l_: ('stt', s) if s else None]
    for f in khoa:
        kho = {}
        for b in con.values():
            if (k := f(bo_dau_cau(b['goc'].get('chu_de', '')), b['stt'], b['goc'].get('link', ''))) is not None:
                kho.setdefault(k, []).append(b)
        for i, d in enumerate(ds):
            if kq[i] is None and (cho := kho.get(f(bo_dau_cau(d['chu_de']), str(d.get('stt') or ''), d['link']))):
                kq[i] = cho.pop(0)
                del con[kq[i]['id']]
    return kq


def _tach(cu, goc, moi, o):
    """({ô đổi theo Sheet}, có chỗ CRM đã sửa nên giữ). Ô đang khác lần nạp trước là người dùng đã sửa."""
    doi, giu = {}, False
    for k in o:
        v = moi.get(k, '')
        if v == goc.get(k, '') or v == cu[k]:
            continue
        if cu[k] == goc.get(k, ''):
            doi[k] = v
        else:
            giu = True
    return doi, giu


def _tim_kenh(kenh, ten, nen):
    if nen == 'youtube':
        return next((k for k in kenh if k['nen'] == 'youtube'), None)
    b = bo_dau_cau(ten)
    cung = [k for k in kenh if k['nen'] == nen]
    return next((k for k in cung if bo_dau_cau(k['ten']) == b), None) or next((k for k in cung if len(b) > 6 and (bo_dau_cau(k['ten']) in b or b in bo_dau_cau(k['ten']))), None)


def _dang_cu(g, nay):
    """Sheet ghi Đã đăng và giờ hẹn đã qua, hoặc không ghi giờ: bài đăng từ trước khi vào CRM."""
    return g['tt'] == 'Đã đăng' and _hen(g['hen'], '00:00') <= nay[:16]


def _chay(db, user, dl, ghi, ca_cu=False):
    """Dùng chung cho xem trước (ghi=False) và nạp. Trả các mục đếm. Bài cũ đã đăng mà người nạp không duyệt được thì không tự vào Chờ duyệt: đếm ở da_dang để hỏi, ca_cu là đã đồng ý."""
    co_quyen, nay, cam, muc = quyen.co(user, 'mkt_duyet'), bay_gio(), mk.cau_cam(db), []
    minh = mk.tu_duyet(db, {'nguoi': user['id']}, user['id'])  # bài mới nạp đứng tên người nạp
    kenh = rows(db.execute('SELECT * FROM mkt_kenh ORDER BY thu_tu,id'))
    for ma, ten in (('bd', 'Bài đăng'), ('yt', 'YouTube')):
        if dl[ma] is None:
            continue
        ds, dem, bao, ha, cam_n, kenh_moi, khong_link, cho_hoi = dl[ma], dict(moi=0, doi=0, giu=0, bo=0), [], 0, 0, [], 0, 0
        co = [{**b, 'goc': json.loads(b['goc'])} for b in rows(db.execute('SELECT * FROM mkt_bai WHERE nguon=?', (ma,)))]
        dang = {}
        for r in rows(db.execute('SELECT d.* FROM mkt_dang d JOIN mkt_bai b ON b.id=d.bai_id WHERE b.nguon=?', (ma,))):
            dang[r['bai_id'], r['kenh_id']] = r
        for d, cu in zip(ds, _ghep(co, ds)):
            khong_link += not d['link']
            if cu and cu['xoa']:  # đã xóa trong CRM thì không tạo lại
                dem['bo'] += 1
                continue
            goc, co_doi, bid = {k: d.get(k, '') for k in O_BAI}, False, cu and cu['id']
            cua_minh = not cu or cu['nguoi'] == user['id']
            duyet = co_quyen and not (cua_minh and minh == 'chan')
            hoi = not duyet and not ca_cu
            if hoi and not cu and d['kenh'] and all(_dang_cu(g, nay) for g in d['kenh']):  # cả bài là bài cũ: không tạo bài trống
                cho_hoi, dem['bo'] = cho_hoi + len(d['kenh']), dem['bo'] + 1
                continue
            if cu:
                doi, _ = _tach(cu, cu['goc'], goc, O_BAI)
                co_doi = bool(doi)
                if ghi:
                    sua(db, 'mkt_bai', bid, {**doi, 'goc': json.dumps(goc, ensure_ascii=False), 'stt': str(d.get('stt') or ''), **({'updated': nay, 'ban': cu['ban'] + 1} if doi else {})})
            elif ghi:
                bid = chen(db, 'mkt_bai', dict(**goc, nguoi=user['id'], created=nay, updated=nay, nguon=ma, stt=str(d.get('stt') or ''), goc=json.dumps(goc, ensure_ascii=False)))
            link = {**(cu or {}), **(doi if cu else goc)}.get('link', '')
            for g in d['kenh']:
                k = _tim_kenh(kenh, g['ten'], g['nen'])
                if not k:
                    k = dict(id=-1 - len(kenh), ten=g['ten'][:80], nen=g['nen'], gio='', trang_thai='Đang chạy')
                    kenh_moi.append(k['ten'])
                    if ghi:
                        k['id'] = chen(db, 'mkt_kenh', dict(ten=k['ten'], nen=k['nen'], thu_tu=len(kenh)))
                    kenh.append(k)
                cu_dang = _dang_cu(g, nay)
                g = {**{o: g.get(o, '') for o in O_DANG}, 'tt': g['tt'], 'dang': g['dang'], 'hen': _hen(g['hen'], (k['gio'] or '11:30').split(',')[0])}
                goc_d, r = {o: g[o] for o in (*O_DANG, 'tt', 'dang')}, dang.get((bid, k['id'])) if cu else None
                gc = json.loads(r['goc']) if r else {}
                doi_d = {} if not r or r['trang_thai'] == 'Đã đăng' else _tach(r, gc, g, O_DANG)[0]
                tt, doi_nd = g['tt'], bool(set(doi_d) - {'hen'} or cu and 'link' in doi)
                san = co_quyen and r and r['trang_thai'] == 'Đã duyệt' and not doi_nd  # người khác đã duyệt đúng bản này, chỉ còn ghi Đã đăng
                if hoi and cu_dang and not san and (not r or r['trang_thai'] == 'Chưa đăng'):
                    cho_hoi += 1
                    if not r:
                        continue
                    tt, goc_d['tt'] = r['trang_thai'], gc.get('tt', '')  # giữ nguyên, nhớ trạng thái Sheet cũ để lần sau còn hỏi
                elif tt in ('Đã duyệt', 'Đã đăng') and not duyet and not san:
                    tt, ha = 'Chờ duyệt', ha + (not r or r['trang_thai'] in ('Chưa đăng', 'Chờ duyệt'))
                sach_ = not mk.soi(g['tieu_de'] + '\n' + g['caption'], cam, k['nen'])
                if tt in ('Chờ duyệt', 'Đã duyệt') and (not sach_ or not link or not g['caption'] or not g['hen']):
                    tt = 'Chưa đăng'
                cam_n += not sach_
                xong = dict(link=g['dang'], dang_luc=min(g['hen'] or nay[:16], nay[:16])) if tt == 'Đã đăng' else {}
                ky = tt in ('Đã duyệt', 'Đã đăng') and not (r and r['trang_thai'] in ('Đã duyệt', 'Đã đăng'))  # lượt nạp này chính là lần duyệt
                if ky:
                    xong |= dict(duyet_boi=user['id'], duyet_luc=nay)
                ten_bai = f"{d['chu_de']}, kênh {k['ten']}. Nạp từ Google Sheet" + ('. Tự duyệt bài mình viết vì không còn ai khác duyệt được' if cua_minh and minh else '')
                if not r:
                    co_doi = True
                    if ghi:
                        chen(db, 'mkt_dang', dict(bai_id=bid, kenh_id=k['id'], **{o: g[o] for o in O_DANG}, trang_thai=tt, **xong, goc=json.dumps(goc_d, ensure_ascii=False)))
                        if ky:
                            nhat_ky(db, user['id'], 'Duyệt bài đăng', ten_bai)
                    continue
                them = {}
                if g['tt'] != gc.get('tt') and mk.TT_BAI.index(tt) > mk.TT_BAI.index(r['trang_thai']):  # trạng thái chỉ đi tới, không để Sheet kéo lùi việc đã làm trong CRM
                    them = dict(trang_thai=tt, **xong)
                    if ky and ghi:
                        nhat_ky(db, user['id'], 'Duyệt bài đăng', ten_bai)
                elif r['trang_thai'] in ('Đã duyệt', 'Chờ duyệt') and doi_nd and (not duyet or not sach_):
                    them = dict(trang_thai='Chưa đăng', duyet_boi=None, duyet_luc='')  # nội dung đổi thì duyệt lại
                elif r['trang_thai'] == 'Đã đăng' and not r['link'] and g['dang']:
                    them = dict(link=g['dang'])
                co_doi = co_doi or bool(doi_d or them)
                if ghi:
                    sua(db, 'mkt_dang', r['id'], {**doi_d, **them, 'goc': json.dumps(goc_d, ensure_ascii=False), **({'ban': r['ban'] + 1} if doi_d or them else {})})
            dem['moi' if not cu else 'doi' if co_doi else 'giu'] += 1
        if kenh_moi:
            if ghi:
                page_so.cap(db)
            bao.append(f"Thêm kênh mới: {', '.join(kenh_moi)}. Vào tab Kênh để đặt chỉ tiêu")
        if ha:
            bao.append(f'{ha} bài ghi Đã duyệt hoặc Đã đăng trong Sheet, vào CRM ở Chờ duyệt. Người có quyền duyệt bấm duyệt trong CRM')
        if cho_hoi:
            bao.append(f'{cho_hoi} bài cũ Sheet ghi Đã đăng nhưng chưa ai duyệt trong CRM, chưa đưa vào Chờ duyệt. Muốn đưa vào thì chọn lúc nạp')
        if cam_n:
            bao.append(f'{cam_n} bài có câu cấm, giá hoặc số điện thoại, cần sửa trước khi duyệt')
        if khong_link:
            bao.append(f'{khong_link} bài chưa có link tư liệu https')
        muc.append(dict(ten=ten, **dem, canh_bao=bao, da_dang=cho_hoi))
    return muc


def _nap_bai(viet, user, dl, k):
    with viet() as db:
        return _chay(db, user, dl, True, k.get('da_dang') == 'cho_duyet'), {}


def _xem(ham):
    return lambda db, user, dl, k: {'muc': ham(db, user, dl, False)}


def _nap(ham):
    def f(viet, user, dl, k):
        with viet() as db:
            return ham(db, user, dl, True), {}
    return f


# ---------- Chi quảng cáo ----------
def doc_chi(nguon):
    """[{ngay, camp, chi}]. Báo cáo tải từ Trình quản lý quảng cáo cũng đọc được."""
    for dong in _bang(nguon):
        for i, (_, o) in enumerate(dong[:15]):
            ten = {bo_dau_cau(v): c for c, v in reversed(list(o.items()))}
            cot = {k: next((ten[t] for t in ds if t in ten), None) for k, ds in CHI.items()}
            if None not in cot.values():
                return [{k: d.get(c, '') for k, c in cot.items()} for _, d in dong[i + 1:] if d.get(cot['camp']) or d.get(cot['chi'])]
    raise Loi('Không thấy đủ 3 cột Ngày, Mã camp (hoặc Tên chiến dịch), Chi phí trong 15 dòng đầu của Sheet')


def _so_tien(s):
    """Tiền viết kiểu Việt hay kiểu Anh -> số đồng, làm tròn. Dấu nào đứng đúng chỗ ngăn nghìn thì là ngăn nghìn, dấu còn lại là phần lẻ. Viết lạ thì None để báo dòng sai, không đoán."""
    s = re.sub(r'[^\d.,-]', '', s).strip('.,')
    m = re.fullmatch(r'([1-9]\d{0,2}(?:\.\d{3})+)(?:,(\d+))?|([1-9]\d{0,2}(?:,\d{3})+)(?:\.(\d+))?|(\d+)(?:[.,](\d+))?', s)
    if not m:
        return None
    n = round(float(re.sub(r'[.,]', '', m[1] or m[3] or m[5]) + '.' + (m[2] or m[4] or m[6] or '0')))
    return n if n < 10**11 else None


def _chay_chi(db, user, dl, ghi):
    khop, nay = mk.Khop(rows(db.execute('SELECT * FROM mkt_camp'))), bay_gio()
    gop, la, sai, dem, tay = {}, {}, 0, dict(moi=0, doi=0, giu=0, bo=0), 0
    for d in dl:
        ngay, chi, camp = doc_ngay_o(d['ngay']), _so_tien(d['chi']), khop.tim('', d['camp'])
        if not ngay or chi is None or ngay > hom_nay():
            sai += 1
        elif not camp:
            la[d['camp']] = la.get(d['camp'], 0) + 1
        else:
            gop[camp, ngay] = gop.get((camp, ngay), 0) + chi  # nhiều dòng cùng camp cùng ngày (từng nhóm quảng cáo) thì cộng lại
    co = {(r['camp_id'], r['ngay']): r for r in rows(db.execute('SELECT * FROM mkt_chi'))}
    for (camp, ngay), chi in gop.items():
        r = co.get((camp, ngay))
        if r and (r['chi'] == chi or r['nguon'] == 'tay'):  # số nhập hoặc sửa tay trong CRM thì giữ
            tay += r['chi'] != chi
            dem['giu'] += 1
            continue
        dem['doi' if r else 'moi'] += 1
        if ghi:
            db.execute("INSERT INTO mkt_chi(camp_id,ngay,chi,nguoi,nguon,luc) VALUES(?,?,?,?,'sheet',?) ON CONFLICT(camp_id,ngay) DO UPDATE SET chi=excluded.chi,luc=excluded.luc",
                       (camp, ngay, chi, user['id'], nay))
    dem['bo'] = sai + sum(la.values())
    bao = [f'"{t}" ({n} dòng) không khớp camp nào. Thêm mã camp vào tên, hoặc gắn tên này trong kế hoạch camp' for t, n in list(la.items())[:20]]
    if sai:
        bao.append(f'{sai} dòng sai ngày hoặc sai số tiền')
    if tay:
        bao.append(f'{tay} số đã nhập tay trong CRM khác với Sheet, giữ số trong CRM')
    return [dict(ten='Chi quảng cáo', **dem, canh_bao=bao)]


# Hai link riêng vì bảng bài đăng và bảng YouTube thường nằm ở hai Sheet; cùng một Sheet thì nối link nào cũng đọc đủ
google_sheet.dang_ky('mkt_bai', 'mkt-noi-dung', doc, _xem(_chay), _nap_bai)
google_sheet.dang_ky('mkt_yt', 'mkt-noi-dung', doc, _xem(_chay), _nap_bai)
google_sheet.dang_ky('mkt_chi', 'mkt-quang-cao', doc_chi, _xem(_chay_chi), _nap(_chay_chi))
