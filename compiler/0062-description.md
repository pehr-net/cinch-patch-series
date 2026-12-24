Seed: copy an export's `Bytes` parameter in from C's pointer and length

The seed half of `stage3/0062-an-export-copies-bytes-parameters-in.patch`, whose description has
the reasons. `foreign_contract` classifies an export's `Bytes` parameter as a pointer whose role
is `copied`, with no allocator, and the export entry takes it as two C parameters, `ptr %cN` and
`i64 %cN.n`. It freezes both, copies them into a fresh `Bytes` with `cinch_bytes_from_data`,
which faults (exit 71) on a negative length or a null pointer with a positive length, and passes
the word to the export, which consumes it. An import's `Bytes` argument keeps the refusal.

Checked on `078988572` on chatg, with the seed halves of 0062 to 0064 applied in that order and
no other patch, in a lane of its own (`cargo test --release --test ffi`). Both pass:
- a. `foreign_export_copies_bytes_in`: from C, a length and a byte sum of "abc", an empty byte
  string passed as a null pointer, two byte strings around a word (each placed by its own
  index), and C's buffer unchanged afterwards;
- b. `foreign_export_refuses_a_negative_bytes_length`: a length of -1 stops the program with
  exit 71 before the export runs.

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
