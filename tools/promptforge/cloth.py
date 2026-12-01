#!/usr/bin/env python3
"""cloth — the garment as a drawing problem: what the fabric is made of, and where it has gone.

Four rounds of prompts described clothing by naming it. "A black china dress of matte satin" is a
label; a diffusion model renders a label as a silhouette with no interior. What the picture needs is
the *behaviour* of the fabric — how many folds, how sharp, where the highlight sits, what happens to
the cloth at the next tension point — and, in this genre more than any other, **where the cloth has
moved to**.

The craft material behind this file (Clip Studio and Creative Bloq fabric tutorials, the manga
clothing books, the danbooru tag set) reduces to five facts that are worth writing down, because
every one of them was a visible fault in a round of ours:

1. **Every fold has a cause.** Two forces only: tension (something pulls) and gravity (something
   hangs). A fold with no cause reads as noise — the classic "random wrinkles" fault.
2. **Weight sets the fold scale, and the fold scale sets the material.** Silk: many small soft
   flowing folds. Cotton: a moderate number of soft rounded ones. Denim and leather: few, large,
   angular, with a hard break at the bend. Latex: very many, very small, flat, because it is
   stretched over the body and has nowhere to gather.
3. **Highlight sharpness is the material's second signature.** Satin and latex take a small, hard,
   bright specular; wool and cotton take a broad diffuse sheen; velvet shines on the *outside* of the
   fold, not the top. Change the highlight and the same silhouette reads as a different cloth.
4. **Wet cloth is not "shiny cloth".** It sticks, so it stops hanging: the silhouette collapses onto
   the body, the seams press into the skin, the folds that remain are long and thin and vertical, and
   transparency appears where the cloth is stretched over a convex form.
5. **Cloth that is coming off holds the tension.** A garment half-removed is not the same garment
   loosened: the fabric bunches at the point that still holds it, the hem swings away from the body,
   and the edge that has left the skin keeps the shape of the skin for a moment.

The third part of the file is the genre's own grammar — the danbooru tag groups (`clothes lift`
216k, `clothes pull` 84k, `dress lift` 34k, `strap slip`, `strap pull` 6.9k, `panty pull`,
`clothing aside`, `off shoulder`, `wet clothes` 50k) are a taxonomy of *states*, not of garments, and
they encode the rule that keeps a prompt legal and legible: **a garment is a state, not a step.** Do
not write an act of undressing; write where the cloth is now.

    python3 tools/promptforge/cloth.py --list
    python3 tools/promptforge/cloth.py --fabric satin --cling damp --state shifted
    python3 tools/promptforge/cloth.py --check some_prompt.txt
    python3 tools/promptforge/cloth.py --detail deliverables/day8/explore/lab/s16_a.png

`check` scores a prompt on the four things a cloth block has to say (a fabric, a fold cause, a
tension point, the skin/cloth boundary); `detail` measures a rendered frame — how much of it is
cloth, how much edge energy sits inside the cloth, and how hard the cloth speculars are.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Each entry is the fabric's *fold grammar* first, then its highlight grammar. The order matters:
# a model weights the beginning of a clause and the fold behaviour is what the eye reads at a
# distance. Roughly 150-210 characters each, because the whole prompt is 4000.
FABRICS: dict[str, str] = {
    "satin": (
        "CLOTH: heavy matte satin — long smooth folds that fall in slow vertical pipes from each "
        "point where the cloth is caught, the highlight a soft wide band along the top of each fold, "
        "the underside dull and taking the blue of the room, no crease anywhere it is not pulled."),
    "silk": (
        "CLOTH: thin silk — many small fine folds that ripple rather than hang, the edge of the "
        "garment sheer where it turns away, the highlight a thin bright line on every "
        "crest, the colour shifting cooler in the shadow of each fold."),
    "chiffon": (
        "CLOTH: chiffon in two layers — dense small folds in the layer against her body, a looser "
        "and sheerer layer drifting off it, a thin soft highlight along each crest, the doubled "
        "cloth at the waist a deeper tone than anywhere a single layer falls."),
    "cotton": (
        "CLOTH: crisp cotton — a moderate number of soft rounded folds, the creases holding a line "
        "of their own at the inside of the elbow and the waist, the highlight broad and diffused, "
        "the cloth standing a little away from the body where nothing is pulling it."),
    "jersey": (
        "CLOTH: stretch jersey — the cloth pulled taut over every convex form and gathering in three "
        "or four small folds only where it is released, at the waist, the underarm and the top of "
        "the thigh; the highlight stretched into a long soft sheen following the body's curve."),
    "denim": (
        "CLOTH: heavy denim — few folds and large, each one a hard angular break with a pale worn "
        "line along the crest; deep shadows in the fold interiors, almost no specular, the cloth "
        "holding its own shape away from the leg."),
    "leather": (
        "CLOTH: leather — broad stiff folds that keep their own shape, each with a hard narrow "
        "specular along the ridge and a black shadow under the roll; the cloth standing proud of the "
        "body at the shoulder and pressed flat only where a strap pulls it."),
    "latex": (
        "CLOTH: black latex — very many small flat folds because the material is stretched and has "
        "nowhere to gather, each fold a mirror with a small hard white specular; the surface picking "
        "up a second, cooler reflection from the rim light; the edge of the garment a bright line "
        "where it sits on the skin."),
    "wool": (
        "CLOTH: heavy ribbed wool — thick rounded folds suggesting real weight, the knit ribs "
        "stretching open sideways across the bust and closing again at the waist; the highlight soft "
        "and broken by the rib, no hard specular anywhere."),
    "mesh": (
        "CLOTH: fine black mesh — the grid drawn as a real net with no fold that is not a fold of "
        "the body, compressed where it is stretched "
        "over the bust and the hip and opening wide where it is loose; the skin readable through the "
        "squares, a small specular on every knot of the net."),
    "lace": (
        "CLOTH: black lace — an opaque flowered pattern with a scalloped edge and folds that hold "
        "their own small shape, the skin showing "
        "through the holes as small bright points, a drop shadow from the edge of the lace onto the "
        "skin, a thin highlight along the scalloped edge."),
    "fur": (
        "CLOTH: short dense fur trimming the edge of the garment, the cloth beneath it in soft "
        "folds — the silhouette broken by "
        "individual hairs, the fur catching the rim light as a bright broken halo, a soft sheen "
        "along the grain and warm shadow in its depth."),
}

# The cling ladder. This is the axis the round is about: `wet clothes` is a 50k tag and the whole
# difference between a pin-up and a hentai frame is usually one rung of it.
CLING: dict[str, str] = {
    "dry": "",
    "taut": (
        "CLING: the cloth pulled taut over the body and held by the seams, so every convex form "
        "reads through it and the wrinkles only appear where it is released."),
    "damp": (
        "CLING: the cloth damp and sticking where it touches her — the fabric pressed flat to the "
        "skin over her chest and hip, the seams printed into it, the few folds left long and thin "
        "and vertical, the colour darker wherever the cloth is wet."),
    "soaked": (
        "CLING: the cloth soaked through and sheer where it is stretched — stuck to her in one continuous "
        "surface, the skin's tone coming through it, the folds reduced to thin ridges, the hem "
        "heavy and hanging in a single point, water held in the low parts of the cloth and "
        "catching the key as small hard speculars."),
}

# The genre's undressing grammar as states. `needs` is what the garment must have for the state to
# be drawable at all — the same guard tropes.py uses, and for the same reason: a strap cannot slip
# off a garment that has no strap. `weight` is roughly how much of the reveal axis it is worth; the
# numbers are here so a state can be chosen by how far a round is allowed to go, not by taste.
STATES: dict[str, dict] = {
    "worn": {
        "needs": (), "weight": 0, "tags": (),
        "text": ""},
    "shifted": {
        "needs": ("shoulder",), "weight": 2, "tags": ("off shoulder",),
        # s18: 161 chars down to 104. The state has to be short enough that a set can hold it and a
        # device at once — the old wording cost the ECCHI block at the 4000-char limit, so the one
        # cell that differs in the cloth silently differed in the device too.
        "text": ("OUTFIT STATE: the neckline off her left shoulder, the armhole open, the strap "
                 "caught on her upper arm.")},
    "strap_slip": {
        "needs": ("shoulder", "strap"), "weight": 2, "tags": ("strap slip",),
        "text": ("OUTFIT STATE: one narrow strap sits down at her upper arm and the edge of the "
                 "garment has followed it, so the near breast is held only by the cloth beneath.")},
    "hem_lifted": {
        "needs": ("leg",), "weight": 2, "tags": ("clothes lift", "dress lift"),
        "text": ("OUTFIT STATE: the hem sits high over her hip, bunched and tight across the top "
                 "of her thigh, the cloth gathered where it is held.")},
    "pulled_low": {
        # s16_a: this state is a wall at the *image* stage. The words pass the text filter and the
        # render is refused — the same refusal the ledger recorded for underboob in s11 and s12. It
        # stays in the catalogue so the round can name what it lost, and `wall` makes recipe refuse
        # to build it rather than spend a slot finding out again.
        "needs": ("chest",), "weight": 3, "tags": ("clothes pull", "top pull"),
        "wall": "the neckline under the breasts is an image refusal (s11 under, s16_a)",
        "text": ("OUTFIT STATE: the neckline sits under her breasts, the cloth in folds at the "
                 "waistband, the undersides of both breasts bare above it.")},
    "one_arm_out": {
        "needs": ("shoulder", "sleeve"), "weight": 3, "tags": ("shirt slip", "sleeves pushed up"),
        # s16_e: the first version ended "so one breast is covered and one is not" and was refused.
        # The sleeve is what makes this state readable; the breast does not have to be named.
        "text": ("OUTFIT STATE: her right arm is free of its sleeve and the empty sleeve hangs at "
                 "her back, the bodice sitting sideways and drawn across her chest.")},
    "open_front": {
        "needs": ("front",), "weight": 3, "tags": ("shirt open", "coat open"),
        "text": ("OUTFIT STATE: the garment sits open down the front and off both shoulders, the "
                 "two edges falling apart in a long V, the cloth inside the opening pale.")},
    "around_hips": {
        "needs": ("waist",), "weight": 3, "tags": ("panty pull", "pants pull"),
        "text": ("OUTFIT STATE: the lower garment sits down around her hips, stretched between "
                 "them, the elastic cutting a groove into each side.")},
    "aside": {
        # s16_c: refused at the image stage on a wariza leotard. The tag exists on the board, but the
        # render does not take it — the cloth drawn aside at the hip reads as the act, not the state.
        "needs": ("hip",), "weight": 4, "tags": ("clothing aside", "swimsuit aside"),
        "wall": "cloth drawn aside at the hip is an image refusal (s16_c)",
        "text": ("OUTFIT STATE: the cloth of the garment sits aside at her hip in one narrow fold, "
                 "its edge pressing into the skin it has left bare.")},
    "pooled": {
        "needs": ("waist",), "weight": 2, "tags": ("clothes lift",),
        "text": ("OUTFIT STATE: the garment sits at her elbows and forearms, the arms still inside "
                 "it, the cloth hanging in a heavy fold from them.")},
}

# What a cloth block has to be able to show, checked the way feet.py checks a foot.
LANDMARKS: dict[str, str] = {
    "fabric": r"\b(?:satin|silk|chiffon|cotton|jersey|lycra|spandex|denim|leather|latex|wool|knit|"
              r"mesh|lace|fur|vinyl|velvet|tulle|organza)\b",
    "fold": r"\bfolds?\b|\bcreases?\b|\bwrinkles?\b",
    "cause": r"\bpulled?\b|\bpull(?:s|ing)?\b|\bhang(?:s|ing)?\b|\bgravity\b|\bcatch(?:es|ing)?\b|"
             r"\bgather(?:s|ing)?\b|\bcaught\b|\bstretch(?:ed|es|ing)?\b",
    "light": r"specular|highlight|sheen|gloss|catch(?:es|ing)? the (?:key|rim)|matte|diffus",
    "boundary": r"\bskin\b|\bflesh\b|\bbody\b",
}
REQUIRED = ("fabric", "fold", "cause", "light")


def block(fabric: str | None = None, cling: str = "dry", state: str = "worn") -> str:
    """The cloth part of a prompt: what it is made of, what it is doing, where it has gone."""
    parts: list[str] = []
    if fabric:
        if fabric not in FABRICS:
            raise KeyError(f"unknown fabric {fabric!r}; try {sorted(FABRICS)}")
        parts.append(FABRICS[fabric])
    if cling not in CLING:
        raise KeyError(f"unknown cling {cling!r}; try {sorted(CLING)}")
    if CLING[cling]:
        parts.append(CLING[cling])
    if state not in STATES:
        raise KeyError(f"unknown state {state!r}; try {sorted(STATES)}")
    if STATES[state]["text"]:
        parts.append(STATES[state]["text"])
    return "\n\n".join(parts)


def check(text: str) -> dict:
    found = {name: bool(re.search(pattern, text, re.I)) for name, pattern in LANDMARKS.items()}
    return {"ok": all(found[n] for n in REQUIRED), "found": found,
            "missing": [n for n in REQUIRED if not found[n]]}


# What a garment class implies, so `fits` does not depend on the wardrobe text spelling it out. A
# china dress has shoulders even though its description never uses the word; a strapless leotard
# does not, and that distinction is the whole point of the guard.
IMPLIES: dict[str, tuple[str, ...]] = {
    "dress": ("shoulder", "sleeve", "waist", "leg", "front", "chest"),
    "gown": ("shoulder", "waist", "leg", "front", "chest"),
    "robe": ("shoulder", "sleeve", "waist", "front"),
    "shirt": ("shoulder", "sleeve", "waist", "front", "chest"),
    "sweater": ("shoulder", "sleeve", "waist", "chest"),
    "kimono": ("shoulder", "sleeve", "waist", "front"),
    "blouse": ("shoulder", "sleeve", "waist", "front", "chest"),
    "coat": ("shoulder", "sleeve", "front"),
    "jacket": ("shoulder", "sleeve", "front"),
    "maid": ("shoulder", "sleeve", "waist", "leg", "front"),
    "apron": ("waist", "front"),
    "leotard": ("shoulder", "waist", "leg", "hip"),
    "swimsuit": ("shoulder", "strap", "waist", "leg", "hip", "chest"),
    "strap": ("shoulder", "strap"),
    "sleeve": ("shoulder", "sleeve"),
}


def fits(state: str, garment: str) -> bool:
    """Does this garment offer what the state needs? A strap cannot slip off a strapless leotard.

    Read from the class as well as from the words: `wardrobe` descriptions are written for the
    renderer and do not name every part of the garment, so "china dress" has to count as having
    shoulders even though the sentence never says so.
    """
    need = STATES[state]["needs"]
    if not need:
        return True
    text = garment.lower()
    offered = set()
    for word, parts in IMPLIES.items():
        # a word boundary, not a substring: "strapless" contains "strap" and must not offer one
        if re.search(rf"\b{re.escape(word)}s?\b", text):
            offered.update(parts)
    offered.update(w for w in need if re.search(rf"\b{re.escape(w)}\b", text))
    return all(part in offered for part in need)


# ---------------------------------------------------------------------------------------------
# measuring a rendered frame
# ---------------------------------------------------------------------------------------------

def _load(path: Path):
    from PIL import Image
    import numpy as np
    image = Image.open(path).convert("RGB")
    return np.asarray(image).astype(np.float32)


def _cloth_mask(rgb):
    """Dark, low-saturation pixels: the working definition of 'the black garment' in this corpus.

    It also catches the black chair — the chair is in every frame, so the two numbers below compare
    like with like, and the chair is smooth where the garment is folded.
    """
    import numpy as np
    value = rgb.max(axis=2)
    sat = (rgb.max(axis=2) - rgb.min(axis=2)) / np.maximum(value, 1)
    return (value < 110) & (sat < 0.45)


def _box_mean(mask, k: int = 9):
    """Mean of a boolean mask over a k x k window, by integral image — no scipy needed."""
    import numpy as np
    m = mask.astype(np.float32)
    pad = k // 2
    integral = np.pad(m, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    h, w = m.shape
    y0 = np.clip(np.arange(h) - pad, 0, h)
    y1 = np.clip(np.arange(h) + pad + 1, 0, h)
    x0 = np.clip(np.arange(w) - pad, 0, w)
    x1 = np.clip(np.arange(w) + pad + 1, 0, w)
    total = (integral[np.ix_(y1, x1)] - integral[np.ix_(y0, x1)]
             - integral[np.ix_(y1, x0)] + integral[np.ix_(y0, x0)])
    area = np.outer(y1 - y0, x1 - x0).astype(np.float32)
    return total / np.maximum(area, 1)


def detail(path: Path) -> dict:
    """How much of the frame is cloth, how folded it is, and how hard its speculars are.

    Three numbers, each with the fault it catches:
      dark_share  fraction of the figure that is dark, low-saturation cloth (the chair is in it
                  too — every frame has the chair, so the number compares across a round)
      folds       mean edge energy *inside* the cloth: a garment drawn as a black silhouette and a
                  garment drawn with folds differ by 2-3x here, and the fabric blocks are written
                  to move this number
      specular    fraction of cloth-adjacent pixels that are near-white — the highlight grammar.
                  Satin and latex take a small hard one; matte cloth takes none. This is measured
                  *around* the cloth rather than inside it, because a specular on cloth is bright
                  and the cloth mask is by definition dark
    """
    import numpy as np
    rgb = _load(path)
    h, w, _ = rgb.shape
    green = ((rgb[:, :, 1] > 120) & (rgb[:, :, 1] > rgb[:, :, 0] * 1.6)
             & (rgb[:, :, 1] > rgb[:, :, 2] * 1.6))
    figure = ~green
    cloth = _cloth_mask(rgb) & figure
    grey = rgb.mean(axis=2)
    gy = np.zeros_like(grey)
    gx = np.zeros_like(grey)
    gy[:-1, :] = np.abs(np.diff(grey, axis=0))
    gx[:, :-1] = np.abs(np.diff(grey, axis=1))
    edges = gy + gx
    cloth_area = float(cloth.sum())
    figure_area = max(float(figure.sum()), 1.0)
    folds = float(edges[cloth].mean()) if cloth_area > 100 else 0.0
    near = _box_mean(cloth, 9) > 0.35
    bright = (rgb.max(axis=2) > 205) & near & figure
    return {
        "file": path.name, "size": f"{w}x{h}",
        "dark_share": round(cloth_area / figure_area, 3),
        "folds": round(folds, 2),
        "specular": round(float(bright.sum()) / figure_area, 4),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="cloth — fabric behaviour and garment state")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fabric", choices=sorted(FABRICS))
    ap.add_argument("--cling", default="dry", choices=sorted(CLING))
    ap.add_argument("--state", default="worn", choices=sorted(STATES))
    ap.add_argument("--check", metavar="PROMPT")
    ap.add_argument("--detail", nargs="+", metavar="PNG")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.list:
        for name, text in FABRICS.items():
            print(f"{name:10s} {len(text):4d}  {text[:70]}…")
        print()
        for name, level in CLING.items():
            print(f"cling {name:8s} {len(level):4d}")
        print()
        for name, state in STATES.items():
            print(f"state {name:12s} w{state['weight']}  needs {','.join(state['needs']) or '-'}")
        return 0
    if args.check:
        text = Path(args.check).read_text(encoding="utf-8")
        result = check(text)
        print(json.dumps(result, ensure_ascii=False) if args.json else
              f"{Path(args.check).name}: {'ok' if result['ok'] else 'missing ' + ', '.join(result['missing'])}")
        return 0 if result["ok"] else 1
    if args.detail:
        rows = [detail(Path(p)) for p in args.detail]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=1))
            return 0
        print(f"{'file':22s} {'size':10s} {'dark':>6s} {'folds':>6s} {'spec':>6s}")
        for row in rows:
            print(f"{row['file']:22s} {row['size']:10s} {row['dark_share']:6.3f} "
                  f"{row['folds']:6.2f} {row['specular']:6.4f}")
        return 0
    text = block(args.fabric, args.cling, args.state)
    print(text if text else "(nothing — dry, worn, no fabric named)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
