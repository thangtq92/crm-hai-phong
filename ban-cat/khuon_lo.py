"""Khuôn nhận ra khóa, mã bí mật lọt vào mã. Dùng chung cho lúc sắp đẩy (kiem_truoc.py) và lúc quét cả kho (trung_tam/kiem/lo_khoa_kiem.py), chạy được trên mọi máy."""
import re

KHOA = re.compile(r'sk-(?:ant|proj|live)-[\w-]{16,}|\bEAA[A-Za-z0-9]{40,}|\bAIza[\w-]{30,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}|\bxox[abp]-[\w-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY')
