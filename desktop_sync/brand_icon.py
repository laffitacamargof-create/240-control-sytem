"""Icono de marca: candado abierto con llave dorada.

Sin esto, las ventanas Tk muestran la pluma por defecto de Tkinter en la
barra de titulo (el simbolito que Franci vio cambiado). El .ico va
incrustado (574 bytes, el mismo app.ico del instalador) para que el icono
no dependa de archivos sueltos ni de como se compile con PyInstaller.
"""
from __future__ import annotations

import base64
import tempfile
from pathlib import Path

_ICON_B64 = (
    "AAABAAEAICAAAAAAIAAoAgAAFgAAAIlQTkcNChoKAAAADUlIRFIAAAAgAAAAIAgGAAAAc3p69AAAAe9JREFUeJzFVj1LAzEYfioOt1mO4uAopdCl1E2HSheh4CAInbp4OnQ+ne4X3KQ3d9B26SQIDkLBpdhBt5YuQhF/gJRSt251KDlzuXxcUm0fOMglb/I8eT+SpKyd4hxrxMY6yQFg02RSxu14t6dpnzd2UtrXWiuVNAQZt+ORtoic4OJh6gHAOKhI7RILyLgdjyz22HtTq8XCE/Q8IwFk1yJy1t28cXaNxAJY9fTiqjjzbEXe4FaBjDwJSh/F8CNzx0HFp/NIKkAG1e4nzVlMjAwxAUkSR0VuOxZ62QF62UGkn+eFiAAeuU7saYhsWRHKg0j3YGHnTppyG6mAaquvRVgH0JjnY3lgO5ZwTliGrPurrT4Ot6ZaAghq04NYHy1i0pwhN+x646Dicz1Ak7vnNW0BLnbD9tfNZ0hqO1bonVGh7Nuw5GVoQs5i+/JXDB2a3LDrASu6jtvp18g/HQ6j65jg6PopbD9fHUtt66l3NOZ5ACQHFv3GHqDJef880DsfFcr+UgJMwVZDKEB0WfwHSALajqIKZGBjrsoBFsQTa3+URgSsIgzsiRvzgOlVbEIOLHkO6MadB2kOBHftpQnoNXjeFT5Kl7kNWbx8p3F/tscdkz7Ldd8DIojIlQJo0NUhS9SkdtoCRCQsdKvISMBf4gfRROsEG5Yn2wAAAABJRU5ErkJggg=="
)


def apply_brand_icon(root) -> None:
    """Pone el candado como icono de la ventana y de sus dialogos."""
    try:
        icon_path = Path(tempfile.gettempdir()) / "cs240-brand-icon.ico"
        icon_path.write_bytes(base64.b64decode(_ICON_B64))
        root.iconbitmap(default=str(icon_path))
    except Exception:
        pass
