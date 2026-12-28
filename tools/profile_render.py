"""Measure warm headless rendering on this machine."""
import argparse
import os
import statistics
from time import perf_counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from game.engine import Game


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=180)
    args = parser.parse_args()
    if args.frames < 2:
        parser.error("At least two frames are required")
    game = Game()
    try:
        game.action("play")
        game.action("confirm")
        for quality in ("Low", "Medium", "High"):
            game.settings.quality = quality
            for _ in range(12):
                game.draw(1/60)
            samples = []
            for _ in range(args.frames):
                start = perf_counter()
                game.time += 1/60
                game.draw(1/60)
                samples.append((perf_counter()-start)*1000)
            samples.sort()
            print(f"{quality}: n={len(samples)}, median={statistics.median(samples):.2f} ms, "
                  f"p95={samples[int(.95*(len(samples)-1))]:.2f} ms")
    finally:
        game.collector = None
        pygame.quit()


if __name__ == "__main__":
    main()
