"""Các đường gọi của cổng. Mỗi đường chỉ nhận, kiểm dữ liệu vào, trả kết quả; việc nằm ở dich_vu.py. Bảng đường: THIET-KE.md mục 2."""
import asyncio
import logging
import re
import time
from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, ValidationError
from starlette.exceptions import HTTPException

from .gioi_han import Vo
from .loi_api import LoiApi


def _sach(v):
    if re.search(r'[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]', v):
        raise ValueError('ký tự lạ')
    return v


def _so(v):
    if not 8 <= len(re.sub(r'[^0-9]', '', v)) <= 15:
        raise ValueError('số điện thoại')
    return v


def _chu(dai, ngan=0):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=ngan, max_length=dai), AfterValidator(_sach)]


class KhachMoi(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    ten: _chu(80, 2)
    sdt: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r'^\+?[0-9 ().-]{8,30}$'), AfterValidator(_so)]
    dong_y: Literal[True]
    nhu_cau: _chu(1000) = ''
    chien_dich: _chu(120) = ''


CAU = {'ten': 'Tên khách từ 2 tới 80 chữ', 'sdt': 'Số điện thoại chưa đúng', 'dong_y': 'dong_y phải là true: khách đã đồng ý để được liên hệ', 'nhu_cau': 'nhu_cau tối đa 1000 chữ, không có ký tự điều khiển',
       'chien_dich': 'chien_dich tối đa 120 chữ, không có ký tự điều khiển'}
NHIP = .5  # giây. Lượt có gọi CRM chỉ trả lời ở đúng các mốc này, để không đo giờ mà đoán được số nào đã có trong CRM
MA_LOI = {404: 'Không có đường gọi này', 405: 'Đường này không nhận kiểu gọi đó'}


def _doc_khach(than):
    """Câu lỗi chỉ nói tên trường, không chép lại dữ liệu đã gửi."""
    try:
        return KhachMoi.model_validate_json(than).model_dump()
    except ValidationError as e:
        o = e.errors(include_url=False, include_context=False, include_input=False)[0]
        raise LoiApi(422, 'Có trường không được nhận. Chỉ gửi: ' + ', '.join(KhachMoi.model_fields) if o['type'] == 'extra_forbidden' else CAU.get(next(iter(o['loc']), ''), 'Dữ liệu phải là một đối tượng JSON')) from None


def _mot(r, ten):
    """Giá trị một tiêu đề. Gửi lặp thì coi như không có, không đoán lấy dòng nào."""
    ds = r.headers.getlist(ten)
    return ds[0] if len(ds) == 1 else ''


def tao(ch, dv):
    thu = {} if ch.thu else {'docs_url': None, 'redoc_url': None, 'openapi_url': None}
    app = FastAPI(title='Cổng API đối tác', version='1', redirect_slashes=False, **thu)
    than_vao = {'requestBody': {'required': True, 'content': {'application/json': {'schema': KhachMoi.model_json_schema()}}}}

    async def chay(r, viec, ham):
        """Chạy việc ở luồng phụ vì có đọc kho và gọi mạng, rồi ghi nhật ký. ham(vet) điền vet['d'], vet['ma'] khi đã biết."""
        bd, vet, http = time.monotonic(), {'d': None, 'ma': ''}, 500

        def lam():
            nonlocal http
            try:
                http, kq = ham(vet)
                return JSONResponse(kq, http)
            except LoiApi as e:
                http = e.ma
                raise
            finally:
                if vet['d'] or http != 429:  # dò khóa dồn dập thì thôi ghi, kẻo phình kho
                    try:
                        dv.kho.nhat_ky(vet['d'], viec, http, vet['ma'], int((time.monotonic() - bd) * 1000))
                    except Exception as e:
                        logging.error('Không ghi được nhật ký: %s', type(e).__name__)
        try:
            return await run_in_threadpool(lam)
        finally:
            if vet['d']:
                await asyncio.sleep(NHIP - (time.monotonic() - bd) % NHIP)

    def noi(r):
        return r.client.host if r.client else '?'

    def nhan(vet, d, r, than):
        vet['d'] = d['ma']
        ma, moi = dv.gui_khach(d, _mot(r, 'Idempotency-Key'), _doc_khach(than))
        vet['ma'] = ma
        return 201 if moi else 200, {'ma': ma, 'trang_thai': 'da_nhan'}

    @app.get('/v1/song')
    async def song():
        return {'ok': True}

    @app.post('/v1/khach', status_code=201, openapi_extra=than_vao)
    async def gui_khach(r: Request):
        than = await r.body()
        return await chay(r, 'gui', lambda vet: nhan(vet, dv.theo_khoa(_mot(r, 'Authorization'), noi(r)), r, than))

    @app.post('/v1/webhook/khach', status_code=201, openapi_extra=than_vao)
    async def webhook(r: Request):
        than = await r.body()
        return await chay(r, 'webhook', lambda vet: nhan(vet, dv.theo_chu_ky(_mot(r, 'X-Doi-Tac'), _mot(r, 'X-Thoi-Gian'), _mot(r, 'Idempotency-Key'), than, _mot(r, 'X-Chu-Ky'), noi(r)), r, than))

    @app.get('/v1/khach/{ma}')
    async def tinh_trang(ma: str, r: Request):
        def ham(vet):
            d = dv.theo_khoa(_mot(r, 'Authorization'), noi(r))
            vet['d'] = d['ma']
            kq = dv.tinh_trang(d, ma)
            vet['ma'] = kq['ma']
            return 200, kq
        return await chay(r, 'xem', ham)

    @app.exception_handler(LoiApi)
    async def loi_api(r, e):
        return JSONResponse({'loi': e.cau}, e.ma, {'Retry-After': str(e.cho)} if e.cho else None)

    @app.exception_handler(HTTPException)
    async def loi_http(r, e):
        return JSONResponse({'loi': MA_LOI.get(e.status_code, 'Yêu cầu không hợp lệ')}, e.status_code, e.headers)

    @app.exception_handler(RequestValidationError)
    async def loi_kieu(r, e):
        return JSONResponse({'loi': 'Dữ liệu gửi lên chưa đúng'}, 422)
    app.add_middleware(Vo)
    return app
