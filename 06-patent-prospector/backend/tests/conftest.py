"""Test isolation: never call a real LLM provider during the test suite.

`Settings` reads `.env` and the environment at import time, so a developer with
Ollama enabled locally would otherwise make every API test wait ~40s for a 27B
model. Force the deterministic template path for tests.
"""

import os

os.environ["PATENT_PROSPECTOR_OLLAMA_ENABLED"] = "false"
os.environ["PATENT_PROSPECTOR_OPENROUTER_API_KEY"] = ""
os.environ["PATENT_PROSPECTOR_OPENROUTER_ENABLED"] = "false"
