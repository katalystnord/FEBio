# GridForge's branch of FEBio

`gridforge-dev` is [FEBio](https://github.com/febiosoftware/FEBio)'s `develop` with what
[GridForge](https://github.com/katalystnord/GridForge) needs: FEBio built and run with open-source
libraries alone, without Intel's MKL. FEBio is the work of the University of Utah, Columbia University
and others, under the MIT license; so are these changes.

- **MUMPS as a direct solver** (`NumCore/MumpsSolver.cpp`), the default without MKL. Before, only the
  skyline solver was left then: slow, and for symmetric matrices only.
- **A loose part is said**: a singular matrix is solved with what is free left in place, with a warning.
- `febcode/types.h` compiles with GCC 15, and FEBio links on Linux without MKL.

Still MKL's alone: the iterative solvers `fgmres` and `cg`, their preconditioners, and `feast`.

## Checked against FEBio's own records

FEBio's [test suite](https://github.com/febiosoftware/TestSuite), run 2027-01-01 on Linux: 541 of 550 problems
agree with the recorded answers, to 1e-3 or better, or within twice the spread between FEBio's own records for
Linux, macOS and Windows. The other nine:

| Problem | Why |
|---|---|
| op01, op02, op06 | need levmar, not built in |
| op09 | stops at a worse fit; cause not found |
| ar05 | 0.4 % off; remeshed by MMG 5.8.0, perhaps not the version of the record |
| dy04 | 0.1 % off; the skyline solver takes the same steps |
| ma57 | nothing holds the model in z, so it drifts by a different amount each run, and the recorded number includes the drift (by luck within the spread in some runs); with one node held in z the runs repeat |
| di03, sh18 | the last rounding decides: they finish with some of MUMPS's orderings and not with others |

To repeat it:

    git clone https://github.com/febiosoftware/TestSuite.git
    python3 gridforge/compare.py BUILD/bin/febio4 out -j 8 -t 300
    python3 gridforge/judge.py out

`block.py` writes a pulled block of any size, its answer known by hand, for timing.
