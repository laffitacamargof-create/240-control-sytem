import ast
from pathlib import Path


def test_setup_wizard_uses_a_visible_single_window_not_hidden_modal_dialogs():
    source = Path(__file__).parents[1] / "desktop_sync" / "setup_wizard.py"
    text = source.read_text(encoding="utf-8")
    tree = ast.parse(text)
    function = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "run_setup_wizard"
    )
    calls = [node for node in ast.walk(function) if isinstance(node, ast.Call)]
    assert any(isinstance(node.func, ast.Attribute) and node.func.attr == "Tk" for node in calls)
    assert any(isinstance(node.func, ast.Attribute) and node.func.attr == "mainloop" for node in calls)
    assert "root.withdraw()" not in text
    assert "Toplevel(root)" not in text


def test_wizard_verifies_chain_and_prepares_local_database_before_provisioning_business():
    source = Path(__file__).parents[1] / "desktop_sync" / "setup_wizard.py"
    text = source.read_text(encoding="utf-8")
    assert "/api/desktop/provision/chains/verify" in text
    assert 'cab_mode.get() == "template"' in text
    assert 'shutil.copy2(selected, destination)' in text
    assert text.index("chain_mode.get()") < text.index('"/api/desktop/provision/business"')
    assert "No se crea un archivo Access vacío" in text
