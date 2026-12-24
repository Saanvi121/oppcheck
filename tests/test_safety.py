"""Safety boundary: the judged build is sandboxed.

Verification tools must work only on supplied local files. This test fails if any tool or
agent module imports a networking library. Only oppcheck/llm.py may reach the network,
and only to call the LLM provider.
"""

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "oppcheck"
NETWORK_MODULES = {"requests", "httpx", "urllib", "urllib3", "socket", "aiohttp", "http"}
ALLOWED = {PKG / "llm.py"}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_no_network_imports_outside_llm_client():
    offenders = {}
    for path in PKG.rglob("*.py"):
        if path in ALLOWED:
            continue
        bad = imported_modules(path) & NETWORK_MODULES
        if bad:
            offenders[str(path.relative_to(PKG))] = sorted(bad)
    assert not offenders, f"Network imports found: {offenders}"
