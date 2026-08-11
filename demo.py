"""Phase-1 proof: the Director closes a scene and hard-cuts to the next — with
NO player narration of the transition. Mirrors the exact beat that was broken in
the Shadowrun game (the walk back to the Coda), but here it is STRUCTURAL: the
Director owns the cut, the narrator cannot skip it.

Run offline (no API):   python3 demo.py
Run against a model:     OPENROUTER_API_KEY=... python3 demo.py --real
"""
from __future__ import annotations
import sys

from narrator_engine.state import World, Entity, Scene
from narrator_engine.director import Director
from narrator_engine.narrator import MockNarrator, OpenRouterNarrator
from narrator_engine.engine import Engine


def build_world() -> World:
    w = World()
    w.entities = {
        "Alek": Entity("Alek", role="house security", location="alley", present=True),
        "Marek": Entity("Marek", role="Puyallup pimp who wants Rue back",
                        goals=["reclaim Rue"], location="alley", present=True),
        "Lyss": Entity("Lyss", role="Coda owner", location="coda"),
    }
    w.scene = Scene(id="s1", location="laundry-cut alley",
                    question="Does Marek back down?", cast=["Alek", "Marek"],
                    tension="high")
    # The scene the Director will CUT to once the alley resolves — no one had to
    # ask for it; the Director moves the world.
    w.pending_scenes = [
        Scene(id="s2", location="Coda floor (Friday crowd)",
              question="Does Alek & Lyss's thaw move tonight?",
              cast=["Lyss"], tension="low"),
    ]
    return w


def main() -> None:
    real = "--real" in sys.argv
    narrator = OpenRouterNarrator() if real else MockNarrator()
    eng = Engine(build_world(), Director(), narrator)

    # Note turn 2 does NOT ask to travel — the Director cuts on RESOLUTION alone.
    script = [
        "we made a deal — you leave and never come back.",
        "good riddance.",
    ]

    print(f"=== Phase 1 demo — Director-driven pacing ({'REAL model' if real else 'MockNarrator'}) ===\n")
    for line in script:
        out = eng.turn(line)
        print(f"PLAYER  : {line}")
        print(f"DIRECTOR: {out['beat']:<9} [clock +{out['clock_min']}m | scene: {out['scene']}]")
        print(f"NARRATOR: {out['text']}\n")

    scene = eng.world.scene.location
    assert "Coda" in scene, f"expected the Director to have cut to the Coda, still in: {scene}"
    print(f">>> PROOF: the Director closed the alley and cut to '{scene}' on its own — "
          f"the player never narrated the walk. Clock advanced to +{eng.world.clock_min}m.")


if __name__ == "__main__":
    main()
