"""Lightweight stand-ins for the paid Gnani SDK so tests run without it or its keys.
Only applied when the real package is not installed."""
import importlib.util
import sys
import types

if importlib.util.find_spec("gnani") is None:
    gnani = types.ModuleType("gnani")
    stt = types.ModuleType("gnani.stt")
    tts = types.ModuleType("gnani.tts")

    class _Any:
        def __init__(self, *args, **kwargs):
            pass

    for name in ("GnaniSTTClient", "GnaniSTTStreamClient", "StreamErrorEvent",
                 "StreamTranscriptEvent"):
        setattr(stt, name, type(name, (_Any,), {}))
    stt.APIError = type("APIError", (Exception,), {})
    for name in ("GnaniTTSClient", "AudioConfig"):
        setattr(tts, name, type(name, (_Any,), {}))

    gnani.stt, gnani.tts = stt, tts
    sys.modules.update({"gnani": gnani, "gnani.stt": stt, "gnani.tts": tts})
