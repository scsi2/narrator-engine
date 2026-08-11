"""The Director — the drive engine.

Runs BEFORE the narrator every turn and decides the *shape* of the next beat.
It NEVER emits "wait": it always returns a forward beat, and it owns the
authority to CLOSE a scene and hard-cut so the player never narrates a
transition. This is the structural fix for "I have to drive everything."

Phase 1 uses transparent heuristics for scene-resolution + departure detection.
Phase 2 swaps `_resolved()` for an LLM judgement behind the same interface —
the rest of the engine does not change.
"""
from __future__ import annotations
from dataclasses import dataclass

from .state import World, Scene

# Beat kinds. Note there is deliberately no "WAIT".
ADVANCE = "ADVANCE"       # push the current scene forward
COMPLICATE = "COMPLICATE"  # a wrinkle / an NPC moves first
PAYOFF = "PAYOFF"          # land a pending thread
REACT = "REACT"            # respond to the player, but with momentum
CUT = "CUT"                # scene resolved -> transition/time-skip, open next


@dataclass
class Beat:
    kind: str
    instructions: str
    next_scene: Scene | None = None
    time_skip_min: int = 0


_RESOLUTION_SIGNALS = (
    "concedes", "backs down", "walks away", "drives off", "is gone", "gone.",
    "leaves", "hangs up", "disappears", "deal is done", "goodbye",
)
_DEPART_SIGNALS = (
    "head back", "heading back", "walk back", "i leave", "i go to", "back to the",
    "i return", "i walk to", "on my way",
)


def _last_narration(world: World) -> str:
    for turn in reversed(world.history):
        if turn["role"] == "narrator":
            return turn["text"].lower()
    return ""


def _resolved(world: World) -> bool:
    """Has the current scene's dramatic question been answered?

    Phase 1 heuristic: the scene is flagged resolved, or the most recent
    narration shows a resolution signal (an exit, a concession, a farewell).
    Phase 2: replace the body with an LLM judgement over scene + recent history.
    """
    scn = world.scene
    if not scn:
        return False
    if scn.resolved:
        return True
    return any(sig in _last_narration(world) for sig in _RESOLUTION_SIGNALS)


def _departing(player_input: str) -> bool:
    low = (player_input or "").lower()
    return any(sig in low for sig in _DEPART_SIGNALS)


class Director:
    def decide(self, world: World, player_input: str) -> Beat:
        scn = world.scene

        # 1) Scene resolved, or player signalled travel -> CUT to the next scene.
        #    The Director closes the scene; the player never narrates the move.
        if _resolved(world) or _departing(player_input):
            nxt = world.pending_scenes.pop(0) if world.pending_scenes else None
            if nxt is not None:
                skip = self._transit_minutes(scn, nxt)
                opener = nxt.cast[0] if nxt.cast else "the room"
                return Beat(
                    kind=CUT, next_scene=nxt, time_skip_min=skip,
                    instructions=(
                        f"The '{scn.location}' scene is OVER (question: {scn.question} "
                        f"-> answered). HARD-CUT: in one line narrate the transition and "
                        f"skip ~{skip} min of travel, then OPEN the '{nxt.location}' scene "
                        f"mid-action on {opener} — something already happening before the "
                        f"player speaks. Do NOT make the player narrate the move."))
            # Nothing queued next, but still never stall:
            return Beat(kind=ADVANCE, instructions=(
                "The scene's question is answered and nothing is queued: introduce a NEW "
                "live development or an NPC acting on their own goal. Never idle."))

        # 2) Drifting -> force momentum with a self-driven move.
        if scn and scn.turns_since_progress >= 1:
            return Beat(kind=COMPLICATE, instructions=(
                "The scene is drifting. An NPC makes a move on their OWN agenda, or a fresh "
                "pressure lands. One push. Never end static."))

        # 3) Normal -> react to the player, but always hand them something live.
        return Beat(kind=REACT, instructions=(
            "Advance from the player's action: show the consequence and hand them something "
            "LIVE to react to (a person mid-action, a choice, a pressure). Never end on a "
            "static hold like 'the line stays open' or 'she waits'."))

    @staticmethod
    def _transit_minutes(a: Scene | None, b: Scene) -> int:
        return 20  # placeholder travel model; Phase 2: derive from locations
