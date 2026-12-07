#!/usr/bin/env python3
"""Render the Nyx typing scene as a short looping GIF preview."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deepkit_preview as dp

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots")


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for i in range(28):
        img = dp.home(i).resize((dp.W * 2, dp.H * 2), dp.Image.LANCZOS)
        frames.append(img.convert("P", palette=dp.Image.Palette.ADAPTIVE, colors=64))
    path = os.path.join(OUT, "deepkit_home.gif")
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=110,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print("wrote", path, "frames:", len(frames))


if __name__ == "__main__":
    main()
