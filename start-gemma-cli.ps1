param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Args
)

$python = "C:\Users\jaebu\anaconda3\envs\whisperx\python.exe"

if (-not (Test-Path $python)) {
    throw "whisperx Python was not found at $python"
}

& $python "$PSScriptRoot\cli_chat.py" @Args
