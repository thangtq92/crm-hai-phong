"""API Phòng Media: kho mẫu, đề bài, gợi ý cách làm, kịch bản, kế hoạch, hàng đợi lệnh. Hàm ở đây chỉ nhận và trả, phép tính ở media_*.py."""
from . import core
from . import media as M
from . import media_ai, media_bai, media_bo_mau, media_kb, media_ke, media_kq, media_lenh, media_lo, media_loat, media_mau, media_nghe, media_soi, media_tep, media_viec
from .core import Tep, route

GHI, DUYET = (M.GHI, M.DUYET), M.DUYET
core.LON |= {'/api/media/mau/tep'}  # giới hạn thật là media_tep.TEP_TOI_DA, báo lỗi rõ hơn


@route('GET', '/api/media/chon', quyen=M.MAN)
def chon(x):
    """Danh sách cho các ô chọn: ngành, mục tiêu, nguyên liệu, kênh, dạng, cách làm, kiểu mở đầu, chặng."""
    r = M.rieng()
    dang, skill = {**media_nghe.DANG, **(r.get('dang') or {})}, {**media_nghe.SKILL, **(r.get('skill') or {})}
    return dict(nganh=media_nghe.NGANH, nganh_rieng=r.get('nganh') or '', muc_tieu=media_nghe.MUC_TIEU, nguyen_lieu=media_nghe.NGUYEN_LIEU, kenh={k: dict(ten=v['ten'], kho=v['kho'], dai=v['dai'], nen=v['nen']) for k, v in media_nghe.KENH.items()},
                dang={k: dict(ten=v['ten'], mo=v.get('mo', '')) for k, v in dang.items()}, skill={k: dict(ten=v['ten'], ton_tien=bool(v.get('ton_tien')), viec=v.get('viec') or []) for k, v in skill.items()},
                mo_dau=M.MO_DAU, chang=media_soi.CHANG, cua=M.CUA, loai=media_mau.LOAI, viec=media_lenh.VIEC, tt_lenh=M.TT_LENH, vai=media_lo.VAI, buoc=[t for _, t in M.BUOC], nguon=media_kq.NGUON)


@route('POST', '/api/media/mau_thu', quyen=DUYET)
def mau_thu(x):
    """{xoa}: thêm hoặc xóa bộ dữ liệu mẫu của riêng màn này."""
    return {'so': media_bo_mau.xoa(x.db) if x.body.get('xoa') else media_bo_mau.tao(x.db, x.user['id'])}


# ---------- Kho mẫu ----------
@route('GET', '/api/media/mau', quyen=M.MAN)
def mau(x):
    return media_mau.danh_sach(x)


@route('POST', '/api/media/mau/tep', quyen=GHI, raw=True)
def mau_tep(x):
    """Tệp lời .txt, .srt, .docx (tối đa 2 MB) -> {chu, cau}. Đọc xong là bỏ, không lưu tệp."""
    chu = media_tep.doc_kich_ban(x.raw)
    return {'chu': chu, 'cau': len(media_tep.tach(chu))}


@route('GET', '/api/media/mau/xem', quyen=M.MAN)
def mau_xem(x):
    return media_mau.chi_tiet(x, x.q.get('id'))


@route('POST', '/api/media/mau', quyen=GHI)
def mau_luu(x):
    return {'id': media_mau.luu(x, x.body)}


@route('POST', '/api/media/mau/bo', quyen=GHI)
def mau_bo(x):
    media_mau.bo(x, x.body.get('id'))


@route('GET', '/api/media/anh', quyen=M.MAN)
def anh(x):
    t = Tep('anh', 'image/jpeg', media_tep.doc_anh(x.q.get('ma')))
    t.xem = True
    return t


# ---------- Bảng, đề bài ----------
@route('GET', '/api/media/bang', quyen=M.MAN)
def bang(x):
    return media_bai.bang(x)


@route('GET', '/api/media/dong', quyen=M.MAN)
def dong(x):
    return media_bai.dong(x)


@route('GET', '/api/media/bai', quyen=M.MAN)
def bai(x):
    d = media_bai.chi_tiet(x, x.q.get('id'))
    return {**d, 'ke_tt': media_ke.tom_tat(d['bai'])}


@route('POST', '/api/media/bai', quyen=GHI)
def bai_luu(x):
    return {'id': media_bai.luu(x, x.body)}


@route('GET', '/api/media/bai/goi_y', quyen=M.MAN)
def goi_y(x):
    b = M.lay(x, x.q.get('id'))
    return {'ds': media_bai.goi_y(x, b), 'thieu': media_nghe.soi_bai(M.bai_dict(b), M.rieng())}


@route('POST', '/api/media/bai/giao', quyen=GHI)
def bai_giao(x):
    media_bai.giao(x, x.body)


@route('POST', '/api/media/bai/bo', quyen=GHI)
def bai_bo(x):
    media_bai.bo(x, x.body.get('id'))


@route('POST', '/api/media/bai/nhan_ban', quyen=GHI)
def nhan_ban(x):
    return {'id': media_bai.nhan_ban(x, x.body.get('id'))}


@route('POST', '/api/media/ke/giao', quyen=GHI)
def ke_giao(x):
    media_ke.giao(x, x.body)


@route('GET', '/api/media/loat/thu', quyen=GHI)
def loat_thu(x):
    """?id&so_ban&nhip&han: xem trước có kịp không, chưa ghi gì."""
    return media_loat.thu(x, x.q)


@route('POST', '/api/media/loat', quyen=GHI)
def loat(x):
    return media_loat.tao(x, x.body)


# ---------- Kịch bản ----------
@route('POST', '/api/media/kb/tao', quyen=GHI)
def kb_tao(x):
    return {'id': media_kb.tao(x, x.body)}


@route('POST', '/api/media/kb/luu', quyen=GHI)
def kb_luu(x):
    return media_kb.luu(x, x.body)


@route('POST', '/api/media/kb/bo', quyen=GHI)
def kb_bo(x):
    media_kb.bo(x, x.body)


@route('POST', '/api/media/kb/gui', quyen=GHI)
def kb_gui(x):
    media_kb.gui(x, x.body)


@route('POST', '/api/media/kb/duyet', quyen=DUYET)
def kb_duyet(x):
    media_kb.duyet(x, x.body)


@route('POST', '/api/media/kb/mo_lai', quyen=GHI)
def kb_mo_lai(x):
    media_kb.mo_lai(x, x.body)


@route('GET', '/api/media/kb/lenh', quyen=GHI)
def kb_lenh(x):
    """Lệnh viết kịch bản để chép sang Claude."""
    return {'chu': media_viec.lenh_viet(x, x.q.get('id'))}


@route('POST', '/api/media/dan', quyen=GHI)
def dan(x):
    """Dán kết quả từ Claude về."""
    return media_ai.dan(x, x.body)


# ---------- Hàng đợi ----------
@route('POST', '/api/media/lenh', quyen=GHI)
def lenh(x):
    return media_viec.tao(x, x.body)


@route('GET', '/api/media/lenh/chu', quyen=GHI)
def lenh_chu(x):
    return {'chu': media_viec.chu(x, x.q.get('id'))}


@route('POST', '/api/media/lenh/duyet_chi', quyen=DUYET)
def duyet_chi(x):
    media_viec.duyet_chi(x, x.body)


@route('POST', '/api/media/lenh/huy', quyen=GHI)
def lenh_huy(x):
    media_viec.huy(x, x.body)


# ---------- Trạm dựng: máy của công ty lấy việc qua Trung tâm (trung_tam/media_tram.py) ----------
@route('GET', '/api/media/tram', quyen=DUYET)
def tram(x):
    return {'ds': media_viec.ds_tram(x.db)}


@route('POST', '/api/media/tram/tao', quyen=DUYET)
def tram_tao(x):
    """{ten} -> {id, khoa}. Khóa chỉ trả một lần này."""
    return media_viec.tao_khoa(x, x.body.get('ten'))


@route('POST', '/api/media/tram/thu_hoi', quyen=DUYET)
def tram_thu_hoi(x):
    media_viec.thu_hoi(x, x.body.get('id'))
