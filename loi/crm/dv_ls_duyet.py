"""Lịch sử duyệt của dự án Dịch vụ: mỗi lần có người duyệt hoặc trả sửa là một lượt. API ở api_dv_ls_duyet.py, màn ở dv-ls-duyet.js.

Không có bảng riêng: đọc thẳng dòng lịch sử đang có, dv_buoc của hạng mục và dv_nk của bài nội dung, mục sản xuất, báo cáo gửi khách, bài học. Nhờ vậy dữ liệu cũ hiện đủ, và không có hai nơi ghi cùng một việc.
Nhận ra lượt theo phần chữ không có tên công ty, vì tên hai bên trong câu cũ có thể khác tên đang khai.
Đổi câu lịch sử ở dich_vu.BUOC, dv_duyet_cap.qua, dv_cong_bam, dv_bai.BUOC, dv_sx.BUOC, dv_bct.buoc, dv_bh thì sửa điều kiện nhận ra lượt ở đây; bài kiểm dv_ls_duyet đi qua từng nút thật nên sẽ báo.
Chờ bao lâu: nội bộ tính từ lần gửi duyệt gần nhất trước đó, khách tính từ lúc nội bộ duyệt xong. Không có dấu lần gửi (việc nhập từ bảng cũ) thì để trống, không đoán.
Lần đầu: quyết định đầu tiên khép lại một lần gửi của mục đó. Duyệt mới qua một cấp, hoặc còn chờ người khác cùng cấp, thì chưa khép. Mục sản xuất tính riêng từng bước duyệt."""
import json
import re

from . import dich_vu as dv, dv_bai as bai, dv_bct, dv_bh, dv_cung_lam as cl, dv_loc_ky, dv_mkt as M, dv_sx as sx
from .core import chuoi, doc_int

LOAI = {'hm': 'Hạng mục', 'bai': 'Bài nội dung', 'sx': 'Sản xuất', 'bct': 'Báo cáo gửi khách', 'bh': 'Bài học'}
KQ = {'duyet': 'Duyệt', 'tra': 'Trả sửa', 'khach_duyet': 'Khách duyệt', 'khach_tra': 'Khách trả sửa'}
NHOM_KQ = {'dat': ('duyet', 'khach_duyet'), 'sua': ('tra', 'khach_tra')} | {k: (k,) for k in KQ}  # giá trị của ô lọc kết quả
KHACH = "kq IN('khach_duyet','khach_tra')"
CAC_DUYET = sorted({b[0] for v in sx.LOAI.values() for b in v['buoc'] if b[1] == 'duyet'})  # tên các bước chờ duyệt của bảng sản xuất
_CHUA_KHEP = "b.viec LIKE '% cấp 1/2%' OR b.viec LIKE '% cấp 1/3%' OR b.viec LIKE '% cấp 2/3%' OR b.viec LIKE '%, còn chờ %'"
# Mỗi nguồn cho đủ các cột: loai, id, doi, ten, viec, nd, luc, ai, dt_id, lam, lam_ngoai, buoc, khep, kq ('gui' là lần gửi, chỉ để tính giờ chờ)
_HM = f"""SELECT 'hm' loai,b.id,b.hm_id doi,h.ten,b.viec,b.nd,b.luc,b.user_id ai,b.dt_id,
    COALESCE(h.lam_id,'')||','||COALESCE((SELECT group_concat(k.ai) FROM dv_ph k WHERE k.hm_id=h.id AND k.loai='{cl.LOAI}'),'') lam,h.lam_ngoai,'' buoc,NOT({_CHUA_KHEP}) khep,
    CASE WHEN b.viec IN('Gửi duyệt','Gửi phần khách làm') THEN 'gui' WHEN b.viec='Đổi người duyệt' THEN NULL WHEN b.viec LIKE '% duyệt trên cổng đối tác' OR b.viec LIKE '% duyệt: %, __/__/____' THEN 'khach_duyet' WHEN b.viec LIKE '% yêu cầu sửa' THEN 'khach_tra'
        WHEN b.viec LIKE '% trả sửa' THEN 'tra' WHEN b.viec LIKE '% duyệt' OR b.viec LIKE '% duyệt cấp _/_%' OR b.viec LIKE '% duyệt, còn chờ % người' OR b.viec LIKE 'Tự duyệt,%' THEN 'duyet' END kq
    FROM dv_buoc b JOIN dv_hm h ON h.id=b.hm_id WHERE """
_BAI = """SELECT 'bai',n.id,n.doi_id,b.ten,n.viec,n.nd,n.luc,n.user_id,NULL,COALESCE(b.viet_id,''),'','',1,
    CASE n.viec WHEN 'Gửi duyệt' THEN 'gui' WHEN 'Duyệt bài' THEN 'duyet' WHEN 'Trả sửa' THEN 'tra' END FROM dv_nk n JOIN dv_bai b ON b.id=n.doi_id WHERE n.loai='bai' AND """
_SX = f"""SELECT 'sx',n.id,n.doi_id,s.ten,n.viec,n.nd,n.luc,n.user_id,NULL,COALESCE(s.lam_id,'')||','||COALESCE(s.lam2_id,'')||','||COALESCE(s.dang_id,''),'',substr(n.viec,instr(n.viec,'(')),1,
    CASE WHEN n.viec IN({','.join(f"'Chuyển bước: {t}'" for t in CAC_DUYET)}) THEN 'gui' WHEN n.viec LIKE 'Duyệt (%' THEN CASE WHEN n.nd LIKE '% duyệt: %, __/__/____.%' THEN 'khach_duyet' ELSE 'duyet' END WHEN n.viec LIKE 'Trả sửa (%' THEN 'tra' END
    FROM dv_nk n JOIN dv_sx s ON s.id=n.doi_id WHERE n.loai='sx' AND """
_BCT = """SELECT 'bct',n.id,n.doi_id,'Báo cáo gửi khách '||b.tuan,n.viec,n.nd,n.luc,n.user_id,NULL,COALESCE((SELECT g.user_id FROM dv_nk g WHERE g.loai='bct' AND g.doi_id=n.doi_id AND g.id<n.id AND g.viec='Gửi duyệt' ORDER BY g.id DESC LIMIT 1),''),'','',1,
    CASE WHEN n.viec='Gửi duyệt' THEN 'gui' WHEN n.viec LIKE 'Duyệt lần %' THEN 'duyet' WHEN n.viec='Trả sửa' THEN 'tra' END FROM dv_nk n JOIN dv_bct b ON b.id=n.doi_id WHERE n.loai='bct' AND """
_BH = """SELECT 'bh',n.id,n.doi_id,b.xay_ra,n.viec,n.nd,n.luc,n.user_id,NULL,COALESCE(b.viet_id,''),'','',1,
    CASE WHEN n.viec IN('Viết, gửi duyệt','Sửa, gửi duyệt lại') THEN 'gui' WHEN n.viec='Duyệt, đưa vào Kho tri thức' THEN 'duyet' WHEN n.viec='Trả lại' THEN 'tra' END FROM dv_nk n JOIN dv_bh b ON b.id=n.doi_id WHERE n.loai='bh' AND """


def _nguon(x):
    """[(loại, câu SELECT, tham số)] các nguồn người này được xem, mỗi nguồn theo đúng phạm vi của màn gốc."""
    ds = [('hm', _HM, *dv.pham_vi(x))]
    if x.co('lich-noi-dung'):
        ds += [('bai', _BAI, *bai.pham_vi(x)), ('sx', _SX, *sx.pham_vi(x))]
    if x.co('xem_het'):
        ds.append(('bct', _BCT, '1' if x.co('hop-dong') else "b.tuan NOT LIKE 'HD-%'", []))
    if x.co('tri-thuc'):  # ai viết, lời trả lại chỉ người viết và người duyệt đọc được, như dv_bh.mot
        dk, a = dv_bh.pham_vi(x)
        ds.append(('bh', _BH, dk if x.co('tri_sua') else dk + ' AND b.viet_id=?', a if x.co('tri_sua') else [*a, x.user['id']]))
    return ds


def _luot(nguon):
    """(phần WITH, tham số): bảng luot gồm mọi lượt duyệt, kèm tu (giờ bắt đầu chờ), dau (1 là quyết định khép lần gửi đầu)."""
    cau = ' UNION ALL '.join(f'SELECT * FROM ({c}{dk})' for _, c, dk, _ in nguon)
    return f"""WITH tho AS ({cau}),
        moc AS (SELECT *, MAX(CASE WHEN kq='gui' THEN luc END) OVER truoc gui, MAX(CASE WHEN kq='duyet' THEN luc END) OVER truoc noi_bo,
            MIN(CASE WHEN khep AND (kq IN('duyet','tra') OR loai='sx' AND kq='khach_duyet') THEN id END) OVER (PARTITION BY loai,doi,buoc) khep_dau
            FROM tho WHERE kq IS NOT NULL WINDOW truoc AS (PARTITION BY loai,doi ORDER BY id)),
        luot AS (SELECT *, id=khep_dau AND kq IN('duyet','tra') dau, CASE WHEN loai='hm' AND {KHACH} THEN noi_bo ELSE gui END tu FROM moc WHERE kq<>'gui')""", [t for n in nguon for t in n[3]]


def _loc(x):
    """(điều kiện, tham số) theo thời gian, người duyệt, người làm, loại, ô tìm. Chưa gồm kết quả."""
    q, (k, a) = x.q, dv_loc_ky.loc(x.q, 'luc')
    dk, a = '1' + k, list(a)
    if q.get('duyet') == 'khach':
        dk += f' AND {KHACH}'
    elif q.get('duyet'):
        dk += f' AND ai=? AND NOT {KHACH}'
        a.append(x.user['id'] if q['duyet'] == 'toi' else doc_int(q['duyet'], 'Người duyệt'))
    if q.get('lam'):
        dk += " AND instr(','||lam||',',','||?||',')>0"
        a.append(str(x.user['id'] if q['lam'] == 'toi' else doc_int(q['lam'], 'Người làm')))
    if q.get('loai'):
        dk += ' AND loai=?'
        a.append(M.doc_chon(q['loai'], LOAI, 'Loại'))
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(nd),bo_dau(?))>0)'
        a += [t, t]
    return dk, a


def _gop(ds):
    """Cộng các nhóm rồi tính tỉ lệ, giờ chờ. Không có gì để chia thì None."""
    s = {k: sum(r[k] or 0 for r in ds) for k in ('so', 'dau', 'dat', 'co_cho', 'phut')}
    return {'so': s['so'], 'dau': s['dau'], 'dat': s['dat'], 'ti_le': round(100 * s['dat'] / s['dau']) if s['dau'] else None, 'co_cho': s['co_cho'], 'cho': round(s['phut'] / s['co_cho']) if s['co_cho'] else None}


def _thong_ke(ds):
    """Từ các nhóm (người, kết quả) → (thẻ thống kê, bảng theo người duyệt). Lượt của khách gộp một dòng, ai=None."""
    tk = {k: sum(r['so'] for r in ds if r['kq'] == k) for k in KQ}
    khach, noi_bo = [r for r in ds if r['kq'].startswith('khach')], [r for r in ds if not r['kq'].startswith('khach')]
    theo = [(i, [r for r in noi_bo if r['ai'] == i]) for i in dict.fromkeys(r['ai'] for r in noi_bo)] + ([(None, khach)] if khach else [])
    nguoi = [_gop(d) | {'ai': i, 'khach': d is khach, 'duyet': sum(r['so'] for r in d if r['kq'].endswith('duyet')), 'tra': sum(r['so'] for r in d if r['kq'].endswith('tra'))} for i, d in theo]
    return tk | {'tong': sum(tk.values()), 'noi_bo': _gop(noi_bo), 'khach': _gop(khach)}, sorted(nguoi, key=lambda n: (n['khach'], -n['so']))


def _cap(r):
    """Cấp duyệt để hiện: 'Cấp 1/2', tên bước của mục sản xuất, hoặc ''."""
    if r['loai'] == 'sx':
        return r['buoc'].strip('()').capitalize()
    m = re.search(r' cấp (\d/\d)(, còn chờ \d+ người)?', r['viec']) or re.search(r'()(, còn chờ \d+ người)', r['viec'])
    return (f'Cấp {m[1]}' if m[1] else 'Duyệt chung') + (m[2] or '') if m else 'Tự duyệt' if r['viec'].startswith('Tự duyệt') else ''


def _ten_khach(r, dt):
    """Tên người phía khách: tài khoản ở cổng đối tác, hoặc tên người ghi hộ đã nhập."""
    if r['dt_id']:
        return dt.get(r['dt_id'], '')
    m = re.match(r'.+? duyệt: (.+?), \d\d/\d\d/\d{4}', r['viec'] if r['loai'] == 'hm' else r['nd'])
    return m[1] if m and r['kq'] == 'khach_duyet' else ''


def _hien(db, ds):
    dt = dict(db.execute(f"SELECT id,ten FROM dv_dt WHERE id IN({','.join('?' * len(ds))})", [r['dt_id'] for r in ds]).fetchall()) if ds else {}
    for r in ds:
        if r['loai'] == 'bct':
            ky = r['ten'].rsplit(' ', 1)[1]
            r['ten'] = 'Báo cáo gửi khách, ' + dv_bct.KY[dv_bct.loai_ky(ky)]['ten'](ky)
        elif r['loai'] == 'bh':
            r['ten'] = dv_bh.rut(r['ten'])
        r |= {'cap': _cap(r), 'khach': _ten_khach(r, dt), 'lam': [int(i) for i in str(r['lam']).split(',') if i], 'dau': bool(r['dau'])}
        for k in ('viec', 'buoc', 'dt_id'):
            del r[k]
    return ds


def ds(x):
    """?tg=<kỳ, xem dv_loc_ky> &duyet=<id>|toi|khach &lam=<id>|toi &kq=dat|sua|duyet|tra|khach_duyet|khach_tra &loai=hm|bai|sx|bct|bh &q= &trang= &moi_trang=
    Thống kê theo mọi ô lọc trừ kq, để số trên các thẻ không đổi theo chính thẻ đang bấm."""
    nguon = _nguon(x)
    (dau, a0), (dk, a), (moi, trang) = _luot(nguon), _loc(x), M.trang(x.q)
    dk_kq, a_kq = '', []
    if x.q.get('kq'):
        kq = NHOM_KQ[M.doc_chon(x.q['kq'], NHOM_KQ, 'Kết quả')]
        dk_kq, a_kq = f" AND kq IN({','.join('?' * len(kq))})", list(kq)
    # Một câu cho cả ba phần, để bảng luot chỉ dựng một lần: 0 là thống kê, 1 là trang đang xem, 2 là người duyệt để chọn
    phan = [[], [], []]
    for p, d in x.db.execute(f"""{dau} SELECT 0,json_object('ai',ai,'kq',kq,'so',so,'dau',dau,'dat',dat,'co_cho',co_cho,'phut',phut) FROM(SELECT CASE WHEN {KHACH} THEN NULL ELSE ai END ai,kq,COUNT(*) so,SUM(dau) dau,SUM(dau AND kq='duyet') dat,COUNT(tu) co_cho,SUM((julianday(luc)-julianday(tu))*1440) phut
        FROM luot WHERE {dk} GROUP BY 1,2)
        UNION ALL SELECT 1,json_object('loai',loai,'id',id,'doi',doi,'ten',ten,'viec',viec,'nd',nd,'luc',luc,'ai',ai,'dt_id',dt_id,'lam',lam,'lam_ngoai',lam_ngoai,'buoc',buoc,'kq',kq,'dau',dau,'cho',CAST(ROUND((julianday(luc)-julianday(tu))*1440) AS INTEGER))
        FROM(SELECT * FROM luot WHERE {dk}{dk_kq} ORDER BY luc DESC,loai,id DESC LIMIT ? OFFSET ?)
        UNION ALL SELECT 2,ai FROM(SELECT DISTINCT ai FROM luot WHERE ai IS NOT NULL AND NOT {KHACH} ORDER BY ai LIMIT 200)""", (*a0, *a, *a, *a_kq, moi, (trang - 1) * moi)):
        phan[p].append(d if p == 2 else json.loads(d))
    (tk, nguoi), d, chon = _thong_ke(phan[0]), phan[1], sorted(phan[2])
    d.sort(key=lambda r: -r['id'])  # câu gộp không hứa giữ thứ tự từng phần: xếp lại đúng luc giảm, loai tăng, id giảm
    d.sort(key=lambda r: r['loai'])
    d.sort(key=lambda r: r['luc'], reverse=True)
    tong = sum(tk[k] for k in a_kq) if a_kq else tk['tong']
    return {'ds': _hien(x.db, d), 'tong': tong, 'trang': trang, 'moi': moi, 'tk': tk, 'nguoi': nguoi, 'nguoi_duyet': chon, 'loai': {k: LOAI[k] for k, *_ in nguon}, 'xem_het': x.co('xem_het')}
