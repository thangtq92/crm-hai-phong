"""Popup chiến dịch của màn Ads: nhóm, quảng cáo và mẫu đang chạy (chữ, tiêu đề, nút bấm, đường dẫn video, bài viết). Chỉ đọc Facebook.
Số chi, đơn, ROAS không lấy ở đây: màn hình hỏi api_phan_tich để số trong popup khớp với dòng vừa bấm."""
import logging
import re
import time

from crm.core import NHO_KHAC, Loi, ngoai_khoa, route
from crm.nguon import cau_hinh, facebook as fb, lay_khoa

from . import ads_that

TIN = 'object_story_spec{page_id,video_data{video_id,message,title,link_description,call_to_action},link_data{message,name,description,link,call_to_action}},asset_feed_spec{bodies,titles,descriptions,call_to_action_types,videos}'
MAU = 'id,title,body,object_type,call_to_action_type,effective_object_story_id,video_id'
COT = 'id,name,effective_status,adset{{id,name,effective_status,daily_budget}}{them},creative{{{mau}}}'
GIU, TOI_DA = 600, 5  # nhớ 10 phút để mở lại là thấy ngay, đỡ tốn lượt hỏi Facebook; số camp cùng tên đọc một lần
_nho = NHO_KHAC['mau_quang_cao'] = {}


def _d(v, *k):
    for t in k:
        v = v.get(t) if isinstance(v, dict) else None
    return v


def _chu(*ds, dai=3000):
    return next((s.strip()[:dai] for s in ds if isinstance(s, str) and s.strip()), '')


def _nhieu_ban(m, k):
    """Quảng cáo nhiều phiên bản chữ: Facebook để các bản trong asset_feed_spec."""
    ds = _d(m, 'asset_feed_spec', k)
    return [t for x in (ds if isinstance(ds, list) else []) if (t := _chu(_d(x, 'text')))]


def _so(v):
    return str(v) if re.fullmatch(r'\d{5,30}', str(v or '')) else ''


def doc_mau(a):
    """Một quảng cáo của Facebook -> những gì khách nhìn thấy."""
    m = a.get('creative') if isinstance(a.get('creative'), dict) else {}
    vd, lk = _d(m, 'object_story_spec', 'video_data') or {}, _d(m, 'object_story_spec', 'link_data') or {}
    chu, tieu, mo_ta = (_nhieu_ban(m, k) for k in ('bodies', 'titles', 'descriptions'))
    nut = _d(m, 'asset_feed_spec', 'call_to_action_types')
    video = _d(m, 'asset_feed_spec', 'videos')
    bai, xem = str(m.get('effective_object_story_id') or ''), str(a.get('preview_shareable_link') or '')
    return dict(
        id=str(a['id']), ten=_chu(a.get('name'), str(a['id']), dai=300), tt=str(a.get('effective_status') or ''), bat=a.get('effective_status') == 'ACTIVE',
        chu=_chu(m.get('body'), _d(vd, 'message'), _d(lk, 'message'), *chu), tieu_de=_chu(m.get('title'), _d(vd, 'title'), _d(lk, 'name'), *tieu, dai=300),
        mo_ta=_chu(_d(vd, 'link_description'), _d(lk, 'description'), *mo_ta, dai=300), so_ban=max(len(chu), 1),
        nut=_chu(m.get('call_to_action_type'), _d(vd, 'call_to_action', 'type'), _d(lk, 'call_to_action', 'type'), *(nut if isinstance(nut, list) else []), dai=60),
        loai=str(m.get('object_type') or ''), video=_so(m.get('video_id')) or _so(_d(vd, 'video_id')) or _so(_d(video[0], 'video_id') if isinstance(video, list) and video else ''),
        bai=bai if re.fullmatch(r'\d+_\d+', bai) else '', xem=xem if re.match(r'https://(fb\.me|(www|business)\.facebook\.com)/', xem) else '')


def _hoi(goi, camp):
    """Mọi quảng cáo của một camp. Khóa nào không được đọc phần chi tiết thì lấy phần cơ bản, vẫn có chữ và nút bấm."""
    for them, mau in ((',preview_shareable_link', f'{MAU},{TIN}'), ('', MAU)):
        try:
            return goi.het_trang(f'/{camp}/ads', fields=COT.format(them=them, mau=mau), limit=50)
        except fb.LoiFacebook as e:
            if e.tam or e.khoa or not them:
                raise
    return []


def _bai_viet(goi, ds):
    """Quảng cáo chạy từ bài có sẵn trên Page có khi không kèm chữ: hỏi thêm chữ của bài. Khóa không xem được bài thì thôi."""
    can = {q['bai']: q for q in ds if q['bai'] and not q['chu']}
    if can:
        try:
            for i, b in goi.get('/', ids=','.join(list(can)[:50]), fields='message').items():
                if i in can:
                    can[i]['chu'] = _chu(_d(b, 'message'))
        except fb.LoiFacebook as e:
            logging.warning('Chữ của bài viết: Facebook chưa cho đọc (%s, mã %s)', e.loai, e.ma)


@route('POST', ads_that.GOC + '/cay', quyen='ms_ads', chi_xem=True)
def cay(x):
    """{ten, tk}: chiến dịch vừa bấm. Trả nhóm, quảng cáo kèm mẫu; `loi` nói vì sao chưa có mẫu, khi đó popup vẫn đủ số của CRM."""
    ten, tk = (str(x.body.get(k) or '') for k in ('ten', 'tk'))
    if not 0 < len(ten) <= 300 or len(tk) > 300:
        raise Loi('Chưa rõ chiến dịch cần xem')
    db, ch, khoa = x.db, cau_hinh(x.db, 'ads_that'), lay_khoa(fb.NGUON)
    cho = {t['id'] for t in ch.get('tk') or []}
    camp = [dict(r) for r in db.execute('SELECT id,ten,tk,tk_id,bat FROM fb_camp WHERE ten=?', (ten,)) if r['id'].isdigit() and r['tk_id'] in cho and tk in ('', r['tk'])][:TOI_DA]
    kq = dict(camp=[dict(id=c['id'], tk_id=c['tk_id'], bat=bool(c['bat'])) for c in camp], qc=[], nhom=[], loi='')
    if not camp or not khoa:
        return kq | dict(loi='Chưa nối Facebook nên chưa lấy được mẫu quảng cáo.' if not khoa else 'Chưa thấy chiến dịch này trong các tài khoản Facebook đã nối.')
    luc, moi = time.time(), []
    can = [c['id'] for c in camp if luc - _nho.get(c['id'], (0,))[0] > GIU]
    if can and ads_that.xem_han(ch)['tt'] == 'chan':
        kq['loi'] = 'Facebook đang giới hạn lượt hỏi. Mẫu quảng cáo sẽ xem được khi hết giới hạn.'
    elif can:
        with ngoai_khoa():
            goi = fb.Goi(khoa, 25)
            try:
                for c in can:
                    ds = _hoi(goi, c)
                    q = [doc_mau(a) | dict(nhom_id=str(_d(a, 'adset', 'id') or '')) for a in ds if a.get('id')]
                    _bai_viet(goi, q)
                    nhom = {str(g['id']): dict(id=str(g['id']), ten=_chu(g.get('name'), dai=300), bat=g.get('effective_status') == 'ACTIVE', ngan_sach=fb.so(g.get('daily_budget'))) for a in ds if isinstance(g := a.get('adset'), dict) and g.get('id')}
                    moi.append((c, (time.time(), q, nhom)))
            except fb.LoiFacebook as e:
                kq['loi'] = e.msg
    if len(_nho) > 300:
        _nho.clear()
    _nho.update(moi)
    ten_crm = dict(db.execute(f"SELECT id,ten FROM fb_nhom WHERE camp_id IN({','.join('?' * len(camp))})", [c['id'] for c in camp]))
    for c in camp:
        _, q, nhom = _nho.get(c['id'], (0, [], {}))
        nhom = {i: g | dict(ten=ten_crm.get(i) or g['ten']) for i, g in nhom.items()}  # cùng tên với bảng số thì mới ghép được
        kq['nhom'] += nhom.values()
        kq['qc'] += [a | dict(nhom=nhom.get(a['nhom_id'], {}).get('ten', '')) for a in q]
    return kq
