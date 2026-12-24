Prove every FixedArray index is below the array's length

Stage 3 accepts this program, which the seed refuses:

```cinch
pick: Usize -> U64
pick i = let a = fixedArrayRepeat 4 (7: U64) in fixedArrayGet a i
```

The seed's `check_fixed_array_index` has proved `i < n` for every index since FixedArray
arrived in `66089ed2f`, refusing with "cannot prove `FixedArray` index bounds (`i < n`)".
Stage 3's `check-fixed-array-index` (compiler/cinch/infer/expr.cinch) checks a literal index
against the length and any other index only for its type. The accessors lower to
`getelementptr inbounds` and a load or store with no test, so on Stage 3 `fixedArrayGet`,
`fixedArraySet`, `fixedArrayRef` and `fixedArrayMut` read and write past a stack array at an
index the program has not bounded. The one refusal test,
`fixed_array_rejects_out_of_bounds_and_counted_elements`, uses a literal, which both
compilers refuse.

Two programs show what this does at run time. One reads index `i` of
`fixedArrayRepeat 4 (7: U64)` and exits 0 if it gets 7. The other sets index `i` of a
four-word `withLocal` array to 9 and exits 0 if the four words still sum to 0. `i` is the
program's argument count, so no optimisation folds it. Built by Stage 3 at `078988572` on
x86-64 Linux, at `--opt 0` and `--opt 2` alike. Each program exits 0 when the out-of-range
access was not caught: the read returned 7, or the write left the array's four words
untouched.

| `i` | read | write |
| --- | --- | --- |
| 3 (in range) | 7, exit 0 | sum 9, exit 3 |
| 4 | not 7, exit 3; valgrind: conditional jump on an uninitialised value | sum 0, exit 0: the store landed outside the array; valgrind reports nothing |
| 16 | not 7, exit 3; valgrind reports nothing | sum 0, exit 0; valgrind reports nothing |

<details><summary>The two programs</summary>

```cinch
import data/core
import data/machine
import data/nat as nat
import data/list as list
import effect/process as process

-- Reads index i of a four-word stack array; i is the number of arguments, so no optimiser
-- can fold it. With four arguments the index is 4, one past the end.
pick: Usize -> U64
pick i = let a = fixedArrayRepeat 4 (7: U64) in fixedArrayGet a i

as-index: Nat -> Usize
as-index n = if n <= 9223372036854775807 then wrapping-i64-to-usize (nat/to-i64 n) else 0

main: [IO] Int
main = do
  r <- process/args
  case r of
    Ok words -> if eq-u64 (pick (as-index (list/length-nat words))) 7 then 0 else 3
    Err e -> 4
```

```cinch
import data/core
import data/machine
import data/nat as nat
import data/list as list
import effect/process as process

-- Writes index i of a four-word stack array, then sums the four words in range; i is the
-- number of arguments. With four arguments the index is 4, one past the end.
poke: Usize -> U64
poke i = withLocal (fixedArrayRepeat 4 (0: U64)) (\buf -> do
    fixedArraySet buf i 9
    wrapping-add-u64 (wrapping-add-u64 (fixedArrayGet buf 0) (fixedArrayGet buf 1)) (wrapping-add-u64 (fixedArrayGet buf 2) (fixedArrayGet buf 3))
  )

as-index: Nat -> Usize
as-index n = if n <= 9223372036854775807 then wrapping-i64-to-usize (nat/to-i64 n) else 0

main: [IO] Int
main = do
  r <- process/args
  case r of
    Ok words -> if eq-u64 (poke (as-index (list/length-nat words))) 0 then 0 else 3
    Err e -> 4
```

Run with three, four or sixteen arguments.

</details>

With this branch Stage 3 refuses both programs at the index: "cannot prove `FixedArray`
index bounds (`i < n`): the index is not shown to be below the length 4".

This branch keeps the literal case and, for any other index, proves `index < length` from
the facts in scope through the operation obligations that subtraction and division already
use: `operation-goal` gains `#index-below`, `scoped-prove-index` proves it, and
`check-fixed-array-index` refuses with the seed's message when it cannot. There is no seed
change.

The proof decides the access and is not kept in Core as a certificate, as a subtraction's is:
the index is not a primitive operation that `refresh-certificates` re-proves. If it should be
recorded, I'd follow your preferred form.

The tests are eight cases in `seed/tests/cinch/fixed_array_index`. Each accessor with an
unbounded index is refused, as is a read under `i <= 4` on a four-element array. Literals 0
and 3 run, literal 4 is refused, and an index bounded by the caller's precondition
`(i < 4) =>` runs at 3. Each case holds on the seed and on Stage 3.

Checked on this branch, on x86-64 Linux: `tooling/bootstrap.sh check -j 3`
passes, and each of the eight cases holds on the seed (`cargo test --test cinch_corpus`) and
on Stage 3 (`tooling/run-stage-targets.sh --stage 3`). On the base, five of the cases fail
on Stage 3, which compiles the unbounded accesses or refuses the borrows with other wording;
the other three, the two literal indexes and the index under a precondition, pass there as
they should, since they hold what was accepted or refused before.

Stage 3 with this change also accepts an index bounded by a branch
(`if i < 4 then fixedArrayGet a i else 0`), since the branch's fact is in scope. The seed
accepts only a literal or a precondition, so the tests use only those. Should Stage 3 refuse
the branch form, or should the seed accept it?
