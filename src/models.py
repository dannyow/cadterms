"""One triangulation for the printable STL, interactive view and renderer."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

from geometry import model, M, Mesh
from render import picture


def compile_renderer():
    compiler = os.environ.get("CXX") or shutil.which("clang++") or "g++"
    subprocess.run([compiler, "-std=c++17", "-O3", "-shared", "-fPIC",
                    "src/raster.cpp", "-o", ".tmp/raster.so"], check=True)


def image_id(locales, lang, k):
    label = locales[lang]["labels"].get(k)
    for code, data in locales.items():
        if data["labels"].get(k) == label:
            return k if code == "en" else f"{k}-{code}"


def export(k, variants):
    parts, notes = model(int(k))
    assert bool(next(iter(variants.values()))) == any(n[2] for n in notes), k
    indices, offset = [], 0
    for vert, faces, _ in parts:
        indices.append(faces + offset)
        offset += len(vert)
    v = np.concatenate([p[0] for p in parts]).astype("<f")
    c = np.concatenate([p[2] for p in parts])
    order = np.argsort(c, kind="stable")
    f = np.concatenate(indices)[order].astype("<u4")
    c = c[order]
    # Hex keeps binary model data distinct from words in the source audit.
    assert len(v) < 65536, k
    payload = (v.tobytes()+f.astype("<u2").tobytes()+c.tobytes()).hex()
    data = json.dumps([len(v), len(f), payload, notes], separators=(",", ":"))
    Path(f"site/data/{k}.js").write_text(f'window.showPart("{k}",{data});\n')
    path = Path(f"site/stl/{k}.stl")
    trimesh.Trimesh(v, f, process=False).export(path)
    m = trimesh.load_mesh(path)
    assert m.is_volume and np.isfinite(m.vertices).all() and len(f) == len(m.faces), k
    assert np.allclose(m.triangles, v[f], atol=1e-6), k
    solids = [M(Mesh(a,b)) for a,b,_ in parts]
    for j, solid in enumerate(solids):
        assert all((solid ^ s).volume() < 1e-4 for s in solids[:j]), k
    for stem, label in variants.items():
        for im, suffix in zip(picture(int(k), v[f], c, notes, label), ("", "-dark")):
            im.resize((675,384), Image.Resampling.LANCZOS).save(
                f"site/img/{stem}{suffix}.webp", quality=92, method=5)
    return path.stat().st_size
