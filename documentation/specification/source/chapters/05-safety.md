# Memory safety {#safety}

This chapter defines what Huros guarantees, the mechanism that delivers the guarantee, and what the guarantee does not cover. The rules are stated so that a compiler can implement them exactly; the examples in [Section 5.12](#safety-examples){.xref} show accepted and rejected programs with the diagnostics a conforming compiler produces.

## The guarantee {#safety-guarantee}

Let P be a program accepted by a conforming compiler. Under the assumptions of [Section 5.2](#safety-boundary){.xref}, every execution of P on a conforming target satisfies the following statements.

1. **Spatial safety.** Every memory access reads or writes storage within the bounds of a live object, using a type the object was stored with.
2. **Temporal safety.** No access goes through a loan, view, `string`, closure or `dynamic` value after the storage it refers to has been destroyed, moved from, released, or reused.
3. **Initialization.** No read observes storage that has not been initialized.
4. **Validity.** Every value of type `boolean`, `character`, an enumeration, a loan, a view, an editview or `string` has a valid representation, and every `string` holds valid UTF-8.
5. **Exclusivity.** While an edit loan of a place is live, the place is accessed only through that loan. While a read loan of a place is live, the place is not modified, except through types that synchronize or confine their own mutation (atomics, locks, cells).
6. **Data-race freedom.** No two threads access the same memory location concurrently unless both accesses are atomic or both are reads.
7. **Single destruction.** Every owned value is destroyed at most once.
8. **Defined behaviour.** Every operation either has the result this specification defines or stops the program with a trap at that operation ([Section 6.13](#traps){.xref}). No operation has undefined behaviour.

Statements 1 to 7 are the memory safety property. Statement 8 is what makes them hold for every program rather than only for programs without mistakes: an index that is out of range, an overflow or an exhausted region stops the program at a defined point instead of corrupting memory. (G2)

## Boundary of the guarantee {#safety-boundary}

The guarantee rests on four assumptions.

- **A1.** Every `unchecked` block, `unchecked` function and assumption pragma in P and its dependencies, including the standard library, meets the obligations of the operations it performs ([Section 5.11](#unchecked){.xref}). The audit report lists every one of them, so the assumption is a finite, enumerable list of code locations.
- **A2.** Foreign code called through `foreign` declarations behaves as its declaration states and does not violate the guarantee on its own.
- **A3.** The compiler, the linker, the runtime support library and the processor behave as specified.
- **A4.** The operating system honours its documented interface, including memory protection.

The guarantee does not cover:

- memory leaks, for example a cycle of `memory.shared` references or a value passed to `memory.forget`;
- deadlocks, livelocks and starvation;
- logic errors, including the use of a stale but valid pool handle, which yields a valid but unintended element;
- resource exhaustion, which ends the program with a trap (stack, result region, a trapping allocator) or is reported as an error (a fallible allocator);
- timing and other side channels.

**Stack exhaustion.** On hosted targets the stack ends in a guard page and the compiler emits stack probes for frames larger than a page, so exhaustion is a trap (`T0006`) at no cost to functions with small frames. On freestanding targets without a guard region, every function with a frame compares the stack pointer with the thread's stack limit on entry and traps if the frame does not fit. `pragma stackcheck off` removes the comparison for one function; it is an unchecked assertion that the stack is large enough and is listed in the audit report. (G1, G2)

## Model overview {#model-overview}

Huros obtains the guarantee with no garbage collector, no reference counts and no run-time ownership data. Each mechanism below is specific to Huros in the way it is combined and spelled; the third column states why the obvious conventional mechanism was not used. (G5)

| Mechanism | Problem it solves | Conventional approach and why it was rejected |
|---|---|---|
| **Access modes** `read`, `edit`, `take`, with `edit` and `move` written at the call site ([Section 5.5](#loans){.xref}) | Stating whether a function may modify or keep what it is given | Reference types with lifetime parameters make every signature that relates two references carry abstract lifetime names, the largest learning cost of static memory safety (G3). Reference counting pays for every copy and cannot express exclusive access (G1). |
| **Anchors** and the `from` clause, which names parameters ([Section 5.6](#anchors){.xref}) | Functions that return views and loans into their arguments | Lifetime variables are rejected as above; forbidding returned views forces copies (G1). Naming a parameter that already exists adds no new concept. |
| **One anchor per structure value** | Parsers, cursors and other structures that hold views | Types parameterized by lifetimes are precise but add a second level of annotation. Huros accepts a small loss of precision: a structure holding views from two sources lives as long as the shorter-lived source. |
| **Result regions** ([Section 5.7](#result-regions){.xref}) | Returning text and arrays whose size is known only at run time | A heap allocation per result violates G1; caller-provided buffers force two-pass interfaces (G3); fixed-capacity results truncate or fail. |
| **Flow facts** and `pragma checks forbid` ([Section 5.10](#reconciliation){.xref}) | Proving indices and arithmetic safe at no run-time cost, and knowing that they were proved | Implicit checks that the optimizer removes only when it happens to prove them leave the programmer unable to know or require that a check is gone (G1). Dependent types make the programmer write proofs (G3). |
| **Static destruction placement** ([Section 5.4](#ownership){.xref}) | Deterministic cleanup after a value is moved on some paths | Run-time flags recording whether a value was moved are hidden bookkeeping (G1). |
| **Closures as anchored values** ([Section 6.5](#closures){.xref}) | Callbacks and structured parallelism | A separate thread-safety system for closures; in Huros the ordinary loan rules check them, so one rule set covers sequential and parallel code (G3). |
| **Unchecked blocks that state a reason**, with audit reports and dependency policy ([Section 5.11](#unchecked){.xref}) | Hardware access, allocators and foreign code | An unrestricted escape hatch with no required justification gives no way to enumerate or pin what was trusted. |

## Places, ownership and moves {#ownership}

A **[place]{.ix}** is a location that holds a value: a local variable or parameter, a field of a place, a tuple element of a place, an element of an array, view or editview place, or the referent of a loan. Every value stored in a place is **owned** by that place, and every value has exactly one owner at a time.

Assignment, initialization and argument passing either **copy** or **move** a value. A value of a copyable type ([Section 4.6](#structure-types){.xref}) is copied. A value of any other type is moved, which leaves the source place **empty**. Moving out of a named place is written `move place`; a `return` statement and a temporary need no marker. Omitting a required marker is error `H0413`. Reading an empty place is error `H0401`. A value may not be moved out of an element of an array or view, since that would leave a hole the type cannot describe, nor out of a field of a value whose type has a cleanup function, since the cleanup function would see an incomplete value (`H0411`); `swap`, `replace` and `optional.takevalue` exchange values instead. Moving out of a field of any other structure leaves the structure partially empty: it cannot be used as a whole until the field is assigned again, and only its remaining fields are destroyed.

A place is **destroyed** when its scope ends, when it is assigned a new value, or when its owner is destroyed. Destroying a value runs the `cleanup` function of its type, if any, and then destroys its fields in reverse declaration order. Local variables are destroyed in reverse order of declaration at the end of their block. Empty places are not destroyed.

Whether a place is full or empty is known at compile time at every program point. When a value is moved on some paths into a join point and not on others, the compiler destroys it at the end of each path on which it was not moved, immediately before the paths join, so no run-time flag is needed. A variable moved inside a loop body must be assigned again before the next iteration (`H0410`). (G1, G2)

## Loans {#loans}

A **[loan]{.ix}** is temporary access to a place. A read loan permits reading; an edit loan permits reading and modifying. Loans are created by passing an argument to a `read` or `edit` parameter, by `read place` and `edit place`, by `for` loops over their subject, by method receivers, and by closures that capture variables.

**Exclusivity rule.** At every program point, for every place, either any number of read loans of overlapping places are live, or exactly one edit loan is live and the place is accessed only through it. A loan is **live** from its creation to the last use of any value that depends on it ([Section 5.6](#anchors){.xref}); its lifetime is computed by the compiler and never written. (G2, G3)

**Overlap.** Two places overlap when one is a prefix of the other. Two different fields of one place do not overlap. Two elements of one place overlap unless both indices are compile-time constants with different values, so `edit values[0]` and `edit values[1]` may be passed together while `edit values[i]` and `edit values[j]` may not; `swapelements` and `splitat` cover the dynamic cases. The referent of a loan overlaps the place the loan was taken from.

**Calls.** All arguments of a call are evaluated first, from left to right. The loans of the call are created after that, immediately before control enters the callee, and end when it returns unless the result depends on them. Two arguments of one call may not overlap if either is passed in `edit` mode (`H0404`).

**Mutability.** An edit loan may be taken only of a place rooted in a `variable` or in an `edit` or `take` parameter, or of a place reached through an edit loan or an editview, whatever the binding that holds the loan or editview (`H0409`).

## Anchors and the from clause {#anchors}

An **[anchor]{.ix}** is something a value depends on for its validity. Every value has an **anchor set**, computed by the compiler:

- a loan's anchor set contains the loan itself;
- a view, `string`, `dynamic` value or erased function value has the anchors of the storage it refers to;
- a structure, tuple, array, optional or enumeration value has the union of the anchor sets of its components, which gives **one anchor per structure value**;
- a string literal, a module-level constant and a function declared at module level have only the **static** anchor, which is always valid;
- a value created in a result region has the anchor of that region ([Section 5.7](#result-regions){.xref}).

A type whose values can have anchors other than static is an **anchored** type: loans, views, editviews, `string`, `dynamic` values, function values, and every type with an anchored component. All other types are **unanchored**.

The anchors of a value keep it valid: as long as a value is live, every loan in its anchor set is live, and so every place it depends on stays unmodified (for read loans) or unaccessed (for edit loans) and is not destroyed. A value that would be used after one of its anchors ends is rejected at the point of the conflicting action, such as destroying the place (`H0405`) or editing it (`H0402`).

**The `from` clause.** A function whose result type is anchored states where the result comes from.

- `from p` means the result may refer into the argument for parameter p. At a call, the result's anchor set is the loan of that argument together with the argument's own anchors.
- `from p.f` names a field of a parameter that holds a view or loan. The result may refer to what that field refers to, but not into the parameter itself. At a call, the result's anchor set is the anchor set of the argument's contents, without the loan of the argument.
- Several sources are separated by commas, and the result's anchor set is their union.
- When p is a `take` parameter, `from p` means that the result may contain the value of p or parts of it, as a constructor that stores its argument does, and the result's anchor set is the anchor set of that value. A view into p's own storage is still a loan of a local of the function and is rejected (`H0407`).
- Without a `from` clause, an anchored result must be static or fresh, that is, created in the result region during the call. A function with a `from` clause cannot return a fresh value, so the caller never mistakes region storage for storage that lives as long as an argument.

The body of the function is checked against its header: returning a value whose anchors are not covered by the clause, including a fresh value from a function that has one, is error `H0415`, and returning a value that depends on a local of the function is error `H0407`. A `from` clause in an exported function may name only exported fields.

```huros
export structure Tokenizer
    export string source
    unsignedinteger position

export function optional of string nexttoken(edit Tokenizer state) from state.source
    while state.position < state.source.length and state.source.bytes[state.position] == " "
        state.position += 1
    if state.position == state.source.length
        return none
    constant start = state.position
    while state.position < state.source.length and state.source.bytes[state.position] != " "
        state.position += 1
    return state.source[start until state.position]

export function integer countwords(string text)
    variable state = Tokenizer(source = text, position = 0)
    variable count = 0
    while constant word = nexttoken(edit state)
        count += 1
    return count
```

Because `nexttoken` declares `from state.source`, each word depends on `text` and not on the loan of `state`, so the loop may call `nexttoken` again while the previous word is still in use.

**Anchors that flow into edited places.** A function may store a value it receives into a place it edits, as `list.append` does, or into a value with **interior mutability** that it reads, as `memory.cell.store` does. A type has interior mutability when it contains `memory.cell` or one of the atomic and synchronization types of the `atomics` and `sync` modules; these are the only values that can change through a read loan, and the compiler recognizes them structurally. At a call, the anchor set of every place passed in `edit` mode, and of every place with interior mutability passed in `read` mode, therefore grows by the anchor sets of the values passed in `take` mode and of the anchored values passed in `read` mode. Types through which several owners or endpoints share one value (`memory.shared`, `memory.atomicshared` and the channel endpoints of `sync`) require their contents to be `unanchored`, because a value stored through one owner can be reached through another that the anchors of the first do not constrain. This is conservative and needs no annotation. Inside a function, storing a value that depends on one of the function's own locals into a place reachable from a parameter is error `H0416`, because the parameter's place outlives those locals. A value with anchors other than static can never reach a module-level variable or a value sent to an independent thread, because those require the `unanchored` bound. (G2, G3)

## Result regions {#result-regions}

Every thread has a **[result region]{.ix}**: a contiguous block of memory used as a stack, with a base, a current top and a limit. Values whose size is known only at run time and that must outlive the function that computes them are stored there: text produced by interpolation, strings and views returned by functions without a `from` clause, and storage requested with `regionview`.

**Allocation** rounds the top up to the required alignment, compares the new top with the limit, traps with `T0005` if it would exceed it, and advances the top. **Release** sets the top back to a recorded mark. Both are a handful of instructions and need no locking, because the region belongs to one thread.

**Which storage lives how long.** A value created in the region during a statement belongs to a block, determined at compile time:

1. If the value is stored into a local place, it belongs to the block that declares that place.
2. If the value is returned from the function, it belongs to the calling statement in the caller, and rule 1 or 3 applies there.
3. Otherwise it belongs to the statement that created it, and its storage is released when that statement ends.

A value may not be stored into a place declared outside the innermost loop body in which the value was created (`H0408`). Without this rule, each iteration would leave its storage behind until the loop ended. When control leaves a block by any path other than returning a fresh value from the function, the top is reset to the mark recorded when the block was entered; along a path that returns a fresh value, it is left unchanged and the caller releases the storage. A function does not move its result to compact the region, so storage that a function allocated before its result is released by the caller together with the result.

<!-- generate: region-diagram -->

**Sizes.** On hosted targets the main thread's region reserves 8 MiB of address space by default, committed as it is used; the manifest field `build.resultregion` changes it ([Section 8.7](#manifest){.xref}). Threads created by the `threads` module have regions of a size given at creation, 1 MiB by default. On freestanding targets the default size is zero, which disables the region: an operation that would allocate in it is error `H0408` until the manifest gives a size, and the storage is then a static array.

**Interrupts and signals.** An interrupt or signal handler that uses the region runs to completion before the interrupted code resumes and releases everything it allocated. If it interrupts an allocation between reading and writing the top, it allocates at the same address and has released that storage before the interrupted allocation completes. The region therefore needs no masking of interrupts.

**Cost.** Allocation costs one thread-local load, an addition, a comparison and a store. Release costs one store. A function that creates no fresh values pays nothing; the region is not even created for a program that never uses it. (G1, G6)

## Formal rules {#formal-rules}

The checks of this chapter run on the flow IR of each function ([Section 7.3](#intermediate-representations){.xref}): a control-flow graph whose statements read, write, move and lend places. The state at each program point consists of:

- for every place, whether it is **full**, **empty** or **partially empty**;
- the set of **loans** created so far, each a triple of a kind (`read` or `edit`), a place and a creation point;
- for every local, its **anchor set**, a set whose members are loans, region anchors and the symbolic anchors of the function's parameters;
- the set of **live** loans: a loan is live at a point if some local whose anchor set contains it, directly or through another live loan, is used at that point or later.

Liveness is computed backward over the graph and the other components forward, to a fixed point. The rules below must hold at every point; each names the diagnostic for its violation.

| Rule | Condition | Diagnostic |
|---|---|---|
| R1 Read | A place that is read is full on every path to the point, and no live edit loan overlaps it except one through which the read is made. | `H0501`, `H0403` |
| R2 Write | A place that is assigned is mutable, and no live loan overlaps it except one through which the write is made. The old value is destroyed after the new value is computed. | `H0409`, `H0402`, `H0403` |
| R3 Move | A place moved from is full, is not an element, and no live loan overlaps it. Afterwards it is empty. | `H0401`, `H0406`, `H0411` |
| R4 Lend for reading | The place is full and no live edit loan overlaps it. | `H0403` |
| R5 Lend for editing | The place is full and mutable, and no live loan overlaps it. | `H0402`, `H0403`, `H0409` |
| R6 Call | Arguments satisfy R3, R4 or R5 for their modes; no two arguments overlap if either is in `edit` mode, and no edit loan of the call overlaps a loan held by another argument's value; the result's anchors are those named by the `from` clause when the callee has one, and otherwise static or the calling statement's region; each place passed in `edit` mode, and each place with interior mutability passed in `read` mode, gains the anchors of the values passed in `take` and `read` mode. | `H0404` |
| R7 Return | With a `from` clause, the returned value's anchors are static or covered by the clause; without one, they are static or the caller's region. They never include a loan of a local, including a `take` parameter. | `H0407`, `H0415` |
| R8 Store | Storing a value into a place adds the value's anchors to the anchor set of the place's root local. A value that depends on a local of the function may not be stored into a place rooted in a parameter, because parameters outlive the function's locals. | `H0416` |
| R9 Destroy | When a place is destroyed, no live loan overlaps it. | `H0405` |
| R10 Region | A place whose anchor set contains the anchor of a region block is declared inside that block, and that block lies within the innermost loop body around the allocation. | `H0408` |
| R11 Thread boundary | A value passed to a parameter bounded by `sendable`, `shareable` or `unanchored` satisfies the bound ([Section 6.8](#concurrency){.xref}). | `H0601`, `H0602`, `H0603` |
| R12 Unchecked | An operation listed in [Section 5.11](#unchecked){.xref} occurs in an unchecked context. | `H0801` |

**Soundness argument.** Define the invariant I over the states of a running checked program:

- **I1.** For every live loan, the storage of its place is allocated and holds an initialized value of the place's type.
- **I2.** For every live edit loan, no other live loan overlaps its place, and the place is accessed only through it.
- **I3.** Every address held in a live value refers to storage that is allocated: static storage, storage owned by a place whose loan is in the value's anchor set, or region storage below the region's current top.
- **I4.** Every value held in a full place is valid for its type.
- **I5.** For any two threads, the loans each holds on places reachable from the other are read loans of shareable types, or the places are disjoint.

The initial state satisfies I. Each rule establishes that the corresponding step preserves I: R1, R4 and R5 preserve I1 and I2 at the point a loan is created; R2, R3 and R9 ensure that no action invalidates storage that a live loan refers to; R6 and R7 carry anchors across calls so that I3 holds in the caller; R8 and R10 ensure that region storage referenced by a live value is never released; R11 establishes I5 when values cross between threads; checked operations can only produce valid values, which gives I4; and every residual run-time check stops execution before an operation that would break I. Statements 1 to 7 of [Section 5.1](#safety-guarantee){.xref} follow from I. This argument is a proof outline: the rules have not been mechanised for Huros, and [Appendix B](#feasibility){.xref} records that status.

## Failure classes {#failure-classes}

| Failure class | How Huros excludes it | When |
|---|---|---|
| Out-of-bounds access | Indices are proved in range by flow facts or checked; views carry their length; iteration needs no index | Compile time, or a run-time check (`T0001`) |
| Null or absent values | There is no null address in checked code; absence is `none` of an optional type, reachable only through matching, `try`, `must` or `else` | Compile time |
| Uninitialized reads | Definite initialization (R1); `memory.uninitialized` requires `unchecked` to read | Compile time |
| Dangling references | Anchors and liveness (R7, R9); result regions (R10) | Compile time |
| Use after free | A destroyed or moved place cannot be reached by any live loan (R3, R9) | Compile time |
| Double free | One owner per value, and an empty place is never destroyed (R3) | Compile time |
| Iterator invalidation | A `for` loop holds a read loan of its subject, so an edit of the subject inside the loop violates R5 | Compile time |
| Data races | `sendable` and `shareable` bounds on every thread boundary (R11); closures obey the exclusivity rule | Compile time |
| Aliasing violations | The exclusivity rule (R4, R5, R6) | Compile time |
| Integer overflow | Overflow traps unless proved impossible; `wrapping`, `saturating` and `checked` state other intentions | Compile time, or a run-time check (`T0002`) |
| Invalid enumeration states | Closed variants; `E.convert` validates numbers; reinterpretation requires `unchecked` | Compile time, or `none` from `convert` |
| Division by zero, shift range | Proved or checked | Compile time, or a run-time check (`T0003`, `T0010`) |
| Stack and region exhaustion | Guard pages or entry checks; region limit check | Run-time check (`T0006`, `T0005`) |

## Reconciling performance and safety {#reconciliation}

Goal G1 asks for code no slower than an expert's hand-written code; goal G2 asks that no accepted program violate memory safety. Most of the guarantee costs nothing at run time, because temporal safety, aliasing, initialization, data races and validity are decided entirely by the compiler. The remaining run-time checks protect only against values the compiler cannot know: indices, arithmetic results, divisors, shift amounts and resource limits.

### Flow facts {#flow-facts}

The compiler proves indices and arithmetic safe with **[flow facts]{.ix data-term="flow facts"}**: constraints of the form `a - b <= c`, where a and b are integer locals, lengths of local arrays, views and strings, or zero, and c is an integer constant. Facts are generated, removed and combined by fixed rules, so every conforming compiler proves exactly the same accesses.

- A condition `a < b`, `a <= b`, `a > b`, `a >= b` or `a == b`, where each side is a fact term plus an optional constant, adds its constraint in the branch where it holds and the negated constraint in the other branch. In the branch where `a == 0` is false for an unsigned a, the fact `a >= 1` holds.
- `for i in a until b` adds `a <= i` and `i <= b - 1` in the body; `for i in a to b` adds `a <= i` and `i <= b`.
- Every unsigned local and every length is at least zero.
- Assigning `x = y + c` replaces the facts about x with `x - y <= c` and `y - x <= -c`. Any other assignment to x removes the facts about x.
- Creating an edit loan of a place, moving it or assigning it removes the facts about its length.
- Where paths join, a fact holds if it holds on every incoming path.

An access `v[i + c]` is proved in range when the facts imply `i + c >= 0` and `i + c <= v.length - 1`. An operation `x + c` on an integer type is proved not to overflow when the facts bound x accordingly. The compiler keeps the set of facts closed under transitivity; with n tracked terms, adding a fact costs at most n squared operations, and so does joining two closed sets, because the element-wise maximum of two closed sets is closed. A conforming compiler must apply these rules completely.

The optimizer may remove further checks, but only checks proved by the rules above count for `pragma checks forbid`, so whether a program compiles never depends on the optimization level.

### Residual checks and their cost {#residual-checks}

| Check | Discharged at compile time when | Residual run-time code | Cost when present |
|---|---|---|---|
| Index in range | the flow facts prove it, or the loop iterates elements directly | compare index with length, branch to trap | one comparison and one predicted branch |
| Integer overflow | the flow facts or constant values prove it | test of the overflow condition | one predicted branch; it can prevent a loop from being vectorized |
| Zero divisor | the divisor is a non-zero constant or the facts prove `d >= 1` | compare divisor with zero | one comparison and branch |
| Shift amount | the amount is a constant below the width | compare amount with width | one comparison and branch |
| String slice boundary | the offsets are constants within ASCII literals | test that the byte at the offset is not a continuation byte | one load, mask and comparison |
| `must` | never; the programmer wrote it | test of the variant | one comparison and branch |
| Region limit | never | compare new top with limit | one comparison and branch per allocation |
| Stack limit on freestanding targets | never | compare stack pointer with limit | one comparison and branch per function with a frame |

Every residual check branches to a cold trap path, so in the common case it costs one predicted-not-taken branch. The checks are visible in three ways:

- `huros check --report checks` lists every residual check with its location, kind, and the fact that was missing ([Section 8.5](#tool-check){.xref});
- `pragma checks forbid` turns every residual check of the listed kinds in a function, block or module into error `H0701`, so code that must contain none is verified to contain none;
- `wrapping`, `saturating` and `checked` state a different arithmetic intention explicitly and need no check.

### Reaching the hardware without leaving the guarantee {#raw-capability}

A programmer who needs exactly the machine code an expert would write has, in order of preference:

1. restructuring the loop so that the facts prove the accesses, as in [Section 5.12](#safety-examples){.xref};
2. arithmetic forms that state the intended overflow behaviour;
3. `simd` vectors, atomics and the `hardware` module, which are checked interfaces to machine features;
4. an `unchecked` block that states why an access is in range, using `uncheckedelement` or pointer operations. The guarantee then rests on that stated reason, which the audit report lists.

No hardware capability is unavailable: inline assembly, arbitrary memory layouts, volatile access, calling conventions and linkage control are all reachable, the last three in checked code. (G1, G2, G4)

## Unchecked code {#unchecked}

The following operations are allowed only in an **[unchecked]{.ix}** context: inside an `unchecked` block, or in the body of a function declared `unchecked function` when the operation is inside one of its own `unchecked` blocks.

| Operation | Obligation the programmer takes on |
|---|---|
| `p.load()`, `p.store(value)`, `p.volatileload()`, `p.volatilestore(value)` on a `pointer of T` | p is aligned and refers to live storage holding a valid T (for loads) or writable storage for a T (for stores), and no live loan conflicts with the access. |
| `p.offset(n)`, `pointer of T.fromaddress(n)` | The resulting address stays within, or one past the end of, the same allocation, or is a device address. |
| `view of T.fromparts(p, n)`, `editview of T.fromparts(p, n)` | p refers to n valid, initialized elements that stay valid and correctly shared or exclusive for as long as the view is used. |
| `uncheckedelement(v, i)` | i is less than `v.length`. |
| Calling a `foreign` function or using a `foreign` variable | The foreign code matches its declaration and upholds the guarantee. |
| Calling an `unchecked function` | The preconditions in its `safety` documentation hold. |
| Reading a field of an `overlay` structure | The bytes hold a valid value of that field's type. |
| `assembly(...)` | The instructions respect the declared operands and clobbers, and the guarantee. |
| Using a module-level variable whose type is not shareable | No other thread accesses it concurrently. |
| `memory.reinterpret of T (value)` where some bit patterns of the source are invalid for T | The bits are a valid T. |
| Calling a `targetfeature` function without a matching feature test | The processor supports the features. |
| `pragma assume`, `pragma stackcheck off` (declaration level) | The asserted property holds. |

Converting a value to its bits, such as `memory.reinterpret of unsignedinteger32 (1.5)`, is checked code when every bit pattern of the source is valid for the destination.

**Audit surface.** Every unchecked construct is visible to tools:

- each `unchecked` block states its reason as a string literal, and an `unchecked function` must document its preconditions with a `safety` field (`H0806`);
- `huros check --report unchecked` lists every unchecked block, unchecked function, foreign declaration and assumption pragma in the package and its dependencies, with the package, file, line, reason and a content hash of each;
- the manifest field `build.unchecked = "deny"` makes every unchecked construct in the package an error (`H0802`);
- a dependency entry may set `unchecked = "deny"`, which fails the build if the dependency contains unchecked code, or `audit = "sha256:..."`, which fails the build with `H0807` if the dependency's unchecked report no longer matches the recorded hash, so a changed unchecked block in a dependency is never accepted without review.

**Why the escape exists.** Allocators hand out raw memory, device drivers write to addresses defined by hardware, kernels install interrupt vectors, and every operating system interface is foreign code. A type system cannot verify these from the source, so a language that forbade them could not be used for G4 and G6. Huros confines them to small, named, enumerable regions whose correctness is a stated claim. The standard library is written the same way and is subject to the same report.

A memory-mapped device register. The unchecked block is confined to constructing the register from a documented address; using it is checked code.

```huros
import hardware

export structure Uart
    hardware.register of unsignedinteger32 data
    hardware.register of unsignedinteger32 status

export function Uart openuart()
    unchecked "0x4000C000 and 0x4000C018 are the UART0 data and status registers on this board"
        return Uart(
            data = hardware.register of unsignedinteger32 (pointer of unsignedinteger32.fromaddress(0x4000C000)),
            status = hardware.register of unsignedinteger32 (pointer of unsignedinteger32.fromaddress(0x4000C018))
        )

export function send(edit Uart uart, view of unsignedinteger8 bytes)
    for byte in bytes
        while (uart.status.load() & 0x20) != 0
            pass
        uart.data.store(unsignedinteger32(byte))
```

A bump allocator over caller-provided storage, the core of `memory.arena`. Pointer arithmetic is the only unchecked operation, and its reason refers to the comparison just before it.

```huros
export structure Bump
    editview of unsignedinteger8 storage
    unsignedinteger used

export function optional of pointer of unsignedinteger8 reserve(edit Bump arena, unsignedinteger size, unsignedinteger alignment)
    constant current = arena.storage.start.address + arena.used
    constant padding = (alignment - current % alignment) % alignment
    constant end = checked(arena.used + padding + size) else return none
    if end > arena.storage.length
        return none
    constant offset = arena.used + padding
    arena.used = end
    unchecked "offset + size is at most storage.length, checked above, and each byte range is handed out once"
        return arena.storage.start.offset(offset)
```

The entry point of a bare-metal program. No startup code is generated; the function never returns.

```huros
import hardware

pragma entry
pragma linkname "reset"
function never reset()
    hardware.enableinterrupts()
    while true
        hardware.waitforinterrupt()
```

## Worked examples {#safety-examples}

Each rejected program below is followed by the exact diagnostic, then by an accepted version. Line and column numbers count from 1.

### Iterator invalidation {#example-iterator}

```huros-reject
import memory
from collections import list

function main()
    variable scores = list of integer (memory.heap)
    scores.append(10)
    scores.append(3)
    for score in scores
        if score > 5
            scores.append(score)
```

```diagnostic
error H0402 in scores.huros at line 10, column 13
  cannot edit scores while it is held for reading

   8 |     for score in scores
     |                  ^^^^^^ held for reading by this loop, which ends after line 10
  10 |             scores.append(score)
     |             ^^^^^^ edit needed here: append takes its first parameter in edit mode

  why: appending may move the elements of scores, and score refers to one of them
  help: collect the new values in another list and append them after the loop
```

```huros
import memory
from collections import list

function main()
    variable scores = list of integer (memory.heap)
    scores.append(10)
    scores.append(3)
    variable additions = list of integer (memory.heap)
    for score in scores
        if score > 5
            additions.append(score)
    for addition in additions
        scores.append(addition)
    print("{scores.length()} scores")
```

```output
3 scores
```

### Returning a view of a local {#example-dangling}

```huros-reject
function view of integer firsttwo()
    constant values = [1, 2, 3]
    return values[0 until 2]
```

```diagnostic
error H0407 in firsttwo.huros at line 3, column 12
  the returned view refers to values, which is destroyed when firsttwo returns

   2 |     constant values = [1, 2, 3]
     |              ^^^^^^ declared here, inside firsttwo
   3 |     return values[0 until 2]
     |            ^^^^^^^^^^^^^^^^^ returned here

  help: take the values as a parameter and add "from values" to the header, or return an array
```

```huros
function view of integer firsttwo(view of integer values) from values
    return values[0 until 2]

function main()
    constant values = [1, 2, 3]
    for value in firsttwo(values)
        print("{value}")
```

```output
1
2
```

### Use after move {#example-moved}

```huros-reject
import memory
from strings import text

function keep(take text value)
    print(value)

function main()
    variable message = text(memory.heap)
    message.append("hello")
    keep(move message)
    print(message)
```

```diagnostic
error H0401 in message.huros at line 11, column 11
  message has no value here

  10 |     keep(move message)
     |          ^^^^^^^^^^^^ moved here, into keep
  11 |     print(message)
     |           ^^^^^^^ read here

  help: print before moving, or keep a copy with message.clone(memory.heap)
```

### Two editors at once {#example-race}

```huros-reject
import threads

function main()
    variable counter = 0
    function first()
        counter += 1
    function second()
        counter += 1
    threads.join(move first, move second)
    print("{counter}")
```

```diagnostic
error H0403 in counter.huros at line 8, column 9
  cannot edit counter while it is held for editing by first

   5 |     function first()
     |              ^^^^^ captures counter for editing; the capture lasts until line 9
   8 |         counter += 1
     |         ^^^^^^^ second needs counter for editing here

  why: first and second are both alive at line 9, and threads.join runs them at the same time
  help: give each task its own data, or make counter an atomics.atomic of integer
```

```huros
import atomics
import threads

function main()
    constant counter = atomics.atomic of integer (0)
    function first()
        counter.add(1, atomics.ordering.relaxed)
    function second()
        counter.add(1, atomics.ordering.relaxed)
    threads.join(move first, move second)
    print("{counter.load(atomics.ordering.relaxed)}")
```

```output
2
```

### Overlapping edit arguments {#example-aliasing}

```huros-reject
function exchange(edit integer first, edit integer second)
    constant saved = first
    first = second
    second = saved

function swapat(edit array of (integer, 3) values, unsignedinteger i, unsignedinteger j)
    exchange(edit values[i], edit values[j])
```

```diagnostic
error H0404 in exchange.huros at line 7, column 30
  values[i] and values[j] may be the same element

   7 |     exchange(edit values[i], edit values[j])
     |              ^^^^^^^^^^^^^^  ^^^^^^^^^^^^^^ both passed for editing to one call

  why: when i equals j, exchange would receive two edit loans of one place
  help: use values.swapelements(i, j), which is correct when the indices are equal
```

### Reading before assignment {#example-uninitialized}

```huros-reject
function boolean ready()
    return false

function main()
    variable integer total
    if ready()
        total = 1
    print("{total}")
```

```diagnostic
error H0501 in total.huros at line 8, column 13
  total may be read before it has a value

   5 |     variable integer total
     |                      ^^^^^ declared without a value
   6 |     if ready()
     |        ^^^^^^^ when this condition is false, total is not assigned
   8 |     print("{total}")
     |             ^^^^^ read here

  help: give total an initial value, or assign it in an else branch
```

### Text that outlives its loop iteration {#example-region}

```huros-reject
function main()
    constant items = [1, 2, 3]
    variable label = ""
    for item in items
        label = "item {item}"
    print(label)
```

```diagnostic
error H0408 in label.huros at line 5, column 17
  this text is stored in the result region of the loop body and cannot outlive it

   3 |     variable label = ""
     |              ^^^^^ declared outside the loop
   5 |         label = "item {item}"
     |                 ^^^^^^^^^^^^^ created once per iteration

  why: keeping it would leave one copy per iteration in the region until main returns
  help: build the text in a strings.text with an allocator, or use it inside the loop
```

### A residual check where none is allowed {#example-forbid}

```huros-reject
pragma checks forbid bounds
function integer increases(view of integer values)
    variable count = 0
    for index in 0 until values.length
        if values[index + 1] > values[index]
            count += 1
    return count
```

```diagnostic
error H0701 in increases.huros at line 5, column 12
  this index needs a run-time bounds check, which pragma checks forbid does not allow

   1 | pragma checks forbid bounds
     | ^^^^^^^^^^^^^^^^^^^^^^^^^^^ run-time bounds checks are forbidden in increases
   5 |         if values[index + 1] > values[index]
     |            ^^^^^^^^^^^^^^^^^ known: index < values.length; needed: index + 1 < values.length

  help: iterate over 1 until values.length and compare values[index] with values[index - 1]
```

The rejected function also contains a real defect: on the last iteration it reads past the end. The accepted version below has no residual checks at all; both accesses are proved by the facts `1 <= index` and `index < values.length`.

```huros
pragma checks forbid bounds
function integer increases(view of integer values)
    variable count = 0
    for index in 1 until values.length
        if values[index] > values[index - 1]
            count += 1
    return count
```

### An overflow at run time {#example-overflow}

The following program is accepted. It prints five lines on standard output and then stops with the trap report on standard error when the counter passes 255.

```huros
function main()
    variable unsignedinteger8 level = 250
    for step in 0 until 10
        level += 1
        print("{step}: {level}")
```

```output
0: 251
1: 252
2: 253
3: 254
4: 255
trap T0002 in level.huros at line 4, column 9, in function main
  integer overflow: 255 + 1 does not fit in unsignedinteger8
```
