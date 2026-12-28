@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
set "PATH=%PATH%;C:\Program Files\Git\cmd;C:\Program Files\nodejs"
python -X utf8 -B "%~dp0ban-cat\phat_hanh.py" %*
exit /b %ERRORLEVEL%
