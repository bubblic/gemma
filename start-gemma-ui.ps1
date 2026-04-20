$python = "C:\Users\jaebu\anaconda3\envs\whisperx\python.exe"

if (-not (Test-Path $python)) {
    throw "whisperx Python was not found at $python"
}

& $python "$PSScriptRoot\app.py"
