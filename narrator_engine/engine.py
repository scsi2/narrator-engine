"""Engine — the run loop tying Director + Narrator + State together.

Order per turn: record player input -> Director decides the beat -> Narrator
writes prose -> apply state changes (a CUT advances the clock and swaps the
scene) -> record narration. Phase 2 inserts NPC-agent ticks and a Bookkeeper.
"""
from __future__ import annotations

from .director import Director
from .narrator import Narrator
from .state import World


class Engine:
    def __init__(self, world: World, director: Director, narrator: Narrator):
        self.world = world
        self.director = director
        self.narrator = narrator

    def turn(self, player_input: str) -> dict:
        w = self.world
        if player_input:
            w.history.append({"role": "player", "text": player_input})

        beat = self.director.decide(w, player_input)
        text = self.narrator.write(w, beat, player_input)

        # Apply a CUT: the Director closed the scene and opened the next.
        if beat.next_scene is not None:
            w.clock_min += beat.time_skip_min
            w.scene = beat.next_scene
            for e in w.entities.values():
                e.present = e.name in beat.next_scene.cast

        w.history.append({"role": "narrator", "text": text})
        return {"beat": beat.kind, "clock_min": w.clock_min,
                "scene": w.scene.location, "text": text}
