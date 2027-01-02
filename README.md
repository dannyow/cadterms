# CADTerms

**[cadterms.com](https://cadterms.com/)**

A visual reference for 192 mechanical design terms in English, Polish, Japanese, German and Russian. Each term has a picture, a short definition and a 3D model you can rotate or download as STL.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/search-dark.png">
  <img src="docs/search-light.png" alt="CADTerms showing search results for hole for screw head: counterbore, countersink and related screws">
</picture>

## Why

An LLM works best when you use the proper names for things. The problem starts when you move into a new field and don't know those names. I'm not a trained mechanical engineer. When I design parts I often know exactly how something should look, but not how to explain it, and that leads to long back-and-forth sessions with the LLM.

Some of the words don't help either, because they mean something else everywhere else. Here a boss is a raised pad for a hole or fastener, a gate is where plastic enters a mould, and a blank is a piece of sheet metal cut to shape before it is bent.

It's not about knowing the language. I often don't know the proper term in my mother tongue either.

## Search in your own words

You don't need to know the term to find it. Describe the thing in plain words, in any of the five languages:

| You type | You get |
|---|---|
| hole for screw head | Counterbore, Countersink |
| rounded corner | Outside radius (round), Inside radius (fillet) |
| bump for screw | Boss |
| gap between parts | Clearance (gap) |

Names, synonyms and term numbers work too. In the pictures, blue marks what the term names.

There are also [posters to print](site/posters/): one with every term and an A4 sheet for each section. The models are simplified to show the idea and are not manufacturing drawings.

## Build

The site also works offline: open [`site/index.html`](site/index.html) from a local copy. To rebuild it you need Python 3.12, Node.js 24 and a C++17 compiler.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm ci
python src/build.py
```

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to correct a translation, add a language, run the checks and publish.

## Licence and credit

Created by Daniel Owsianski ([@dannyow](https://x.com/dannyow)). Based on the idea and term list of a [Japanese sheet](https://x.com/a28szk/status/2138452776992776388) by Atsuya Suzuki ([@a28szk](https://x.com/a28szk)), Things, Inc.

[MIT licence](LICENSE). Fonts and libraries are listed in [third-party notices](THIRD_PARTY.md).
