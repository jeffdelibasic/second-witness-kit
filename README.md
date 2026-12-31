# Second Witness

Your AI wrote the code. The same AI wrote the tests. Everything passes. How do you know it's right, if you can't read it?

This is an early sample (0.0.2) of a free checking kit for researchers in that spot. **[Open the page first](https://jeffdelibasic.github.io/second-witness-kit/)**: it shows the idea in a minute, with no programming. (It is also here as `index.html`.)

## Six moves
1. **Say it first.** Write down what you expect and what would prove you wrong. Lock it before you look.
2. **Keep something back.** Put part of the data away. Open it once, at the end.
3. **Bring a simple rival.** The dullest possible method, with the same information.
4. **Break it on purpose.** Change data the program shouldn't have seen yet. If earlier answers change, find out why: it may be peeking.
5. **Ask someone who didn't build it.** Another AI family or, better, a person.
6. **Say what wasn't checked.** Next to the result.

## Try the example
You need Python 3.8 or newer, nothing else. On Windows, start with `python` instead of `python3`. Inside `--run`, `python3` always means the Python you started the tool with.

    cd example
    python3 ai_style_tests.py program_a.py
    python3 ../witness.py future --data birds.csv --date day --cut 2025-06-30 --run "python3 program_a.py {in} {out}"

Program A passes all its tests and beats the simple rival. It is also peeking. `program_b.py` differs in one line and plays fair.

## On your own program
It must read a table (CSV) with a date in every row, written like 2025-06-30, and write its answers to a table with the same date column. It should give an answer for the same days every time. Try more than one cut.

**Work in a copy of your folder.** The tool gives your program copies of the data and never writes to your data file itself. But it starts your program, and your program can do whatever it can always do. If your program changes the data file named in `--data`, the tool stops, says so, and keeps the original beside it with `.before` at the end. It doesn't watch any other file.

    python3 witness.py lock claim.md
    python3 witness.py check
    python3 witness.py brief --purpose purpose.md my_program.py
    python3 witness.py record --not-checked "nobody outside has seen the raw data"

Blank forms are in `templates`.

## What it can't see
- **"No peeking found" is not a proof.** It covers one cut, five kinds of change (larger, mixed up, taken away, zero, negative) and the columns it names. Words and labels are not changed. A program that reacts only to some other special value gets through.
- Peeking through anything other than this table, such as a second file, the internet or a number typed into the code. If later answers don't react to later data at all, it says it can't tell.
- Whether peeking matters. If earlier answers disappear when later rows are gone, it says it can't tell: the program may be peeking, or only waiting.
- A wrong idea carried out correctly.
- The date of a lock is only your own computer's word, until you give the fingerprint to somebody else. It can't know whether you had already seen the result.
- Whether the brief is fair. It is a first draft for you to read.

## Status
See `STATUS.txt`. `test_witness.py` tries the tool on programs with known faults, but it was written by the same author as the tool, so take it for what it is.

Made by Jeff Bjarnvig Delibasic with AI. Code: MIT. Text: CC BY 4.0.
