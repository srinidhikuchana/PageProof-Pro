@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
set "PY=.venv\Scripts\python.exe"
if not exist .venv\pro.ready (
  %PY% -m pip install --upgrade pip || goto fail
  %PY% -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu || goto fail
  %PY% -m pip install -r advanced.txt || goto fail
  echo installed>.venv\pro.ready
)
if not exist .env copy .env.example .env
set RAG_MODE=hybrid
set OMP_NUM_THREADS=2
%PY% app.py
exit /b
:fail
echo Setup failed. Check Python 3.12 x64, your internet connection and the error above.
pause
exit /b 1
