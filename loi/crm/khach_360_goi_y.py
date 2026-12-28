"""Ba việc nên làm với một khách, chọn bằng luật từ dữ liệu đã gom ở khach_360.py. Không gọi AI.

Luật xếp theo thứ tự trong ba_viec(): việc giữ khách, giữ đơn trước, bán thêm sau. Mỗi việc trả {ma, ten, lam, gap, nut, can_cu, noi?, hoi?}:
  can_cu: chỗ gốc để sale bấm xem, luật nào không có căn cứ thì không được đưa ra;
  nut: việc mở được ngay (tin | goi | don | ghi | sua | su_co); noi: lời nhắn soạn sẵn để chép, CRM không tự gửi."""
import json

from . import khach_vang as kv
from .core import cong_ngay, hom_nay, ngay_vn
from .khach_360_chu import NGAI
from .nguon import pk_chat as ch

HAN_NHAN = 7      # ngày: quá hạn này Facebook thường không cho Page nhắn, phải gọi
MOI = 14          # ngày: tin nhắn còn mới, đáng gọi lại để chốt
NHO_LIEN = 2      # số cuộc gọi nhỡ liền nhau thì nên đổi giờ
CON_NGAI = 60     # ngày: điều khách ngại nói lâu hơn thì thôi nhắc
DUNG = ('Sai số', 'Không nhu cầu')


def _ten(c):
    return f"{c['xung_ho'].lower()} {c['name'].split()[-1]}" if c['name'].split() else c['xung_ho'].lower()


def _viec(ma, ten, lam, nut, can_cu, gap=0, **them):
    return {'ma': ma, 'ten': ten, 'lam': lam, 'gap': gap, 'nut': nut, 'can_cu': [c for c in can_cu if c][:4], **{a: b for a, b in them.items() if b}}


def _mon_moi(db, k):
    """Món đáng mời nhất: món khách từng hỏi mà chưa mua, rồi tới món khách khác hay mua kèm. Kèm đúng size, màu khách hay lấy nếu món đó có."""
    hoi, kem = k['thich']['hoi_mon'], (k['nhom'] or {}).get('moi') or []
    ma = hoi[0]['ma'] if hoi else kem[0][0] if kem else ''
    s = db.execute('SELECT ma,ten,ngan,mau_sac,size FROM san_pham WHERE ma=? AND dang_ban=1', (ma,)).fetchone() if ma else None
    if not s:
        return None
    hop = lambda loai, cot: next((t['ten'] for t in k['thich'][loai] if t['ten'] in json.loads(s[cot] or '[]')), '')
    return {'ten': s['ngan'] or s['ten'] or s['ma'], 'size': hop('size', 'size'), 'mau': hop('mau', 'mau_sac'), 'can': hoi[0]['can_cu'] if hoi else [], 'so': 0 if hoi else kem[0][2]}


def _tra_loi(k, cc):
    han = cong_ngay(hom_nay(), -HAN_NHAN)
    for h in k['hoi']:
        if h['cho_tu'] and h['mo'] and h['loai'] == 'INBOX' and h['cho_tu'][:10] >= han:
            cau = h['ai']['goi_y'] if h['ai'] and not h['ai']['cu'] else ''
            can = [cc('tin', m['id'], m['luc'], m['chu'], m['hoi_id']) for m in k['tin'] if m['hoi_id'] == h['id'] and m['luc'] >= h['cho_tu'] and m['chu']]
            return _viec('tra_loi', 'Trả lời tin khách đang chờ', f"Khách nhắn từ {h['cho_tu'][11:16]} ngày {ngay_vn(h['cho_tu'])}, cửa hàng chưa trả lời.", 'tin', can or [cc('tin', '', h['cho_tu'], 'Khách gửi ảnh hoặc nhãn dán', h['id'])], 1, noi=cau, hoi=h['id'])


def _chot(k, cc):
    """Khách đang muốn mua mà chưa có đơn từ lần hỏi này."""
    han = cong_ngay(hom_nay(), -MOI)
    for h in k['hoi']:
        if h['muc'] != 'nong' or h['co_don'] or not h['mo'] or h['khach_luc'][:10] < han:
            continue
        cua = [m for m in k['tin'] if m['hoi_id'] == h['id'] and m['luc'] >= h['dot_tu'] and m['chu']]
        chung = set(h['ai']['tin_chung']) if h['ai'] else set()
        can = [m for m in cua if m['id'] in chung] or [m for m in cua if ch.CHOT.search(ch.bo_dau(m['chu']))] or cua
        thieu = h['ai']['thieu'] if h['ai'] else [t for t, co in (('địa chỉ', 'dia_chi' in h['dau']), ('size', 'size' in h['dau'] or not k['co_size'])) if not co]
        lam = 'Gọi chốt ngay, khách để qua ngày dễ nguội. ' + (f"Hỏi nốt: {', '.join(thieu[:4])}." if thieu else 'Đã đủ thông tin để lên đơn.')
        return _viec('chot', 'Chốt đơn, khách đang muốn mua', lam, 'don', [cc('tin', m['id'], m['luc'], m['chu'], h['id']) for m in can], 1, hoi=h['id'])


def _can_than(k, cc):
    g = k['nhom']
    if g and g['nhom'] == 'can_than':
        ds = [d for d in k['don'] if d['status'] == 'Chờ giao' and not d['de_so']] + [d for d in k['don'] if d['status'] in ('Hoàn hàng', 'Hủy đơn') and not d['de_so']]
        return _viec('can_than', 'Gọi xác nhận trước khi gửi hàng', g['lam'], 'goi', [cc('don', d['id'], d['created'], f"{d['status']}. {d['reason'] or d['hang']}") for d in ds], 1)


def _hen_tre(k, cc):
    tre = [v for v in k['viec'] if v['status'] == 'cho' and v['due'] < hom_nay() and v['kind'] not in ('giao', 'su_co')]
    if tre:
        v = min(tre, key=lambda t: t['due'])
        return _viec('hen_tre', f"Làm việc đã trễ hẹn: {v['title']}", f"Hẹn từ {ngay_vn(v['due'])}, tới nay chưa làm.", 'goi', [cc('viec', t['id'], t['due'], t['title']) for t in tre], 1)


def _de_so(k, cc):
    ds = [d for d in k['don'] if d['de_so']]
    if ds and len(ds) == len(k['don']) and ds[0]['created'][:10] >= cong_ngay(hom_nay(), -kv.GOI_LAI):
        return _viec('de_so', 'Gọi khách vừa để lại số', kv.NHOM['de_so'][1], 'goi', [cc('don', d['id'], d['created'], d['hang'] or 'Để lại số, chưa lên hàng') for d in ds], 1)


def _ngai(k, cc):
    han = cong_ngay(hom_nay(), -CON_NGAI)
    n = next((n for n in k['ngai'] if n['con'] and any(not c['luc'] or c['luc'][:10] >= han for c in n['can_cu'])), None)
    if n:
        return _viec('ngai', f"Gỡ điều khách ngại: {n['ten'].lower()}", NGAI[n['khoa']][1], 'goi', n['can_cu'])


def _hoi_tham(k, cc):
    """Vừa nhận hàng: hỏi thăm trước, chưa mời mua."""
    g = k['nhom']
    da = next((d for d in k['mua'] if d['status'] == 'Giao thành công'), None)
    if g and g['nhom'] == 'hoi_tham' and da:
        return _viec('hoi_tham', 'Hỏi thăm sau khi nhận hàng', 'Hỏi hàng có ổn không, xin ảnh hoặc đánh giá. Khách khen rồi mới mời thêm.', 'goi', [cc('don', da['id'], da['delivered'] or da['created'], f"Đã nhận: {da['hang']}")],
                     noi=f"Dạ {_ten(k['c'])} ơi, {_ten(k['c'])} nhận hàng rồi dùng có ưng không ạ? Có gì chưa vừa ý mình nhắn em xử lý ngay nhé.")


def _moi(db, k, cc):
    """Mời mua thêm: đúng lúc (tới nhịp mua, hoặc đã qua lúc hỏi thăm) và đúng món, size, màu."""
    if not k['mua'] or (k['nhom'] or {}).get('nhom') in ('hoi_tham', 'can_than', 'dang') or any(d['status'] in ('Chờ giao', 'Đang giao') for d in k['mua']):
        return None
    cuoi, nhip = k['mua'][0], k['so']['mua']['nhip']
    qua, mon = (kv._ngay(hom_nay()) - kv._ngay(cuoi['created'])).days, _mon_moi(db, k)
    toi = bool(nhip and qua >= nhip)
    if not mon and not toi:
        return None
    chi = ', '.join(t for t in (mon['size'] and f"size {mon['size']}", mon['mau'] and f"màu {mon['mau'].lower()}") if t) if mon else ''
    vi = f'Khách thường mua lại sau {nhip} ngày, lần cuối đã {qua} ngày.' if toi else f'Lần mua cuối đã {qua} ngày.'
    if mon:
        vi += ' Khách từng hỏi món này mà chưa mua.' if mon['can'] else f" {mon['so']} khách mua món giống khách này cũng mua."
        vi += ' Xem còn hàng rồi hãy mời.'
    gia = k['thich']['gia']
    can = [*(mon['can'][:2] if mon else []), *(cc('don', d['id'], d['created'], d['hang']) for d in k['mua'][:3])]
    return _viec('moi', f"Mời {mon['ten']}{', ' + chi if chi else ''}" if mon else 'Mời mua lại, đã tới nhịp', vi + (f" Khách quen mức {gia['giua']:,}đ một món.".replace(',', '.') if gia and not mon else ''), 'goi', can,
                 noi=f"Dạ {_ten(k['c'])} ơi, bên em có {mon['ten']}{', ' + chi if chi else ''}. Em gửi ảnh thật mình xem thử nhé?" if mon else '')


def _coc(k, cc):
    ds = [d for d in k['don'] if d['status'] == 'Hoàn hàng']
    h = k['so']['hoan']
    if (h['hoan'] or h['muc'] == 2) and k['c']['status'] not in DUNG:
        can = [cc('don', d['id'], d['closed_at'] or d['created'], f"Hoàn hàng. {d['reason'] or d['hang']}") for d in ds] or [cc('ho_so', k['c']['id'], '', f"Theo số điện thoại: nhận {h['nhan']}, hoàn {h['hoan']} đơn")]
        return _viec('coc', 'Đơn sau xin cọc hoặc chuyển khoản trước', f"Khách nhận {h['nhan']} đơn, hoàn {h['hoan']} đơn. Gọi xác nhận kỹ rồi mới gửi.", 'don', can)


def _doi_gio(k, cc):
    cuoc = [a for a in k['goi'] if a['kenh'] == 'Gọi điện']
    nho = []
    for a in cuoc:
        if a['kq'] != 'Không nghe máy':
            break
        nho.append(a)
    if len(nho) >= NHO_LIEN:
        hop, da = k['gio']['hop'], {kv.BUOI[kv.buoi(int(a['created'][11:13] or 0))] for a in nho}
        lam = f"Khách hay nhắn, đặt hàng {hop}, gọi lại vào giờ đó." if hop and hop not in da else f"Đã gọi {', '.join(sorted(da))} mà khách không nghe. Nhắn tin trước rồi gọi vào buổi khác."
        return _viec('doi_gio', f'Đổi giờ gọi, đã nhỡ {len(nho)} cuộc liền', lam, 'tin' if k['hoi'] else 'goi', [cc('goi', a['id'], a['created'], f"Không nghe máy lúc {a['created'][11:16]}") for a in nho], hoi=k['hoi'][0]['id'] if k['hoi'] else '')


def _sap_het(k, cc):
    r = k['c']['runout']
    if r and r <= cong_ngay(hom_nay(), 7):
        return _viec('sap_het', 'Hỏi khách còn dùng được bao lâu', f"{'Đã hết' if r < hom_nay() else 'Sắp hết'} theo dự kiến ngày {ngay_vn(r)}, đúng lúc mời mua lại.", 'goi', [cc('ho_so', k['c']['id'], '', f'Dự kiến hết {ngay_vn(r)}')])


def _hoi_them(k, cc):
    """Chưa đủ để tư vấn trúng: hỏi thứ còn thiếu, không đoán."""
    t, c = k['thich'], k['c']
    thieu = [n for n, co in (('size, số đo', t['size'] or t['so_do'] or not k['co_size']), ('màu thích', t['mau'] or not k['co_mau']), ('mức giá', t['gia'] or c['budget']), ('nhu cầu', c['wish'] or t['mon'] or t['hoi_mon'])) if not co]
    if thieu:
        return _viec('hoi_them', 'Hỏi thêm để tư vấn trúng', f"Chưa biết {', '.join(thieu)}. Hỏi trong lần gọi tới rồi ghi vào hồ sơ.", 'sua', [cc('ho_so', c['id'], '', 'Hồ sơ còn trống: ' + ', '.join(thieu))])


def _xin_phep(k, cc):
    c = k['c']
    if k['mua'] and c['consent'] == 'Chưa hỏi':
        return _viec('xin_phep', 'Xin phép nhắn khi có hàng mới', 'Hỏi khách muốn nhận tin qua kênh nào, giờ nào. Có phép thì lần sau mời dễ hơn.', 'sua', [cc('ho_so', c['id'], '', 'Chưa hỏi khách có đồng ý nhận chăm sóc')])


def ba_viec(db, k, cc):
    """Tối đa ba việc, việc quan trọng trước. Khách từ chối liên hệ: không gợi ý gì. Có sự cố: chỉ lo sự cố và tin đang chờ, không mời mua."""
    c = k['c']
    if c['dnc'] or c['consent'] == 'Từ chối':
        return []
    mo = [s for s in k['su_co'] if s['status'] == 'Đang xử lý']
    k['co_mau'], k['co_size'] = (db.execute(f"SELECT 1 FROM san_pham WHERE dang_ban=1 AND {o}<>'[]' LIMIT 1").fetchone() is not None for o in ('mau_sac', 'size'))
    if mo:
        ds = [_viec('su_co', 'Xử lý sự cố trước', kv.SU_CO[1], 'su_co', [cc('su_co', s['id'], s['created'], s['description']) for s in mo], 1), _tra_loi(k, cc)]
    elif c['status'] == 'Sai số':
        ds = [_tra_loi(k, cc)]
    elif c['status'] in DUNG:
        ds = [_tra_loi(k, cc), _chot(k, cc), _coc(k, cc)]
    else:
        ban = not k['chan']  # đang bị chặn chốt đơn theo luật của dự án thì không giục mua
        ds = [_tra_loi(k, cc), _chot(k, cc) if ban else None, _can_than(k, cc), _hen_tre(k, cc), _de_so(k, cc), _doi_gio(k, cc), _ngai(k, cc), _hoi_tham(k, cc), _sap_het(k, cc) if ban else None,
              _moi(db, k, cc) if ban else None, _coc(k, cc), _hoi_them(k, cc), _xin_phep(k, cc)]
    return [d for d in ds if d and d['can_cu']][:3]
