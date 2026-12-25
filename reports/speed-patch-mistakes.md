# 0041, 0042 and 0088: which mistakes each could make, and what covers it

Written before their test phase, by reading the patches at dd48b4847. "Covered" names what would fail.
None of the three has a proof of its own: Cinch proves things about a program's source, and these change
what the compiler makes of it.

## 0042: borrow a `Bytes` buffer that a function only writes

| Mistake | Covered by |
| --- | --- |
| A builtin is listed as borrowing while code generation consumes its buffer, so the buffer is freed early or never | read: all ten names are in `builtin-borrow-mask`. No test compares the two lists, so a later edit to one could part them |
| A function that keeps, returns or captures the buffer is taken for a borrower | inference still counts each of those as an owned use, and 0042 does not touch it; the corpus case covers a store seen by the caller, and the new case below the function that stores and then returns or keeps it |
| A loop that passes a fresh buffer to itself loses its jump or leaks | `check-self-tail-args` makes such a parameter owned, and groups of mutually recursive loops are left out. the new case below does it with a store |
| A write is lost or lands in a copy | the write was already in place whoever held the buffer; the corpus case |
| The buffer is held longer than before | true, and not a wrong answer: the caller now frees it after the call returns |

**Written, not yet run:** `a_stored_buffer_that_escapes_or_is_replaced_each_pass`: a function that stores and
returns its buffer, one that stores and keeps it in a pair, and a loop that stores into a new buffer each
pass, which would need 13 GB if it kept them. It has no direct check for a small leak.

## 0041: find a raised call's application inside an argument or evidence

| Mistake | Covered by |
| --- | --- |
| The partial is used twice, and one use is left without a definition | each step refuses when both sides mention it; branches, lambdas and handlers are not entered |
| An effect or an argument is evaluated in another order | read: the arguments already given are bound where the partial was, and the call happens where it was applied. The case gives the same sum either way, so only the new case below would show a change of order |
| A piece of evidence mentions the partial after it is gone | `Proof` is not a term, so only `CRefineProof` can, and that is not entered |
| The wrong argument is filled | the arity must match exactly; the case |

**Written, not yet run:** `a_partial_call_nested_in_an_argument_keeps_its_order`: the partial's argument and
three others each append a digit to one buffer, so the order shows in the answer.

## 0088: a module exports a prim whose last arrow has an effect

It changes what is accepted, not how fast anything runs: today a program that imports `prim/atomic` cannot
be built from modules at all.

| Mistake | Covered by |
| --- | --- |
| The entry is given a wrong number of arguments | effects add none, and the entry is built from the same type; its own case calls such a prim across modules |
| An effect is run early, or twice, because the prim is taken for a pure one | the question "may this be evaluated ahead of its branch" keeps its old, stricter answer (`primitive-object-callable`); its own case has a store in a branch that is not taken |
| A prim is accepted whose entry would be wrong: type parameters, or an effect on an earlier arrow | still refused by `last-arrow-effects`; **no case holds the refusal** |

**Gap:** a refusal case for each of those two. No refusal case in upstream's corpus spans two modules, so it
may have to be a Rust test.
