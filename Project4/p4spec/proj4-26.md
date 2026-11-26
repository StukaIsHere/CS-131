# Project #4: Brewin#

CS 131 Fall 2026

Due date: November 30, 2026 at 12pm (noon)

## Important Info

In this project, you will build the fourth version of the Brewin interpreter.
The updated language is called Brewin# and is based on Brewin++. Brewin# keeps
the small Lisp-like, square-bracketed prefix syntax and functional programming
features from Brewin++, and it adds two features that make larger programs
easier to write: list comprehensions and exception handling with `try`,
`catch`, and `throw`.

You are only required to implement `interpreterv4.py`. The lexer, parser, AST
node class, base interpreter class, and testing harness are provided. Do not
modify the provided lexer or parser to solve this project.

Your Gradescope score is your final score. You may submit to Gradescope as many
times as you like before the deadline, and the last submission score is the
score you will receive on the assignment.

Use Barista for "what if" questions. Barista is the reference interpreter for
program behavior, output formatting, and required runtime error type.

## Table of Contents

- [Introduction](#introduction)
- [What You Need To Build](#what-you-need-to-build)
- [Brewin# Feature Summary](#brewin-feature-summary)
- [List Comprehensions](#list-comprehensions)
- [Comprehension Scoping And Evaluation Order](#comprehension-scoping-and-evaluation-order)
- [Exceptions](#exceptions)
- [Exception Propagation And Evaluation Order](#exception-propagation-and-evaluation-order)
- [AST Node Reference](#ast-node-reference)
- [AST Visualizations](#ast-visualizations)
- [Required Error Conditions](#required-error-conditions)
- [What We Will And Will Not Test](#what-we-will-and-will-not-test)
- [Coding Requirements](#coding-requirements)
- [Deliverables](#deliverables)
- [Grading](#grading)
- [Academic Integrity](#academic-integrity)

## Introduction

The Brewin standards body (aka Carey and Tobias) has been tinkering again.
This time, the updated language gets a new name: Brewin#. Brewin# starts with
Brewin++ and adds two new expression-oriented tools.

The first new tool is the list comprehension. A comprehension builds a new list
by iterating through one or more source lists, optionally filtering each
combination with boolean guards, and collecting the result of an output call.

For example:

```brewin
[func main []
  [print [comp [+ x 1]
    [for x in {10 20 30}]
    [when [> x 10]]]]]
```

This prints:

```text
{21 31}
```

The second new tool is exception handling. Brewin# programs may use `throw`
to signal a string exception tag, and `try`/`catch` to recover from matching
tags.

For example:

```brewin
[func risky [n]
  [if [== n 0]
      [throw "zero"]
      [/ 100 n]]]

[func main []
  [print [try
    [risky 0]
    [catch "zero" 999]]]]
```

This prints:

```text
999
```

Both features are expressions. A comprehension evaluates to a list. A `try`
expression evaluates either to the value of its body, or to the value of the
first matching catch body.

The rest of this spec explains these features in detail and documents the
runtime errors your interpreter must report.

## What You Need To Build

Create a class named `Interpreter` in `interpreterv4.py`. It must inherit from
`InterpreterBase` and support the constructor shape used by the test harness:

```python
class Interpreter(InterpreterBase):
    def __init__(self, console_output=True, inp=None, trace_output=False):
        ...

    def run(self, program):
        ...
```

The `program` argument to `run` is a Python string containing a complete
Brewin# program. Your `run` method should call the provided parser:

```python
from brewparse import parse_program

ast = parse_program(program)
```

You may assume all official test programs are syntactically valid. Runtime
errors are your interpreter's responsibility; syntax errors are not.

## Brewin# Feature Summary

Brewin# is based on Brewin++. Unless this document says otherwise, the
Brewin++ behavior from Project #3 remains in force.

Brewin# adds two language features and one new automatic exception source:

- list comprehensions using `[comp ...]`;
- exception throwing using `[throw expr]` and `[try body [catch "tag" handler] ...]`;
- automatic `"div-by-zero"` exceptions for integer division by zero.

Here is a short program using a comprehension with two generators and two
guards:

```brewin
[func main []
  [print [comp [+ x y]
    [for x in {1 2 3}]
    [for y in {10 20 30}]
    [when [> x 1]]
    [when [< y 30]]]]]
```

This prints:

```text
{12 22 13 23}
```

Here is a short program where an inner function throws and an outer function
catches the exception. The second print in the `seq` body is skipped because
the exception interrupts the sequence:

```brewin
[func inner []
  [throw "boom"]]

[func outer []
  [try
    [seq []
      [print "before inner"]
      [inner]
      [print "after inner"]]
    [catch "boom" [print "caught boom"]]]]

[func main []
  [outer]]
```

This prints:

```text
before inner
caught boom
```


## List Comprehensions

A list comprehension has this shape:

```brewin
[comp output_call
  [for name1 in list_expr1]
  [for name2 in list_expr2]
  ...
  [when guard_expr1]
  [when guard_expr2]
  ...]
```

The `output_call` is a function-call expression (like [dbl x]). It is evaluated once for each
combination of generator values that passes all guard expressions. The value
returned by each output call is appended to the result list.

For example:

```brewin
[func dbl [x] [+ x x]]

[func main []
  [print [comp [dbl x] [for x in {1 2 3}]]]]
```

This prints:

```text
{2 4 6}
```

Each `[for name in list_expr]` clause is a generator. The source expression
must evaluate to a list. The generator variable takes on each top-level element
of that list.

Each `[when guard_expr]` clause is a guard. A guard expression must evaluate to
a boolean. If any guard evaluates to `#f`, the output call is skipped for that
combination.

For example:

```brewin
[func id [x] x]

[func main []
  [print [comp [id x]
    [for x in {1 2 3 4 5}]
    [when [> x 2]]]]]
```

This prints:

```text
{3 4 5}
```

Comprehensions may have multiple generators. The generators act like nested
loops in the order they appear: the first generator is the outermost loop, and
the last generator changes fastest.

```brewin
[func main []
  [print [comp [+ x y]
    [for x in {1 2}]
    [for y in {10 20}]]]]
```

This prints:

```text
{11 21 12 22}
```

The order is equivalent to:

```text
x = 1, y = 10
x = 1, y = 20
x = 2, y = 10
x = 2, y = 20
```

The output call may call a user-defined function, a lambda, a function value
stored in a variable, or a function value produced by another expression.

```brewin
[func inc [x] [+ x 1]]

[func main []
  [print [comp [f x]
    [for f in {inc [lambda [n] [* n 10]]}]
    [for x in {2 3}]]]]
```

This prints:

```text
{3 4 20 30}
```

## Comprehension Scoping And Evaluation Order

This section uses the following small example:

```brewin
[func main []
  [print [comp [+ x y]
    [for x in {1 2 3}]
    [for y in {10 20}]
    [when [> x 1]]
    [when [< y 20]]]]]
```

This prints:

```text
{12 13}
```

Here is how that comprehension is evaluated:

1. First evaluate the generator source lists from left to right. In this
   example, evaluate `{1 2 3}` for `x`, then evaluate `{10 20}` for `y`.
   These expressions are evaluated in the surrounding environment, before the
   comprehension creates the temporary generator variables `x` and `y`.
2. Next, try every pair of one `x` value and one `y` value. The first
   generator is the outer loop, so `x` changes more slowly. The pairs are
   tried in this order: `(x=1, y=10)`, `(x=1, y=20)`, `(x=2, y=10)`,
   `(x=2, y=20)`, `(x=3, y=10)`, and `(x=3, y=20)`.
3. For each pair, create a temporary scope where `x` and `y` have those
   values. For example, while checking the pair `(x=2, y=10)`, expressions in
   the guards and output call see `x` as `2` and `y` as `10`.
4. Evaluate the guards from left to right in that temporary scope. In this
   example, the guards are `[> x 1]` and `[< y 20]`. A pair is kept only if
   both guards evaluate to `#t`.
5. If the pair passes all guards, evaluate the output call `[+ x y]` and
   append that result to the output list. The only pairs that pass are
   `(x=2, y=10)` and `(x=3, y=10)`, so the output list becomes `{12 13}`.

Generator source expressions are evaluated exactly once, before iteration
starts. They are not re-evaluated for each loop iteration.

```brewin
[func tag [label values]
  [seq [] [print label] values]]

[func main []
  [print [comp [+ x y]
    [for x in [tag "xs" {1 2}]]
    [for y in [tag "ys" {10 20}]]
    [when [seq [] [print "guard"] #t]]]]]
```

This prints:

```text
xs
ys
guard
guard
guard
guard
{11 21 12 22}
```

The generator variables introduced by a comprehension are never visible in that
comprehension's source expressions, including sources for later generators.
Names in every source expression are resolved using the surrounding scope,
following the normal name-lookup rules. If an outer variable has the same name
as a generator variable, a source expression using that name refers to the
outer variable.

```brewin
[func main []
  [print [comp [[lambda [z] z] y]
    [for x in {1 2}]
    [for y in x]]]]
```

The program above reports `ErrorType.NAME_ERROR`, because `x` is not defined in
the surrounding scope while evaluating the source expression for `y`.

If an outer `x` exists, its value is used as the source for `y`:

```brewin
[func main []
  [seq [[x 5]]
    [print [comp [+ x y]
      [for x in {1 2}]
      [for y in x]]]]]
```

This reports `ErrorType.TYPE_ERROR`: the source for `y` is the outer integer
`5`, and every source must be a list. If the outer binding were `[x {10 20}]`,
the same comprehension would print `{11 21 12 22}`. In both cases, the source
for `y` uses the outer `x`; it never uses a value from the generator for `x`.

A comprehension may shadow an outer variable:

```brewin
[func id [x] x]

[func main []
  [seq [[x 99]]
    [print [comp [id x] [for x in {1 2 3}]]]]]
```

This prints:

```text
{1 2 3}
```

Generator variable names inside a single comprehension must be unique. This is
a name error:

```brewin
[func main []
  [print [comp [[lambda [z] z] x]
    [for x in {1}]
    [for x in {2}]]]]
```

Guards short-circuit. If an earlier guard evaluates to `#f`, later guards and
the output call are not evaluated for that combination.

Lambdas created by a comprehension capture the generator values for the
iteration that created them:

```brewin
[func main []
  [seq [[fns [comp [[lambda [x] [lambda [] x]] x]
                 [for x in {7 8}]]]]
    [print [[car fns]]]
    [print [[car [cdr fns]]]]]]
```

This prints:

```text
7
8
```

If a `throw` occurs while evaluating a generator source, guard, or output call,
the comprehension stops immediately and the thrown exception propagates
outward.

### Variable Scopes

The existing `seq`, function parameter, and lambda scoping rules remain in force.

A `seq` evaluates its local variable initializers from left to right and binds
each variable immediately after its initializer finishes. Later initializers
can use earlier variables in the same `seq`, and lambdas created by later
initializers can capture those earlier bindings. For example:

```brewin
[func main []
  [seq [[a 5]
        [b [* a 2]]
        [f [lambda [] b]]]
    [print [f]]]]
```

This prints `10`. A variable is not bound until its own initializer finishes,
so that initializer may still refer to an outer binding with the same name.

List comprehensions introduce temporary generator variables. These variables
are visible only while evaluating the comprehension's guards and output call.
They may shadow variables from an enclosing scope, and they do not leak out of
the comprehension.

For example:

```brewin
[func main []
  [seq [[x 99]]
    [print [comp [+ x 1] [for x in {1 2 3}]]]
    [print x]]]
```

This prints:

```text
{2 3 4}
99
```

The generator variable `x` shadows the outer `x` only inside the comprehension.


## Exceptions

Brewin# supports throwing exceptions which are string values, e.g., `[throw "invalid-value-error"]`. 
An exception may be raised explicitly with `throw`, and must automatically be raised when division by zero occurs.

### `throw`

A `throw` expression has this shape:

```brewin
[throw expr]
```

The operand expression is evaluated first. It must evaluate to a string value.
That string becomes the exception tag.

```brewin
[throw "file-not-found"]
```

The `throw` expression does not complete normally. It interrupts the current
expression and begins looking for the nearest dynamically enclosing `try`
expression with a matching catch tag.

The tag expression may be computed:

```brewin
[func main []
  [seq [[tag "my-error"]]
    [try
      [throw tag]
      [catch "my-error" [print "caught"]]]]]
```

This prints:

```text
caught
```

Throwing a non-string value is a type error:

```brewin
[throw 42]
```

The program above reports `ErrorType.TYPE_ERROR`.

Only exception tags are catchable. Ordinary interpreter errors, such as name
errors and type errors, are still reported with `super().error(...)` and are
not caught by `try`/`catch`.

### Division By Zero

If the `/` operator receives two integer operands and the second operand is
`0`, the operation automatically throws the string tag `"div-by-zero"`.

```brewin
[func main []
  [try
    [seq []
      [print "before"]
      [print [/ 10 0]]
      [print "after"]]
    [catch "div-by-zero" [print "caught div zero"]]]]
```

This prints:

```text
before
caught div zero
```

The attempted `print [/ 10 0]` never finishes, and the later
`[print "after"]` expression is skipped.

If no matching catch handles this automatic exception, it is an uncaught
exception and must report `ErrorType.FAULT_ERROR`, just like an uncaught
explicit `throw`.

### `try` And `catch`

A `try` expression has this shape:

```brewin
[try
  body_expr
  [catch "tag1" handler_expr1]
  [catch "tag2" handler_expr2]
  ...]
```

The body expression is evaluated first. If the body finishes without throwing,
the whole `try` expression evaluates to the body's value, and no catch body is
evaluated.

```brewin
[func main []
  [print [try
    [+ 1 2]
    [catch "unused" 99]]]]
```

This prints:

```text
3
```

If the body throws a tag, catch clauses are checked from left to right. The
first catch whose literal tag string exactly matches the thrown tag handles the
exception. The `try` expression then evaluates to the value of that catch
body.

```brewin
[func main []
  [print [try
    [throw "network-error"]
    [catch "file-not-found" 3]
    [catch "network-error" 5]]]]
```

This prints:

```text
5
```

If two catches have the same tag, the first matching catch wins:

```brewin
[func main []
  [try
    [throw "alpha"]
    [catch "alpha" [print "first"]]
    [catch "alpha" [print "second"]]]]
```

This prints:

```text
first
```

Catch bodies for nonmatching catch clauses are not evaluated:

```brewin
[func main []
  [try
    [throw "wanted"]
    [catch "other" missing]
    [catch "wanted" [print "matched"]]]]
```

This prints:

```text
matched
```

The `missing` name in the nonmatching catch body is never evaluated. 
No name error needs to be generated.

If no catch matches, the original exception continues propagating outward:

```brewin
[func main []
  [try
    [throw "actual"]
    [catch "different" [print "no"]]]]
```

The program above reports `ErrorType.FAULT_ERROR`, because the thrown exception
is never caught.

If a catch body throws a new exception, that new exception propagates outward.
Later catches in the same `try` expression are not checked.

```brewin
[func main []
  [try
    [try
      [throw "first"]
      [catch "first" [throw "second"]]]
    [catch "second" [print "caught second"]]]]
```

This prints:

```text
caught second
```

## Exception Propagation And Evaluation Order

Thrown exceptions propagate dynamically through function calls and lambda
calls. A function does not need to declare that it might throw.

```brewin
[func leaf [] [throw "deep"]]
[func mid [] [leaf]]
[func top [] [mid]]

[func main []
  [try
    [top]
    [catch "deep" [print "caught deep"]]]]
```

This prints:

```text
caught deep
```

When an exception is thrown, the current expression stops evaluating. This
matters for expressions with multiple subexpressions.

Function-call arguments are evaluated from left to right. If one argument
throws, later arguments are not evaluated, and the function body is not run.

```brewin
[func f [a b c]
  [print "in f"]]

[func main []
  [try
    [f [seq [] [print "arg1"] 1]
       [throw "arg2"]
       [seq [] [print "arg3"] 3]]
    [catch "arg2" [print "caught arg2"]]]]
```

This prints:

```text
arg1
caught arg2
```

The first argument finishes, then the second argument throws. The third
argument is not evaluated, so `arg3` is not printed. The call to `f` never
starts, so `in f` is not printed either.

The same left-to-right interruption rule applies anywhere an expression has
multiple child expressions to evaluate. For a list literal, this means the
list elements are evaluated from left to right, so in `{1 [throw "e"] 3}` the
`3` is never evaluated. For a built-in call such as `print`, the arguments are
evaluated from left to right before the built-in function itself runs. For arithmetic
and comparison operators, the left operand is evaluated before the right
operand. For a `seq`, the local variable initializers are evaluated first, and
then the body expressions are evaluated in order. A division-by-zero exception
interrupts evaluation the same way an explicit `throw` does.

```brewin
[func main []
  [try
    [seq []
      [print "before"]
      [throw "stop"]
      [print "after"]]
    [catch "stop" [print "handled"]]]]
```

This prints:

```text
before
handled
```

For `if`, the condition is evaluated first. If the condition throws, neither
branch is evaluated. If the condition does not throw, only the selected branch
is evaluated, as usual.

If a thrown exception reaches the end of `main` without being caught, your
interpreter must report `ErrorType.FAULT_ERROR`. Output produced before the
uncaught exception must remain in the output log.

```brewin
[func main []
  [seq []
    [print "printed first"]
    [throw "boom"]]]
```

The required output/error sequence is:

```text
printed first
ErrorType.FAULT_ERROR
```

## AST Node Reference

This section focuses on the AST node types that are new or especially relevant
in Brewin#. Nodes not listed here behave as described elsewhere in this
document.

### Comprehension Node

```text
elem_type: "comp"
dict:
  fn: expression node for the output call (e.g., [f x y])
  generators: list of vardef nodes (e.g., [for x in {1 2 3}])
  guards: list of expression nodes (e.g., [> x 10])
```

The `fn` field contains the output call expression from the source program. In
this project, the output expression should be treated as a function call that
is evaluated once for each combination that passes the guards.

Each `[for name in expr]` clause is represented as a `vardef` node stored in
the comprehension node's `generators` list:

```text
elem_type: "vardef"
dict:
  name: generator variable name
  val: source list expression node
```

Each `[when expr]` clause contributes an `expr` AST node directly to the
comprehension node's `guards` list. For example, `[when [> x 10]]` stores the
`fcall` node for `[> x 10]` in the `guards` list.

The parser does not create separate `for` or `when` AST nodes.

### Try Node

```text
elem_type: "try"
dict:
  body: expression node (e.g., [f x] or [seq ...])
  catchers: list of catch nodes (e.g., [catch "div-by-zero" ...])
```

Evaluating a `try` node evaluates the body expression first. If the body throws, the
catchers are checked from left to right.

### Catch Node

```text
elem_type: "catch"
dict:
  tag: string
  body: expression node
```

The `tag` field is the literal string from the catch clause. It is not an
expression node.

### Throw Node

```text
elem_type: "throw"
dict:
  val: expression node
```

The `val` expression is evaluated first and must evaluate to a string value.

## AST Visualizations

The provided parser can plot ASTs. The following examples show the important
new Brewin# shapes.

A comprehension with two generators and one guard:

```brewin
[func main []
  [print [comp [+ x y]
    [for x in {1 2}]
    [for y in {10 20}]
    [when [> y 10]]]]]
```

![AST for comprehension generators and guards](ast-comp-generators-guards.png)

A `try` expression with a `throw` body and two catch clauses:

```brewin
[func main []
  [try
    [throw "boom"]
    [catch "boom" [print "caught"]]
    [catch "other" 0]]]
```

![AST for try, catch, and throw](ast-try-catch-throw.png)

## Required Error Conditions

For every required runtime error, call `super().error(required_type, ...)`.
The exact message string is not graded. The required `ErrorType` is graded.

Earlier output must remain in the output log if a later expression reports an
error.

All required Brewin++ errors from Project #3 still apply. The tables below
list the new Project #4 error situations and the existing error categories that
matter specifically because of comprehensions or exceptions.

### Name Errors

| Situation | Required error type |
| --- | --- |
| A comprehension repeats the same generator variable name | `ErrorType.NAME_ERROR` |
| A comprehension generator source expression uses a name that cannot be resolved in the surrounding scope | `ErrorType.NAME_ERROR` |
| A comprehension output call uses the wrong number of arguments for its target | `ErrorType.NAME_ERROR` |

### Type Errors

| Situation | Required error type |
| --- | --- |
| A comprehension generator source evaluates to a non-list value | `ErrorType.TYPE_ERROR` |
| A comprehension guard evaluates to a non-boolean value | `ErrorType.TYPE_ERROR` |
| A comprehension output call target evaluates to a non-callable value | `ErrorType.TYPE_ERROR` |
| `throw` is given a value that is not a string | `ErrorType.TYPE_ERROR` |

### Fault Errors

| Situation | Required error type |
| --- | --- |
| An explicit or automatic exception reaches the end of `main` without being caught | `ErrorType.FAULT_ERROR` |

## What We Will And Will Not Test

Expect tests for:

- simple comprehensions with one generator;
- comprehensions with multiple generators;
- comprehension output ordering;
- guards, including guard short-circuiting;
- generator source expressions being evaluated once;
- generator source expressions resolving names in the surrounding scope,
  including outer variables with the same names as generator variables;
- generator variables shadowing outer variables;
- generator variables not leaking outside the comprehension;
- duplicate generator variable names;
- non-list generator sources;
- non-boolean guards;
- comprehension output calls to functions, lambdas, and computed call targets;
- throws from ordinary expressions, functions, lambdas, list literals, and
  comprehensions;
- automatic `"div-by-zero"` exceptions from `/` with a zero right operand;
- catching and propagating automatic `"div-by-zero"` exceptions;
- `try` expressions that catch the first matching tag;
- `try` expressions that return a normal body value when no throw occurs;
- nonmatching catch bodies not being evaluated;
- throws that propagate through calls and nested `try` expressions;
- throws that occur inside catch bodies;
- uncaught exceptions reporting `ErrorType.FAULT_ERROR`;
- every required error condition listed above.

We may also include regression tests for Brewin++ behavior.

You may assume:

- all programs are syntactically valid according to the provided parser;
- tests will use the parser and AST node classes we provide;
- tests will check the `ErrorType`, not your exact error message.

## Coding Requirements

The coding requirements are:

- Your interpreter source file must be named `interpreterv4.py`.
- The file must define a class named `Interpreter`.
- `Interpreter` must inherit from `InterpreterBase`.
- `Interpreter` must implement `run(self, program)`.
- `Interpreter` must support the constructor signature used by the test
  harness.
- Do not modify `intbase.py`, `brewlex.py`, `brewparse.py`, `element.py`,
  `tester.py`, or `harness.py`.
- Use Python 3.11 and only the Python standard library.

You may add helper classes or helper functions inside `interpreterv4.py`. You
may also add additional Python source modules if your submitted interpreter
imports them, but your solution should not depend on changing the provided
infrastructure.

## Deliverables

Submit:

- `interpreterv4.py`;
- `readme.txt`, indicating known issues or saying "all good";
- any additional Python source modules used by `interpreterv4.py`.

Do not submit the provided parser, lexer, AST element class, base interpreter
class, or testing harness files.

## Grading

Your score is determined by your interpreter's ability to run Brewin#
programs correctly and report required errors with the correct `ErrorType`.

Use the local test harness regularly while developing. You should also write
your own tests for the new Project #4 features, especially combinations of
comprehensions and exception propagation.

We will grade using Python 3.11.

## Academic Integrity

Follow the course academic integrity policy. Do not copy another student's
interpreter, share your completed interpreter, or publish your solution in a
public repository before the end of the quarter.

Allowed activities include discussing general concepts, asking course staff
conceptual questions, and sharing test cases if permitted by course policy.
