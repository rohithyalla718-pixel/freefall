# Windows + Telugu preview

Based on upstream commit `2a563a4` (0.3.0). This checkout adds Telugu command
aliases and an optional single-request microphone launcher to the existing
Windows client. It is not yet a published release or a verified MSI build.

## Installed preview (PowerShell)

Install the Windows x64 MSI from this fork's preview release (once the
Windows build workflow completes). It includes
Python, the Windows client, and the microphone dependencies. In one terminal:

```powershell
freefall-brain --stt-language te
```

In another terminal:

```powershell
freefall-telugu
```

Press Enter to record a five-second Telugu request. The default is dry-run.
For background actions in an open Notepad window use
`freefall-telugu --mode background --private notepad`. Configure provider API
keys in the existing Freefall configuration before starting the brain and voice launcher.
This fork's MSI uses upstream's install location; it upgrades an existing
Freefall installation rather than installing side-by-side.

## Setup from source (PowerShell)

Install Python 3.11+, Rust with the MSVC toolchain, and Visual Studio C++ Build
Tools. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[voice]"
cargo build --manifest-path clients/Cargo.toml -p freefall-windows --release
```

Configure the planner and STT credentials using Freefall's existing environment
variables/configuration. The default speech provider is OpenAI; `te` is passed
as the language hint. Actual Telugu recognition quality depends on the speech
provider and has not been measured in this checkout.

Start the brain in one terminal:

```powershell
.\.venv\Scripts\freefall.exe serve --host 127.0.0.1 --stt-language te
```

In a second terminal, submit Telugu text:

```powershell
.\clients\target\release\freefall-windows.exe --text "కిందికి స్క్రోల్ చేయండి" --mode dry-run
```

Or record one spoken request (Enter starts a five-second recording):

```powershell
.\.venv\Scripts\python.exe -m freefall.windows_voice --client .\clients\target\release\freefall-windows.exe
```

To act on an open Notepad window:

```powershell
.\.venv\Scripts\python.exe -m freefall.windows_voice --client .\clients\target\release\freefall-windows.exe --mode background --private notepad
```

`--record-seconds 10` changes the recording length; `--stt provider:model`
selects an existing Freefall STT adapter. Audio is submitted to that provider
only after recording finishes, and silent recordings are discarded.
This is one request per invocation, not an always-listening voice UI. During
execution use the client's Esc-twice stop: the microphone launcher is no
longer listening. A recorded stop phrase cancels submission of that request.

## Instant phrases

| Telugu | Meaning |
|---|---|
| కిందికి స్క్రోల్ చేయండి | Scroll down |
| పైకి స్క్రోల్ చేయండి | Scroll up |
| తదుపరి ట్యాబ్ | Next tab |
| మునుపటి ట్యాబ్ | Previous tab |
| కొత్త ట్యాబ్ తెరవండి | New tab (browser only) |
| ఈ పేజీలో వెతుకు | Find on this page (browser only) |
| క్లిక్ చేయండి | Click at the pointer |
| జూమ్ ఇన్ / జూమ్ అవుట్ | Zoom in / out |
| మళ్ళీ | Repeat a recent scroll |
| ఆపు / ఆపండి / రద్దు చేయండి | Cancel the voice request |

Longer requests still go to the configured model. Literal Telugu text can be
sent with the existing `type "తెలుగు"` command. Instant phrases use the same
safety gate and platform restrictions as English. Some modifier shortcuts
are unavailable in the headless Windows background mode; Telugu aliases do
not change that limitation.

## Release status

The dedicated `Windows Telugu Preview` workflow runs Python regression tests,
Rust client tests, the MSI build and installation checks. It uploads the MSI,
this guide and SHA256SUMS as a build artifact. The release tag is
`v0.3.1-preview.1`; the numeric package/MSI version is `0.3.1`.
Voice dependencies are included in the Windows hashed dependency lock.
The upstream multi-platform release workflow excludes preview tags.

Local verification covers parsing, browser scoping, repeat expiry, Unicode
argument passing and stop phrases. Microphone capture, hosted Telugu
transcription, Windows desktop execution and installer installation still
require end-to-end verification.
