# Contributing to Dibs

Start with a [test result](https://github.com/Anasabubakar/Dibs/issues/new/choose) or a small change. Reproductions on real monitors and virtual displays are especially useful. Use a disposable document and report only counts and versions.

## Local checks

Use Python 3.12 with Tk. The application has no external runtime dependencies.

```sh
python -m unittest -v
python check_docs.py
python build.py
```

On Windows also run `python native.py` and the interactive [typing test](README.md). Record what you could and could not verify. Run `ruff check --select E4,E7,E9,F,B .` with Ruff 0.11.12 for the same lint checks as CI.

## Pull requests

Fork the repo, branch from main, add a failing test when fixing a bug, then open a focused PR. Link the issue and explain how to reproduce the change. Keep global input, clipboard access, access to unrelated windows and collection of typed content out of the experiment.

New control methods need an explicit target, an outcome check and a safe stop when the target changes. Never take over the foreground as a silent fallback. See the [conduct policy](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).
