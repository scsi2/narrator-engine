# Narrator Engine

A story engine that **drives**. The player reacts to a world in motion; the
engine leads. Model-agnostic; long-term target is a self-hosted, uncensored
narrator for a "virtual club" of NPC AI + humans.

See **[DESIGN.md](DESIGN.md)** for the full architecture and phasing.

## The core idea
Today's GM tools are *narrator-centric*: one prompt → one reply → wait. That
single loop is why the model goes passive. This engine is **director-centric** —
a Director owns pacing and always emits a forward beat (including closing a scene
and hard-cutting); the Narrator only writes the prose it's told to. Drive is
**structural**, not a prompt line the model can ignore.

## Status — Phase 1 (proof of the Director)
- `narrator_engine/state.py` — structured World state (entities, scene, clock).
- `narrator_engine/director.py` — the Director: decides the beat, owns the CUT.
- `narrator_engine/narrator.py` — `MockNarrator` (offline) + `OpenRouterNarrator`.
- `narrator_engine/engine.py` — the turn loop.
- `demo.py` — proves the Director closes a scene and cuts on its own.

## Run
```bash
python3 demo.py                              # offline, no API — proves the Director
OPENROUTER_API_KEY=sk-... python3 demo.py --real   # real prose via a live model
```

The offline demo asserts the Director cut from the alley to the Coda **without
the player narrating the walk** — the exact beat that stalls in reactive engines.

## Next (Phase 2)
- Swap the Director's heuristic `_resolved()` for an LLM judgement (same interface).
- NPC agents with goals that act *between* turns.
- Bookkeeper (state sync) + retrieval-by-relevance context assembler.
- Guards pipeline (no-meta / no-repeat / presence coherence).
