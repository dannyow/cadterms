"""Build the publication from the repository root."""
import os
from pathlib import Path
import subprocess
import shutil
from concurrent.futures import ProcessPoolExecutor

Path(".tmp").mkdir(exist_ok=True)
os.environ.update(TMPDIR=str(Path(".tmp").resolve()), OPENBLAS_NUM_THREADS="1",
                  VECLIB_MAXIMUM_THREADS="1", OMP_NUM_THREADS="1", GOMAXPROCS="2")

from catalog import load, IDS, SECTIONS
from models import export, compile_renderer, image_id


def assets(locales):
    for sub in ("data", "img", "stl", "posters"):
        Path("site", sub).mkdir(parents=True, exist_ok=True)
    compile_renderer()
    variants = [{image_id(locales, lang, k): loc["labels"].get(k)
                 for lang, loc in locales.items()} for k in IDS]
    with ProcessPoolExecutor(max_workers=max(1, min(3, (os.cpu_count() or 1)-4))) as pool:
        sizes = list(pool.map(export, IDS, variants))
    print(len(sizes), "closed models,", sum(sizes), "bytes,", max(sizes), "largest")
    for folder, ext in (("data", "js"), ("stl", "stl")):
        assert {p.stem for p in Path("site", folder).glob(f"*.{ext}")} == set(IDS)


def website(locales):
    from pages import publish
    for name in ("style.css", "favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        shutil.copyfile("src/"+name, "site/"+name)
    shutil.copytree("src/flags", "site/flags", dirs_exist_ok=True)
    subprocess.run(["node_modules/.bin/esbuild", "src/viewer.js", "src/app.js",
                    "--bundle", "--minify", "--outdir=site"], check=True)
    shutil.copyfile("node_modules/three/LICENSE", "site/three-LICENSE.txt")
    publish(locales)


def main():
    locales = load()
    from poster import poster
    assets(locales)
    website(locales)
    with ProcessPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 1)-4))) as pool:
        jobs = [pool.submit(poster, locales, lang, only) for only in (None, *SECTIONS) for lang in locales]
        for job in jobs:
            job.result()
    from check_site import verify
    verify()


if __name__ == "__main__":
    main()
