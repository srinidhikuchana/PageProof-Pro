@echo off
cd /d "%~dp0"
set RAGAS_DO_NOT_TRACK=true
set OMP_NUM_THREADS=2
.venv\Scripts\python.exe benchmark.py || goto fail
if not exist .eval\Scripts\python.exe py -3.12 -m venv .eval
.eval\Scripts\python.exe -m pip install -r evaluation.txt || goto fail
.eval\Scripts\python.exe evaluate.py || goto fail
pause
exit /b
:fail
echo Run start-pro.bat first and check the errors above.
pause
exit /b 1
