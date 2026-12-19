"""Generate the V1 ranked CSV and static plots using the shared backend."""

import argparse
from pathlib import Path

from backend.app.catalog import DATA_DIR, PROJECT_ROOT, analyze_catalog, load_catalog


def create_figures(ranked_df, figures_dir: Path, show: bool = True) -> None:
    import matplotlib.pyplot as plt

    figures_dir.mkdir(parents=True, exist_ok=True)

    # Color palette
    BG = "#0B0F19"
    PANEL = "#151B2B"
    BLUE = "#54699E"
    LIGHT = "#C3CEEB"
    GRID = "#334155"

    # Global chart styling
    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": GRID,
        "axes.labelcolor": LIGHT,
        "text.color": LIGHT,
        "xtick.color": LIGHT,
        "ytick.color": LIGHT,
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 16,
        "axes.titleweight": "bold",
        "grid.color": GRID,
        "grid.alpha": 0.4,
        "savefig.facecolor": BG
    })


    # 1. EXOPLANET SCATTER PLOT

    fig, ax = plt.subplots(figsize=(11, 7))

    ax.scatter(
        ranked_df["pl_insol"],
        ranked_df["pl_rade"],
        color=BLUE,
        alpha=0.75,
        s=65,
        edgecolors=LIGHT,
        linewidths=0.4,
        label="Exoplanet Candidates"
    )

    # Highlight Earth
    ax.scatter(
        1, 1,
        color=LIGHT,
        s=180,
        marker="*",
        label="Earth",
        zorder=5
    )

    ax.set_title("EXOPLANET DISCOVERY", pad=25)
    ax.set_xlabel("Stellar Insolation (Earth = 1)", labelpad=12)
    ax.set_ylabel("Planetary Radius (Earth = 1)", labelpad=12)

    ax.grid(True, linestyle="--", alpha=0.25)
    ax.set_axisbelow(True)

    ax.legend(
        facecolor=PANEL,
        edgecolor=GRID,
        labelcolor=LIGHT,
        loc="upper right"
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()

    plt.savefig(
        figures_dir / "exoplanet_scatter.png",
        dpi=300,
        bbox_inches="tight"
    )

    if show:
        plt.show()
    plt.close(fig)

    # 2. TOP 10 EXOPLANET RANKINGS

    top10 = ranked_df.head(10)

    fig, ax = plt.subplots(figsize=(11, 7))

    bars = ax.barh(
        top10["pl_name"],
        top10["earth_similarity_score"],
        color=BLUE,
        height=0.65,
        alpha=0.9
    )

    # Highlight the best-ranked candidate
    if len(bars):
        bars[0].set_color(LIGHT)

    ax.invert_yaxis()

    ax.set_title("TOP 10 EARTH-LIKE EXOPLANETS", pad=25)
    ax.set_xlabel("Earth Similarity Score (Lower = Better)", labelpad=12)

    # Display scores beside bars
    for bar in bars:
        width = bar.get_width()

        ax.text(
            width + 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{width:.3f}",
            va="center",
            color=LIGHT,
            fontsize=10
        )

    ax.set_xlim(
        0,
        max(0.1, top10["earth_similarity_score"].max() * 1.2) if not top10.empty else 1.0
    )

    ax.grid(axis="x", linestyle="--", alpha=0.25)
    ax.set_axisbelow(True)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)

    plt.tight_layout()

    plt.savefig(
        figures_dir / "top10_exoplanets.png",
        dpi=300,
        bbox_inches="tight"
    )

    if show:
        plt.show()
    plt.close(fig)

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--figures-dir", type=Path, default=PROJECT_ROOT / "figures")
    parser.add_argument("--no-show", action="store_true", help="Save figures without opening windows")
    args = parser.parse_args()

    result = analyze_catalog(load_catalog(args.data_dir / "exoplanets.csv"))
    result.ranked.to_csv(args.data_dir / "ranked_exoplanets.csv", index=False)
    create_figures(result.ranked, args.figures_dir, show=not args.no_show)


if __name__ == "__main__":
    main()
