"""Adaptador CLI para git-big-picture; la presentacion es propia de ProjectBench."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

from .database import encode
from .errors import DomainError, require
from .project_tools import quiet_flags


def graph_image(tools, project_id, image_format="svg"):
    _, root = tools.root(project_id)
    require(image_format in {"svg", "png"}, "graph_format", "Formato de imagen no admitido.")
    require(
        importlib.util.find_spec("git_big_picture"),
        "graph_dependency",
        "Instala las dependencias de ProjectBench para usar git-big-picture.",
        409,
    )
    dot = shutil.which("dot")
    if not dot:
        candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Graphviz/bin/dot.exe"
        dot = str(candidate) if candidate.is_file() else None
    require(dot, "graphviz_missing", "Instala Graphviz para generar el grafico de Git.", 409)
    head = tools.git_command(root, "rev-parse", "HEAD")
    require(head.returncode == 0, "empty_repository", "El repositorio necesita al menos un commit.", 409)
    refs = tools.git_command(root, "for-each-ref", "--format=%(objectname) %(refname)").stdout
    defaults = {
        "bg": "#101513",
        "panel": "#19201c",
        "line": "#53664d",
        "text": "#eef2e9",
        "accent": "#d0f58a",
    }
    theme = tools.store.get_setting("theme", {})
    palette = {
        key: theme.get(key)
        if isinstance(theme.get(key), str) and re.fullmatch(r"#[a-fA-F0-9]{6}", theme[key])
        else value
        for key, value in defaults.items()
    }
    key = hashlib.sha256(
        encode(
            {
                "project": project_id,
                "root": str(root),
                "head": head.stdout,
                "refs": refs,
                "palette": palette,
                "format": image_format,
                "style": 1,
            }
        ).encode()
    ).hexdigest()
    directory = tools.store.db.data_dir / "cache/git-graphs"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (key + "." + image_format)
    if target.is_file():
        return target
    try:
        interpreter = Path(sys.executable)
        if interpreter.name.lower() == "pythonw.exe":
            interpreter = interpreter.with_name("python.exe")
        source = subprocess.run(
            [
                str(interpreter),
                "-m",
                "git_big_picture",
                "--graphviz",
                "--no-viewer",
                "--no-outfile",
                "--no-processed",
                "--branches",
                "--tags",
                "--roots",
                "--merges",
                "--bifurcations",
                str(root),
            ],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=35,
            env={
                **os.environ,
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_OPTIONAL_LOCKS": "0",
                "PYTHONIOENCODING": "utf-8",
            },
            **quiet_flags(),
        )
        require(source.returncode == 0, "graph_failed", "git-big-picture no pudo leer este repositorio.", 409)
        require(
            len(source.stdout) < 6 * 1024 * 1024,
            "graph_large",
            "El repositorio produce un grafico demasiado grande.",
            409,
        )
        data = source.stdout
        require(
            data.lstrip().startswith("digraph"),
            "graph_invalid",
            "La herramienta no devolvio un grafico valido.",
            409,
        )
        p = palette
        attributes = f'\n graph [bgcolor="{p["bg"]}",pad="0.4",nodesep="0.35",ranksep="0.65",splines="spline"];\n node [shape="box",style="rounded,filled",fillcolor="{p["panel"]}",color="{p["line"]}",fontcolor="{p["text"]}",fontname="Segoe UI",fontsize="12",margin="0.20,0.12",penwidth="1.3"];\n edge [color="{p["line"]}",arrowsize="0.7",penwidth="1.4"];\n'
        position = data.index("{") + 1
        data = data[:position] + attributes + data[position:]
        data = re.sub(
            r'color="/pastel13/[123]", style=filled',
            f'color="{p["accent"]}", fillcolor="{p["panel"]}", fontcolor="{p["accent"]}", penwidth="1.8", style="rounded,filled"',
            data,
        )
        image = subprocess.run(
            [dot, "-T" + image_format],
            input=data.encode("utf-8"),
            capture_output=True,
            check=False,
            timeout=35,
            **quiet_flags(),
        )
        require(
            image.returncode == 0 and len(image.stdout) < 12 * 1024 * 1024,
            "graph_render",
            "Graphviz no pudo dibujar este grafico.",
            409,
        )
        output = image.stdout
        if image_format == "svg":
            svg = ET.fromstring(output)
            for parent in svg.iter():
                for child in list(parent):
                    if child.tag.rsplit("}", 1)[-1] in {"script", "foreignObject", "image", "a"}:
                        parent.remove(child)
                for attribute in list(parent.attrib):
                    if attribute.lower().startswith("on") or attribute.rsplit("}", 1)[-1] in {"href", "src"}:
                        del parent.attrib[attribute]
            ET.register_namespace("", "http://www.w3.org/2000/svg")
            output = ET.tostring(svg, encoding="utf-8", xml_declaration=True)
        temporary = target.with_suffix(".tmp-" + str(os.getpid()) + "-" + str(threading.get_ident()))
        temporary.write_bytes(output)
        os.replace(temporary, target)
    except subprocess.TimeoutExpired as exc:
        raise DomainError(
            "graph_timeout",
            "El grafico ha superado el tiempo disponible. La consulta de commits sigue disponible.",
            409,
        ) from exc
    return target
