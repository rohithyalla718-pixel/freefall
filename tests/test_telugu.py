"""Telugu uses the same command parser and execution constraints as English."""

import unittest
from argparse import Namespace
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from freefall.audio.utterance import is_stop
from freefall.instant import InstantError, match, plan
from freefall.windows_voice import _run, client_args


class TeluguCommands(unittest.TestCase):
    def test_voice_passes_unicode_without_shell_interpretation(self):
        text = 'తెలుగు "పరీక్ష" & echo injected'
        self.assertEqual(
            client_args("client.exe", text, "background", "notepad"),
            ["client.exe", "--text", text, "--mode", "background", "--private", "notepad"],
        )
        with self.assertRaises(ValueError):
            client_args("client.exe", text, "background", None)
        with self.assertRaises(ValueError):
            client_args("client.exe", text, "drive", "notepad")

    def test_windows_shortcuts_and_browser_scope(self):
        for telugu, english in (
            ("కిందికి స్క్రోల్ చేయండి", "scroll down"),
            ("పైకి స్క్రోల్ చేయి", "scroll up"),
            ("తదుపరి ట్యాబ్", "next tab"),
            ("మునుపటి ట్యాబ్", "previous tab"),
            ("కొత్త ట్యాబ్ తెరువు", "new tab"),
            ("వెనక్కి వెళ్ళు", "go back"),
            ("ఈ పేజీలో వెతుకు", "find on this page"),
            ("జూమ్ ఇన్", "zoom in"),
        ):
            for app in ("msedge", "notepad", None):
                with self.subTest(text=telugu, app=app):
                    self.assertEqual(
                        match(telugu, platform="windows", app=app),
                        match(english, platform="windows", app=app),
                    )
        intent = match("కొత్త ట్యాబ్ తెరువు", platform="windows", app="msedge")
        self.assertEqual(plan(intent, 800, 600), ["press control+t"])

    def test_click_requires_pointer(self):
        intent = match("క్లిక్ చేయండి")
        with self.assertRaises(InstantError):
            plan(intent, 800, 600)
        self.assertEqual(plan(intent, 800, 600, (10, 20)), ["click 10 20"])

    def test_repeat_expiry(self):
        self.assertIsNone(match("మళ్ళీ"))
        self.assertIsNone(match("మళ్ళీ", last_scroll=(0, 0, 360), now=16))
        intent = match("మళ్ళీ", last_scroll=(0, 0, 360), now=1)
        self.assertEqual(plan(intent, 800, 600), ["scroll 400 300 0 360"])

    def test_literal_text_and_compound_requests(self):
        self.assertEqual(match('type "క్లిక్ చేయండి"').text, "క్లిక్ చేయండి")
        for text in ('"క్లిక్ చేయండి"', "క్లిక్ చేయండి తరువాత టైప్ చేయండి", "క్లిక్ చేయండి\nఆపు"):
            self.assertIsNone(match(text))
        self.assertEqual(match("  క్లిక్   చేయండి! "), match("click"))

    def test_stop_whole_utterances(self):
        for text in ("ఆపు", "ఆపండి!", "ఆగు", "ఆగండి", "రద్దు చేయి", "రద్దు చేయండి", "ఆపు ఆపు"):
            self.assertTrue(is_stop(text), text)
        for text in ("టైమర్ ఆపు", "ఆపు అని టైప్ చేయి", "రద్దు చేయండి అనే పదాలు"):
            self.assertFalse(is_stop(text), text)


class TeluguVoicePipeline(unittest.IsolatedAsyncioTestCase):
    async def test_speech_stop_and_silence(self):
        for text, speech, expected_runs in (
            ("కిందికి స్క్రోల్ చేయండి", True, 1),
            ("ఆపు", True, 0),
            ("", False, 0),
        ):
            with self.subTest(text=text, speech=speech):
                sd = MagicMock()
                sd.RawInputStream.return_value.__enter__.return_value.read.return_value = (b"\x01\x00" * 1600, False)
                stt = SimpleNamespace(transcribe=AsyncMock(return_value=text), key_missing=False)
                args = Namespace(stt=None, record_seconds=1, mode="dry-run", private=None)
                with (
                    patch.dict("sys.modules", {"sounddevice": sd}),
                    patch("freefall.config.load_config", return_value=SimpleNamespace(stt="openai:test")),
                    patch("freefall.audio.stt.make_stt", return_value=stt),
                    patch("freefall.audio.utterance.heard_speech", return_value=speech),
                    patch("builtins.input", return_value=""),
                    patch("builtins.print"),
                    patch("freefall.windows_voice.subprocess.run", return_value=SimpleNamespace(returncode=0)) as run,
                ):
                    self.assertEqual(await _run(args, "client.exe"), 0)
                    self.assertEqual(run.call_count, expected_runs)
                    self.assertEqual(stt.transcribe.await_count, int(speech))
                    if expected_runs:
                        self.assertEqual(run.call_args.args[0][2], text)


if __name__ == "__main__":
    unittest.main()
