# Introduction {#introduction}

## Scope {#scope}

This document specifies version 0.1 of Huros, a Cebuano word chosen as the name of a compiled, statically typed programming language. It defines the source text, the syntax, the type system, the semantics of execution, the memory safety guarantee and its boundary, the implementation strategy, the command line toolchain, the project manifest and dependency resolution, the builtins and standard library, the layout of the project repository, and the continuous integration strategy with its target matrix.

The specification is written so that an independent team can build a conforming compiler, standard library and toolchain from it. Where a property depends on a tool or platform outside the project, [Appendix B](#feasibility){.xref} records whether the property was verified or assumed and on what basis.

## Conformance {#conformance}

The following terms have fixed meanings in this document.

- **must** and **must not** state requirements on programs or on implementations. A program that violates a requirement on programs is rejected with a diagnostic unless the requirement says otherwise.
- **may** states a permission.
- A **[conforming compiler]{.ix}** accepts every program that satisfies this specification, rejects every program that violates a compile-time rule with a diagnostic that carries the code given in this document, and produces executables whose behaviour matches the semantics given here.
- A **[diagnostic]{.ix}** is a message with a code of the form `H` followed by four digits. Codes `H0001` to `H0999` are errors. Codes beginning with `W` are warnings, which never change whether a program is accepted.
- A **[trap]{.ix}** is the defined termination of a program at a specific operation. Trap codes have the form `T` followed by four digits ([Section 6.13](#traps){.xref}).
- **Implementation-defined** behaviour is behaviour that a conforming implementation chooses and documents. This specification never leaves behaviour undefined.
- A **[checked program]{.ix}** is a program in which no package contains an `unchecked` block, an `unchecked` function or an assumption pragma, apart from the standard library.

## Notation {#notation}

Grammar productions use the notation of [Appendix A](#grammar){.xref}: `=` defines a production, `|` separates alternatives, `[ x ]` means zero or one `x`, `{ x }` means zero or more, terminal symbols are in double quotes and `(* ... *)` encloses commentary.

Code samples are labelled. A sample labelled **Huros** is a complete program or a fragment of a function body; every such sample in this document was checked by the reference grammar validator that is part of the specification sources. A sample labelled **Huros, rejected by the compiler** conforms to the grammar but violates a semantic rule; the diagnostic it produces follows it. **Output** shows what the program prints, and **Compiler diagnostic** shows the exact diagnostic text.

Each design decision cites the goals it serves in the form (G1) to (G6), defined in [Section 1.4](#goals){.xref}.

## Design goals {#goals}

Huros is designed against six goals, listed in priority order. When two goals conflict, the higher goal decides, the tradeoff is stated, and the design serves the lower goal as far as the physical constraints allow. [Section 1.5](#goal-conflicts){.xref} lists every conflict that shaped the language.

[G1]{.ix data-term="goal G1, hardware limit"} **The hardware is the only speed limit.** Huros has no garbage collector, no mandatory runtime, no interpreter layer, no implicit heap allocation and no hidden bookkeeping in the default path. Every abstraction compiles to what an expert would write by hand for the same task, and no capability of the hardware is withheld.

[G2]{.ix data-term="goal G2, memory safety"} **Memory safety is a property of every accepted program.** [Chapter 5](#safety){.xref} defines the guarantee as a set of statements about every execution and states its boundary.

[G3]{.ix data-term="goal G3, learnability"} **Learnability.** The keyword set is small, orthogonal and made of words. Blocks are delimited by indentation. A competent programmer reads unfamiliar Huros code correctly on the first pass.

[G4]{.ix data-term="goal G4, low-level control"} **Low-level control.** Memory layout, alignment, allocators, atomics, vector instructions, linkage, calling conventions, freestanding and bare-metal targets, and direct hardware access are available.

[G5]{.ix data-term="goal G5, originality"} **Originality where it matters.** Variables, functions, loops, static types and modules are conventional and are not presented as novel. The execution, safety and abstraction model is specific to Huros; each distinctive mechanism states the problem it solves and why the conventional mechanism was rejected ([Section 5.3](#model-overview){.xref}).

[G6]{.ix data-term="goal G6, expressiveness"} **Expressiveness.** Kernels, firmware, drivers, games, desktop applications, servers, distributed systems, GPU compute and data pipelines can be written in Huros.

## Resolution of goal conflicts {#goal-conflicts}

The table lists each conflict between goals that shaped a decision. The winning goal is the higher one in the list above. The last column states how the losing goal is still served.

| Conflict | Goals | Decision | How the lower goal is served |
|---|---|---|---|
| Index validity that cannot be proved at compile time | G1 against G2 | An index the compiler cannot prove in range is checked at run time. G2 is a guarantee, so the check cannot be dropped; G1 is served by making the check as rare and as cheap as possible. | Flow facts discharge most checks at compile time ([Section 5.10](#reconciliation){.xref}); every remaining check is listed by `huros check --report checks`; `pragma checks forbid` turns any remaining check in a scope into a compile-time error; `unchecked` access is available for proofs the compiler cannot follow. |
| Integer overflow | G1 against G2 and the requirement that overflow is never silent | Arithmetic on fixed-width integers stops the program on overflow unless the overflow is proved impossible. | The check is one predicted branch on the overflow flag; `wrapping`, `saturating` and `checked` request the exact machine behaviour with no check ([Section 4.19](#arithmetic){.xref}). |
| Dynamically sized results such as formatted text | G1 against G3 and G6 | No implicit heap allocation; values of run-time size returned from functions live in the caller's result region ([Section 5.7](#result-regions){.xref}). | The seed program and ordinary string code need no allocator; storage is a pointer increment on a per-thread stack and is released at block exit. |
| Allocation in containers | G1 against G3 | Every growable container is constructed with an explicit allocator value. | The allocator appears once, at construction; growth calls need no further ceremony, and an allocator whose exhaustion traps makes growth infallible to the caller ([Section 6.11](#allocators){.xref}). |
| Raw hardware access and foreign code | G2 against G4 | Operations the type system cannot verify are confined to `unchecked` blocks that state a reason. | Every such block is listed by the audit report; a package can deny unchecked code for itself or require it of a dependency ([Section 5.11](#unchecked){.xref}). |
| Exclusive access rules | G2 against G3 | Loans of places are checked statically. | No lifetime parameters exist; access is stated with three words (`read`, `edit`, `take`) and dependencies are stated by naming parameters ([Section 5.5](#loans){.xref}). |
| Error propagation | G1 against G3 | No exceptions and no unwinding; errors are ordinary return values. | `try`, `must` and `else` make propagation a single word ([Section 6.3](#errors){.xref}). |
| Asynchronous functions | G1 against G6 | No coroutines, since they need either a hidden runtime or a second kind of function. | Event-driven servers use `io.poller` with explicit state; parallel work uses threads with checked loans ([Section 6.8](#concurrency){.xref}). |
| Stack exhaustion on targets without memory protection | G1 against G2 | Functions on such targets compare the stack pointer with a limit on entry. | One comparison per function with a frame; hosted targets use guard pages and pay nothing ([Section 5.2](#safety-boundary){.xref}). |
| Data races | G2 against G1 | Thread safety is a static property of types. | The check has no run-time cost. |
| Cyclic and shared data structures | G2 against G6 | Ownership is a tree; cycles use pool handles and shared ownership is an explicit library type. | `collections.pool` handles are indices with an optional generation check, and `memory.shared` provides reference counting where the program asks for it ([Section 6.11](#allocators){.xref}). |
| Indentation and line structure | G3 against G6 | Blocks use exactly four spaces and there is no single-line block form. | Expressions continue across lines inside brackets or after an operator ([Section 2.2](#lines){.xref}). |

## A first program {#first-program}

The following program is the seed sample that fixes the declaration order of Huros. A function declaration names its result type before its name, and a missing result type is inferred.

```huros
function string x(string name) comment expected to return a string
    return "Hello {name}"

function main() comment infered
    print(x("huros"))
```

```output
Hello huros
```

`x` takes a `string` in the default `read` mode and returns a new string built by interpolation. The new string is stored in the caller's result region, so no heap allocation takes place ([Section 5.7](#result-regions){.xref}). `main` declares no result type; it returns nothing, so its result type is inferred as `nothing`.

A second program shows a view parameter and a loop.

```huros
function integer sum(view of integer values)
    variable total = 0
    for value in values
        total += value
    return total

function main()
    constant numbers = [3, 5, 8]
    print("total {sum(numbers)}")
```

```output
total 16
```

The array `numbers` is passed as a view without copying. The loop variable is a read loan of each element. If the addition overflowed, the program would stop with trap `T0002` at that addition instead of producing a wrapped value.
