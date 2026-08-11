"""The Narrator — prose generation behind a provider abstraction.

The narrator is DUMB about pacing: it never decides to wait or to cut. It only
writes the prose the Director's beat calls for. Two implementations share one
interface, so the offline demo proves the architecture with no API, and the
real model is a drop-in (and, in Phase 3, a self-hosted fine-tune).
"""
from __future__ import annotations
import json
import os
import urllib.request

from .director import Beat, CUT, COMPLICATE
from .state import World


class Narrator:
    def write(self, world: World, beat: Beat, player_input: str) -> str:
        raise NotImplementedError


class MockNarrator(Narrator):
    """Deterministic, no API. Renders the beat's SHAPE, not artful prose —
    enough to prove the Director drives (closes scenes, hard-cuts) offline.

    It also applies a tiny NPC rule so a scene can resolve *from the fiction*
    (an ultimatum -> the antagonist concedes) rather than being hand-forced,
    which is what lets the Director then decide to CUT on its own next turn.
    """
    _ULTIMATUM = ("never come back", "leave and never", "disappear", "or else", "last chance")

    def write(self, world, beat, player_input):
        scn = world.scene
        if beat.kind == CUT and beat.next_scene is not None:
            nxt = beat.next_scene
            who = nxt.cast[0] if nxt.cast else "the room"
            return (f"[cut ~{beat.time_skip_min}m] He makes the move and the {scn.location} "
                    f"falls behind him. — {nxt.location} — {who} is already mid-action "
                    f"as he arrives; the scene is live before he says a word.")
        if beat.kind == COMPLICATE:
            return (f"({scn.location}) Someone moves first — an NPC acts on their own agenda, "
                    f"and the player has a fresh pressure to answer.")
        # REACT / ADVANCE: react to the player. If it's an ultimatum, the
        # antagonist concedes (a resolution signal the Director will read next turn).
        low = (player_input or "").lower()
        if any(u in low for u in self._ULTIMATUM):
            return "He weighs it a beat, then concedes — backs down and drives off. Gone."
        return (f"({scn.location}) The consequence lands, and something live is already waiting "
                f"for a reply.")


class OpenRouterNarrator(Narrator):
    """Real prose. Needs OPENROUTER_API_KEY in env. Same interface as the mock."""

    URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, model: str = "x-ai/grok-4.5"):
        self.model = model
        self.key = os.environ.get("OPENROUTER_API_KEY")

    def write(self, world, beat, player_input):
        if not self.key:
            raise RuntimeError("OPENROUTER_API_KEY not set")
        system = (
            "You are the NARRATOR of a story engine. A Director has already decided the beat; "
            "write ONLY the next in-world prose that fulfils it. Never wait, never recap the "
            "player's action, never break character. Drive.\n\n"
            f"DIRECTOR BEAT [{beat.kind}]: {beat.instructions}\n\n"
            + _assemble_context(world))
        body = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": player_input or "(begin)"},
            ],
        }).encode()
        req = urllib.request.Request(
            self.URL, data=body,
            headers={"Authorization": f"Bearer {self.key}",
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.load(resp)
        return data["choices"][0]["message"]["content"].strip()


def _assemble_context(world: World) -> str:
    """Phase-1 context assembler: scene + cast + recent turns. Phase 2 makes
    this retrieval-by-relevance over the whole World state."""
    scn = world.scene
    cast = "; ".join(f"{e.name} ({e.role})" for e in world.cast_entities()) or "—"
    recent = "\n".join(f'{t["role"]}: {t["text"]}' for t in world.history[-6:]) or "(scene opening)"
    return (f"SCENE: {scn.location} | question: {scn.question} | tension: {scn.tension}\n"
            f"CAST HERE: {cast}\nRECENT:\n{recent}")
