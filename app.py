
import streamlit as st
import pandas as pd
import plotly.express as px

from backend.app.catalog import DATA_DIR, PROJECT_ROOT, analyze_catalog, load_catalog
from backend.app.preprocessing.screening import MAX_RADIUS, MIN_INSOLATION, MAX_INSOLATION

st.set_page_config(
    page_title="Exoplanet Explorer",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Color palette
BG = "#0B0F19"
PANEL = "#151B2B"
BLUE = "#54699E"
LIGHT = "#C3CEEB"
MUTED = "#8493B5"
GRID = "#263249"

# Custom styling and background animations
st.html(f"<style>{(PROJECT_ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>")


# Cache by snapshot modification time so refreshed data invalidates results.
@st.cache_data
def load_data(snapshot_path, snapshot_version):
    return analyze_catalog(load_catalog(snapshot_path))


try:
    snapshot = DATA_DIR / "exoplanets.csv"
    result = load_data(snapshot, snapshot.stat().st_mtime_ns)
except (OSError, ValueError) as exc:
    st.error(f"Unable to load the exoplanet catalog: {exc}")
    st.stop()

df, clean_df, ranked_df = result.raw, result.clean, result.ranked
energy_df = result.energy

if ranked_df.empty:
    st.error("No candidate planets were found in the catalog.")
    st.stop()


# Apply consistent styling to both Plotly charts
def style_chart(fig, height=450):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial",
            color=LIGHT,
            size=12
        ),
        margin=dict(l=25, r=30, t=40, b=30),
        hoverlabel=dict(
            bgcolor=PANEL,
            bordercolor=BLUE,
            font_color=LIGHT
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=LIGHT),
            orientation="h",
            y=1.12
        )
    )

    fig.update_xaxes(
        gridcolor=GRID,
        zeroline=False,
        linecolor=GRID,
        title_font=dict(color=LIGHT),
        automargin=True
    )

    fig.update_yaxes(
        gridcolor=GRID,
        zeroline=False,
        linecolor=GRID,
        title_font=dict(color=LIGHT),
        automargin=True
    )

    return fig


# Main page header
st.html("""
<div class="hero">
    <div class="hero-tag">
        NASA Exoplanet Archive
    </div>

    <h1 class="hero-title">
        Exoplanet <span class="hero-accent">Explorer</span>
    </h1>

    <div class="hero-description">
        Explore planets beyond our solar system and discover
        how their physical characteristics compare to Earth.
    </div>

    <div class="hero-line"></div>
</div>
""")


# Summary statistics
st.header("Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Exoplanets", f"{len(df):,}")
col2.metric("Valid Records", f"{len(clean_df):,}")
col3.metric("Potential Candidates", len(ranked_df))
col4.metric(
    "Best Similarity Score",
    f"{ranked_df['earth_similarity_score'].min():.3f}"
)

st.divider()

st.header("Planetary Analysis")

chart1, chart2 = st.columns(2)

# Scatter plot of candidate planets
with chart1:
    st.subheader("Exoplanet Distribution")
    st.caption("Hover over a planet to view its measurements.")

    fig = px.scatter(
        ranked_df,
        x="pl_insol",
        y="pl_rade",
        hover_name="pl_name",
        hover_data={
            "pl_insol": ":.3f",
            "pl_rade": ":.3f",
            "earth_similarity_score": ":.3f"
        },
        labels={
            "pl_insol": "Insolation (Earth = 1)",
            "pl_rade": "Radius (Earth = 1)",
            "earth_similarity_score": "Similarity Score"
        }
    )

    fig.update_traces(
        name="Candidates",
        showlegend=True,
        marker=dict(
            color=BLUE,
            size=11,
            opacity=0.9,
            line=dict(color=LIGHT, width=0.7)
        )
    )

    # Earth reference point
    fig.add_scatter(
        x=[1],
        y=[1],
        mode="markers",
        name="Earth",
        marker=dict(
            color=LIGHT,
            size=19,
            symbol="star"
        ),
        hovertemplate=(
            "<b>Earth</b><br>"
            "Radius: 1.000<br>"
            "Insolation: 1.000"
            "<extra></extra>"
        )
    )

    # Reference lines for Earth's radius and insolation
    fig.add_vline(
        x=1,
        line_dash="dot",
        line_color=MUTED,
        opacity=0.35
    )

    fig.add_hline(
        y=1,
        line_dash="dot",
        line_color=MUTED,
        opacity=0.35
    )

    fig = style_chart(fig)

    st.plotly_chart(
        fig,
        width="stretch",
        theme=None,
        config={"displaylogo": False}
    )


# Rank the ten candidates with the lowest similarity scores
with chart2:
    st.subheader("Top 10 Candidates")
    st.caption("Lower scores indicate greater similarity to Earth.")

    top10 = ranked_df.head(10)

    fig2 = px.bar(
        top10,
        x="earth_similarity_score",
        y="pl_name",
        orientation="h",
        text_auto=".3f",
        labels={
            "earth_similarity_score": "Similarity Score",
            "pl_name": ""
        }
    )

    # Highlight the highest-ranked planet
    bar_colors = [
        LIGHT if i == 0 else BLUE
        for i in range(len(top10))
    ]

    fig2.update_traces(
        marker_color=bar_colors,
        textposition="outside",
        textfont=dict(color=LIGHT, size=11),
        cliponaxis=False
    )

    fig2.update_yaxes(
        autorange="reversed",
        showgrid=False
    )

    fig2.update_xaxes(
        range=[
            0,
            max(0.1, top10["earth_similarity_score"].max() * 1.25)
        ]
    )

    fig2 = style_chart(fig2)

    st.plotly_chart(
        fig2,
        width="stretch",
        theme=None,
        config={"displaylogo": False}
    )

st.divider()


# Display the highest-ranked candidate
st.header("Featured Exoplanet")

best_planet = ranked_df.iloc[0]

st.subheader(best_planet["pl_name"])

col1, col2, col3 = st.columns(3)

col1.metric(
    "Planetary Radius",
    f"{best_planet['pl_rade']:.3f} R⊕"
)

col2.metric(
    "Stellar Insolation",
    f"{best_planet['pl_insol']:.3f} S⊕"
)

col3.metric(
    "Similarity Score",
    f"{best_planet['earth_similarity_score']:.3f}"
)

st.caption(
    "The highest-ranked candidate based on radius and "
    "insolation alone. Habitability is not confirmed."
)

st.divider()


# Search and filter candidate planets
st.header("Explore Exoplanets")

search = st.text_input(
    "Planet Name",
    placeholder="Search for an exoplanet..."
)

col1, col2 = st.columns(2)

with col1:
    radius_range = st.slider(
        "Planetary Radius (Earth Units)",
        min_value=0.0,
        max_value=MAX_RADIUS,
        value=(0.0, MAX_RADIUS),
        step=0.05
    )

with col2:
    insolation_range = st.slider(
        "Stellar Insolation (Earth Units)",
        min_value=MIN_INSOLATION,
        max_value=MAX_INSOLATION,
        value=(MIN_INSOLATION, MAX_INSOLATION),
        step=0.05
    )

# Filter candidates using the selected ranges
filtered_df = ranked_df[
    (ranked_df["pl_rade"] >= radius_range[0]) &
    (ranked_df["pl_rade"] <= radius_range[1]) &
    (ranked_df["pl_insol"] >= insolation_range[0]) &
    (ranked_df["pl_insol"] <= insolation_range[1])
].copy()

if search:
    filtered_df = filtered_df[
        filtered_df["pl_name"].str.contains(
            search,
            case=False,
            regex=False,
            na=False
        )
    ]

st.caption(
    f"Showing {len(filtered_df)} of {len(ranked_df)} candidates."
)

# Select and rename columns for display
display_df = filtered_df[
    ["pl_name", "pl_rade", "pl_insol", "earth_similarity_score"]
].rename(columns={
    "pl_name": "Exoplanet",
    "pl_rade": "Radius",
    "pl_insol": "Insolation",
    "earth_similarity_score": "Similarity Score"
})

if filtered_df.empty:
    st.info("No planets match the selected filters.")

else:
    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        height=420,
        column_config={
            "Radius": st.column_config.NumberColumn(
                format="%.3f"
            ),
            "Insolation": st.column_config.NumberColumn(
                format="%.3f"
            ),
            "Similarity Score": st.column_config.NumberColumn(
                format="%.3f"
            )
        }
    )

    st.download_button(
        label="Download CSV",
        data=filtered_df.to_csv(index=False),
        file_name="exoplanet_candidates.csv",
        mime="text/csv"
    )

st.divider()


# Results from the NumPy insolation analysis
st.header("Insolation Analysis")

st.write(
    "Comparison of calculated stellar insolation "
    "against recorded NASA measurements."
)

col1, col2, col3 = st.columns(3)

col1.metric("Planets Compared", f"{len(energy_df):,}")
col2.metric("Mean Discrepancy", f"{result.insolation.mean_discrepancy:.2f}%" if result.insolation.mean_discrepancy is not None else "N/A")
col3.metric("Median Discrepancy", f"{result.insolation.median_discrepancy:.2f}%" if result.insolation.median_discrepancy is not None else "N/A")

st.write(
    "The mean discrepancy is influenced by extreme outliers. "
    "Differences may result from measurement uncertainties, "
    "inconsistent source parameters, or assumptions in the model."
)

with st.expander("Largest Insolation Discrepancies"):

    largest_differences = energy_df.sort_values(
        "percent_difference",
        ascending=False
    ).head(5)

    discrepancy_table = largest_differences[
        ["pl_name", "pl_insol", "calculated_insol", "percent_difference"]
    ].rename(columns={
        "pl_name": "Exoplanet",
        "pl_insol": "NASA Insolation",
        "calculated_insol": "Calculated Insolation",
        "percent_difference": "Relative Discrepancy (%)"
    })

    st.dataframe(
        discrepancy_table,
        hide_index=True,
        width="stretch"
    )

st.divider()


# Explain the screening criteria and calculations
st.header("Methodology")

with st.expander("Data Cleaning and Filtering"):
    st.markdown("""
The dataset was processed using Pandas to remove incomplete
records and identify potential candidates.

**Selection criteria:**

- Valid planetary radius and insolation measurements.
- Planetary radius of 1.8 Earth radii or less.
- Stellar insolation between 0.35 and 1.5 Earth flux.

These thresholds are simplified screening criteria rather
than definitive indicators of habitability.
    """)

with st.expander("Earth Similarity Score"):
    st.latex(r"S = |R_p - 1| + |I_p - 1|")

    st.markdown("""
- **S:** Similarity deviation score.
- **R:** Planetary radius relative to Earth.
- **I:** Stellar insolation relative to Earth.

Candidates are ranked by their combined deviation from
Earth's radius and insolation. Lower scores indicate
greater similarity across these two measurements.
    """)

with st.expander("Insolation Calculations"):
    st.latex(r"I = \frac{10^{L}}{a^2}")

    st.markdown("""
- **I:** Estimated insolation in Earth flux.
- **L:** Base-10 logarithm of stellar luminosity relative to the Sun.
- **a:** Orbital semi-major axis in astronomical units.

NumPy was used to calculate insolation across the dataset
and compare the results against NASA's recorded values.
    """)

    st.latex(
        r"D = \frac{|I_{calc} - I_{NASA}|}{I_{NASA}} \times 100"
    )

    st.write(
        "The relative discrepancy measures the percentage "
        "deviation from NASA's recorded insolation."
    )

with st.expander("Limitations"):
    st.markdown("""
This project is an exploratory analysis, not a validated
planetary habitability model.

Factors not considered include:

- Atmospheric composition
- Surface temperature and pressure
- Presence of liquid water
- Stellar radiation
- Orbital eccentricity
- Planetary mass and composition

NASA composite records may contain measurements from
different publications. This may contribute to the
observed insolation discrepancies.

Recorded NASA insolation values are retained for
candidate selection and ranking.
    """)

with st.expander("Data Source and Tools"):
    st.markdown("""
**Dataset:** [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/)

**Tools:** Python, Pandas, NumPy, Matplotlib,
Plotly, Streamlit and CSS.
    """)

st.divider()

# Page footer
st.html("""
<div class="footer">
    <p>Exoplanet Explorer · V1.0</p>
    <p>Developed by Abdirahman Ahmed</p>
    <p>Data provided by the NASA Exoplanet Archive</p>
</div>
""")