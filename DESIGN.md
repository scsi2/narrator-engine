# Narrator Engine — Design Scope (v0.1)

A story engine that **drives**. The player reacts to a world in motion; the
engine leads. Model-agnostic; the long-term target is a self-hosted,
uncensored narrator feeding the "virtual club" product (humans + NPC AI).

> **The one idea:** today's GM tools are *narrator-centric* — one big prompt →
> one reply → wait. That single loop is why the LLM goes passive: nothing ever
> decides "the scene is over, cut to the next thing." This engine is
> **director-centric**: a planner owns pacing and always emits a *forward beat*;
> the narrator only writes the prose it's told to write. That inversion **is**
> the fix for "I have to drive everything."

---

## Components

### 1. World State Store (source of truth)
Structured state, not a text log:
- **Entities**: characters (goals, drives, relationships, location, knowledge,
  inventory, voice), factions, places.
- **Scenes**: location, present cast, the scene's *dramatic question*, tension
  level, open threads, resolution flag.
- **Clock / calendar**, standing/heat boards, journal.

(The Shadowrun app already has a primitive of this — we formalize it, and it
doubles as the fix for token bloat: assemble context from *relevant* state, not
the whole history.)

### 2. The Director  ← the drive engine, the new part
A control step that runs **before** narration each turn and decides the *shape*
of the next beat:
- Reads scene state: Is the dramatic question resolved? Is there dead air? Are
  pending threads/payoffs due? Did an NPC agent (below) queue an action?
- Emits a **beat directive**, e.g. `ADVANCE`, `COMPLICATE`, `ESCALATE`,
  `PAYOFF`, `REACT`, or **`CUT`** (scene resolved → transition / time-skip and
  open the next scene).
- Owns **pacing**: one push per beat (calibrated, no firehose), a tension curve,
  and — critically — the authority to **close a scene and hard-cut** so the
  player never narrates travel/waiting/transitions.

Cheap model or rules+LLM hybrid. The narrator is never asked "continue" — it's
handed "the scene is over; CUT to the Coda, open on Lyss mid-action, tension
low-warm."

### 3. NPC Agents (agency between turns)
Each significant NPC has goals + a lightweight "initiative" tick: they take
actions on their own agendas (pursue a goal, initiate contact, react to an
event) that the Director can promote into a beat. This is "the world moves
without me pushing." (Shadowrun's lives-in-motion/faction passes are the crude
ancestor.)

### 4. The Narrator (prose)
Takes the Director's beat directive + assembled state + recent context → writes
the prose. **Model-agnostic** behind a provider abstraction (OpenRouter now;
vLLM self-hosted later). This is where the fine-tuned uncensored model plugs in.

### 5. The Bookkeeper (state sync)
Post-turn extraction pass: updates world state from what happened (money,
relationships, presence, deaths, threads). Shadowrun already does this; we keep
it, tighten it (the Marek/Marek-Sull dedup, presence exit-on-scene-change).

### 6. Context Assembler + Guards
- **Assembler**: builds each call's context from structured state by relevance
  (kills token bloat + stale-context echo at the root).
- **Guards**: post-gen validators (no meta/refusal, no self-repeat, presence
  coherence) — Shadowrun's guards, formalized as a pipeline.

---

## Why this beats retrofitting the HTML app
The single-file app is narrator-centric to the bone; "drive" is bolted on as
prompt directives the model can ignore. Here the **Director is a separate
control step that cannot be skipped** — drive is structural, not a suggestion.

## Model track (Vast — later, for different reasons)
A self-hosted fine-tuned narrator buys **no refusals + no per-token cost +
full control + always-on** — real product wins, but *not* a drive fix. Sequence:
1. Build engine, prototype against existing uncensored models (Vast for
   *inference* if desired).
2. Once it drives well, fine-tune a self-hosted narrator **on the engine's own
   transcripts** (Vast for *training*).
Training first is backwards — you'd have no good data and no way to tell if the
weights or the harness were the problem.

---

## Phasing
- **Phase 0 (done):** drive experiment via prompt in the current game — learn
  how far prompting alone gets. Findings feed the Director spec.
- **Phase 1:** State store + Director + Narrator, single scene / one NPC.
  Goal: prove the Director closes scenes and hard-cuts on its own.
- **Phase 2:** NPC agents + multi-thread world + Bookkeeper + Assembler.
- **Phase 3:** self-hosted fine-tuned narrator (Vast training).
- **Phase 4:** multi-human + multi-NPC — the club.

## Stack (first cut)
Python async orchestration · SQLite/JSON state · provider abstraction
(OpenRouter → vLLM) · thin web UI (can borrow the Shadowrun frontend's shape).

## Open questions
- Director as pure-LLM planner vs. rules+LLM hybrid (cost vs. determinism)?
- How much scene-structure is authored vs. emergent?
- Reuse the Shadowrun frontend, or clean web UI?
- Which base model to fine-tune in Phase 3 (size vs. Vast cost vs. quality)?
