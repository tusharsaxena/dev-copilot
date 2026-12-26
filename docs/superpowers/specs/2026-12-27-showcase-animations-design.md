# Showcase animations: WebP and GIF, regular and hi-res

Status: approved by the owner 2026-12-27. Source: LibKa0s issue #145 and the owner's rulings of 2026-12-27.
Repo: dev-copilot (`/dev-copilot:wow-screenshot-showcase`, `scripts/showcase/`).

## Intent

The deck's animation should look as good as CurseForge's 2 MB file limit allows, and a hi-res copy
should exist for posts, videos and sites. Today's 960x540 GIF uses 0.45 to 1.36 MB of the limit,
is soft, and turns vivid interface colors gray or tan.

## What the owner decided

- Every build makes a regular and a hi-res version, each as WebP and as GIF.
- No transitions between slides, in either format, so the formats stay consistent.
- The WebP is the image uploaded to CurseForge and embedded at the top of the README.
- The size limit is hard: one byte over is a failure.
- Build it on the existing Pillow code (approach 1 below).

This supersedes the issue's "the existing 960x540 GIF stays exactly as it is".

## Outputs

All in `media/screenshots/showcase/`, committed with the deck. Same slides, same order, each slide
held 2.8 s, looping forever, hard cuts.

| File | Contents | Size limit | Uploaded |
|---|---|---|---|
| `showcase.webp` | 1920x1080, lossy, highest quality that fits | under 2,000,000 bytes | yes: featured image and README hero |
| `showcase.gif` | widest size that fits, up to 1920, own palette per slide | under 2,000,000 bytes | no |
| `showcase-hires.webp` | 1920x1080, lossless | none | no |
| `showcase-hires.gif` | 1920x1080, 256 colors per slide | none | no |

"Under" is strict: CurseForge's own check is `size < limit`. 2,000,000 is safe whether the site counts
2 MB as 2,000,000 or 2,097,152 bytes. The slide JPEGs keep their 1.9 MB budget.

## Fitting

- **WebP:** at 1920 wide, the highest quality from 100 down to 75 that fits. If none does, reduce the
  width at quality 75, not below 1280.
- **GIF:** search widths from 1920 down to 960 and 256, 192 or 128 colors per slide. Of the results that
  fit, keep the one closest to the original slides (compared at 1920x1080).
- **Still too big:** leave feature slides out from the end of the deck, as today. Both regular files
  then leave out the same slides, and the report names them. The hi-res files always carry every slide.
- **Nothing fits:** the build fails. An over-limit file is never written under a regular name, and
  `upload` re-checks the WebP's size before it opens the browser.
- Candidates are encoded in parallel, within the machine's cores and memory. Target: about a minute
  for a 9-slide deck.

## GIF color

Per-slide palettes already recover much of the lost color. During the build, compare Pillow's other
palette methods on Search Master and Aura Master, and use the best. No new program is installed.

## Command and code changes

- `gif.py` becomes `anim.py`: the fitting logic stays stdlib and testable with fake sizes; encoding
  stays in the venv. The wipe, iris and slide-over code is removed.
- `ka0s-showcase anim <path>` rebuilds the four files from the rendered slides. `gif` stays as an alias.
- `render`'s report lists all four with bytes, dimensions, settings and left-out slides.
- `upload`: `showcase.webp` takes the GIF's place in the ready check, plan, deck check, upload, order,
  star and record. The upload name is `<folder lowercased>-showcase.webp`.
- After the upload, confirm the CDN copy is still an animated WebP with every slide. If it is not,
  stop before the old gallery is deleted or the README is changed, and tell the owner.
- `set_hero` replaces an existing hero ending `.gif` or `.webp`.
- Docs follow: the command file, `wow-readme`, README, `docs/ARCHITECTURE.md`, `DEPENDENCIES.md`,
  `CLAUDE.md`, and a minor version bump to 2.38.0.

## Testing

- Unit tests for the fitting: exactly 2,000,000 bytes is refused and 1,999,999 accepted; the best
  fitting result wins; slides drop together; nothing fitting is an error.
- Venv tests that build a small deck: four files, right dimensions, one frame per slide, 2.8 s each,
  looping, and a pixel-exact hi-res WebP.
- README tests: a GIF hero is replaced by a WebP one, and a rerun keeps a single hero.
- Real decks: all 20 published addons built into a scratch folder, sizes and settings reported. No
  addon repo is touched.

## Approaches considered

1. **Extend the Pillow code (chosen).** Nothing to install; the owner's approved samples came from it.
   GIF color stays the weakest part.
2. **`gifski` and `img2webp`.** Probably better GIF color, but often larger files, and two more programs
   to maintain.
3. **Pillow for WebP, `gifski` for GIF.** Spends the effort on what is now the fallback file.

## Evidence (2026-12-27)

- Removing the wipe cut today's GIF by 34 to 40% on 8 decks.
- WebP without it, 1920x1080: Aura Master (9 slides) 1,983,778 bytes at quality 97; Search Master
  (7 slides) 989,268 at quality 100.
- GIF without it: Aura Master fits at 1152 wide (1,878,409 bytes), Search Master at 1920 (1,761,971).
- CurseForge's gallery uploader and description editor both list `image/webp`. That was read from the
  page's code; that an upload stays animated is not yet proven.

## Not in this work

- Rebuilding or uploading the 20 published addons' showcases. That is a separate step on the owner's
  go-ahead, one addon first, and it adds `*.webp binary` to the standard's and each addon's
  `.gitattributes`. Git already detects WebP as binary, so nothing breaks before then.
- Slide design, the JPEGs and the social preview.
- Hi-res beyond 1920x1080: the captures hold no more detail.
