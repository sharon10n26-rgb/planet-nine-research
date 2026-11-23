# Fig. 3D deterministic plotting revision

The draft copied the axes selection expression `axes[bool(k)]`, which is boolean indexing for a NumPy ndarray and yields an ndarray subset. The plotting helper must receive an individual Matplotlib Axes. `check_plot_b.py` recreates the first failure on fifteen synthetic CSV rows, with no simulation or outcome changes. The corrected B-only renderer uses index 0 or 1 and verifies the output formats. A was already frozen and uses a different renderer that was not changed. Use the new renderer with `python -m cp10.tools.plot_b`.
