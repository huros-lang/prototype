# Builtins and standard library {#library}

## Library layers {#library-layers}

The library has three layers. Each module belongs to one layer and may depend only on modules of its own layer or of a lower layer. A program that imports a module its target does not provide is rejected with error `H0207`, so a freestanding build never fails at link time because of a missing operating system. (G4, G6)

- **Core** is always present. It contains the prelude and the compile-time `target` module, both of which every module can use without an import. It uses no operating system and never allocates.
- **Freestanding** modules need only memory and the processor. They are available on every target, including firmware, kernels, UEFI applications, GPU kernels and WebAssembly without a system interface. Functions in them that need an operating system, such as the heap allocator, say so in their entries.
- **Hosted** modules need an operating system: files, sockets, processes, threads, clocks and standard streams. They are available on every hosted target ([Section 8.8](#target-names){.xref}); on WebAssembly with WASI they are available to the extent the WASI version provides the underlying interfaces, and the remaining functions report `io.error.unsupported`.

<!-- generate: layering-diagram -->

<!-- generate: module-overview-table -->

## Builtins {#builtins}

The **prelude** declares the composite type constructors (`view`, `editview`, `array`, `tuple`, `optional`, `outcome`, `pointer`, `vector`, `dynamic`, `editdynamic`, `foreignfunction`, `range`), the enumeration `order` with the variants `less`, `equal` and `greater`, the type `formatter` used by `printable`, the standard interfaces of [Section 9.4](#standard-interfaces){.xref}, and the builtin functions below. Builtins that are not ordinary functions, because they change how their operand is evaluated or need compiler support, are marked as forms.

<!-- generate: builtins-table -->

**Operations on sequences.** Arrays, views, editviews and strings have the following prelude members, called with member syntax.

| Member | Applies to | Result and behaviour |
|---|---|---|
| `s.length` | arrays, views, editviews, strings | number of elements or bytes; a property, written without parentheses |
| `s.start` | views, editviews, strings | the address of the first element as a `pointer`; never zero, even for an empty view |
| `s.bytes` | strings | the text as `view of unsignedinteger8` |
| `s.first()`, `s.last()` | arrays, views, editviews | `optional of read T` of the first or last element |
| `s.splitat(i)` | arrays, views | `tuple of (view of T, view of T)` before and from index i; i greater than the length traps with `T0001` |
| `s.editsplitat(i)` | editviews, editable arrays | the same as two disjoint editviews, which may be edited independently and in parallel |
| `s.swapelements(i, j)` | editviews, editable arrays | exchanges two elements; correct when i equals j |
| `s.fill(value)` | editviews, editable arrays | sets every element to a copy of value |
| `s.copyfrom(source)` | editviews, editable arrays | copies a view of equal length; different lengths trap with `T0001` |
| `s.contains(value)`, `s.find(value)` | arrays, views, editviews | membership, and the index of the first equal element as an optional |
| `s.sortelements()` | editviews, editable arrays of an ordered type | stable sort in place |
| `p.address` | pointers | the address as `unsignedinteger` |
| `o.takevalue()` | optional places, through an edit loan | the value, leaving `none` in the place |

## Type properties {#type-properties}

A type followed by a member name gives a property of the type. All of them are evaluated at compile time except the conversion functions, whose arguments may be run-time values.

<!-- generate: type-property-table -->

## Standard interfaces {#standard-interfaces}

The prelude declares the interfaces that the language itself relies on. The compiler derives `copyable`, `sendable`, `shareable`, `unanchored` and `plain`; they have no functions, and a program cannot declare conformance to them except through `pragma assume` ([Section 6.8](#concurrency){.xref}).

```huros
export interface equatable of T
    function boolean equals(T first, T second)

export interface ordered of T where T is equatable
    function order compare(T first, T second)

export interface printable of T
    function format(T value, edit formatter output)
    function debugformat(T value, edit formatter output)
        format(value, edit output)

export interface iterable of C
    type item
    type position
    function position begin(C collection)
    function optional of item next(C collection, edit position state) from collection

export interface editable of C
    type item
    type position
    function position beginedit(C collection)
    function optional of item nextedit(edit C collection, edit position state) from collection

export interface consumable of C
    type item
    type remainder
    function remainder consume(take C collection)
    function optional of item nextowned(edit remainder rest)

export interface addable of T
    function T add(T first, T second)

export interface subtractable of T
    function T subtract(T first, T second)

export interface multipliable of T
    function T multiply(T first, T second)

export interface divisible of T
    function T divide(T first, T second)
    function T remainder(T first, T second)

export interface negatable of T
    function T negate(T value)
```

**Formatting values.** `formatter` is the destination of `format` and `debugformat`: the text being built by an interpolation, by `print` or by a writer. The prelude gives it three functions, which are everything a type needs to implement `printable`.

| Function | Behaviour |
|---|---|
| `function write(edit formatter output, string text)` | Appends `text`. |
| `function writecharacter(edit formatter output, character value)` | Appends one character. |
| `function writevalue(edit formatter output, T value) where T is printable` | Appends the text of `value`, formatted without format words. |

The format words that apply to every type, `width`, `left`, `right`, `center` and `debug`, are handled by the formatter: `debug` calls `debugformat` instead of `format`, and padding is added around the text the function writes. When a hole asks for right or centered alignment, the formatter first collects that text in the result region of the enclosing statement, so that it can measure it; no other storage is used. The other format words apply only to numbers and strings, and are error `H0311` on any other type.

```huros
structure Point
    integer x
    integer y

function format(Point value, edit formatter output)
    output.write("(")
    output.writevalue(value.x)
    output.write(", ")
    output.writevalue(value.y)
    output.write(")")

function main()
    constant corner = Point(x = 3, y = -4)
    print("{corner} and [{corner as width 10 right}]")
```

```output
(3, -4) and [   (3, -4)]
```

A `for` loop over a subject of type `Collection` uses `iterable` (`for x in c`), `editable` (`for edit x in c`) or `consumable` (`for x in move c`). The loop holds a read loan, an edit loan or ownership of the subject for its whole duration, which is what rejects iterator invalidation ([Section 5.12](#example-iterator){.xref}). Because `next` returns items derived from the collection rather than from the position, the items of a read iteration may be kept for as long as the collection is held.

The prelude also declares `integral`, satisfied by every integer type, `floatingpoint`, satisfied by every floating-point type, and `numeric`, satisfied by both; they carry no functions and are used as bounds by numeric library functions. `hashing.hashable`, `memory.allocator`, `io.reader` and `io.writer` are declared in their modules.

## Conventions of the reference {#library-conventions}

Each module below lists its types, its constants and its functions. A type entry shows the declaration with its exported fields, variants and members; private fields are omitted, so a type whose fields are all private is shown by its first line alone. Every function entry gives:

- the **signature**, which conforms to the grammar of [Appendix A](#grammar){.xref};
- the **semantics**;
- **errors**: the failures reported through `fails`, and the traps the function can cause;
- **complexity** in time, with n the number of elements involved;
- **allocation**: whether and through which allocator the function allocates, and whether its result is placed in the caller's result region;
- **safety**: the loans the function holds and any obligation on the caller;
- a runnable **example**. An example is the body of `main` in a module that imports the documented module. When it also uses other modules, its label names them, and the module imports them as well. Its expected output follows it.

Functions declared `unchecked function` list their obligations under safety, and may be called only from unchecked code ([Section 5.11](#unchecked){.xref}).

<!-- generate: library-reference -->
