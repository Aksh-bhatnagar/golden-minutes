import os

os.environ.setdefault("GROQ_API_KEY", "test-key")  # the SDK client needs one to be created

from tests import _stubs  # noqa: E402,F401
