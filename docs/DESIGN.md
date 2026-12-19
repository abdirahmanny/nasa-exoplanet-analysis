# Atlas visual direction

Atlas V2 will keep the original V1 palette. The two user-supplied screenshots are inspiration for a new original UI, not assets to publish or templates to copy exactly.

## Required palette

| Token | Hex |
| --- | --- |
| Primary background | #0B0F19 |
| Secondary background | #151B2B |
| Primary accent | #54699E |
| Primary text | #C3CEEB |
| Muted text | #8493B5 |
| Grid / borders | #263249 |

No replacement bright-blue or purple theme. Keep analytical plots legible with labels, symbols and contrast rather than relying on color alone.

## Reference 1: cinematic planet introduction (image(7).webp)

The reference has a broad planetary horizon, a large dark planet silhouetted against a luminous atmosphere, quiet black space above the horizon, fine diagonal orbital paths and sparse navigation. Translate those ideas into an original Atlas environment using new imagery. Keep the approved cool palette; do not reuse ExoCosmos branding, page copy, or its exact composition.

- Minimal Atlas wordmark and navigation: Home, Explorer, Analysis, Methodology.
- Central question: **Which planets beyond Earth could potentially support life?**
- Concise explanation of the dataset and analysis, and clear Explore / View Analysis links.
- A large original planet/horizon composition with subtle parallax, drifting stars and infrequent distant comets; preserve the readable dark negative space.
- Below the hero: real snapshot counts, featured candidates with illustrative artwork, and a compact pipeline explanation.

## Reference 2: observatory workspace (image(8).webp)

The reference frames a large circular sky viewport between a dense selected-target panel and a narrow right-hand analytical column. Its technical labels, fine gridlines, restrained glow and precise selection markers create an instrument-console feel. Use that hierarchy for Atlas, not the telescope's actual controls or branding.

- Left: selected exoplanet identity, host star and measured physical properties; show units, unavailable values and provenance.
- Center: large interactive sky viewport with real coordinates **only when available**. Toggle between spatial, feature scatter and PCA/cluster views. Show axes and legends relevant to each view.
- Right: candidate ranking, selected-target comparison and compact evaluation/distribution charts.
- Lower control area: filters, model selection and adjustable similarity weights. Never simulate live observing, playback, clocks or telemetry that Atlas does not perform.
- Analytical tabs: Overview / Clustering / Similarity / Statistics / Data Pipeline.
- Explorer: all planetary records, query/search, structured filters, sortable catalog and linked profiles.
- Methodology: data source, model and metric definitions, scope and limitations; document that a similarity score is not a probability of habitability.

Dark ink panels, restrained borders, readable typography, monospaced numeric values and sparse atmospheric decoration should feel like an observatory. Decorative stars and comets have a separate non-interactive layer, visually distinct from measured sky positions and chart points.

## Interaction and accessibility

- Slow, non-distracting environmental motion; no constant intrusive loops on charts.
- Reduced-motion support, keyboard-operable controls, non-color cluster encodings.
- Desktop three-panel observatory; responsive stacked panels/tabs at narrower widths.
- Use original imagery or appropriately licensed sources and label artist impressions. No copied reference imagery in the public repo.
- Use React/Next.js, Tailwind, Motion and selective Plotly/Three.js rendering. Keep expensive WebGL offscreen or lazy-loaded, and provide a usable non-WebGL view.

Exact layout, typography and artwork will be reviewed before Stages 7–9.

## Stage 8 delivered

Original wide illustrative artwork at `frontend/public/atlas-horizon.webp` (1774 × 887, ~65 KiB), generated with the built-in image generation tool. Prompt: cinematic original exoplanet observatory hero; deep ink blue space, a dark blue-grey planet at right with icy muted atmospheric crescent, a barren curved rocky horizon at bottom, realistic astronomical film texture, dark left-side text space, no text/logos/overlays, original Atlas palette. It is labeled as an artist illustration, not an observed world. Motion uses CSS scene drift, orbital lines, drifting decorative stars and occasional comet with reduced-motion override. No video, paid service, or external font requests.

Desktop (1440×900) and mobile (390×844) static production screenshots inspected; full-data load and mobile navigation passed using local headless Chromium. Typecheck and production build passed.

## Stage 9 delivered

The observatory has a three-column layout with planet search/profile, a canvas viewport and ranked candidate list. The chart supports a north-pole azimuthal projection of archive RA/Dec, log radius/flux, and PCA with cluster shapes/colors. Candidate filtering, hover/point selection, searchable keyboard-accessible target selection and weight controls operate entirely on the complete bundled dataset. Decorative stars/orbits/comet remain outside the measured plot. Analysis sections expose model trials, cluster medians, weighted contributions/partial bounds, stability, V1 comparison, discovery distribution, missingness and ingestion history. Explorer exposes all 6,488 rows with pagination, filters, sorting, CSV export and profile links. The methods page explains limitations.

Desktop and 390px mobile layouts were inspected. Browser tests exercised chart toggles, ranked/profile selection, slider/reset, ranking CSV download, analysis tabs, search and direct explorer-to-observatory navigation; no page errors or horizontal overflow were observed. The Canvas implementation was selected instead of a WebGL/Plotly dependency for small bundle size and low request cost; tables/search provide alternate access to data. No imagery is represented as an actual planet photograph.
