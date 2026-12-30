"""Self-contained HTML session reports.

One file per session: pipeline results, figures embedded as base64 PNGs, and
the method disclosure. No server, no JavaScript dependencies, no external
assets — a report can be archived or shared exactly as generated.
"""

from __future__ import annotations

import base64
import html
import json
import sys
import time
from pathlib import Path

from open_emotiv.core.pipeline import process_recording

STYLE = """
body { font-family: ui-sans-serif, system-ui, sans-serif; background: #0b0d12;
  color: #cad3f5; margin: 0; padding: 2rem; line-height: 1.5; }
main { max-width: 960px; margin: 0 auto; }
h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.05rem; margin-top: 2rem; border-bottom: 1px solid #2a2f3d;
  padding-bottom: 0.35rem; }
.meta { color: #7c8db0; font-size: 0.85rem; margin-bottom: 1.5rem; }
table { border-collapse: collapse; width: 100%; font-size: 0.85rem; }
th, td { text-align: left; padding: 0.4rem 0.6rem; border-bottom: 1px solid #1c212e; }
th { color: #a5adcb; }
td { color: #cad3f5; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0.75rem; margin: 1rem 0; }
.card { background: #10131b; border: 1px solid #2a2f3d; border-radius: 0.75rem;
  padding: 0.75rem 1rem; }
.card .value { font-size: 1.35rem; font-weight: 700; }
.card .label { color: #7c8db0; font-size: 0.75rem; }
img { width: 100%; border-radius: 0.75rem; border: 1px solid #2a2f3d; margin-top: 0.75rem; }
.note { color: #7c8db0; font-size: 0.8rem; margin-top: 2rem; }
"""


def _b64(png: bytes) -> str:
    return base64.b64encode(png).decode("ascii")


def _row(cells: list[str]) -> str:
    return "<tr>" + "".join(f"<td>{html.escape(str(cell))}</td>" for cell in cells) + "</tr>"


def _card(value: str, label: str) -> str:
    return (
        f'<div class="card"><div class="value">{html.escape(value)}</div>'
        f'<div class="label">{html.escape(label)}</div></div>'
    )


def render_html_report(result: dict, generated: float | None = None) -> str:
    """Render one pipeline result dict as a self-contained HTML document."""
    generated = generated or time.time()
    parts: list[str] = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        "<title>Emotiv Companion session report — "
        f"{html.escape(result.get('participant', 'anonymous'))}</title>",
        f"<style>{STYLE}</style></head><body><main>",
        "<h1>Emotiv Companion session report</h1>",
        "<div class='meta'>Generated "
        f"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(generated))} · "
        f"{html.escape(str(result.get('session', '')))} · local processing, no cloud upload</div>",
    ]
    cards = [
        (f"{result.get('duration_seconds', 0)} s", "duration"),
        (str(result.get("channels", 0)), "channels"),
        (f"{result.get('sampling_rate', 0)} Hz", "sampling rate"),
        (str(result.get("events", 0)), "events"),
        (str(result.get("annotations", 0)), "annotations"),
    ]
    parts.append(
        '<div class="grid">' + "".join(_card(value, label) for value, label in cards) + "</div>"
    )

    artifacts = result.get("artifacts", {})
    if artifacts:
        parts.append("<h2>Artifact scan</h2>")
        parts.append(
            '<div class="grid">'
            + _card(f"{artifacts.get('mean_quality', 0)}%", "mean signal quality")
            + _card(f"{artifacts.get('min_quality', 0)}%", "worst window quality")
            + _card(f"{100 * artifacts.get('artifact_fraction', 0):.1f}%", "windows with artifacts")
            + "</div>"
        )
        flags = artifacts.get("flags", {})
        if flags:
            rows = "".join(_row([flag, str(count)]) for flag, count in sorted(flags.items()))
            parts.append(f"<table><tr><th>flag</th><th>windows</th></tr>{rows}</table>")

    spectral = result.get("spectral", {})
    if spectral.get("band_power"):
        parts.append("<h2>Spectral summary</h2>")
        rows = "".join(
            _row([band, f"{100 * power:.1f}%"])
            for band, power in sorted(spectral["band_power"].items())
        )
        header = (
            f"<tr><th>band</th><th>mean relative power over {spectral['windows']} windows</th></tr>"
        )
        parts.append(f"<table>{header}{rows}</table>")

    erp = result.get("erp", {})
    if erp.get("summary"):
        parts.append("<h2>Event-related potentials</h2>")
        parts.append(
            f"<div class='meta'>{erp.get('epochs', 0)} epochs · "
            f"{100 * erp.get('rejection_rate', 0):.0f}% rejected · "
            f"types: {html.escape(', '.join(erp.get('event_types', [])))}</div>"
        )
        rows = "".join(
            _row(
                [
                    row["event_type"],
                    row["window"],
                    row["epochs"],
                    row["peak_channel"],
                    f"{row['peak_amplitude_uv']} µV",
                    f"{row['peak_latency_ms']} ms",
                ]
            )
            for row in erp["summary"]
        )
        parts.append(
            "<table><tr><th>event type</th><th>window</th><th>epochs</th><th>peak channel</th>"
            f"<th>peak amplitude</th><th>peak latency</th></tr>{rows}</table>"
        )

    insights = result.get("insights", {})
    if insights.get("performance_metrics"):
        parts.append("<h2>Performance metrics</h2>")
        rows = "".join(
            _row([key, str(value)])
            for key, value in sorted(insights["performance_metrics"].items())
        )
        parts.append(f"<table><tr><th>metric</th><th>score</th></tr>{rows}</table>")
        for line in insights.get("summary", []):
            parts.append(f"<p class='meta'>{html.escape(line)}</p>")

    for name, png in result.get("figures", {}).items():
        parts.append(f"<h2>{html.escape(name.title())} figure</h2>")
        source = f"data:image/png;base64,{_b64(png)}"
        parts.append(f"<img alt='{html.escape(name)} figure' src='{source}'>")

    parts.append(
        "<p class='note'>Emotiv Companion processes everything locally. Performance metrics are "
        "transparent heuristics, not validated clinical or proprietary measures. Artifact "
        "screening is intentionally simple and does not replace manual or ICA cleaning. "
        f"Method: {html.escape(str(insights.get('method', 'see repository documentation')))}</p>"
    )
    parts.append("</main></body></html>")
    return "".join(parts)


def write_report(session_json: str | Path, out: str | Path | None = None) -> Path:
    """Process a session export and write its `-report.html` sibling."""
    result = process_recording(session_json)
    if out:
        target = Path(out)
    else:
        target = Path(session_json).with_name(f"{Path(session_json).stem}-report.html")
    target.write_text(render_html_report(result))
    return target


def main(argv: list[str] | None = None) -> int:
    """CLI: `open-emotiv-report session.json [more.json ...]`."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or "-h" in args or "--help" in args:
        print("usage: open-emotiv-report <session-export.json> [...]")
        print("writes <session>-report.html next to each export — fully local processing")
        return 0 if args else 1
    status = 0
    for arg in args:
        path = Path(arg)
        if not path.exists():
            print(f"error: {path} does not exist", file=sys.stderr)
            status = 1
            continue
        try:
            report = write_report(path)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            status = 1
            continue
        print(f"wrote {report}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
