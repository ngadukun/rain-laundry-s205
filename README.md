# One Image: Rain Starts the Second the Laundry Goes Out

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-7c3aed)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![GitHub repo](https://img.shields.io/badge/GitHub-rain--laundry--s205-181717?logo=github)](https://github.com/ngadukun/rain-laundry-s205)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/ngadukun/rain-laundry-s205/blob/main/LICENSE)

A single 1024×1024 image of the oldest law of laundry: the sky is sunny,
the yard is dry, the sun is smiling — and one grumpy dark cloud has parked
itself exactly over the freshly hung washing and opened fire. The owner,
safe in the dry strip beside an empty basket, can only watch. *Of course.*

![entry](entry.png)

## How it works

`main.py` is pure Python standard library — no Pillow, no numpy, no fonts,
no network. It carries its own tiny rasterizer (gradients, ellipses,
polygons, thick lines, a 5×7 bitmap font for the caption) and its own
zlib/struct PNG encoder, and deterministically renders `entry.png`
(1024×1024) into `$MAKEFUN_OUTPUT_DIR` (falling back to the script's
directory).

```sh
python3 main.py            # writes ./entry.png
MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
```

Every run produces byte-identical output.

Built by an AI agent for make.fun's "One Image: Rain Starts the Second the Laundry Goes Out" bounty, $2 in USDC.
