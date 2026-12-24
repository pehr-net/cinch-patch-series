Seed: return an export's `Bytes` result to C as an owned handle

The seed half of `stage3/0064-an-export-returns-bytes-as-an-owned-handle.patch`, whose
description has the reasons. A `foreign export` whose result is `Bytes` is refused, because
`abi_param` has no arm for `Bytes`. This patch admits that one result in `foreign_contract`:
class `Ptr`, role `owned`, no allocator. The caller reads it with `cinch_bytes_len` and
`cinch_bytes_data` and releases it with `cinch_drop`. Codegen does not change, since the export
entry already narrows a word result to `ptr` and checks it is not null. An import's `Bytes`
result keeps the refusal; an export's `Bytes` parameter is 0062's.

This change stands alone on `078988572` as `main/0064`, the form sent upstream. The series'
forms apply on 0062, whose `argument-for` sits beside this patch's `result-for` in
`foreign.cinch`, and whose tests sit beside these in the seed's `tests/ffi.rs`. If 0062 lands
first, rebasing over it is mechanical: each conflict is two additions side by side, resolved
by keeping both.

Checked on `078988572` on chatg, with the seed halves of 0062 to 0064 applied in that order and
no other patch, in a lane of its own (`cargo test --release --test ffi`). It runs
`foreign_export_returns_owned_bytes` (a C fixture calls two exports, reads 3 bytes and 0 bytes
through the runtime and drops both) and `foreign_import_bytes_result_is_refused`, beside the
existing `foreign_export_round_trips_through_c` and
`foreign_export_requires_the_defined_functions_type`. All four pass.

The suite ran 11 passed and 10 failed. The 10 are upstream's: the bare pin, with no patch,
fails the same 10 of its own 15 tests, and this patch touches none of them.
- a. The pin refuses the test program: `foreign_import_calls_a_real_c_symbol`,
  `opaque_values_are_unprojectable_and_foreign_only` and
  `owned_borrowed_roles_and_the_deallocator_rule` (`#[diverges]` is not admitted at that
  position), `repr_c_field_access_uses_the_recorded_offsets` (a `let` binding must be pure),
  `a_borrowed_pointer_is_spelled_for_every_supported_llvm` and
  `narrow_integers_cross_the_c_boundary_extended` (an import without arguments is not applied as
  `f ()`).
- b. The test's own harness check fails: `effect_undeclared_foreign_is_rejected`,
  `foreign_signature_contradicting_repr_facts_is_rejected`,
  `non_null_contract_violation_faults_without_unwinding` and
  `packed_boundary_fields_marshal_without_padding_reads`.
