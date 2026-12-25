# Orchestration patterns

68 patterns, from single agents to fleets. This is a list of shapes and what has been tried, not a list of recommendations. Nothing here is a new HOTL field, and Hermes does not run every pattern.

**Status.** *Measured*: there are numbers, good or bad. *Used*: ran for real without a controlled comparison. *Built*: code and tests, or a small trial. *Not run*, *simulated*, *stand-in*, *drawing only* and *retired* mean what they say.

**Nearest example** is the closest valid AODL document in this repository, not an exact encoding. A dash means there is none yet.

To compare patterns on real runs, use [run records](../profiles/orchestration-evidence.md).

## One agent, or one agent plus a check

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Solo | one agent, once | used | [`pipeline`](../examples/valid/pipeline.json) |
| Solo and checker | one does it, another confirms | used | [`pipeline`](../examples/valid/pipeline.json) |
| Retry | same model tries again | measured | [`pipeline`](../examples/valid/pipeline.json) |
| Repair | a check fails, the same model gets the failure and fixes it | measured | [`intent-loop`](../examples/valid/intent-loop.json) |
| Pool, then repair | two first attempts are pooled before the repair turn | measured | - |
| Verifier context first | the agent sees the failing test before it starts | measured | [`pipeline`](../examples/valid/pipeline.json) |
| Advisor | a cheaper main model asks a stronger one at decision points | used | - |
| Goal loop | one worker continues until a judge says it is done | used | [`intent-loop`](../examples/valid/intent-loop.json) |

## Chains and escalation

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Pipeline | stages in order | used | [`pipeline`](../examples/valid/pipeline.json) |
| Maker and critic | one makes, one criticises, for bounded rounds | used | [`intent-loop`](../examples/valid/intent-loop.json) |
| Escalate on failure | cheap model first, stronger model only when a check fails | measured | [`tpu-policy-feedback-loop`](../examples/valid/tpu-policy-feedback-loop.json) |
| Solo, then escalate | one full attempt, then a retry with more context | measured | - |
| Route by task type | a different shape for each kind of task | measured | - |
| Vote, then escalate | a small model samples and votes; weak votes go up | measured | - |
| Three-tier cascade | small, then mid-size, then frontier model | measured | - |
| Small model writes code, solver runs it | the exact solver gives the answer | built | - |
| Plan, then offload | a frontier model plans, small models do the parts | measured | [`bounded-recursion`](../examples/valid/bounded-recursion.json) |

## Many attempts at one job

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Best of N | several attempts, a judge keeps one | used | [`market`](../examples/valid/market.json) |
| Hint, then best of N | one short strategy from a stronger model, then many tries | measured | - |
| Sample and take consensus | one model answers several times; the most common answer wins | measured | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Consensus with early abort | stops samples that are going nowhere | measured | - |
| Consensus with a checker model | a second model checks the samples | measured | - |
| Weighted vote or learned pick | two ways to choose among samples | measured | - |
| Isolated fleet | agents share nothing until the final pick | measured | [`parallel-search`](../examples/valid/parallel-search.json) |
| Localize, then race | find the fault, race patches, fall back to a stronger model | measured | - |
| Burst, then verify | a strong model writes the checker, a small model makes many tries at it | measured | - |
| Many checkers on shared context | one plan, many small checkers, an exact check at the end | built | - |
| Parallel flat teams | small teams with a board each, restarted from the best file | built | [`parallel-search`](../examples/valid/parallel-search.json) |
| Clean-artifact relay | a fresh agent gets only the best file | not run | - |
| Swarm of relays | every wave restarts from the best file so far | not run | [`relay-swarm`](../examples/valid/relay-swarm.json) |
| Teams with verifier-owned boards | the verifier, not the agents, writes the board | not run | - |
| Basin halving | start wide, drop weak teams, grow the best one | not run | - |

## Split the work

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Fan-out, fan-in | independent parts, then a merge | used | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Lead and workers | a lead plans, assigns and merges | used | [`bounded-recursion`](../examples/valid/bounded-recursion.json) |
| Tier tree | supervisors, leads and workers in bounded levels | built | [`bounded-recursion`](../examples/valid/bounded-recursion.json) |
| Map-reduce | many small outputs, reduced to a short list | measured | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Lens swarm | the same material from different review angles | measured | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Sharded triage | one large list, split evenly | measured | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Claim-check swarm | one small agent per claim | measured | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Breadth, cut, probe | many cheap ideas, a cut, then live tests of the rest | measured | - |
| Idea swarm | cheap breadth; every output still goes through a check | used | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Synchronized waves | the next batch starts when the last one ends | used | - |
| Immediate refill | a new task starts as soon as a slot frees up | simulated | - |
| C(RAID) cycle | scout, analyse, critique, integrate, ship | used | [`craid`](../examples/valid/craid.json) |
| Corpus review by lens | history split by date, one brief per angle | used | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |

## Panels and taste

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Council | different models answer blind, then merge | used | [`fanout-fanin`](../examples/valid/fanout-fanin.json) |
| Council with cross-examination | round two attacks the others' text | used | - |
| Socratic seminar | many seats, several rounds, one shared board | used | - |
| Red-team seat | one seat exists only to break the plan | used | - |
| Dream loop | render variants, filter, a person picks, repeat | used | [`intent-loop`](../examples/valid/intent-loop.json) |

## Loops that improve something

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Hill climb | one objective, keep or revert | used | [`intent-loop`](../examples/valid/intent-loop.json) |
| Council-driven experiments | repeated failures trigger a council; measurements decide | used | - |
| ABAB meta-research | one role improves the strategy, the other runs it | used | - |
| ABBA paired trials | interleaved runs cancel drift | used | - |
| Best solver per niche | keeps an archive instead of one winner | used | - |
| One-file loop | edit, build, gate, promote | used | [`intent-loop`](../examples/valid/intent-loop.json) |
| Prompt evolution | prompts are the thing being searched | used | - |
| Policy search over traces | searches policies on recorded runs | measured | [`tpu-policy-feedback-loop`](../examples/valid/tpu-policy-feedback-loop.json) |
| Over-gated world model | every step must agree with a model; progress stalled | retired | - |

## Running a fleet

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Chief of staff | one ask, one owner | used | - |
| Dependent task graph | tasks wait for their parents | measured | [`gated-ledger`](../examples/valid/gated-ledger.json) |
| Standing factory | loops that pull work without a person | used | - |
| Paced fleet | starts are held to budget and rate caps | used | - |
| Single-GPU queue | one heavy job at a time | used | - |
| Replica packing | several copies of a small model on one GPU | measured | - |

## Can be drawn, but does not run in Hermes

| Pattern | What it does | Status | Nearest example |
|---|---|---|---|
| Mesh | peers talk directly; runs as fan-out | stand-in | - |
| Marketplace | agents bid; runs as best of N | stand-in | [`market`](../examples/valid/market.json) |
| Ring, star, blackboard | drawings only | drawing only | - |
