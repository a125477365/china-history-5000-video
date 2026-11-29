"""Design a replacement POLITICAL_PALETTE: all 10 colours pairwise
perceptually distinct (CIEDE2000), muted world-atlas style, hues spread
around the wheel. Iterate candidates and report pairwise distances."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_v9_colours import ciede2000, rgb_to_lab, hue_deg

def audit_palette(pal, name):
    print(f"--- {name} ---")
    pairs = []
    for i in range(len(pal)):
        for j in range(i + 1, len(pal)):
            d = ciede2000(rgb_to_lab(pal[i]), rgb_to_lab(pal[j]))
            pairs.append((d, i, j))
    pairs.sort()
    print(f"  min pairwise dE00 = {pairs[0][0]:.1f} "
          f"(palette[{pairs[0][1]}] {pal[pairs[0][1]]} vs "
          f"palette[{pairs[0][2]}] {pal[pairs[0][2]]})")
    for d, i, j in pairs[:6]:
        print(f"    {pal[i]} vs {pal[j]}: dE00={d:.1f} "
              f"hues {hue_deg(pal[i]):.0f}/{hue_deg(pal[j]):.0f}")
    hues = sorted(hue_deg(c) for c in pal)
    print(f"  hues: {[f'{h:.0f}' for h in hues]}")
    return pairs[0][0]

# Candidate: muted but hue-spread (10 colours, no grey — grey is too
# close to muted colours in Lab; use a dark slate instead for the 10th)
CAND_A = [
    (200, 80, 70),    # red
    (225, 135, 55),   # orange
    (210, 175, 55),   # gold
    (150, 175, 80),   # yellow-green / olive
    (85, 170, 105),   # green
    (65, 170, 155),   # teal
    (85, 145, 205),   # blue
    (125, 125, 195),  # indigo / periwinkle
    (175, 120, 195),  # purple
    (210, 105, 155),  # magenta / pink
]
audit_palette(CAND_A, "CAND_A (hue wheel, muted)")

# Candidate B: slightly deeper/more saturated for more separation
CAND_B = [
    (195, 70, 60),    # red
    (225, 125, 40),   # orange
    (205, 170, 45),   # gold
    (140, 175, 70),   # yellow-green
    (70, 165, 95),    # green
    (50, 165, 150),   # teal
    (70, 135, 205),   # blue
    (115, 115, 195),  # indigo
    (170, 105, 195),  # purple
    (205, 90, 150),   # magenta
]
audit_palette(CAND_B, "CAND_B (deeper)")

# Candidate C: keep closer to the original muted lightness, but fix the
# near-duplicates (ochre vs orange-tan, blue vs steel-blue, green vs teal)
CAND_C = [
    (115, 150, 195),  # muted blue (orig 0)
    (125, 175, 135),  # muted green (orig 1)
    (210, 175, 105),  # muted ochre (orig 2)
    (200, 140, 140),  # muted rose (orig 3)
    (110, 170, 165),  # muted teal (orig 4)
    (165, 150, 190),  # muted lavender (orig 5)
    (215, 165, 110),  # muted orange-tan (orig 6) -- dup of ochre, drop
    (160, 160, 160),  # muted grey (orig 7)
    (175, 170, 120),  # muted olive (orig 8)
    (140, 160, 175),  # muted steel blue-grey (orig 9)
]
audit_palette(CAND_C, "CAND_C (original palette, for reference)")
