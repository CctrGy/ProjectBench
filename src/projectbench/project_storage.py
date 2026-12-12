import ctypes
import os
import re
import tempfile
import uuid
from pathlib import Path

from .errors import require


def documents_directory():
    if os.name == "nt":
        # FOLDERID_Documents through the shell, including redirected/OneDrive folders.
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("data1", wintypes.DWORD), ("data2", wintypes.WORD),
                        ("data3", wintypes.WORD), ("data4", ctypes.c_ubyte * 8)]

        folder = GUID.from_buffer_copy(uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le)
        result = ctypes.c_wchar_p()
        shell = ctypes.windll.shell32.SHGetKnownFolderPath
        shell.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE,
                          ctypes.POINTER(ctypes.c_wchar_p)]
        status = shell(ctypes.byref(folder), 0, None, ctypes.byref(result))
        require(status == 0, "documents_unavailable", "No se pudo resolver Documentos del usuario.")
        try:
            return Path(result.value)
        finally:
            free = ctypes.windll.ole32.CoTaskMemFree
            free.argtypes = [ctypes.c_void_p]
            free(ctypes.cast(result, ctypes.c_void_p))
    config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "user-dirs.dirs"
    if config.is_file():
        match = re.search(r'^XDG_DOCUMENTS_DIR="([^"]+)"', config.read_text(), re.MULTILINE)
        if match:
            return Path(match[1].replace("$HOME", str(Path.home())))
    return Path.home() / "Documents"


def available_directory(value):
    require(isinstance(value, str) and bool(value.strip()), "invalid_project_path", "Indica una carpeta absoluta.")
    path = Path(value).expanduser()
    require(path.is_absolute() and path.is_dir(), "invalid_project_path",
            "El directorio de proyectos debe existir y estar disponible; no se ha cambiado el destino.")
    try:
        with tempfile.TemporaryFile(dir=path):
            pass
        return path.resolve(strict=True)
    except OSError:
        require(False, "project_path_unavailable", "No se puede escribir en el directorio de proyectos.")


def project_destination(root, name):
    require(bool(name) and name == name.strip() and len(name) <= 255
            and name not in {".", ".."} and not re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
            and not name.endswith((".", " "))
            and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", name, re.IGNORECASE)
            and name.casefold() != "archived",
            "invalid_project_name", "El nombre no es válido como carpeta de proyecto (Archived está reservada).")
    root = available_directory(root)
    try:
        collision = any(p.name.casefold() == name.casefold() for p in root.iterdir())
    except OSError:
        require(False, "project_path_unavailable", "No se puede consultar el directorio de proyectos.")
    require(not collision,
            "project_folder_collision", "Ya existe una carpeta o archivo con ese nombre. Incorpora la carpeta existente o elige otro nombre.", 409)
    return root / name
