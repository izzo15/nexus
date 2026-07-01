import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_import():
    from app.core.router import parse_intents
    assert callable(parse_intents)

def test_coding_intent():
    from app.core.router import parse_intents
    intents = parse_intents('write a python script')
    assert len(intents) > 0
    assert intents[0][0] == 'coding'

def test_empty_input():
    from app.core.router import parse_intents
    assert len(parse_intents('')) == 0
