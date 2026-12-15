"""Crossfade the 5s map animation into the 4s Youth Tunnel push-in.

Input frames:
  renders/map_anim_frames/map_anim_0001.png ... 0120.png
  renders/portal_anim_frames/portal_anim_0001.png ... 0096.png
Output:
  renders/map_to_tunnel_frames/map_to_tunnel_0001.png ...
Then encode with encode_map_portal.sh.
"""

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RENDERS = ROOT / "blender" / "renders"
MAP = RENDERS / "map_anim_frames"
PORTAL = RENDERS / "portal_anim_frames"
OUT = RENDERS / "map_to_tunnel_frames"
OUT.mkdir(parents=True, exist_ok=True)

FADE = 16
MAP_COUNT = 120
PORTAL_COUNT = 96


def main():
    # remove old output frames
    for old in OUT.glob("map_to_tunnel_*.png"):
        old.unlink()

    out_idx = 0
    # map only, up to frame 104
    for i in range(1, MAP_COUNT - FADE + 1):
        src = MAP / f"map_anim_{i:04d}.png"
        Image.open(src).convert("RGB").save(OUT / f"map_to_tunnel_{out_idx + 1:04d}.png")
        out_idx += 1

    # crossfade: map tail 105..120 with portal head 1..16
    for j in range(FADE):
        m = Image.open(MAP / f"map_anim_{MAP_COUNT - FADE + 1 + j:04d}.png").convert("RGB")
        p = Image.open(PORTAL / f"portal_anim_{j + 1:04d}.png").convert("RGB")
        alpha = (j + 1) / (FADE + 1)
        Image.blend(m, p, alpha).save(OUT / f"map_to_tunnel_{out_idx + 1:04d}.png")
        out_idx += 1

    # portal only, from frame 17
    for i in range(FADE + 1, PORTAL_COUNT + 1):
        src = PORTAL / f"portal_anim_{i:04d}.png"
        Image.open(src).convert("RGB").save(OUT / f"map_to_tunnel_{out_idx + 1:04d}.png")
        out_idx += 1

    print(f"WROTE {out_idx} frames to {OUT}")


if __name__ == "__main__":
    main()
