"""Python-rendered EEG scalp and stylized cortical activation visualization."""

from __future__ import annotations

import io

import numpy as np

# Approximate 10-20 scalp coordinates for Emotiv's 14 channels.
POSITIONS = {
    "AF3": (-0.32, 0.78),
    "F7": (-0.72, 0.47),
    "F3": (-0.36, 0.48),
    "FC5": (-0.48, 0.22),
    "T7": (-0.88, 0.02),
    "P7": (-0.72, -0.43),
    "O1": (-0.28, -0.78),
    "O2": (0.28, -0.78),
    "P8": (0.72, -0.43),
    "T8": (0.88, 0.02),
    "FC6": (0.48, 0.22),
    "F4": (0.36, 0.48),
    "F8": (0.72, 0.47),
    "AF4": (0.32, 0.78),
}


def _mpl():
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    return plt


def _normalize(channel_power: dict[str, float]) -> dict[str, float]:
    values = np.asarray(list(channel_power.values()), dtype=float)
    if not values.size:
        return {}
    lo, hi = np.percentile(values, [10, 90])
    span = max(hi - lo, 1e-9)
    return {k: float(np.clip((v - lo) / span, 0, 1)) for k, v in channel_power.items()}


def _scalp_axes(ax, channel_power: dict[str, float]) -> None:
    from matplotlib import colormaps
    from matplotlib.colors import Normalize

    normalized = _normalize(channel_power)
    grid = np.linspace(-1, 1, 160)
    xx, yy = np.meshgrid(grid, grid)
    inside = xx**2 + yy**2 <= 1.0
    field = np.zeros_like(xx)
    weights = np.zeros_like(xx)
    for name, (x, y) in POSITIONS.items():
        value = normalized.get(name, 0.5)
        dist2 = (xx - x) ** 2 + (yy - y) ** 2
        w = np.exp(-dist2 / 0.11)
        field += value * w
        weights += w
    field = np.divide(field, weights, out=np.zeros_like(field), where=weights > 1e-8)
    field = np.ma.masked_where(~inside, field)
    ax.imshow(
        field,
        extent=(-1, 1, -1, 1),
        origin="lower",
        cmap=colormaps["turbo"],
        norm=Normalize(0, 1),
        interpolation="bilinear",
        alpha=0.95,
    )
    head = plt_circle((0, 0), 1.0)
    ax.add_patch(head)
    ax.plot([0, 0], [1.0, 1.12], color=_PAL["head"], lw=2)
    ax.plot([-0.07, 0, 0.07], [1.0, 1.12, 1.0], color=_PAL["head"], lw=2)
    for name, (x, y) in POSITIONS.items():
        ax.scatter(
            [x], [y], s=20, c=_PAL["electrode"],
            edgecolors=_PAL["electrode_edge"], linewidths=0.7, zorder=3,
        )
        ax.text(x, y - 0.065, name, color=_PAL["label"], fontsize=6, ha="center", va="top")
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.15, 1.17)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Scalp engagement projection", color=_PAL["title"], fontsize=11, pad=8)


def plt_circle(xy, radius):
    from matplotlib.patches import Circle

    return Circle(xy, radius, fill=False, edgecolor=_PAL["head"], linewidth=1.5, zorder=4)


def _cortical_axes(ax, activation: float) -> None:
    from matplotlib import colormaps

    u = np.linspace(0, 2 * np.pi, 70)
    v = np.linspace(0.12, np.pi - 0.08, 42)
    uu, vv = np.meshgrid(u, v)
    folds = 1.0 + 0.025 * np.sin(9 * uu + 2.3 * vv) + 0.018 * np.sin(15 * vv)
    x = 0.82 * folds * np.sin(vv) * np.cos(uu)
    y = folds * np.sin(vv) * np.sin(uu)
    z = 0.72 * folds * np.cos(vv)
    longitudinal = 0.5 + 0.5 * np.sin(uu * 2.0 + vv)
    intensity = np.clip(0.22 + 0.68 * activation + 0.16 * longitudinal, 0, 1)
    colors = colormaps["turbo"](intensity)
    ax.plot_surface(
        x,
        y,
        z,
        facecolors=colors,
        rstride=1,
        cstride=1,
        linewidth=0,
        antialiased=True,
        shade=True,
    )
    ax.set_axis_off()
    ax.set_facecolor(_PAL["bg"])
    ax.grid(False)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor((0, 0, 0, 0))
    ax.set_box_aspect((1.45, 1.75, 1.15))
    ax.view_init(elev=18, azim=-62)
    ax.set_title("Cortical attention state", color=_PAL["title"], fontsize=11, pad=8)


_PAL: dict = {}

FIG_COLORS = {
    True: {  # dark
        "bg": "#0B0D12", "title": "#F8FAFC", "muted": "#697386",
        "electrode": "#F8FAFC", "electrode_edge": "#111827", "label": "#E5E7EB",
        "head": "#AAB2C5",
    },
    False: {  # light
        "bg": "#FFFFFF", "title": "#12151C", "muted": "#8A92A2",
        "electrode": "#FFFFFF", "electrode_edge": "#4B5261", "label": "#12151C",
        "head": "#4B5261",
    },
}


def render_brain_png(
    channel_power: dict[str, float],
    attention: float,
    flow: float,
    size: tuple[int, int] = (980, 500),
    dark: bool = True,
) -> bytes:
    """Render a compact scalp + stylized cortical activation dashboard figure."""
    plt = _mpl()
    width, height = size
    global _PAL
    _PAL = FIG_COLORS[dark]
    fig = plt.figure(figsize=(width / 100, height / 100), dpi=100, facecolor=_PAL["bg"])
    grid = fig.add_gridspec(1, 2, width_ratios=[1.18, 1.0], wspace=0.02)
    scalp = fig.add_subplot(grid[0, 0])
    cortical = fig.add_subplot(grid[0, 1], projection="3d")
    _scalp_axes(scalp, channel_power)
    activation = np.clip((0.64 * attention + 0.36 * flow) / 100.0, 0, 1)
    _cortical_axes(cortical, activation)
    fig.text(
        0.02,
        0.025,
        "Prototype visualization — spatial projection is illustrative, not source localization",
        color=_PAL["muted"],
        fontsize=8,
    )
    buf = io.BytesIO()
    fig.savefig(
        buf,
        format="png",
        facecolor=fig.get_facecolor(),
        bbox_inches="tight",
        pad_inches=0.08,
    )
    plt.close(fig)
    return buf.getvalue()
