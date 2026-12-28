"""Phòng Media: đọc phần riêng của dự án (du_an/<mã>/media.json), kiểm từng ô rồi gộp với phần chung. Khai sai thì bỏ qua chỗ sai, không làm hỏng màn."""
import json
import os
from functools import lru_cache

from . import du_an
from .core import chuoi
from .media_dang import DANG as _DANG
from .media_nganh import HOP, LUU_Y
from .media_skill import SKILL

NGUYEN_LIEU = [('canh_that', 'Cảnh quay thật'), ('nguoi_noi', 'Người chịu lên hình nói'), ('anh_sp', 'Ảnh sản phẩm'), ('man_hinh', 'Màn hình phần mềm'), ('loi_khach', 'Lời khách thật, đã đồng ý'),
               ('ho_so', 'Hồ sơ, giấy tờ, số liệu'), ('ban_ve', 'Bản vẽ, mô hình 3D'), ('chua_co', 'Chưa có gì')]
# Dạng kèm danh sách ngành hợp (từ 5 điểm), ngành hợp nhất đứng đầu
DANG = {k: {**d, 'nganh': [n for n, _ in sorted(((n, h[k][0]) for n, h in HOP.items() if n != 'khac' and k in h and h[k][0] >= 5), key=lambda x: -x[1])]} for k, d in _DANG.items()}
LIEU = {k for k, _ in NGUYEN_LIEU}
VIEC = ('phan_tich', 'kich_ban', 'hinh', 'dung', 'sua')
CHAY = ('claude_code', 'claude_ai', 'ca_hai')


def _ds(v, dai=300, toi_da=40):
    return [chuoi(x, dai) for x in v if isinstance(x, str) and x.strip()][:toi_da] if isinstance(v, list) else []


def _doc_skill(k, v, loi):
    if not isinstance(v, dict) or not isinstance(v.get('ten'), str) or not (dang := [d for d in _ds(v.get('dang')) if d in DANG]):
        loi.append(f'Skill {k} thiếu tên hoặc dạng video')
        return None
    chi = v.get('chi') if v.get('chi') in (0, 1, 2) else 1  # không ghi thì coi là có tốn tiền, để phải duyệt
    return {**{o: chuoi(v.get(o), 600) for o in ('ten', 'lam_gi', 'uu_diem', 'han_che')}, 'goi': chuoi(v.get('goi') or k, 80), 'dang': dang, 'manh': [d for d in _ds(v.get('manh')) if d in DANG],
            'nganh': [n for n in _ds(v.get('nganh')) if n in LUU_Y], 'lieu': [n for n in _ds(v.get('lieu')) if n in LIEU], 'viec': [w for w in _ds(v.get('viec')) if w in VIEC],
            'can': _ds(v.get('can')), 'tra': _ds(v.get('tra')), 'dan': _ds(v.get('dan'), 600), 'chi': chi, 'ton_tien': chi > 0, 'chay': v['chay'] if v.get('chay') in CHAY else 'claude_ai', 'rieng': True}


def doc_rieng(du_lieu):
    """Khai báo riêng của dự án, đã kiểm và gộp với phần chung. Chỗ nào sai thì bỏ qua, ghi vào 'loi', không làm hỏng màn."""
    d, loi = (du_lieu if isinstance(du_lieu, dict) else {}), []
    skill = {k: v for k, v in SKILL.items() if k not in _ds(d.get('bo_skill')) or k == 'tu_lam'}
    for ten, kieu in (('skill', dict), ('cong', dict), ('kem', dict), ('duoc_noi', list), ('chua_chot', list), ('cam', list)):
        if d.get(ten) is not None and not isinstance(d[ten], kieu):
            loi.append(f'Mục {ten} sai dạng')
    lay = lambda ten: d[ten] if isinstance(d.get(ten), dict) else {}
    for k, v in lay('skill').items():
        if s := _doc_skill(k, v, loi):
            skill[k] = s
    cong = {}
    for k, v in lay('cong').items():
        if k in DANG and isinstance(v, dict) and type(v.get('diem')) is int:
            cong[k] = dict(diem=max(-15, min(15, v['diem'])), vi_sao=chuoi(v.get('vi_sao'), 300))
        else:
            loi.append(f'Điểm cộng của dạng {k} không đọc được')
    if d.get('nganh') and d['nganh'] not in LUU_Y:
        loi.append('Ngành không có trong danh sách')
    noi = [dict(chu=chuoi(x.get('chu'), 400), nguon=chuoi(x.get('nguon'), 200)) for x in (d.get('duoc_noi') if isinstance(d.get('duoc_noi'), list) else []) if isinstance(x, dict) and x.get('chu')]
    return dict(da_doc=True, nganh=d.get('nganh') if d.get('nganh') in LUU_Y else '', cam_gia=d.get('cam_gia') is not False, cam=_ds(d.get('cam'), 80), giong=chuoi(d.get('giong'), 600), hinh=chuoi(d.get('hinh'), 600),
                duyet=chuoi(d.get('duyet'), 300), duoc_noi=noi[:40], chua_chot=_ds(d.get('chua_chot'), 400), skill=skill, dang=DANG, cong=cong,
                kem={k: [s for s in _ds(v) if s in skill] for k, v in lay('kem').items()}, loi=loi)


@lru_cache(4)
def _tu_tep(tep, _dau):
    try:
        with open(tep, encoding='utf-8-sig') as f:
            return doc_rieng(json.load(f))
    except (OSError, ValueError):
        return {**doc_rieng({}), 'loi': ['Không đọc được media.json của dự án']}


def nap_rieng():
    """Phần riêng của dự án đang chạy. Không có tệp thì dùng phần chung."""
    tep = os.path.join(du_an.THU_MUC, 'media.json')
    return _tu_tep(tep, os.stat(tep).st_mtime_ns) if os.path.isfile(tep) else doc_rieng({})


def rieng_cua(r):
    return r if isinstance(r, dict) and r.get('da_doc') else doc_rieng(r)
