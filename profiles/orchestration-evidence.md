# Orchestration evidence profile

How to compare orchestration patterns on real runs, and where the swarm-scaling sources live. Wire id stays `hotl-0.2`: this adds no node kind, edge relation, harness id or HOTL field, and no runtime.

## One record per run

`aodl.run_record.v1` is a receipt for one finished run of one pattern on one task. `aodl_contract.validate_run_record(doc)` returns a list of issues; an empty list means the record is well formed. It does not prove the numbers are true.

| Field | Rule |
|---|---|
| `pattern` | `id`, `agents`, `teams` and `coordination`: `none`, `sequential`, `shared-best`, `shared-board`, `lead` or `escalation` |
| `contract` | `graphId`, `revision` and SHA-256 of the AODL document that ran, or `null` if the run had none |
| `task` | `suite`, `id`, `split` |
| `models` | every model the pattern was set up to use |
| `outcome` | `valid`, `passed`, `score`, `direction` and `verifier`. A score always carries its direction |
| `cost` | `usd`, `wallSeconds`, `tokens`, `modelCalls` |
| `source` | `kind`, `ref` and SHA-256 of the source row. Never a local path |

Unknown values are `null`, never `0` and never left out. Agents that share nothing count as separate teams, so four independent attempts are `agents: 4, teams: 4`. That includes one model sampled four times. A cascade counts its models.

Records hold no prompts, answers or transcripts. Importers live with the runtime, in `kvnloo/hermes-aodl`.

## Shapes to compare

The full list is in [orchestration-patterns.md](../docs/orchestration-patterns.md). These are the ones the scaling work compares.

| Shape | What the agents share | AODL form |
|---|---|---|
| Solo | nothing | one `executor` and a `verifier` |
| Fleet | nothing until the final pick | separate `policies.isolation.groups` |
| Relay | the next agent gets the best file and nothing else | `executor` -> `verifier` -> `artifact` -> next `executor` |
| Swarm of relays | each wave restarts from the best file so far | [`examples/valid/relay-swarm.json`](../examples/valid/relay-swarm.json) |
| Team with a board | notes and scores | a `stateStore` per team, see [parallel-search.md](parallel-search.md) |

## Swarm scaling law

From [Swarm Scaling Laws](https://www.paradigm.xyz/writing/swarm-scaling-laws) (Dan Robinson and Josu San Martin, Paradigm, 2026-12-18). It gives the cost for a swarm of $K$ relays to reach score $y$, where lower scores are better and $y_*$ is the floor:

$$C(y,K)=c_p(y-y_*)^{-\alpha}K^{1-\lambda}+c_i\frac{(y-y_*)^{-\beta}}{K}$$

The first term is polishing, which costs more as $K$ grows when $\lambda<1$. The second is the penalty for settling on a weak design, which falls as $K$ grows. Appendix A gives the cheapest swarm size:

$$K^*(y)=\left(\frac{c_i}{(1-\lambda)c_p}\right)^{\frac{1}{2-\lambda}}(y-y_*)^{-\frac{\beta-\alpha}{2-\lambda}}$$

So easy targets want one relay and hard targets want more. Limits to keep in mind:

- The authors ask readers to take the fit with a grain of salt: many parameters, few large-swarm runs.
- The constants were fitted on one kernel-optimization task. They have not been fitted to any run recorded under this profile. Do not reuse them for another task or model.
- Fitting needs cost to reach several target scores at several swarm sizes. Final scores alone are not enough.
- The appendix predicts that starting wide and tapering to one or two agents is cheaper. It calls this a testable prediction, not a result.
- If a quick local gain can beat a deeper unfinished idea, one large swarm can do worse than a fleet.

## Sources

| Source | What it adds |
|---|---|
| [Swarm Scaling Laws](https://www.paradigm.xyz/writing/swarm-scaling-laws) | the formula above; relays, fleets and swarms compared |
| [paradigmxyz/nanoclimb](https://github.com/paradigmxyz/nanoclimb) at `bd6ecb1` | the relay and swarm runner |
| [Predictable Swarm Scaling](https://wenhaochai.com/blogs/predictable-swarm-scaling.html) and [the post that led here](https://x.com/wenhaocha1/status/2134078895985209403) | Wenhao Chai's simulator: it replays task graphs to study swarms before paying for real runs. In its real-agent reference test, counted by submissions, no swarm beat one agent |
| [arXiv 2611.09798](https://arxiv.org/abs/2611.09798) | parallel agent teams; includes five EdgeBench tasks |
| [modal-projects/parallel-agent-teams-scaling](https://github.com/modal-projects/parallel-agent-teams-scaling) at `30a2de7` | its code and per-run scores and tokens |
| [EdgeBench](https://github.com/ByteDance-Seed/EdgeBench) at `4623710`, [arXiv 2607.05155](https://arxiv.org/abs/2607.05155) | 51 public tasks with graders |

## Comparing fairly

1. Compare at equal tokens. Ten agents against one agent is not a fair test; ten agents against the best of about ten solo runs is.
2. Use the same task, model, time limit and grader on both sides.
3. Keep invalid runs in the data with `valid: false`.
4. Report the interval, not only the mean.
5. EdgeBench is the shared task suite. Grading the unmodified `vliw_kernel_optimization` starter gave 147,734 cycles, the value its docs state. That checks the grader, not any pattern.
