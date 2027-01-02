"""Kho quảng cáo để chọn nhân bản: cây chiến dịch, nhóm, bài kèm mẫu quảng cáo thật trên Facebook, và gửi nhiều việc nhân bản một lượt.
Danh sách camp lấy từ số đã có trong CRM nên hiện ngay; cây và mẫu của các camp đang nhìn thì hỏi Facebook gộp trong một lần. Việc nhân bản chạy ở fb_lenh.py."""
import json

from crm import core
from crm.core import Loi, cong_ngay, doc_int, hom_nay, ngoai_khoa, route
from crm.nguon import facebook as fb, lay_khoa

from . import anh_qc, fb_lenh as L
from .api_phan_tich import nguong

MOI_LAN, MOI_LUOT = 10, 30  # số camp mỗi lần hỏi cây, số việc nhân bản mỗi lượt
KY = (3, 7, 14, 30)
COT_CAY = f'{L.COT_CAMP},adsets.limit(50){{{L.COT_NHOM}}},ads.limit(100){{{L.COT_BAI},creative{{id,title,body,object_type,call_to_action_type,effective_object_story_id}}}}'


def _ky(x):
    n = doc_int(x.q.get('ky') or 7, 'Số ngày', 1, 30)
    if n not in KY:
        raise Loi('Khoảng ngày chưa đúng')
    return cong_ngay(hom_nay(), 1 - n), hom_nay()


@route('GET', L.GOC + '/kho', quyen='ms_camp')
def kho(x):
    """Mọi camp của các tài khoản đã mở, kèm kết quả trong kỳ. Chưa hỏi Facebook."""
    db, ch, (tu, den) = x.db, L._mo(x), _ky(x)
    cho = ','.join('?' * len(ch['tk']))
    so, n, theo = L._so_bai(db, f'c.tk_id IN({cho})', ch['tk'], tu, den), nguong(db), {}
    for q in db.execute(f'SELECT q.id, q.camp_id FROM fb_qc q JOIN fb_camp c ON c.id=q.camp_id WHERE c.tk_id IN({cho})', ch['tk']):
        theo.setdefault(q['camp_id'], []).append(so.get(q['id'], L.TRONG))
    ds = [dict(id=r['id'], ten=r['ten'], tk=r['tk'], tk_id=r['tk_id'], ma=r['ma'], page=r['page'], bat=bool(r['bat']), so_bai=len(theo.get(r['id'], [])), **L._gop(theo.get(r['id'], []), n))
          for r in db.execute(f'SELECT * FROM fb_camp WHERE tk_id IN({cho})', ch['tk']) if r['id'].isdigit()]
    return dict(ds=sorted(ds, key=lambda r: (-r['dt'], -r['chi'], not r['bat'])), tran=ch['tran'], it_nhat=L.IT_NHAT, moi_luot=MOI_LUOT, anh_qc=anh_qc.cua_ma(db))


def _ids(v, toi_da):
    ds = list(dict.fromkeys(v if isinstance(v, list) else str(v or '').split(',')))
    if not 1 <= len(ds) <= toi_da:
        raise Loi(f'Mỗi lần từ 1 đến {toi_da} mục')
    return [L._so_id(i) for i in ds]


@route('GET', L.GOC + '/kho_cay', quyen='ms_camp')
def kho_cay(x):
    """Cây thật của các camp đang nhìn: nhóm, bài, chữ của mẫu quảng cáo. Camp nào không đọc được thì nêu trong `hong`."""
    db, ch, ids, (tu, den) = x.db, L._mo(x), _ids(x.q.get('ids'), MOI_LAN), _ky(x)
    goi = fb.GoiLenh(lay_khoa(fb.NGUON), 40)
    try:
        with core.nha_doc(db):
            d = anh_qc.nhieu(goi, ids, COT_CAY)
    except fb.LoiFacebook as e:
        raise L._loi_fb(e)
    so, n, kq, hong = L._so_bai(db, f"c.id IN({','.join('?' * len(ids))})", ids, tu, den), nguong(db), {}, []
    bai = [str(a['id']) for c in d.values() if isinstance(c, dict) for a in L._con(c, 'ads')]
    anh = {r[0]: r[1] for r in db.execute("SELECT qc_id, anh FROM fb_mau WHERE qc_id IN(SELECT value FROM json_each(?)) AND anh<>''", (json.dumps(bai),))}
    for i in ids:
        c = d.get(i)
        if not isinstance(c, dict) or str(c.get('account_id') or '') not in ch['tk'] or not L._hien(c):
            hong.append(i)
            continue
        nhom, cua = L._con(c, 'adsets'), {}
        for a in L._con(c, 'ads'):
            m = a.get('creative') if isinstance(a.get('creative'), dict) else {}
            cua.setdefault(str(a.get('adset_id')), []).append(dict(
                id=str(a['id']), ten=a.get('name') or a['id'], bat=L._bat(a), tt=a.get('effective_status') or '', anh=anh.get(str(a['id']), ''), chu=str(m.get('body') or '')[:600], tieu_de=str(m.get('title') or '')[:200],
                loai=str(m.get('object_type') or ''), nut=str(m.get('call_to_action_type') or ''), bai_viet=str(m.get('effective_object_story_id') or ''), **L._gop([so.get(str(a['id']), L.TRONG)], n)))
        ns, abo = L._ngan_sach_camp(c, nhom)
        xep = lambda r: (not r['bat'], -(r['dt'] or 0), -r['chi'])  # noqa: E731
        ds = sorted((dict(id=str(g['id']), ten=g.get('name') or g['id'], bat=L._bat(g), ngan_sach=L._ns(g), bai=sorted(cua.get(str(g['id']), []), key=xep), **L._gop([so.get(a['id'], L.TRONG) for a in cua.get(str(g['id']), [])], n)) for g in nhom), key=xep)
        kq[i] = dict(id=i, bat=L._bat(c), tt=c.get('effective_status') or '', ngan_sach=ns, abo=abo, muc_tieu=str(c.get('objective') or ''), nhom=ds, thieu=any((c.get(k) or {}).get('paging', {}).get('next') for k in ('adsets', 'ads')),
                     tron_doi=bool(fb.so(c.get('lifetime_budget'))) or any(fb.so(g.get('lifetime_budget')) for g in nhom))
    return dict(cay=kq, hong=hong)


@route('POST', L.GOC + '/anh_mau', quyen='ms_camp')
def anh_mau(x):
    """Tải ảnh mẫu của các bài đang nhìn về kho ảnh của CRM, mỗi bài một lần. Trả {bài: ảnh}."""
    L._mo(x)
    ids, db = _ids(x.body.get('ids'), 60), x.db
    co = anh_qc.da_co(db, ids)
    can = [i for i in ids if i not in co]
    if can:
        goi, moi = fb.GoiLenh(lay_khoa(fb.NGUON), 40), {}
        with ngoai_khoa():
            try:
                d = anh_qc.nhieu(goi, can, 'account_id,' + anh_qc.COT)
            except fb.LoiFacebook as e:
                raise L._loi_fb(e)
            tk = set(L._ch(db)['tk'])
            d = {i: v for i, v in d.items() if isinstance(v, dict) and str(v.get('account_id') or '') in tk}
            moi = anh_qc.tai_mau(d, can)
        anh_qc.ghi_mau(db, moi)
        co |= moi
    return dict(anh={i: a for i, a in co.items() if a})


@route('POST', L.GOC + '/nhan_nhieu', quyen='ms_camp')
def nhan_nhieu(x):
    """Gửi nhiều việc nhân bản một lượt. Mỗi việc: cap, id, ten, bai, và tùy cách nhân: ngan_sach, nhom, tach, dich. Việc nào sai thì bỏ riêng việc đó, có nói lý do."""
    ch, b = L._mo(x), x.body
    viec, goc, xong, bo, nho = b.get('viec'), L._ma_lenh(b)[:40], [], [], {}
    if not isinstance(viec, list) or not 1 <= len(viec) <= MOI_LUOT or not all(isinstance(v, dict) for v in viec):
        raise Loi(f'Mỗi lượt từ 1 đến {MOI_LUOT} bản')
    for i, v in enumerate(viec):
        try:
            xong.append(L._tao(x, ch, {**{k: v.get(k) for k in ('cap', 'id', 'ten', 'bai', 'ngan_sach', 'nhom', 'tach', 'dich')}, 'chay': b.get('chay'), 'ngay': b.get('ngay'), 'ma': f'{goc}-n{i}'}, nho=nho))
        except Loi as e:
            bo.append(dict(stt=i, ten=str(v.get('ten') or '')[:200], loi=e.msg))
            if e.code == 502:  # Facebook đang trục trặc hoặc giới hạn: dừng, đừng hỏi tiếp
                bo += [dict(stt=j, ten=str(w.get('ten') or '')[:200], loi='Chưa làm tới vì Facebook đang trục trặc') for j, w in enumerate(viec[i + 1:], i + 1)]
                break
    return dict(xong=xong, bo=bo)
