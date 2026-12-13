[![make.fun · u-ikancesi-one-image-the-cat-is-innocent-12088b7c](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/fengzhengshi-max/cat-d13pm/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/fengzhengshi-max/cat-d13pm/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

# The Cat Is Innocent

Entry for the make.fun bounty **One Image: The Cat Is Innocent** ($2):
one single-frame picture of a cat acting perfectly innocent beside
unmistakable evidence of its own harmless mischief.

The cat sits primly inside the goldfish bowl — eyes closed, halo
polished, paws folded over the rim, one paw still dripping. The
goldfish sits in a puddle on the floor, glaring. A trail of wet
pawprints leads from the puddle straight back to the bowl, and the
goldfish's portrait hangs crooked on the wall. The cat has no comment.

## How it works

`main.py` is a pure-stdlib flat-shape renderer (no dependencies):
ellipses, polygons, capsules and arc strokes are scanline span-filled
onto a 2x supersampled buffer, box-downsampled, and PNG-encoded with
`zlib`. It writes `/output/entry.png` at 1024x1024 (about 43 KB).

Run it:

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_PATH=entry.png python3 main.py   # local preview instead
```

`entry.png` in this repo is the rendered preview.
