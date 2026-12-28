# Plan loop

How an agent in any harness picks an orchestration method, writes it down as a valid HOTL 0.2 document, records what the check returned, and sees what is stuck. Wire id stays `hotl-0.2`: no node kind, edge relation, harness id or HOTL field is added.

The `aodl` command (`aodl_contract/tool.py`, launched by `skills/aodl/aodl`) reads and writes plain local files. It starts no agent, schedules nothing, holds no money and has no background process.

## Install

Clone this repository and link `skills/aodl` into the skill folder of each harness. That one link is the whole install; it needs Python 3.11 and no packages. To undo it, remove the link.

| Harness | Skill folder |
|---|---|
| shared by several harnesses | `~/.agents/skills/` |
| `claude` | `~/.claude/skills/` |
| `codex` | `~/.agents/skills/` or `~/.codex/skills/` |
| `omp` | `~/.agents/skills/` |
| `hermes` | `$HERMES_HOME/skills/`, or the bundled copy in [kvnloo/hermes-aodl](https://github.com/kvnloo/hermes-aodl) |

Antigravity (`agy`) documents `~/.gemini/config/skills/`; that path has not been tested here. It is not a HOTL harness id, so leave `--worker` unset there.

A skill costs its one-line description until an agent opens it. Nothing is added per turn.

## Files

Under `$AODL_FLOW_HOME`, default `~/.local/state/aodl-flow`:

| Path | Holds |
|---|---|
| `contracts/<id>.json` | one plan: goal, method, why, check, the HOTL document, attempts and changes |
| `records/*.jsonl` | `aodl.run_record.v1` lines ([orchestration evidence](orchestration-evidence.md)). Put records of past experiments here and `aodl patterns` shows them |
| `briefs/<id>.md` | problem briefs written for a person |

## States

`aodl status` works the state out from the file each time, so a stall shows even if the agent that owned the plan is gone.

| State | Means |
|---|---|
| `CORRUPT`, `INVALID` | the file cannot be read, or its document does not validate |
| `NOT STARTED` | planned, and nobody began within `--start-within` minutes |
| `DEAD` | the process given to `aodl start --pid` is gone and left no result |
| `SILENT` | nothing recorded for `--silent-after` minutes |
| `PLATEAU` | `--patience` attempts in a row without progress |
| `STUCK` | a harness board says a card waits on an unfinished one |
| `WAITING ON A PERSON` | a brief was written |

All of these make `aodl status` exit 3. `RUNNING`, `PASSED` and a fresh `DRAFT` exit 0. An invalid document exits 1 and a bad request exits 2.

## Changing the plan

After a plateau the next step is a changed plan, not another attempt. `aodl change` needs a bottleneck (`specification`, `observability`, `knowledge`, `capability`) and what will be different, and refuses a change that is the same try again. One change that does not help widens the loop to outside sources; two in a row call for a problem brief.

These limits are defaults chosen by judgement, not measured optima.

## Measured effect

In one small blind test (12 past problems, two frontier models, three repeats) the guide did not measurably improve the choice of method: the models already picked well without it when shown the options. On five plateau histories they also changed course without it. With the skill they said more often why progress had stopped. So use this for the shared record, the past results and the visible stalls, not as proof of better choices.
