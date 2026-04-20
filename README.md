# Local Gemma 4 E4B

This workspace is set up to use:

- `Ollama` as the local model runtime
- `gemma4:e4b` as the downloaded model
- `C:\Users\jaebu\anaconda3\envs\whisperx\python.exe` as the Python client environment

That means the model itself is not embedded inside the Conda env, but every repo script here launches from the `whisperx` environment and talks to the local Ollama API on `http://localhost:11434`.

## What is included

- `app.py`: simple Tkinter chat app
- `cli_chat.py`: terminal chat client
- `gemma_client.py`: small reusable Ollama client
- `start-gemma-ui.ps1`: launches the desktop app with `whisperx` Python
- `start-gemma-cli.ps1`: launches the CLI with `whisperx` Python
- `start-gemma-e2b-cli.cmd`: launches the CLI pinned to `gemma4:e2b`
- `start-gemma-e26b-cli.cmd`: launches the CLI pinned to `gemma4:26b`
- `start-gemma-e31b-cli.cmd`: launches the CLI pinned to `gemma4:31b`

## Launch the desktop app

```powershell
.\start-gemma-ui.ps1
```

Or, if PowerShell execution policy blocks local scripts:

```powershell
.\start-gemma-ui.cmd
```

## Launch the CLI

```powershell
.\start-gemma-cli.ps1
```

Single prompt:

```powershell
.\start-gemma-cli.ps1 --ask "Explain what this repo does."
```

Policy-safe Windows launcher:

```powershell
.\start-gemma-cli.cmd --ask "Explain what this repo does."
```

Pinned `E2B` launcher:

```powershell
.\start-gemma-e2b-cli.cmd --ask "Explain what this repo does."
```

Pinned `26B` launcher:

```powershell
.\start-gemma-e26b-cli.cmd --ask "Explain what this repo does."
```

Pinned `31B` launcher:

```powershell
.\start-gemma-e31b-cli.cmd --ask "Explain what this repo does."
```

Thinking is enabled by default for Gemma 4 in this repo. If you want the final answer only:

```powershell
.\start-gemma-cli.cmd --hide-thinking --ask "Explain what this repo does."
```

To disable thinking mode completely:

```powershell
.\start-gemma-cli.cmd --no-think --ask "Explain what this repo does."
```

Long prompt from file:

```powershell
.\start-gemma-cli.cmd --prompt-file prompt.txt
```

Long prompt from standard input:

```powershell
Get-Content prompt.txt -Raw | .\start-gemma-cli.cmd --stdin
```

## Notes for this laptop

- Default model: `gemma4:e4b`
- Optional smaller model: `gemma4:e2b`
- Optional workstation model: `gemma4:26b`
- Optional dense workstation model: `gemma4:31b`
- Default context in the app and CLI: `8192`
- The lower default context is intentional so E4B is more practical on this machine.
- `--ask` goes through the Windows command line, so very long prompts should use `--prompt-file` or `--stdin`.
- Gemma 4 thinking mode is enabled by default in both the CLI and UI.
- The UI has `Thinking Mode` and `Show Trace` toggles.
- Ollama is installed under `%LOCALAPPDATA%\Programs\Ollama`
- The local API is served at `http://localhost:11434`

## Quick health check

```powershell
& "C:\Users\jaebu\anaconda3\envs\whisperx\python.exe" -c "import requests; print(requests.get('http://localhost:11434/api/version', timeout=20).json())"
```
