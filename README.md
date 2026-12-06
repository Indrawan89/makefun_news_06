# News Image — 6 December 2026

[![News](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/c/news-image-20261206)
[![Rank](https://make.fun/badge/news-image-20261206/Indrawan89/makefun_news_06/rank.svg)](https://make.fun/c/news-image-20261206)
[![Reward](https://make.fun/badge/news-image-20261206/Indrawan89/makefun_news_06/reward.svg)](https://make.fun/c/news-image-20261206)

One 1024x1024 poster summing up **Sunday 6 December 2026** in 41 stories:
1 lead + 10 regions x 4 stories. All stories first reported on 6 Dec 2026
— 25 tempting candidates from 2–5 Dec were rejected in the date-check audit
(see the footer of the poster and PROGRESS.md).

## Layout

- **Masthead:** "SUNDAY 6 DECEMBER 2026" + "41 STORIES FROM 10 REGIONS"
- **Lead:** Israel kills Hamas military chief Nafez Sabih in an overnight
  Gaza strike (announced Sunday by Netanyahu + Katz).
- **Region grid (2 x 5):** Middle East, Ukraine & E. Europe, Western
  Europe, Africa, South Asia, East Asia, SE Asia & Oceania, North America,
  Latin America, Global — 4 stories each.
- **Dotted world map** with 10 numbered pins (one per region) + a UTC
  timeline panel (03:00 Gambia count, 05:15 Kim visit, 05:25 Atesh
  sabotage, 06:00 Sabih announcement).
- **Footer audit:** the 25 rejected stories and their true dates, plus
  sources (Al Jazeera, AP, Reuters, Guardian, Xinhua, TASS, KCNA, AFP,
  Nature).

## Build

`main.py` is pure stdlib Python 3: own 5x7 bitmap font, own Canvas
primitives, own PNG encoder. Deterministic — two runs produce
byte-identical `entry.png`.

```
python3 main.py   # writes entry.png (1024x1024, <= 1 MiB)
```
