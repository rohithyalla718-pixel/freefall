"""Record one Telugu request and send it through the Windows client's normal path.

Run with ``python -m freefall.windows_voice``; requires the ``voice`` extra
and an installed/built freefall-windows.exe. The brain must already be running.
"""

from __future__ import annotations

import argparse
import asyncio
import shutil
import subprocess
import sys


def client_args(client: str, text: str, mode: str, private: str | None) -> list[str]:
    """Pass Unicode as one argv entry, never through cmd.exe or a shell."""
    if mode not in {"dry-run", "background", "guide"}:
        raise ValueError("unsupported mode")
    if mode == "background" and not private:
        raise ValueError("background mode requires --private APP")
    args = [client, "--text", text, "--mode", mode]
    if private:
        args.extend(["--private", private])
    return args


async def _run(args: argparse.Namespace, client: str) -> int:
    import sounddevice as sd

    from .audio.stt import make_stt, missing_key
    from .audio.utterance import clean_transcript, heard_speech, is_stop
    from .config import load_config

    overrides = {"stt_language": "te"}
    if args.stt:
        overrides["stt"] = args.stt
    cfg = load_config(overrides=overrides)
    stt = make_stt(cfg.stt, cfg)
    if missing_key(stt):
        raise ValueError("configure the API key for the selected STT provider first")
    # RawInputStream avoids adding NumPy just to record signed 16-bit PCM.
    chunks: list[bytes] = []
    rate = 16000
    print(f"Speech provider: {cfg.stt}; language: Telugu (te).")
    input(f"Press Enter to record {args.record_seconds} seconds: ")
    print("Recording…", flush=True)
    with sd.RawInputStream(samplerate=rate, channels=1, dtype="int16") as stream:
        remaining = rate * args.record_seconds
        while remaining:
            count = min(1600, remaining)
            data, overflowed = stream.read(count)
            if overflowed:
                raise RuntimeError("microphone overflow; please retry the recording")
            chunks.append(bytes(data))
            remaining -= count
    pcm = b"".join(chunks)
    if not heard_speech(pcm, rate):
        print("No speech detected.")
        return 0
    text = clean_transcript(await stt.transcribe(pcm, rate))
    if not text or is_stop(text):
        print("No task started.")
        return 0
    print(f"Heard: {text}", flush=True)
    return subprocess.run(client_args(client, text, args.mode, args.private), check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", default="freefall-windows.exe")
    parser.add_argument("--mode", choices=("dry-run", "background", "guide"), default="dry-run")
    parser.add_argument("--private", metavar="APP")
    parser.add_argument("--stt", help="STT provider:model, otherwise use Freefall configuration")
    parser.add_argument("--record-seconds", type=int, choices=range(1, 31), default=5, metavar="1..30")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("this launcher requires Windows")
    if args.mode == "background" and not args.private:
        parser.error("background mode requires --private APP")
    client = shutil.which(args.client)
    if client is None:
        parser.error("freefall-windows.exe not found; install it or pass --client PATH")
    try:
        return asyncio.run(_run(args, client))
    except (KeyboardInterrupt, EOFError):
        return 130
    except ImportError:
        print('Install Freefall with its voice extra: python -m pip install ".[voice]"', file=sys.stderr)
        return 1
    except Exception:
        # Provider errors can contain credentials or transcript text.
        print(
            "Voice request failed. Check the microphone, provider configuration and brain connection.", file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
