# Parallel search profile

Several small teams work on one problem that a command can score. Teams never see each other. Each team
restarts from its best files only, and the best team's result wins. Wire id stays `hotl-0.2`: no new node
kinds, edge relations or harness ids.

Runnable counterpart: the `parallel-search` skill proposed for the Hermes `advanced-delegation` plugin. This
file is the contract; that skill does the work. Neither needs the other.

## Mapping

| Part of the search | HOTL 0.2 |
|---|---|
| the problem and starting files | `task` |
| one agent | `executor`, `dependency` on the problem |
| a team's board | `stateStore`, written over `data`, read over `observation` |
| the scorer | `verifier`, one per team, fed by `verification` |
| a team's best files | `artifact` |
| next leg starts from the best files | `observation` from the artifact to that team's agents |
| final pick | `verifier` with `fanIn: reducer` |
| most legs | `policies.dynamic.maxDepth` |
| agents per wave, over all teams | `policies.dynamic.maxChildren` |
| teams stay apart | `policies.isolation.groups` |

The next-leg edge is `observation`, never `dependency`, so a leg is not a dependency cycle. The loop must be
declared with `retry` or `recursion` in `policies.kinds`.

## Isolation

`policies.isolation` is optional. When present it is checked:

```json
"isolation": { "groups": { "team1": ["t1a1", "t1a2", "t1board"], "team2": ["t2a1", "t2a2", "t2board"] } }
```

- at least two named groups, each a non-empty list of declared node ids, with no node in two groups;
- no path over any edges, direct or through other nodes, leads from one group into another.

So a shared board fails, and so does feeding the final pick back into a team. A common ancestor (the problem)
and a common descendant (the pick) are fine. This checks the declared graph. It does not prove that a runtime
kept its agents apart.

There is no manager node. A team that wants one is a different graph (`supervisor`).

## Evidence

- [Parallel agent teams](https://arxiv.org/abs/2611.09798): with 100 agents, ten teams of ten beat 100
  separate agents on 10 of 12 tasks and one team of 100 on all 4 tasks tried. Teams run by an assigning agent
  did worse than both on the 3 tasks reported.
- [Swarm scaling laws](https://www.paradigm.xyz/writing/swarm-scaling-laws): successors given only the best
  code file still found new structure (27.8%); given the old workspace they did not (0%).
- Both studies used long runs on scored problems. Neither supports this shape for ordinary bug fixes or for
  work without a scorer.

## Fixtures

| File | Role |
|---|---|
| `examples/valid/parallel-search.json` | two teams of two, at most three legs |
| `examples/invalid/parallel-search-shared-board.json` | team 1's board is read by team 2 |
| `examples/invalid/parallel-search-pick-feedback.json` | the final pick feeds a team, joining both |
