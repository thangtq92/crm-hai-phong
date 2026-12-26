"""Đọc tệp Excel và gọi song song, dùng chung cho các bài kiểm."""
import io
import threading
import xml.etree.ElementTree as ET
import zipfile

X = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def doc_xlsx(data):
    """Đọc lại tệp như một phần mềm bảng tính: mọi phần xml phải đúng, trang tính nối được từ workbook."""
    z = zipfile.ZipFile(io.BytesIO(data))
    assert z.testzip() is None
    for t in z.namelist():
        ET.fromstring(z.read(t))
    kq = []
    for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iterfind('.//m:row', X):
        kq.append([float(c.find('m:v', X).text) if c.find('m:v', X) is not None else ''.join(c.find('m:is', X).itertext()) for c in r.iterfind('m:c', X)])
    return kq


def cung_luc(*viec):
    kq = [None] * len(viec)

    def lam(i, f):
        kq[i] = f()
    ds = [threading.Thread(target=lam, args=(i, f)) for i, f in enumerate(viec)]
    for t in ds:
        t.start()
    for t in ds:
        t.join()
    return kq
