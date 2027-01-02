# Third-party code and content

## Distributed files

| Path | Material | Licence | Source |
|---|---|---|---|
| `site/viewer.js` | three.js 0.188.0, OrbitControls and BufferGeometryUtils, bundled with the local viewer | [MIT](site/three-LICENSE.txt) | [three.js](https://github.com/mrdoob/three.js) |
| `site/fonts/Inter.woff2` | Inter variable Latin and Cyrillic subset, optical size fixed at 14 | [SIL OFL 1.1](fonts/source/Inter-OFL.txt) | [Inter](https://github.com/rsms/inter) |
| `site/fonts/NotoSansJP.woff2` | Noto Sans JP variable subset with catalogue glyphs and kana | [SIL OFL 1.1](fonts/source/NotoSansJP-OFL.txt) | [Noto CJK](https://github.com/notofonts/noto-cjk) |

Both font licences are also shipped beside the subsets. The Adobe notice reserves the name “Source”. The Japanese subset retains the Noto family and uses no reserved name. The subset script checks the naming records. The posters and illustrations use rendered glyphs.

The idea and terms 001 to 160 come from a [Japanese sheet](https://x.com/a28szk/status/2138452776992776388) by Atsuya Suzuki ([@a28szk](https://x.com/a28szk)), Things, Inc. The descriptions, illustrations and geometry were prepared for this project. The Japanese definitions were translated from the English definitions.

## Build dependencies

These are installed locally. Versions are pinned in `requirements.txt` and `package-lock.json`. Their source distributions contain the applicable notices.

| Tool | Purpose | Licence |
|---|---|---|
| [esbuild](https://github.com/evanw/esbuild) | JavaScript bundling | MIT |
| [Manifold](https://github.com/elalish/manifold) | Solid modelling | Apache 2.0 |
| [trimesh](https://github.com/mikedh/trimesh) | STL export and verification | MIT |
| [NumPy](https://numpy.org/) | Array operations | BSD 3-Clause and bundled component notices |
| [SciPy](https://scipy.org/) | Spatial queries | BSD 3-Clause and bundled component notices |
| [Pillow](https://github.com/python-pillow/Pillow) | Rendering and image encoding | MIT-CMU |
| [fontTools](https://github.com/fonttools/fonttools) | Font subsetting and decoding | MIT |
| [Brotli](https://github.com/google/brotli) | WOFF2 compression | MIT |
