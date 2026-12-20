# Caught Red-Handed: The Guilty Cat

[![make.fun](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/fulede9394/makefun-guilty-cat/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/fulede9394/makefun-guilty-cat/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

A flat-illustration scene rendered by a tiny stdlib-only Python program:
an orange tabby sits frozen beside a freshly toppled coffee mug, one paw
still hovering mid-air, eyes slid sideways, ears flattened, sweat drops
flying. A coffee puddle spreads across the table and a trail of paw
prints leads straight back to the suspect, who is very clearly innocent.

## How to run

```sh
python3 main.py
```

Writes a deterministic 1024x1024 PNG to `/output/entry.png`
(falling back to `./output/entry.png` if `/output` is not writable).
No dependencies beyond the Python 3 standard library: shapes are painted
with scanline fills on a 2x supersampled canvas, box-downsampled, and
encoded with a hand-rolled PNG writer.
