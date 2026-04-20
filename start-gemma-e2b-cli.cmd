@echo off
set PYTHON_EXE=C:\Users\jaebu\anaconda3\envs\whisperx\python.exe

if not exist "%PYTHON_EXE%" (
  echo whisperx Python was not found at "%PYTHON_EXE%"
  exit /b 1
)

"%PYTHON_EXE%" "%~dp0cli_chat.py" --model gemma4:e2b %*
