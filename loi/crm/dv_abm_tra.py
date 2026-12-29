"""Hai bảng tra dùng khi tiếp cận khách mục tiêu: thông điệp theo vai trò mua hàng (td), tiêu chuẩn theo thị trường (tc). Ai xem được màn đều đọc; thêm, sửa, bỏ cần quyền lập kế hoạch."""
import json
import re

from . import core, dv_abm as A, dv_abm_cham as C, dv_mkt as M
from .core import Loi, bo_dau_cau, chuoi, nhat_ky, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_abm_td(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, vai TEXT NOT NULL DEFAULT 'khac', ap_luc TEXT NOT NULL DEFAULT '', noi_dau TEXT NOT NULL DEFAULT '', giai_phap TEXT NOT NULL DEFAULT '', bang_chung TEXT NOT NULL DEFAULT '', tai_lieu TEXT NOT NULL DEFAULT '', cau_chot TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dv_abm_tc(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, thi_truong TEXT NOT NULL DEFAULT '', yeu_cau TEXT NOT NULL DEFAULT '', nang_luc TEXT NOT NULL DEFAULT '', dieu_kien TEXT NOT NULL DEFAULT '', tinh_trang TEXT NOT NULL DEFAULT '',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
"""
M.BANG['abm_td'], M.BANG['abm_tc'] = ('dv_abm_td', 'thông điệp'), ('dv_abm_tc', 'tiêu chuẩn')
COT = {'td': {'ap_luc': 'Áp lực', 'noi_dau': 'Nỗi đau', 'giai_phap': 'Giải pháp', 'bang_chung': 'Bằng chứng', 'tai_lieu': 'Tài liệu cần gửi', 'cau_chot': 'Câu chốt'},
       'tc': {'thi_truong': 'Thị trường', 'yeu_cau': 'Yêu cầu', 'nang_luc': 'Năng lực hiện tại', 'dieu_kien': 'Điều kiện', 'tinh_trang': 'Tình trạng'}}
TEN_COT = {'td': 'Vai trò', 'tc': 'Tiêu chuẩn'}
DAI = {'thi_truong': 300, 'tinh_trang': 120}


def suy_vai(ten):
    """Vai trong hội đồng theo chức danh viết tự do. Không rõ thì 'khac'."""
    s = bo_dau_cau(ten)
    for k, mau in (('ms', r'mua sam|mua hang|procurement|purchas|vat tu'), ('cdt', r'chu dau tu|van hanh|owner|operation'), ('kt', r'ky thuat|ky su|\bcto\b|engineer|technical'), ('da', r'du an|\bpm\b|project')):
        if re.search(mau, s):
            return k
    return 'khac'


def ds(x):
    """?loai=td|tc &q= &trang= &moi_trang= → {ds, tong, trang, moi, sua}"""
    loai = M.doc_chon(x.q.get('loai'), COT, 'Bảng')
    dk, a = 'bo=0', []
    if t := chuoi(x.q.get('q'), 80):
        cot = ['ten', *COT[loai]]
        dk += f" AND ({' OR '.join(f'instr(bo_dau({c}),bo_dau(?))>0' for c in cot)})"
        a += [t] * len(cot)
    moi, trang = M.trang(x.q, 20)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_abm_{loai} WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"SELECT id,ten,{'vai,' if loai == 'td' else ''}{','.join(COT[loai])},updated FROM dv_abm_{loai} WHERE {dk} ORDER BY id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': d, 'tong': n, 'trang': trang, 'moi': moi, 'sua': x.co('hm_giao') and x.co('ghi')}


def theo_vai(db, vai):
    """Thông điệp của các vai này, cho ngăn chi tiết của khách."""
    return rows(db.execute(f"SELECT id,ten,vai,{','.join(COT['td'])} FROM dv_abm_td WHERE bo=0 AND vai IN(SELECT value FROM json_each(?)) ORDER BY id LIMIT 40", (json.dumps(sorted(vai)),)))


def luu(x, loai, b, im=False):
    """{id?, ten, vai (td), các cột của bảng}. Ô không gửi thì giữ nguyên."""
    A.can_giao(x)
    M.doc_chon(loai, COT, 'Bảng')
    khoa = 'abm_' + loai
    cu = M.lay(x.db, khoa, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Dòng này')
    g = cu or {}
    d = {'ten': re.sub(r'\s+', ' ', chuoi(b.get('ten', g.get('ten')), 300))} | {k: chuoi(b.get(k, g.get(k)), DAI.get(k, 4000)) for k in COT[loai]}
    if not d['ten']:
        raise Loi(f'Nhập {TEN_COT[loai].lower()}')
    if loai == 'td':
        d['vai'] = M.doc_chon(b.get('vai') or g.get('vai') or suy_vai(d['ten']), C.VAI, 'Vai')
    i = M.ghi(x.db, khoa, cu, d, x.user['id'])
    if not im:
        nhat_ky(x.db, x.user['id'], f"{'Sửa' if cu else 'Thêm'} {M.BANG[khoa][1]}", d['ten'])
    return i


def bo(x, loai):
    A.can_giao(x)
    M.bo(x, 'abm_' + M.doc_chon(loai, COT, 'Bảng'))
