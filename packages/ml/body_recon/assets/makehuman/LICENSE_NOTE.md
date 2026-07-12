# Provenance

`base.obj` and the `*.target` files here are extracted from the official
[MakeHuman](https://github.com/makehumancommunity/makehuman) data assets
(`makehuman/data/3dobjs/base.obj` and `makehuman/data/targets/macrodetails/`).

These specific asset files carry an explicit **CC0** release (see the header
comment inside each file, e.g. "This asset was explicitly released as CC0 in
september 2020"), which is why they're safe to bundle in a commercial
product. This is distinct from MakeHuman's *application code*, which is
AGPLv3 — we do not use or import any of MakeHuman's Python code, only these
CC0 data files, and our blending logic in `makehuman_fit.py` is an original
implementation.

Only 7 of MakeHuman's ~24 macrodetails target files are included (the
"young" age band across all 3 ethnicities x 2 genders) to keep this MVP's
asset footprint small. More can be copied in later the same way if the age
range or fidelity needs to expand.
