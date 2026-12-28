# chrome-extensions-assets

Public static assets loaded at runtime by Chrome extensions.

## Structure

Each extension has its own top-level directory, with assets grouped by purpose.

```
<extension>/<category>/<file>
```

| Directory | Contents |
|---|---|
| `ovice-helper/reactions/` | Reaction images for ovice helper |

## Usage

Always reference assets through a tag, never through a branch, so that a published extension keeps loading the same files.

```
https://raw.githubusercontent.com/tanusuke11/chrome-extensions-assets/<tag>/<extension>/<category>/<file>
```

Example:

```
https://raw.githubusercontent.com/tanusuke11/chrome-extensions-assets/v1/ovice-helper/reactions/clap.png
```

## Versioning

- Tags (`v1`, `v2`, ...) cover the whole repository.
- Published tags are immutable. Never move or delete them.
- To add or change assets, commit to `main` and create a new tag.

## Rules

- Do not rename, delete, or make this repository private. Published extensions depend on its URLs.
- Only add assets that may be made public.
- Bundle assets with the extension itself unless they need to be loaded from an external URL.
- Use lowercase letters, digits, and hyphens in file names.
- Compress images losslessly before committing.

## Asset specifications

### ovice-helper/reactions

| Format | Canvas | Artwork |
|---|---|---|
| PNG | 128 x 128 px, transparent background | Longest side 120 px, centered |
| GIF | 96 x 96 px | Fills most of the canvas |
| Animated PNG | 96 x 96 px, transparent background | Use instead of GIF when edges are blurred or semi-transparent |

`scripts/imgopt.py` losslessly compresses PNG and GIF files and verifies that every pixel is unchanged. It requires only Python 3. PNG files listed in `FIT` in the script are also resized to match the specification above, so their pixels do change.

```bash
python3 scripts/imgopt.py <input-dir> <output-dir>
```

`scripts/gif_to_apng.py` converts a GIF with a white background to an animated PNG with a transparent background.

```bash
python3 scripts/gif_to_apng.py <input.gif> <output.png>
```

`scripts/animate.py` turns a transparent PNG into an animated PNG. `<motion>` is `heart` (sways and beats), `thumb` (pulls back, then thrusts forward), `question` (tilts from side to side), `wave` (waves gently), `clap` (bounces twice), or `pop` (shrinks, then bursts).

```bash
python3 scripts/animate.py <motion> <input.png> <output.png>
```
