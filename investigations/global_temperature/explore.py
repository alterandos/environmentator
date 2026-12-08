"""Scratch notebook. Run: uv run marimo edit investigations/global_temperature/explore.py

Explore here; move anything that becomes part of the story into pipeline.py with a test.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    from investigations.global_temperature.pipeline import INVESTIGATION

    outputs = INVESTIGATION.build()
    frame = outputs.datasets[0].frame
    mo.md(f"**{frame.height}** years loaded")
    return frame, mo, outputs


@app.cell
def _(outputs):
    outputs.charts[0].chart


@app.cell
def _(frame):
    frame.sort("anomaly_c", descending=True).head(25)


if __name__ == "__main__":
    app.run()
