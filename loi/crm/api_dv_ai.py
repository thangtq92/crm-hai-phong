"""API giao hạng mục Kế hoạch cho nhân sự AI. Luật ở dv_ai.py."""
import threading

from . import dv_ai, dv_ai_doi, dv_ai_duyet, dv_ai_nhip  # noqa: F401  dv_ai_duyet tự gắn vào lúc duyệt, trả lại
from .core import route

threading.Thread(target=dv_ai_nhip.vong_lap, daemon=True, name='doi-ai').start()


@route('GET', '/api/dv/ai', quyen='hm_giao')
def doi(x):
    """-> {doi: [{ma, nguoi, ten, phong, truong, viec}], tinh_trang: {san, ly_do, hang, dang, hong, hom_nay, tran}}"""
    return {'doi': dv_ai_doi.xuat(), 'tinh_trang': dv_ai.tinh_trang(x.db)}


@route('POST', '/api/dv/ai', quyen='hm_giao')
def giao(x):
    """{ids, ai: mã|'tu'} -> {so, bo_qua: [{ten, ly}], nguoi, tinh_trang}"""
    return dv_ai.giao(x.db, x.user['id'], x.body.get('ids'), x.body.get('ai')) | {'tinh_trang': dv_ai.tinh_trang(x.db)}


@route('POST', '/api/dv/ai/viec', quyen='hm_giao')
def viec(x):
    """{id, viec: lai|dung}"""
    dv_ai_nhip.viec(x, x.body)
