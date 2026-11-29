# Huros specification v0.1: independent review log

This log records the independent review loop of the specification. It is not part of the specification.

## Procedure

- Each cycle gives a reviewer with fresh context exactly two files: the PDF under review and the requirements list. The reviewer sees no authoring notes, sources or earlier review results.
- The reviewer reviews adversarially against the checklist of the requirements (goal conflicts, safety holes, grammar ambiguity, unverifiable claims, fabricated runner or platform availability, naming rules, forbidden content, samples that contradict the specification, needless complexity) and returns numbered findings, each with a severity of blocking or non-blocking, a location and a required fix.
- The author fixes every blocking finding, rebuilds the PDF and submits it to a new reviewer. The author never approves its own work. The loop ends when a reviewer signs off with zero blocking findings, or after six cycles.
- Every rebuild runs the same checks: every Huros sample is parsed by the reference grammar validator, every library name a sample uses must exist in the library reference, every library signature must parse, and the rendered text is checked for dash characters, names of other programming languages, marketing vocabulary, statements of future plans and unfinished markers.

## Changes made by the author before the first completed review

These were found by the author's own checks while the first review was being set up. They are listed for completeness; they are not review findings and were not approved by the author.

| Change | Reason |
|---|---|
| A function with a `from` clause can no longer return a value stored in the result region. | The caller would have treated region storage as living as long as an argument, which could leave a dangling view after the region was released. |
| Values stored through a read loan into a type with interior mutability now add their anchors to that value, and shared owners and channel endpoints require unanchored contents. | Without this, a value stored into a cell, channel or shared owner could outlive the storage it referred to. |
| Constructors that keep the allocator or value they are given declare a `from` clause, and `from` on a `take` parameter is defined. | Without it, the rules would have rejected the library's own constructors, or accepted them without tracking the anchor. |
| JSON reader events became pure views of the input, with a separate `unescape` function. | The previous design returned region storage from a function with a `from` clause. |
| The complexity of keeping flow facts closed was corrected to quadratic per join. | The earlier text overstated it as cubic. |

## Cycle 1

The first attempt of this cycle stopped before the reviewer produced any findings, because of a usage limit in the environment that ran the review. The cycle was restarted on the current PDF in a clean folder.
