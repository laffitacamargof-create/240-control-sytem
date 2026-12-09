import ast
from pathlib import Path


def test_chain_selection_wizard_imports_tkinter_in_its_own_scope():
    source = Path(__file__).parents[1] / "desktop_sync" / "setup_wizard.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_choose_chain")
    imports_tk = any(
        isinstance(node, ast.Import) and any(alias.name == "tkinter" and alias.asname == "tk" for alias in node.names)
        for node in function.body
    )
    assert imports_tk, "_choose_chain must import tkinter locally; run_setup_wizard's local import is not in scope"
