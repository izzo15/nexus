import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_import():
    from app.core.llm import LLMClient
    assert LLMClient is not None

def test_instantiation():
    from app.core.llm import LLMClient
    client = LLMClient()
    assert client.model is not None
