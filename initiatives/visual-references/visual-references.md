# visual-references — mocap-writer

**Status:** Planned — not started (2026-12-15).

**Goal:** the creator sees the film's images while writing. The scene under
the cursor shows the pictures of its set, characters, props and wardrobe,
and a picture or a 3D model for an item is found from inside the writer:
first in the creator's own library, then on Poly Haven.

**Why:** while writing, the creator often has an image in mind (Rafael,
2026-12-15). The bible already keeps photos, references and `.blend` files
per item, but shows them as file names only (`trelby/bibleform.py:212`),
and the cursor's scene as item names only (`trelby/biblepanel.py:573`).

**Scope:** thumbnails in the item's form and for the cursor's scene; the
preview stored inside a `.blend`; a library of reusable items, searched by
name with its pictures; a search of Poly Haven's free models in the same
window.

**Out of scope:** rendering scenes or storyboards (`mocap-previz`);
generating images with AI; a general web image search (mixed licences);
opening or running Blender from the writer; images inside
`script.fountain` or in its exports; opening an item by clicking its word
in the script (planned later if it is missed).

**Keep in mind:**
- Writing comes first: an image loads in the background and never holds up
  typing or a cursor move.
- No change to `mocap-contracts`: the files go in the catalog's existing
  file fields, and a file's origin and licence in its value's `source` and
  `note` (`bible.harpia`, `BibleValue`).
- Each epic is useful alone: the work can stop after any of them.

**Open decisions for Rafael:**
1. **Order** — before or after `workflow-link`, also planned and not
   started? One initiative chain runs at a time in a clone; neither needs
   the other. Proposed: the `thumbnails` epic first, then decide again.
2. **The library** (before `library/1`) — is it an ordinary film root,
   chosen once in Settings → Misc? Proposed: yes; the item format and Copy to
   film (film-bible/links/4) then work as they are.
3. **Going online** (before `poly-haven/1`) — this is the first time the
   writer uses the network. Proposed: only when the creator presses
   Search on the Poly Haven tab, never at start or in the background.
4. **Personal references** (before `poly-haven/1`) — a photo dropped on an
   item has no known licence. Proposed: it is for looking at only and is
   never an asset of the film; only what comes from Poly Haven is recorded
   as CC0. This reads the workflow's licence rule as covering assets, not
   inspiration: Rafael confirms.

**Initiative gate:** on the neutral film (`tools/make_fixture_film.py`)
with neutral images: moving the cursor between scenes changes the pictures
shown; an item is copied from the library by its picture; a Poly Haven
model is found, its picture shown in the form and its `.blend`, with its
textures, opens in Blender 5.2.

Epics: `epics/README.md`.
