Seed: pass `Bool` across the foreign boundary as C's `bool`

The seed half of `stage3/0063-bool-crosses-the-foreign-boundary-as-c-bool.patch`, whose
description has the reasons. `abi_param` has no arm for `Bool`, so a `Bool` parameter or result
of a foreign import or export is refused. This patch classifies it as `Scalar(U8)`, passed
`i8 zeroext`, and where a byte comes in from C, as an export's argument or an import's result,
`c_boundary_word` makes it 0 or 1.

This change stands alone on `078988572` as `main/0063`, the form sent upstream. The series'
forms apply on 0062, which adds beside the same lines of the seed's `codegen.rs` and
`tests/ffi.rs`. If 0062 lands first, rebasing over it is mechanical: each conflict is two
additions side by side, resolved by keeping both.

Checked on `078988572` on chatg, with the seed halves of 0062 to 0064 applied in that order and
no other patch, in a lane of its own (`cargo test --release --test ffi`). Both pass:
- a. `foreign_export_takes_and_returns_bool`: from C, declaring the byte `uint8_t` so it can
  hand over a true other than 1, `flip(2)` is false and `same(1, 2)` is true;
- b. `foreign_import_bool_is_normalised`: an import returning 4 is `True`, and `True` and
  `False` reach C as 1 and 0.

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
