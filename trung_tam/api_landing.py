"""Màn Landing quảng cáo, chỉ Chủ hệ thống. Nghiệp vụ ở landing_ql.py."""
from . import landing_ql as L
from .nen import route

khoi_tao = L.khoi_tao


@route('GET', '/tt/api/landing', vai=('chu',))
def xem(x):
    return L.xem()


@route('POST', '/tt/api/landing', vai=('chu',))
def luu(x):
    return L.luu(x.user['id'], x.body)


@route('POST', '/tt/api/landing/chuan-bi', vai=('chu',))
def chuan_bi(x):
    return L.chuan_bi(x.user['id'], x.body)


@route('GET', '/tt/api/landing/chi', vai=('chu',))
def cac_ngay(x):
    return L.cac_ngay(x.q.get('ma'))


@route('POST', '/tt/api/landing/chi', vai=('chu',))
def chi(x):
    return L.chi(x.user['id'], x.body)
