"""World State Store — the source of truth. Structured state, not a text log.

Context for each model call is *assembled* from this by relevance (Phase 2),
which is also the root fix for token bloat and stale-context echo.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Entity:
    name: str
    role: str = ""
    goals: list[str] = field(default_factory=list)
    location: str = ""
    present: bool = False          # currently in the active scene?
    voice: str = ""                # a note on how they speak


@dataclass
class Scene:
    id: str
    location: str
    question: str                  # the scene's dramatic question
    cast: list[str] = field(default_factory=list)   # entity names present
    tension: str = "neutral"       # low / neutral / high
    resolved: bool = False
    turns_since_progress: int = 0


@dataclass
class World:
    entities: dict[str, Entity] = field(default_factory=dict)
    scene: Scene | None = None
    clock_min: int = 0             # in-fiction minutes elapsed
    history: list[dict] = field(default_factory=list)   # {"role","text"}
    pending_scenes: list[Scene] = field(default_factory=list)

    def cast_entities(self) -> list[Entity]:
        names = self.scene.cast if self.scene else []
        return [self.entities[n] for n in names if n in self.entities]
