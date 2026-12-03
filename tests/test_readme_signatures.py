"""Every `### `func(...)`` heading in README.md must match the function's real signature."""
import inspect
import re
from pathlib import Path

import baseball_field_viz as bfv

README = Path(__file__).resolve().parents[1] / "README.md"


def _headings():
    return re.findall(r"^### `(\w+)\((.*)\)`", README.read_text(encoding="utf-8"), flags=re.M)


def test_readme_documents_every_public_function():
    assert {name for name, _ in _headings()} == set(bfv.__all__)


def test_readme_signatures_match_code():
    for name, args in _headings():
        real = str(inspect.signature(getattr(bfv, name))).strip("()").replace("'", '"')
        assert args == real, f"README says {name}({args}), code has {name}({real})"
