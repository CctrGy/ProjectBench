"""Portable, opt-in Windows folder decoration for recognized project folders."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path, PurePosixPath

ASSETS = Path(__file__).parent / "web/folder-icons"
MARKER = "; ProjectBench folder icon v1"


def linked(path):
    return path.is_symlink() or bool(path.exists() and getattr(path.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x400)


def _attributes(path, bits):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetFileAttributesW.argtypes = [ctypes.c_wchar_p]
    kernel.GetFileAttributesW.restype = ctypes.c_uint32
    kernel.SetFileAttributesW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
    current = kernel.GetFileAttributesW(str(path))
    if current == 0xFFFFFFFF or not kernel.SetFileAttributesW(str(path), current | bits):
        raise ctypes.WinError(ctypes.get_last_error())


def apply_folder_icons(root, sections=None):
    """Decorate existing standard folders only; preserve foreign desktop.ini files."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("La raíz del proyecto no es una carpeta.")
    catalog = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
    result = {"root": str(root), "applied": [], "skipped": [], "errors": []}
    # This project-owned folder also carries portable Windows icon resources.
    project_dir = root / ".project"
    if linked(project_dir) or not project_dir.resolve().is_relative_to(root):
        raise ValueError("La carpeta .project debe permanecer dentro del proyecto.")
    project_dir.mkdir(exist_ok=True)
    resources = project_dir / "folder-icons"
    if linked(resources) or not resources.resolve().is_relative_to(root):
        raise ValueError("Los recursos deben permanecer dentro del proyecto.")
    resources.mkdir(exist_ok=True)
    paths = dict(catalog["paths"])
    if sections is None:
        manifest = project_dir / "projectbench.json"
        if manifest.is_file() and not linked(manifest) and manifest.stat().st_size <= 2 * 1024 * 1024:
            try:
                value = json.loads(manifest.read_text(encoding="utf-8-sig"))
                sections = (value.get("workspace") or {}).get("sections", []) if value.get("format") == "projectbench.project" else []
            except (OSError, ValueError, AttributeError):
                sections = []
    if not isinstance(sections, list):
        sections = []
    for section in sections[:50]:
        if not isinstance(section, dict):
            continue
        relative, kind = section.get("path", ""), section.get("icon", "")
        if not isinstance(relative, str) or not isinstance(kind, str):
            continue
        path = PurePosixPath(relative.replace("\\", "/"))
        if (path.parts and "\0" not in relative and path.parts[0].startswith(".") and path.parts[0].casefold() not in {".git", ".venv", ".project", ".agents"}
                and not path.is_absolute() and ".." not in path.parts and ":" not in relative and kind in catalog["types"]):
            paths.setdefault(str(path), kind)
    for relative, kind in paths.items():
        folder = root / relative
        if not folder.is_dir():
            continue
        parts = Path(relative).parts
        if any(linked(root.joinpath(*parts[:index])) for index in range(1, len(parts) + 1)) or not folder.resolve().is_relative_to(root):
            result["skipped"].append({"path": relative, "reason": "enlace no personalizable"})
            continue
        ini = folder / "desktop.ini"
        try:
            if ini.is_symlink():
                result["skipped"].append({"path": relative, "reason": "desktop.ini es un enlace"})
                continue
            if ini.exists():
                raw = ini.read_bytes()
                old = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig", errors="replace")
                if not old.startswith(MARKER + "\r\n"):
                    result["skipped"].append({"path": relative, "reason": "personalización existente conservada"})
                    continue
            icon = resources / f"{kind}.ico"
            if icon.is_symlink() or not icon.resolve().is_relative_to(root):
                raise ValueError("El icono no puede ser un enlace externo.")
            content = (ASSETS / f"{kind}.ico").read_bytes()
            if not icon.exists() or icon.read_bytes() != content:
                icon.write_bytes(content)
            reference = os.path.relpath(icon, folder).replace("/", "\\")
            text = f"{MARKER}\r\n[.ShellClassInfo]\r\nIconFile={reference}\r\nIconIndex=0\r\n"
            payload = text.encode("utf-16")
            if not ini.exists() or ini.read_bytes() != payload:
                ini.write_bytes(payload)
            if os.name == "nt":
                _attributes(ini, 0x2 | 0x4)  # Hidden + System, preserving other flags.
                _attributes(folder, 0x1)  # Read-only enables shell folder customization.
                shell = ctypes.WinDLL("shell32")
                shell.SHChangeNotify.argtypes = [ctypes.c_long, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
                shell.SHChangeNotify(0x1000, 0x5, ctypes.cast(ctypes.c_wchar_p(str(folder)), ctypes.c_void_p), None)
            result["applied"].append(relative)
        except (OSError, ValueError) as exc:
            result["errors"].append({"path": relative, "reason": str(exc)})
    return result
