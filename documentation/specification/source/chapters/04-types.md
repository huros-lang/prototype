# Types {#types}

## Overview {#type-overview}

Every expression has a type known at compile time. Structures and enumerations are nominal: two declarations with the same fields are different types. Tuples, arrays, views, optionals, outcomes and function types are structural: two uses with the same arguments are the same type. There is no subtyping; the only implicit conversions are the coercions listed in [Section 4.18](#conversions){.xref}. (G2, G3)

Types fall into the following families.

| Family | Types | Section |
|---|---|---|
| Scalars | `boolean`, `character`, the integer and floating-point types | [4.2](#primitive-types){.xref} |
| Text | `string` | [4.4](#text-types){.xref} |
| Unit and empty | `nothing`, `never` | [4.5](#unit-types){.xref} |
| Declared | structures, enumerations | [4.6](#structure-types){.xref}, [4.7](#enumeration-types){.xref} |
| Sequences | `array of (T, N)`, `view of T`, `editview of T` | [4.8](#sequence-types){.xref} |
| Products and sums | `tuple of (...)`, `optional of T`, `outcome of (T, E)` | [4.9](#tuple-types){.xref}, [4.10](#optional-types){.xref} |
| Callables | function types and closures | [4.11](#function-types){.xref} |
| Access | `read T`, `edit T` | [4.12](#loan-types){.xref} |
| Machine | `pointer of T`, `vector of (T, N)` | [4.13](#pointer-types){.xref}, [4.14](#vector-types){.xref} |
| Dispatch | `dynamic of I`, `editdynamic of I` | [4.15](#dynamic-types){.xref} |

## Primitive types {#primitive-types}

All widths are exact on every target. Alignment is given for the Huros layout ([Section 4.20](#layout){.xref}); under `pragma layout system` the target's ABI alignment applies instead.

| Type | Width in bits | Signedness | Alignment in bytes | Representation | Literal syntax | Values |
|---|---|---|---|---|---|---|
| `boolean` | 8 | none | 1 | 0 is false, 1 is true; other bit patterns are invalid | `true`, `false` | two |
| `character` | 32 | unsigned | 4 | a Unicode scalar value | a one-character string literal where a character is expected | U+0000 to U+D7FF and U+E000 to U+10FFFF |
| `integer8` | 8 | signed | 1 | two's complement | integer literal | -128 to 127 |
| `integer16` | 16 | signed | 2 | two's complement | integer literal | -32768 to 32767 |
| `integer32` | 32 | signed | 4 | two's complement | integer literal | -2^31 to 2^31 - 1 |
| `integer64` | 64 | signed | 8 | two's complement | integer literal | -2^63 to 2^63 - 1 |
| `integer128` | 128 | signed | 16 | two's complement | integer literal | -2^127 to 2^127 - 1 |
| `integer`N, 2 to 128 | N | signed | storage size | two's complement in N bits, sign-extended into its storage | integer literal | -2^(N-1) to 2^(N-1) - 1 |
| `unsignedinteger8` | 8 | unsigned | 1 | binary | integer literal | 0 to 255 |
| `unsignedinteger16` | 16 | unsigned | 2 | binary | integer literal | 0 to 65535 |
| `unsignedinteger32` | 32 | unsigned | 4 | binary | integer literal | 0 to 2^32 - 1 |
| `unsignedinteger64` | 64 | unsigned | 8 | binary | integer literal | 0 to 2^64 - 1 |
| `unsignedinteger128` | 128 | unsigned | 16 | binary | integer literal | 0 to 2^128 - 1 |
| `unsignedinteger`N, 1 to 128 | N | unsigned | storage size | binary in N bits, zero-extended into its storage | integer literal | 0 to 2^N - 1 |
| `integer` | address width | signed | address width in bytes | two's complement | integer literal | as `integer32` or `integer64` |
| `unsignedinteger` | address width | unsigned | address width in bytes | binary | integer literal | as `unsignedinteger32` or `unsignedinteger64` |
| `float16` | 16 | sign bit | 2 | IEEE 754 binary16 | floating-point literal | finite values, infinities, NaN |
| `bfloat16` | 16 | sign bit | 2 | 1 sign, 8 exponent and 7 fraction bits | floating-point literal | as above |
| `float32` | 32 | sign bit | 4 | IEEE 754 binary32 | floating-point literal | as above |
| `float64`, also written `float` | 64 | sign bit | 8 | IEEE 754 binary64 | floating-point literal | as above |
| `float128` | 128 | sign bit | 16 | IEEE 754 binary128 | floating-point literal | as above |

The **storage size** of an integer of width N is the smallest of 1, 2, 4, 8 and 16 bytes that holds N bits. In a structure with `pragma layout bits` the integer occupies exactly N bits. A stored integer whose extension bits disagree with its value is invalid; checked code cannot create one.

On targets whose hardware lacks an operation for a type (for example `float128` everywhere, `float16` arithmetic on many processors, or 64-bit division on 32-bit microcontrollers), the operation is performed by routines in the runtime support library. The result is identical; only the speed differs. (G1, G4)

## The convenience types {#convenience-types}

`integer` and `unsignedinteger` have the width of an address on the target: 64 bits on 64-bit targets and 32 bits on 32-bit targets, including `arm64_32`. They are the types of lengths, indices and sizes, because those quantities are bounded by the address space; making them wider would cost every index operation on 32-bit hardware (G1). `integer` is distinct from `integer64` even where the widths agree, so a program that compiles for a 64-bit target compiles unchanged for a 32-bit target ([Section 4.18](#conversions){.xref}). Overflow traps on every target, so a computation that fits in 64 bits but not in 32 traps on the 32-bit target instead of producing a different value.

`float` names the same type as `float64` on every target. Integer literals without context have type `integer`; floating-point literals without context have type `float64`.

## Text {#text-types}

A **`string`** is an immutable view of UTF-8 encoded text: an address and a length in bytes. Every `string` value holds valid UTF-8; literals are validated by the compiler and conversions from bytes are validated at run time (`strings.fromutf8`). A `string` refers to storage it does not own: static storage for a literal, the storage of another value for a substring, or the result region for text created by interpolation or returned by a function ([Section 5.7](#result-regions){.xref}). It is copyable and its validity is tracked by anchors ([Section 5.6](#anchors){.xref}). Owned, growable text is the library type `strings.text`.

`s.length` is the length in bytes. `s.bytes` is the same text as a `view of unsignedinteger8`. `s[a until b]` is the substring between two byte offsets; an offset that is not on a character boundary traps with `T0011`. Equality compares bytes, and ordering is lexicographic by bytes, which is also the order of Unicode scalar values.

A **`character`** is one Unicode scalar value.

## Nothing and never {#unit-types}

`nothing` has exactly one value and occupies no storage. A function without a result type returns `nothing`. `never` has no values; a function whose result type is `never` does not return, and an expression of type `never` may be used where any type is expected. `trap` and `process.exit` have result type `never`.

## Structures {#structure-types}

A structure value owns its fields. A structure is **copyable**, meaning that assignment and argument passing copy it bit for bit, when every field is copyable and its module declares no `cleanup` function for it ([Section 6.2](#initialization){.xref}). Otherwise a structure is moved, and leaving a named place requires `move`. Copying is never expensive by surprise: warning `W0302` reports an implicit copy of a value larger than 256 bytes. (G1, G2)

## Enumerations {#enumeration-types}

An enumeration value is exactly one of its variants. The set of variants is closed, and a `match` over an enumeration without `else` must handle every variant. A value can be created only by naming a variant or by `E.convert(n)` for an enumeration with a representation, which returns `none` for a number that is not a declared value. Reinterpreting memory as an enumeration requires `unchecked`. Invalid enumeration states are therefore unrepresentable in checked code. (G2)

## Arrays, views and editviews {#sequence-types}

`array of (T, N)` holds exactly N elements of T inline; N is a compile-time constant. `view of T` is a read-only window onto a contiguous sequence of T stored elsewhere, and `editview of T` is a window through which the elements may be modified. A view is copyable; an editview is not, because two copies would be two exclusive windows onto the same elements.

| Operation | Applies to | Result |
|---|---|---|
| `s.length` | arrays, views, editviews, `string` | number of elements, `unsignedinteger` |
| `s[i]` | arrays, views, editviews | the element place; `i` has any unsigned integer type and must be in range ([Section 5.10](#reconciliation){.xref}) |
| `s[a until b]`, `s[a to b]` | arrays, views, editviews, `string` | a view, editview or string of the range |
| `for x in s` | arrays, views, editviews, `string` | elements, or characters for `string` |

An array, `collections.list` or `strings.text` place passed where a view is expected is coerced to a view of its elements, and an editable place passed where an editview is expected is coerced to an editview ([Section 4.18](#conversions){.xref}). Library collections provide indexing by declaring the functions `elements` and `editelements`, which return a view and an editview; indexing such a value indexes that view.

## Tuples {#tuple-types}

`tuple of (A, B, ...)` holds two or more values. A tuple literal is a parenthesized list of at least two expressions. Elements are selected with `.0`, `.1` and so on, or split by a declaration such as `constant (low, high) = bounds`.

## Optional and outcome {#optional-types}

`optional of T` holds either a value of T or `none`. A value of T is coerced to `optional of T` where the optional is expected. The contained value is reached with a binding condition, `match`, `try`, `must` or `else` ([Section 6.3](#errors){.xref}); there is no other way to read it, so an absent value is never used as a present one. (G2)

`outcome of (T, E)` is the result of calling a function declared with `fails E` without handling the failure at the call. It has the variants `success(T)` and `failure(E)`.

## Function types and closures {#function-types}

`function Result (First, Second)` is the type of a callable value that takes arguments of types First and Second and returns Result. Parameter types may carry modes, as in `function (edit Buffer)`, and the type may carry a `fails` clause.

Every nested function and anonymous function that captures variables is a **closure** with its own anonymous type ([Section 6.5](#closures){.xref}). A closure satisfies the bound written as its function type, so generic code that accepts `F where F is function boolean (read T, read T)` is specialised for each closure and the call can be inlined. A closure is also coerced to the erased form `function Result (First, Second)`, which is two addresses: the code and the closure's captured state. An erased function value depends on the storage of the closure it came from, so it is tracked by anchors like any other loan. A function declared at module level is a value of function type that captures nothing and depends on no storage.

## Loans {#loan-types}

`read T` and `edit T` are the types of **[loans]{.ix data-term="loan"}**: temporary access to a value of type T stored in a place owned by someone else. A parameter written `edit Buffer target` has the loan type `edit Buffer`. Loan types may also appear as the result type of a function with a `from` clause, as the type of a local `constant`, as the type of a field, and as a type argument, as in `optional of read Entry`. A loan is used like the value it refers to: fields are selected through it, operators apply to the referent, and a copyable referent is copied when a value is needed. An `edit` loan may be assigned to, which replaces the referent. A loan is never null and never outlives its place ([Chapter 5](#safety){.xref}).

## Pointers {#pointer-types}

`pointer of T` is a machine address that is never zero. Pointers may be created, copied, compared and converted to `unsignedinteger` in checked code with `addressof(place)` and `p.address`. Reading or writing through a pointer, offsetting it and creating one from an integer require `unchecked` ([Section 5.11](#unchecked){.xref}). `optional of pointer of T` represents a nullable address with zero as `none`, which is the form used in foreign signatures. (G4)

## Vectors {#vector-types}

`vector of (T, N)` holds N lanes of T and maps to the target's vector registers. N is a power of two from 2 to 64 and the total size is at most 64 bytes; T is an integer type of width 8, 16, 32 or 64, `float16`, `float32`, `float64` or `boolean`. Operators apply lane by lane. Floating-point vector arithmetic follows IEEE 754 per lane. Integer vector `+`, `-` and `*` must be written inside `wrapping(...)` or `saturating(...)`, because vector units do not report overflow per lane and a trap would need several extra instructions for every operation (`H0312`). Comparisons, selection, shuffles and reductions are functions of the `simd` module. A target without vector registers executes vector operations lane by lane with the same results. (G1, G4)

## Dynamic interface values {#dynamic-types}

`dynamic of I` is a read loan of a value of some type that satisfies the interface I, together with the address of that type's table of functions for I; `editdynamic of I` is the edit form. Calls through it are indirect. A value is coerced to `dynamic of I` where one is expected. An interface can be used dynamically when each of its required functions takes the conforming type exactly once, as the first parameter, in `read` or `edit` mode, and has no type parameters of its own. Owning a value of unknown type requires the library type `memory.box of (dynamic of I)`. (G6)

## Generics and interfaces {#generics}

A generic declaration has type parameters, value parameters, or both. Types declare them with `of` after the name; functions declare them in the `where` clause, where every type parameter of a function must appear.

```huros
structure Ring of (T, unsignedinteger capacity)
    array of (T, capacity) slots
    unsignedinteger start
    unsignedinteger count

function T firstof(view of T values, T fallback) where T is copyable
    if values.length == 0
        return fallback
    return values[0]

function unsignedinteger capacityof(read Ring of (T, capacity) ring) where T is type, capacity is unsignedinteger
    return capacity
```

A **bound** follows `is` in a `where` clause and is one of the following.

| Bound | Meaning |
|---|---|
| `type` | Any type. |
| an interface, possibly with arguments | The type satisfies the interface; `T is convertible of string` means the interface `convertible` with T as its conforming type and `string` as its next argument. |
| a function type | The type is callable with that signature; closures and function values satisfy it. |
| a scalar type such as `unsignedinteger` | The parameter is a compile-time value of that type. |

Several bounds are joined with `and`. Inside the generic declaration, the associated types of a bound interface are written as properties of the parameter, as in `Collection.item`. The compiler derives four interfaces for every type: **copyable** ([Section 4.6](#structure-types){.xref}), **sendable** and **shareable** ([Section 6.8](#concurrency){.xref}), and **unanchored**, which holds when no value of the type can depend on any storage except static storage ([Section 5.6](#anchors){.xref}).

Generic code is checked once, against its bounds, at its declaration, so an error inside a generic function is reported where it is written and not at a distant use. Each instantiation is compiled separately for its type arguments; there is no run-time type information and no boxing. (G1, G3)

## Type inference {#inference}

Type inference in Huros is local: it never crosses a function boundary except through declared signatures.

1. **Local bindings.** A `constant` or `variable` without a type has the type of its initializer.
2. **Expected types.** A declared type, a parameter type, a declared result type and the type of an assignment target are expected types. They decide the type of literals, `none`, array literals, unqualified variant names, the parameter types of anonymous functions, and the omitted trailing type arguments of type calls. An expression whose type cannot be determined is error `H0310`.
3. **Literals.** Without an expected type, integer literals are `integer`, floating-point literals are `float64` and string literals are `string`.
4. **Result types.** A function that is not exported may omit its result type; it is the type of the values of its `return` statements, which must all have the same type, or `nothing` when no `return` carries a value. `main` and nested functions follow this rule. An exported function, an exported constant and an interface member must state their types (`H0304`). A function that is part of a recursive cycle of calls within its module must state its result type (`H0303`), because its type would otherwise depend on itself. `fails` and `from` clauses are never inferred.
5. **Generic arguments.** At a call of a generic function, type arguments are found by matching parameter types against argument types from left to right, and then against the expected result type. A parameter still undetermined is error `H0310`; `f of integer (...)` supplies arguments explicitly.
6. **Separate compilation.** Inference never needs another module's function bodies: everything an importer relies on is a declared signature recorded in the module's interface file ([Section 7.10](#interface-files){.xref}). The inferred result type of a non-exported function is never visible outside its module, so changing it cannot affect another module.

## Conversions {#conversions}

Huros performs no implicit numeric conversion. Every conversion between numeric types is written, and its name states what happens to values that do not fit.

| Form | Applies to | Behaviour |
|---|---|---|
| `T(x)` | conversions that preserve every value of the source type on every target | The value unchanged. Any other use is error `H0302`. |
| `T.convert(x)` | all numeric pairs, integers to `character`, integers to enumerations with a representation | `optional of T`: the same value, or `none` if it cannot be represented exactly. |
| `T.truncate(x)` | integer to integer | The low N bits of the two's complement value. |
| `T.truncate(x)` | floating-point to integer | Rounds toward zero, saturates at the bounds of T, and maps NaN to 0. |
| `T.saturate(x)` | integer to integer | The value clamped to the range of T. |
| `T.nearest(x)` | to a floating-point type | The nearest representable value, ties to even; values beyond the range become infinities. |
| `T.nearest(x)` | floating-point to integer | Rounds to nearest with ties to even, saturates at the bounds of T, and maps NaN to 0. |

`T(x)` is accepted when the conversion is exact for every value, judged for both possible widths of `integer` and `unsignedinteger`: `integer64(i)` and `float64(i32)` are accepted, while `integer(i64)` and `float64(i64)` are not. `unsignedinteger8(flag)` converts a boolean to 0 or 1, and `unsignedinteger32(c)` converts a character to its scalar value.

The complete list of implicit coercions follows. No other conversion happens without being written.

1. Literal typing ([Section 2.9](#literals){.xref}).
2. A value of T to `optional of T`.
3. An expression of type `never` to any type.
4. An array, list or text place to a view or `string` of its contents, and an editable place to an editview.
5. An `editview of T` to a `view of T`, and an `edit T` loan to a `read T` loan.
6. A closure to its erased function type, and a value whose type satisfies I to `dynamic of I`.
7. A loan of a copyable type to a copy of its referent where a value is needed.

## Arithmetic and overflow {#arithmetic}

Arithmetic operators apply to two operands of the same numeric type and produce that type. `+`, `-` and `*` on integers produce the mathematical result when it is in range and otherwise trap with `T0002`. Division `/` rounds toward zero and `%` gives a remainder with the sign of the dividend; a zero divisor traps with `T0003`, and the signed minimum divided by -1 traps with `T0002`. Negating the signed minimum traps with `T0002`. Negation is not defined on unsigned types (`H0301`).

`<<` and `>>` shift by an amount of any unsigned integer type; an amount equal to or greater than the bit width traps with `T0010`. Shifts are bit operations: bits shifted out are discarded, `>>` on signed types copies the sign bit, and `>>` on unsigned types inserts zeros. `&`, `|`, `^` and `~` apply to integers of the same type.

Three builtin forms change the overflow behaviour of every operator written directly inside them. They do not affect functions called from inside them.

| Form | `+ - *` and negation | Division | Shift amount out of range |
|---|---|---|---|
| `wrapping(e)` | modulo 2^N | minimum divided by -1 gives minimum; zero divisor traps | the amount is reduced modulo the width |
| `saturating(e)` | clamped to the range of the type | minimum divided by -1 gives maximum; zero divisor traps | traps |
| `checked(e)` | the whole form yields `none` | the whole form yields `none` | the whole form yields `none` |

`checked(e)` has type `optional of T` where T is the type of e.

```huros
function unsignedinteger32 hash(view of unsignedinteger8 bytes)
    variable unsignedinteger32 state = 2166136261
    for byte in bytes
        state = wrapping((state ^ unsignedinteger32(byte)) * 16777619)
    return state
```

Floating-point operations follow IEEE 754 with rounding to nearest, ties to even. They never trap: division by zero gives an infinity or NaN, and NaN compares unequal to everything, including itself. `%` on floating-point values gives the remainder of division truncated toward zero. Floating-point operations are not reassociated or contracted unless `pragma floatingpoint relaxed` is in effect.

The compiler removes an overflow check when it proves the operation cannot overflow, using the facts of [Section 5.10](#reconciliation){.xref}; the result is the same either way. (G1, G2)

## Memory layout {#layout}

### Size and alignment {#size-alignment}

The size of a scalar is its storage size, and its alignment in the Huros layout equals its size. A `string`, a view, an editview and an erased function value are two addresses with address alignment. A loan, a pointer and a `dynamic` value are one, one and two addresses. `nothing` has size 0. An array of N elements of T has size N times the stride of T, where the stride is the size of T rounded up to its alignment, and the alignment of T. `T.size`, `T.alignment` and `T.offset(field)` give these values as compile-time constants ([Section 9.3](#type-properties){.xref}).

### Structure layouts {#structure-layouts}

`pragma layout` selects one of five algorithms. The Huros layout is the default.

| Layout | Field order | Padding | Alignment | Loans of fields |
|---|---|---|---|---|
| `huros` | decreasing alignment, ties in declaration order | to each field's alignment; size rounded up to the structure's alignment | largest field alignment | allowed |
| `system` | declaration order | as the target's ABI specifies | as the target's ABI specifies | allowed |
| `packed` | declaration order | none | 1 | not allowed for fields with alignment above 1 (`H0412`) |
| `bits` | declaration order, from bit 0 | none; total width rounded up to 8, 16, 32, 64 or 128 bits | the size of that integer | not allowed (`H0412`) |
| `overlay` | every field at offset 0 | size is the largest field size rounded up to the largest alignment | largest field alignment | allowed for writing; reading any field requires `unchecked` |

The Huros layout is fully specified, so it is the same for every conforming compiler on a given target, and it minimises padding without the programmer reordering fields (G1, G4). The `system` layout matches the platform's foreign function ABI and is required for structures passed to foreign code. In the `bits` layout the structure behaves as one unsigned integer of the rounded width, stored in the target's byte order; the first field occupies the least significant bits. Its fields must be integers, `boolean` (one bit) or enumerations with a representation, and unused bits must be declared as explicit fields.

<!-- generate: layout-figures -->

### Enumeration layout {#enumeration-layout}

An enumeration has a discriminant followed by storage for the largest payload. With `pragma representation`, the discriminant has the given integer type and is at offset 0, and a payload-free enumeration is exactly that integer. Without it, the discriminant is the smallest unsigned integer type that can number the variants, and the compiler may store it in bits that no payload value uses. The following representations are guaranteed: `optional of T` has the size and representation of T, with `none` as the all-zero address, when T is a `pointer`, a loan, a view, an editview, a `string`, an erased function value, a `dynamic` value or `memory.box`. These guarantees let foreign signatures use `optional of pointer of T` for nullable addresses. (G4)
