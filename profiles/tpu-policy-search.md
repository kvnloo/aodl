# TPU policy search feedback-loop profile

Extends [searchable-policy-kernel.md](searchable-policy-kernel.md) to connect an AODL `hotl-0.2` policy contract directly to an external TPU optimization kernel and fail-closed TPU infrastructure loop.

Wire id stays `hotl-0.2`. This profile adds **zero** new node kinds, edge relations, harness ids, or HOTL fields.

## Repo and plane boundaries

| Plane | Canonical owner | Responsibility | Must NOT live here |
|---|---|---|---|
| **Contract & IR (`Gamma_t`, `hotl-0.2`)** | `kvnloo/aodl` | Schema, fail-closed validator, fixtures, Hermes dry-run compiler, profile docs | Runtime, scheduler, JAX/TPU training code, personal transcripts |
| **Optimization kernel (`Pi_t` search)** | `kvnloo/evolution-lab` | Vectorized MAP-Elites / ES policy search (`jax.vmap` / `pmap`), bijective `hotl-0.2 <-> genome` codec, multi-round theory ledger | Private session DBs, GCP project IDs |
| **Cloud TPU IaC & observation receipts** | `kvnloo/tpu-iac` | Fail-closed Spot QR provisioning, 4-layer teardown, `flock` spend ledger, `aodl.tpu_observation.v1` receipts | Policy search heuristics, private buckets/paths |
| **Runtime dispatch & taste memory** | `kvnloo/hermes-aodl` | Dispatches validated `hotl-0.2` contracts to Hermes / conductor and records execution receipts | TPU provisioning or offline search |
| **Private telemetry & operator skill** | `kvnloo/home` | Read-only local DB extraction into strictly anonymized `.npz` tensors + closed-loop operator skill | Public repo specs |

## Closed-loop mapping in `hotl-0.2`

Every multi-round theory cycle is expressed purely with existing `hotl-0.2` primitives:

1. **R (Telemetry extract & research)** — `task` + `executor` produces anonymized replay tensors from prior production receipts.
2. **A (Theory prereg & Gate-0 parity)** — `executor` + `verifier` locks hypothesis, immutable `Gamma_t` legal action mask, and held-out temporal split, then runs offline CPU/Boat Gate-0 parity.
3. **I (TPU execution via `tpu-iac` + `evolution-lab`)** — `environment` (`tpu-iac` Spot QR fabric) runs `service` (`evolution-lab` JAX `pmap` search) and tears down with verified-zero readback.
4. **D (Held-out eval, contract compile & gated promotion)** — `verifier` checks held-out lift, `verifier` runs `aodl_contract.validate(doc) == []`, `stateStore` appends the `aodl.tpu_observation.v1` receipt, and `humanGate` gates production promotion.
5. **C (`observation` feedback, never `dependency`)** — `stateStore -> theory_prereg` uses `relation: "observation"` so multi-round theory testing never creates a dependency cycle.

## Bijective provenance convention

To round-trip a discrete policy tensor `int32[G]` without adding HOTL fields, compilers record the deterministic coordinate vector inside `provenance.source`:

```text
tpu-promoted-<engine>|lane=<lane_idx>|gene=<g0,g1,...,g9>
```

and bind `provenance.sourceHash` to its SHA-256 digest.

## Promotion invariants (fail-closed)

1. `teardown_verified_zero == true` in `aodl.tpu_observation.v1` (two independent `NOT_FOUND` readings from `tpu-iac`).
2. `gamma_violations == 0` under the static legal-action mask (`Gamma_t`).
3. `aodl_contract.validate(compiled_doc) == []` for every promoted lane contract.
4. Positive held-out temporal lift over incumbent baseline under Lower Confidence Bound (`LCB90`) — never promote from training metrics alone.
