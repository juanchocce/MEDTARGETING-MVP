"""Vista 2: Torre de Control Asistencial & Red Bidireccional de Corredores Médicos (MVP Demo).

100% Datos Simulados Enteros (sin PII ni fuentes reales):
  - 6 filtros dinámicos (A -> Z) + 6 KPIs estructurales enteros
  - Mapa WebGL 60 FPS (MapLibre GL JS v3.6.2 + Deck.gl v8.9.35 MapboxOverlay) con controles
    nativos NavigationControl y FullscreenControl ('top-right'), arcos Slerp 3D en carriles
    separados (Ida #0F4C81 vs Vuelta #00A896) y leyenda limpia debajo del lienzo
  - Panel lateral de corredores activos (dot-matrix + alertas)
  - Explorador estructural (Segmento Target, Productividad Distrital, Evolución Mensual)
  - Tablas dimensionales con Índice HHI + Top 15 Sedes + Explorador de Programación (botones demo CSV)
"""

from __future__ import annotations

import html
import json
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from app.ui_theme import (
    PALETTE,
    PLOTLY_CONFIG,
    _flat_html,
    apply_clinical_plotly_layout,
    render_centered_table,
    render_chart_header,
    render_demo_export_button,
    render_guide_note,
    render_hero_banner,
    render_kpi_card,
    render_table_legend,
)

MVP_BADGE = "Entorno Demostrativo MVP · Datos 100% simulados con fines de exhibición comercial"


def _fmt_int(val: float | int) -> str:
    return f"{int(round(val)):,}"


def _latlon_to_unit_vec(lat_deg: float, lon_deg: float) -> np.ndarray:
    lat_r = np.radians(lat_deg)
    lon_r = np.radians(lon_deg)
    cos_lat = np.cos(lat_r)
    return np.array([cos_lat * np.cos(lon_r), cos_lat * np.sin(lon_r), np.sin(lat_r)], dtype=np.float64)


def _slerp_geodesic_arc_3d(
    lat_a: float,
    lon_a: float,
    lat_b: float,
    lon_b: float,
    max_altitude_m: float,
    n_pts: int = 28,
) -> list[list[float]]:
    """Compute curved 3D geodesic arc [lon, lat, altitude_m] via spherical Slerp + parabolic elevation."""
    u_a = _latlon_to_unit_vec(lat_a, lon_a)
    u_b = _latlon_to_unit_vec(lat_b, lon_b)
    dot = float(np.clip(np.dot(u_a, u_b), -1.0, 1.0))
    omega = float(np.arccos(dot))
    ts = np.linspace(0.0, 1.0, n_pts)

    coords_3d: list[list[float]] = []
    if omega < 1e-6:
        for t in ts:
            lat = lat_a + t * (lat_b - lat_a)
            lon = lon_a + t * (lon_b - lon_a)
            alt = float(4.0 * t * (1.0 - t) * max_altitude_m)
            coords_3d.append([round(float(lon), 5), round(float(lat), 5), round(alt, 1)])
        return coords_3d

    sin_omega = float(np.sin(omega))
    for t in ts:
        w_a = float(np.sin((1.0 - t) * omega) / sin_omega)
        w_b = float(np.sin(t * omega) / sin_omega)
        v = w_a * u_a + w_b * u_b
        v_norm = float(np.linalg.norm(v))
        if v_norm > 0:
            v = v / v_norm
        lat = float(np.degrees(np.arcsin(np.clip(v[2], -1.0, 1.0))))
        lon = float(np.degrees(np.arctan2(v[1], v[0])))
        alt = float(4.0 * t * (1.0 - t) * max_altitude_m)
        coords_3d.append([round(lon, 5), round(lat, 5), round(alt, 1)])
    return coords_3d


def _compute_group_hhi_int(doc_hours_df: pd.DataFrame, group_col: str) -> pd.Series:
    """Compute integer Herfindahl-Hirschman Index (0-10,000) of doctor hours per group."""
    if doc_hours_df.empty:
        return pd.Series(dtype="int64")
    per_doc = doc_hours_df.groupby([group_col, "hcp_id"], as_index=False)["horas"].sum()
    tot = per_doc.groupby(group_col)["horas"].transform("sum").clip(lower=1)
    per_doc["sq"] = (100.0 * per_doc["horas"] / tot) ** 2
    return per_doc.groupby(group_col)["sq"].sum().clip(1, 10000).round(0).astype("int64")


def _render_corridor_side_panel(top_corr: pd.DataFrame) -> None:
    st.markdown(
        _flat_html(
            "<div style='font-size:0.90rem; font-weight:800; color:#0F172A; "
            "margin-bottom:8px;'>Corredores Activos (Ida ↔ Vuelta)</div>"
        ),
        unsafe_allow_html=True,
    )
    if top_corr.empty:
        st.info("Sin corredores bidireccionales para los filtros seleccionados.")
        return

    max_flow = max(int(top_corr["total"].max()), 1)
    cards_html = []
    for r in top_corr.head(6).itertuples(index=False):
        n_dots = max(1, min(10, int(round(10.0 * r.total / max_flow))))
        ida_share = r.ida / max(r.total, 1)
        n_ida_dots = max(1, min(n_dots, int(round(n_dots * ida_share)))) if r.ida > 0 else 0
        dots = []
        for idx in range(10):
            if idx < n_ida_dots:
                dots.append("<span class='c-dot on-ida'></span>")
            elif idx < n_dots:
                dots.append("<span class='c-dot on-vuelta'></span>")
            else:
                dots.append("<span class='c-dot'></span>")
        alert_cls = " alert" if r.imposibles > 0 else ""
        alert_pill = (
            f"<span class='tech-pill alert' style='font-size:0.65rem; padding:1px 6px;'>⚠ {int(r.imposibles):,} imp.</span>"
            if r.imposibles > 0
            else "<span class='tech-pill real' style='font-size:0.65rem; padding:1px 6px;'>✓ Factible</span>"
        )
        cards_html.append(
            f"<div class='corridor-card{alert_cls}'>"
            f"<div class='corridor-title'><span>{html.escape(str(r.label))}</span>{alert_pill}</div>"
            f"<div class='corridor-dots'>{''.join(dots)}</div>"
            f"<div class='corridor-meta'>"
            f"Ida: <strong>{int(r.ida):,}</strong> · Vuelta: <strong>{int(r.vuelta):,}</strong> · "
            f"Recip.: <strong>{int(r.reciprocidad_pct)}%</strong><br/>"
            f"Viajeros: <strong>{int(r.medicos):,}</strong> HCP · Dist.: <strong>{int(r.dist_km):,} km</strong>"
            f"</div></div>"
        )
    st.markdown(_flat_html("\n".join(cards_html)), unsafe_allow_html=True)


def _build_deckgl_webgl_map_html(corr_view: pd.DataFrame, alcance_lbl: str) -> str:
    """Build self-contained MapLibre GL JS v3.6.2 + Deck.gl v8.9.35 60 FPS WebGL 3D arc map HTML."""
    if corr_view.empty:
        return (
            "<div style='height:520px;display:flex;align-items:center;justify-content:center;"
            "background:#F8FAFC;border:1.5px solid #CBD5E1;border-radius:10px;color:#475569;"
            "font-family:Plus Jakarta Sans,sans-serif;font-weight:600;'>"
            "Sin corredores bidireccionales disponibles para el filtro activo.</div>"
        )

    loop_length = 120.0
    n_pts = 28
    base_ts = np.linspace(0.0, loop_length, n_pts)

    paths_data: list[dict[str, Any]] = []
    trips_data: list[dict[str, Any]] = []
    node_acc: dict[str, dict[str, Any]] = {}

    max_flow = max(float(corr_view["total"].max()), 1.0)
    is_inter = "Inter-Regional" in alcance_lbl

    for idx_r, r in enumerate(corr_view.itertuples(index=False)):
        dist_km = int(r.dist_km)
        if is_inter or dist_km > 80:
            alt_base = float(np.clip(dist_km * 145.0, 12000.0, 95000.0))
        else:
            alt_base = float(np.clip(dist_km * 260.0, 900.0, 14000.0))

        phase_shift = (idx_r * 7.5) % 40.0
        width_px = float(np.clip(2.0 + 4.5 * np.sqrt(float(r.total) / max_flow), 2.0, 7.0))

        arc_ida = _slerp_geodesic_arc_3d(float(r.lat_a), float(r.lon_a), float(r.lat_b), float(r.lon_b), alt_base, n_pts=n_pts)
        arc_vuelta = _slerp_geodesic_arc_3d(float(r.lat_b), float(r.lon_b), float(r.lat_a), float(r.lon_a), alt_base * 1.18, n_pts=n_pts)

        meta = {
            "label": str(r.label),
            "ida": int(r.ida),
            "vuelta": int(r.vuelta),
            "total": int(r.total),
            "reciprocidad": int(r.reciprocidad_pct),
            "medicos": int(r.medicos),
            "dist_km": int(dist_km),
            "imposibles": int(r.imposibles),
        }

        if int(r.ida) > 0:
            paths_data.append({"path": arc_ida, "color": [15, 76, 129, 68], "width": round(width_px * 0.65, 2), "direction": "Ida (A → B)", **meta})
            trips_data.append({"path": arc_ida, "timestamps": [round(float(t + phase_shift), 2) for t in base_ts], "color": [15, 76, 129], "width": round(width_px, 2), "direction": "Ida (A → B)", **meta})

        if int(r.vuelta) > 0:
            paths_data.append({"path": arc_vuelta, "color": [0, 168, 150, 68], "width": round(width_px * 0.65, 2), "direction": "Vuelta (B → A)", **meta})
            trips_data.append({"path": arc_vuelta, "timestamps": [round(float(t + ((phase_shift + 24.0) % 40.0)), 2) for t in base_ts], "color": [0, 168, 150], "width": round(width_px, 2), "direction": "Vuelta (B → A)", **meta})

        for name_n, lat_n, lon_n, is_hub in [
            (str(r.node_a), float(r.lat_a), float(r.lon_a), "LIMA" in str(r.node_a)),
            (str(r.node_b), float(r.lat_b), float(r.lon_b), "LIMA" in str(r.node_b)),
        ]:
            if name_n not in node_acc:
                node_acc[name_n] = {
                    "name": name_n,
                    "position": [round(lon_n, 5), round(lat_n, 5)],
                    "flujos": 0,
                    "medicos": 0,
                    "color": [15, 76, 129, 225] if is_hub else [0, 168, 150, 225],
                }
            node_acc[name_n]["flujos"] += int(r.total)
            node_acc[name_n]["medicos"] += int(r.medicos)

    nodes_data = list(node_acc.values())
    max_nf = max((n["flujos"] for n in nodes_data), default=1)
    lats_all = [n["position"][1] for n in nodes_data]
    lons_all = [n["position"][0] for n in nodes_data]
    span = max(max(lats_all) - min(lats_all), max(lons_all) - min(lons_all), 0.04)

    if span > 6.0:
        zoom, node_radius_base = 4.9, 22000.0
    elif span > 2.5:
        zoom, node_radius_base = 5.8, 14000.0
    elif span > 0.6:
        zoom, node_radius_base = 7.6, 3500.0
    elif span > 0.2:
        zoom, node_radius_base = 9.7, 900.0
    else:
        zoom, node_radius_base = 11.2, 420.0

    for n in nodes_data:
        n["radius"] = round(node_radius_base * (0.45 + 0.85 * float(np.sqrt(n["flujos"] / max_nf))), 1)

    payload_json = json.dumps(
        {
            "paths": paths_data,
            "trips": trips_data,
            "nodes": nodes_data,
            "view": {
                "latitude": round(float(np.mean(lats_all)), 5),
                "longitude": round(float(np.mean(lons_all)), 5),
                "zoom": zoom,
                "pitch": 44,
                "bearing": -8,
            },
            "loopLength": loop_length + 40.0,
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link href="https://unpkg.com/maplibre-gl@3.6.2/dist/maplibre-gl.css" rel="stylesheet" />
<script src="https://unpkg.com/maplibre-gl@3.6.2/dist/maplibre-gl.js"></script>
<script src="https://unpkg.com/deck.gl@8.9.35/dist.min.js"></script>
<style>
html, body {{ margin:0; padding:0; width:100%; height:100%; overflow:hidden; font-family:'Plus Jakarta Sans',sans-serif; background:#F8FAFC; }}
#map-wrap {{ position:relative; width:100%; height:520px; border:1.5px solid #CBD5E1; border-radius:10px; overflow:hidden; }}
#map-canvas {{ width:100%; height:100%; }}
#tooltip {{ position:absolute; z-index:20; pointer-events:none; display:none; background:rgba(255,255,255,0.96); border:1.5px solid #0F4C81; border-radius:8px; padding:8px 11px; font-size:11.5px; color:#0F172A; box-shadow:0 4px 12px rgba(15,23,42,0.14); line-height:1.42; }}
</style>
</head>
<body>
<div id="map-wrap"><div id="map-canvas"></div><div id="tooltip"></div></div>
<script>
const DATA = {payload_json};
const tooltipEl = document.getElementById('tooltip');
function updateTooltip(info) {{
  if (!info || !info.object) {{ tooltipEl.style.display = 'none'; return; }}
  const o = info.object;
  tooltipEl.style.display = 'block';
  tooltipEl.style.left = Math.min(info.x + 14, window.innerWidth - 245) + 'px';
  tooltipEl.style.top = Math.min(info.y + 14, 410) + 'px';
  if (o.label) {{
    const impTxt = o.imposibles > 0 ? `<span style="color:#E11D48;font-weight:700;">⚠ ${{o.imposibles.toLocaleString()}} imp.</span>` : `<span style="color:#00A896;font-weight:700;">✓ Factible</span>`;
    tooltipEl.innerHTML = `<div style="font-weight:800;color:#0F4C81;margin-bottom:3px;">${{o.label}}</div><div>Sentido: <strong>${{o.direction}}</strong></div><div>Ida: <strong>${{o.ida.toLocaleString()}}</strong> · Vuelta: <strong>${{o.vuelta.toLocaleString()}}</strong></div><div>Reciprocidad: <strong>${{o.reciprocidad}}%</strong> · Viajeros: <strong>${{o.medicos.toLocaleString()}}</strong></div><div>Distancia: <strong>${{o.dist_km.toLocaleString()}} km</strong> · ${{impTxt}}</div>`;
  }} else if (o.name) {{
    tooltipEl.innerHTML = `<div style="font-weight:800;color:#0F4C81;margin-bottom:3px;">Plaza: ${{o.name}}</div><div>Flujos totales: <strong>${{o.flujos.toLocaleString()}}</strong></div><div>Viajeros acum.: <strong>${{o.medicos.toLocaleString()}} HCP</strong></div>`;
  }}
}}
const basePathLayer = new deck.PathLayer({{ id:'guide-arcs-3d', data:DATA.paths, getPath:d=>d.path, getColor:d=>d.color, getWidth:d=>d.width, widthUnits:'pixels', widthMinPixels:1.5, capRounded:true, jointRounded:true, pickable:true, onHover:updateTooltip }});
const nodesLayer = new deck.ScatterplotLayer({{ id:'plaza-nodes', data:DATA.nodes, getPosition:d=>d.position, getFillColor:d=>d.color, getLineColor:[255,255,255,235], getRadius:d=>d.radius, radiusMinPixels:5, radiusMaxPixels:20, stroked:true, lineWidthMinPixels:1.5, pickable:true, onHover:updateTooltip }});
function makeTripsLayer(t) {{
  return new deck.TripsLayer({{ id:'bidirectional-trips-3d', data:DATA.trips, getPath:d=>d.path, getTimestamps:d=>d.timestamps, getColor:d=>d.color, getWidth:d=>d.width, widthUnits:'pixels', widthMinPixels:3.2, opacity:0.95, trailLength:32, currentTime:t, capRounded:true, jointRounded:true, pickable:true, onHover:updateTooltip }});
}}
const map = new maplibregl.Map({{ container:'map-canvas', style:'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json', center:[DATA.view.longitude, DATA.view.latitude], zoom:DATA.view.zoom, pitch:DATA.view.pitch, bearing:DATA.view.bearing, antialias:true }});
map.addControl(new maplibregl.NavigationControl(), 'top-right');
map.addControl(new maplibregl.FullscreenControl(), 'top-right');
const deckOverlay = new deck.MapboxOverlay({{ interleaved:false, layers:[basePathLayer, nodesLayer, makeTripsLayer(20)] }});
map.addControl(deckOverlay);
let startTs = null;
function animate(ts) {{
  if (!startTs) startTs = ts;
  const currentTime = (((ts - startTs) / 1000.0) * 26.0) % DATA.loopLength;
  deckOverlay.setProps({{ layers:[basePathLayer, nodesLayer, makeTripsLayer(currentTime)] }});
  requestAnimationFrame(animate);
}}
requestAnimationFrame(animate);
</script>
</body>
</html>"""


def render_view_2_susalud_tower(assets: dict[str, pd.DataFrame]) -> None:
    """Render Vista 2: Torre de Control Asistencial & Red Bidireccional (100% Demo Sintético Entero)."""
    corr_df = assets.get("mart_corredores_bidireccionales_demo", pd.DataFrame())
    fh = assets.get("fact_horarios_demo", pd.DataFrame())
    p = PALETTE

    render_hero_banner(
        "Torre de Control Asistencial & Red Bidireccional de Corredores Médicos",
        (
            "Núcleo diferencial basado en inteligencia de programación asistencial médica en Perú "
            "(horarios exactos día/mes/año y franja horaria por establecimiento georreferenciado), listo para "
            "cruzarse con auditorías de mercado (DDD / PMM), prescripciones (PBS), Sell-In / Sell-Out y CRM en todas las especialidades. "
            "Visualiza corredores Ida y Vuelta, concentración HHI y explorador 2025–2026 sobre datos 100% simulados."
        ),
        pills=[(MVP_BADGE, "sim"), ("Cobertura Asistencial 2025–2026 (24m)", "real")],
    )

    months_sorted = sorted(fh["year_month"].dropna().unique().tolist(), reverse=True)
    deps_sorted = sorted(fh["departamento"].dropna().unique().tolist())

    f1, f2, f3 = st.columns(3)
    with f1:
        sel_mes = st.selectbox(
            "Horizonte / Mes de Programación",
            ["Todos los Meses (2025–2026 · 24m)", "Últimos 12 Meses (2026)", "Año 2025 (12m)"] + months_sorted,
            index=0,
            key="v2t_mes",
        )
    with f2:
        sel_alc = st.selectbox("Alcance de Red Bidireccional", ["Inter-Regional (Lima ↔ Provincias)", "Intra-Departamento", "Todos"], index=0, key="v2t_alc")
    with f3:
        sel_dep = st.selectbox("Departamento (A→Z)", ["Todos"] + deps_sorted, index=0, key="v2t_dep")

    f4, f5, f6 = st.columns(3)
    with f4:
        sel_seg = st.selectbox("Segmento Establecimiento", ["Todos", "Target A High", "Target B Medium", "Target C Low"], index=0, key="v2t_seg")
    with f5:
        sel_tipo = st.selectbox("Tipo Institución", ["Todos", "PUBLICO", "PRIVADO"], index=0, key="v2t_tipo")
    with f6:
        top_n_corr = st.slider("Top Corredores Animados", min_value=8, max_value=30, value=16, step=1, key="v2t_topn")

    ds_f = fh.copy()
    if sel_mes == "Últimos 12 Meses (2026)":
        ds_f = ds_f.loc[ds_f["year_month"].str.startswith("2026")]
    elif sel_mes == "Año 2025 (12m)":
        ds_f = ds_f.loc[ds_f["year_month"].str.startswith("2025")]
    elif sel_mes != "Todos los Meses (2025–2026 · 24m)":
        ds_f = ds_f.loc[ds_f["year_month"] == sel_mes]
    if sel_dep != "Todos":
        ds_f = ds_f.loc[ds_f["departamento"] == sel_dep]
    if sel_seg != "Todos":
        ds_f = ds_f.loc[ds_f["segmento_negocio"] == sel_seg]
    if sel_tipo != "Todos":
        ds_f = ds_f.loc[ds_f["tipo_institucion"] == sel_tipo]

    # 6 Integer Structural KPIs
    n_meds = int(ds_f["hcp_id"].nunique()) if not ds_f.empty else 0
    n_ipress = int(ds_f["codigo_ipress"].nunique()) if not ds_f.empty else 0
    tot_horas = int(ds_f["horas"].sum()) if not ds_f.empty else 0
    sedes_med_pct = int(round(100.0 * float((ds_f.groupby("hcp_id")["codigo_ipress"].nunique() >= 2).mean()))) if n_meds > 0 else 0
    densidad = int(round(n_meds / max(n_ipress, 1)))
    prom_h_med = int(round(tot_horas / max(n_meds, 1)))
    ab_horas = int(ds_f.loc[ds_f["segmento_negocio"].isin(["Target A High", "Target B Medium"]), "horas"].sum()) if not ds_f.empty else 0
    ab_pct = int(round(100.0 * ab_horas / max(tot_horas, 1)))

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        render_kpi_card("Especialistas Activos", _fmt_int(n_meds), "Médicos con turnos activos", "real")
    with k2:
        render_kpi_card("Establecimientos", _fmt_int(n_ipress), "Sedes en monitoreo", "real")
    with k3:
        render_kpi_card("Multilocalización", f"{sedes_med_pct}%", "Especialistas en ≥2 sedes", "")
    with k4:
        render_kpi_card("Densidad Médica", f"{densidad} HCP", "Promedio por sede activa", "")
    with k5:
        render_kpi_card("Prom. Horas / Médico", f"{prom_h_med:,} h", f"Total: {tot_horas:,} h", "proj")
    with k6:
        render_kpi_card("Horas Target A + B", f"{ab_pct}%", "Alta y mediana complejidad", "real")

    # Bidirectional Map (70%) + Side Corridor Cards (30%)
    st.markdown("### Red Geoespacial Bidireccional de Corredores Médicos (Ida y Vuelta)")
    render_guide_note(
        "¿Qué muestra y cómo usarlo? Visualiza los desplazamientos simulados de especialistas que atienden en dos ciudades o distritos distintos. "
        "Usa los botones en la esquina superior derecha para Pantalla Completa (⛶), Zoom (+/-) o rotar la vista."
    )
    cf = corr_df.copy()
    if sel_mes == "Últimos 12 Meses (2026)":
        cf = cf.loc[cf["year_month"].str.startswith("2026")]
    elif sel_mes == "Año 2025 (12m)":
        cf = cf.loc[cf["year_month"].str.startswith("2025")]
    elif sel_mes != "Todos los Meses (2025–2026 · 24m)":
        cf = cf.loc[cf["year_month"] == sel_mes]
    if sel_alc == "Inter-Regional (Lima ↔ Provincias)":
        cf = cf.loc[cf["alcance_corredor"] == "Inter-Regional"]
    elif sel_alc == "Intra-Departamento":
        cf = cf.loc[cf["alcance_corredor"] == "Intra-Departamento"]
    if sel_dep != "Todos":
        cf = cf.loc[(cf["dep_a"] == sel_dep) | (cf["dep_b"] == sel_dep)]
    if sel_seg != "Todos":
        cf = cf.loc[(cf["seg_a"] == sel_seg) | (cf["seg_b"] == sel_seg)]

    if not cf.empty:
        if sel_alc == "Inter-Regional (Lima ↔ Provincias)":
            cf_agg = cf.groupby(["dep_a", "dep_b"], as_index=False).agg(
                ida=("transiciones_ida", "sum"), vuelta=("transiciones_vuelta", "sum"), total=("total_flujos", "sum"),
                medicos=("medicos_viajeros", "max"), imposibles=("flujos_imposibles", "sum"),
                lat_a=("lat_a", "mean"), lon_a=("lon_a", "mean"), lat_b=("lat_b", "mean"), lon_b=("lon_b", "mean"),
                dist_km=("distancia_km", "mean"),
            )
            cf_agg["node_a"] = cf_agg["dep_a"]
            cf_agg["node_b"] = cf_agg["dep_b"]
            cf_agg["label"] = cf_agg["dep_a"] + " ↔ " + cf_agg["dep_b"]
        else:
            cf_agg = cf.groupby(["dep_a", "dist_a", "dep_b", "dist_b"], as_index=False).agg(
                ida=("transiciones_ida", "sum"), vuelta=("transiciones_vuelta", "sum"), total=("total_flujos", "sum"),
                medicos=("medicos_viajeros", "max"), imposibles=("flujos_imposibles", "sum"),
                lat_a=("lat_a", "mean"), lon_a=("lon_a", "mean"), lat_b=("lat_b", "mean"), lon_b=("lon_b", "mean"),
                dist_km=("distancia_km", "mean"),
            )
            cf_agg["node_a"] = cf_agg["dist_a"]
            cf_agg["node_b"] = cf_agg["dist_b"]
            cf_agg["label"] = cf_agg["dist_a"].str.slice(0, 14) + " ↔ " + cf_agg["dist_b"].str.slice(0, 14)

        cf_agg["dist_km"] = cf_agg["dist_km"].round(0).astype("int64")
        cf_agg["reciprocidad_pct"] = (100 * np.minimum(cf_agg["ida"], cf_agg["vuelta"]) // np.maximum(cf_agg["ida"], cf_agg["vuelta"]).clip(lower=1)).astype("int64")
        cf_top = cf_agg.sort_values("total", ascending=False).head(top_n_corr).reset_index(drop=True)
    else:
        cf_top = pd.DataFrame()

    m_col, p_col = st.columns([2.3, 1.0])
    with m_col:
        components.html(_build_deckgl_webgl_map_html(cf_top, sel_alc), height=530, scrolling=False)
    with p_col:
        _render_corridor_side_panel(cf_top)

    render_table_legend([
        ("Pulso Azul Cobalto (#0F4C81)", "Desplazamientos de Ida (A → B) en carril base"),
        ("Pulso Verde Esmeralda (#00A896)", "Desplazamientos de Vuelta (B → A) en carril elevado sin solapamiento"),
        ("Controles Mapa", "Botones en esquina superior derecha para Pantalla Completa (⛶), Zoom (+/-) y Brújula"),
    ])

    # Structural Explorer (3 Plotly charts with full toolbar + integer values)
    st.markdown("### Explorador Estructural: Segmentación, Productividad Distrital y Evolución Mensual")
    v1, v2 = st.columns([1.0, 1.35])
    with v1:
        render_chart_header("% Participación de Horas por Segmento Target (A / B / C)", "Distribución de carga asistencial según categoría de establecimiento")
        seg_agg = ds_f.groupby("segmento_negocio", as_index=False).agg(horas=("horas", "sum"), medicos=("hcp_id", "nunique"))
        if not seg_agg.empty:
            seg_agg["pct"] = (100 * seg_agg["horas"] // max(int(seg_agg["horas"].sum()), 1)).astype("int64")
            seg_order = ["Target A High", "Target B Medium", "Target C Low"]
            seg_agg["ord"] = seg_agg["segmento_negocio"].map({s: i for i, s in enumerate(seg_order)}).fillna(9)
            seg_agg = seg_agg.sort_values("ord", ascending=False)
            seg_colors = {"Target A High": p["primary"], "Target B Medium": p["secondary"], "Target C Low": p["slate"]}
            fig_seg = go.Figure(
                go.Bar(
                    y=seg_agg["segmento_negocio"],
                    x=seg_agg["pct"],
                    orientation="h",
                    marker=dict(color=[seg_colors.get(s, p["slate"]) for s in seg_agg["segmento_negocio"]]),
                    text=[f"{int(pct)}% ({int(h):,} h)" for pct, h in zip(seg_agg["pct"], seg_agg["horas"])],
                    textposition="outside",
                )
            )
            fig_seg.update_xaxes(title_text="% Participación de Horas", range=[0, min(122, int(seg_agg["pct"].max()) + 28)])
            fig_seg.update_yaxes(title_text="")
            apply_clinical_plotly_layout(fig_seg, title=None, height=340, show_legend=False)
            st.plotly_chart(fig_seg, use_container_width=True, config=PLOTLY_CONFIG)

    with v2:
        render_chart_header("Productividad Distrital: Médicos vs Horas (Tamaño = Sedes)", "Relación entre concentración de especialistas y volumen horario por distrito")
        if not ds_f.empty:
            dist_sc = ds_f.groupby(["departamento", "distrito"], as_index=False).agg(medicos=("hcp_id", "nunique"), horas=("horas", "sum"), ipress=("codigo_ipress", "nunique"))
            seg_dom = ds_f.groupby(["departamento", "distrito", "segmento_negocio"], as_index=False)["horas"].sum().sort_values("horas", ascending=False).drop_duplicates(["departamento", "distrito"]).rename(columns={"segmento_negocio": "Segmento"})
            dist_sc = dist_sc.merge(seg_dom[["departamento", "distrito", "Segmento"]], on=["departamento", "distrito"], how="left")
            fig_sc = px.scatter(
                dist_sc,
                x="medicos",
                y="horas",
                size="ipress",
                color="Segmento",
                hover_name="distrito",
                hover_data={"departamento": True, "ipress": True, "horas": ":,"},
                color_discrete_map={"Target A High": p["primary"], "Target B Medium": p["secondary"], "Target C Low": p["slate"]},
                size_max=30,
            )
            fig_sc.update_xaxes(title_text="Especialistas Activos (HCP)")
            fig_sc.update_yaxes(title_text="Horas Programadas")
            apply_clinical_plotly_layout(fig_sc, title=None, height=340, show_legend=True)
            st.plotly_chart(fig_sc, use_container_width=True, config=PLOTLY_CONFIG)

    # Monthly Trend
    tr_m = fh.groupby("year_month", as_index=False).agg(medicos=("hcp_id", "nunique"), horas=("horas", "sum")).sort_values("year_month")
    if not tr_m.empty:
        render_chart_header("Evolución Mensual de Oferta Asistencial: Médicos vs Horas", "Seguimiento mensual de horas programadas y especialistas activos")
        fig_tr = go.Figure()
        fig_tr.add_trace(go.Bar(x=tr_m["year_month"], y=tr_m["horas"], name="Horas Programadas", marker=dict(color="rgba(15, 76, 129, 0.25)", line=dict(color=p["primary"], width=1.2)), yaxis="y"))
        fig_tr.add_trace(go.Scatter(x=tr_m["year_month"], y=tr_m["medicos"], name="Especialistas Activos", mode="lines+markers", line=dict(color=p["secondary"], width=2.8), marker=dict(size=7, color=p["secondary"]), yaxis="y2"))
        fig_tr.update_layout(yaxis=dict(title="Horas Mensuales", showgrid=True, gridcolor=p["grid"]), yaxis2=dict(title="Especialistas (HCP)", overlaying="y", side="right", showgrid=False))
        fig_tr.update_xaxes(title_text="Mes", type="category")
        apply_clinical_plotly_layout(fig_tr, title=None, height=310, show_legend=True)
        st.plotly_chart(fig_tr, use_container_width=True, config=PLOTLY_CONFIG)

    # Dimensional HHI & Top 15 Establishments
    st.markdown("### Tablas Dimensionales de Concentración (Índice HHI) y Top 15 Establecimientos")
    td1, td2 = st.columns([1.15, 1.0])
    with td1:
        dim_choice = st.selectbox(
            "Dimensión Analítica",
            ["Por Departamento", "Por Distrito", "Por Servicio Clínico", "Por Público vs Privado", "Por Segmento y Categoría"],
            index=0,
            key="v2t_dim",
        )
        if not ds_f.empty:
            ds_dim = ds_f.copy()
            if dim_choice == "Por Departamento":
                gcol = "departamento"
            elif dim_choice == "Por Distrito":
                gcol = "distrito"
            elif dim_choice == "Por Servicio Clínico":
                gcol = "servicio_hcp"
            elif dim_choice == "Por Público vs Privado":
                gcol = "tipo_institucion"
            else:
                ds_dim["SegCat"] = ds_dim["segmento_negocio"] + " · " + ds_dim["categoria"]
                gcol = "SegCat"

            dim_tbl = ds_dim.groupby(gcol, as_index=False).agg(ipress=("codigo_ipress", "nunique"), medicos=("hcp_id", "nunique"), horas=("horas", "sum"))
            dim_tbl["hhi"] = dim_tbl[gcol].map(_compute_group_hhi_int(ds_dim, gcol)).fillna(0).astype("int64")
            dim_tbl = dim_tbl.sort_values("horas", ascending=False)
            render_centered_table(
                pd.DataFrame({
                    dim_choice.replace("Por ", ""): dim_tbl[gcol],
                    "Sedes": dim_tbl["ipress"].map(_fmt_int),
                    "% Sedes": (100 * dim_tbl["ipress"] // max(n_ipress, 1)).map(lambda x: f"{int(x)}%"),
                    "Médicos": dim_tbl["medicos"].map(_fmt_int),
                    "Horas": dim_tbl["horas"].map(_fmt_int),
                    "% Horas": (100 * dim_tbl["horas"] // max(tot_horas, 1)).map(lambda x: f"{int(x)}%"),
                    "Índice HHI": dim_tbl["hhi"].map(_fmt_int),
                }),
                max_rows=15,
                truncate_len=24,
            )
            render_demo_export_button(key="v2t_dl_dim")
            render_table_legend([("Índice HHI (0–10,000)", ">2,500 indica Alta Concentración; 1,500–2,500 Moderada; <1,500 Plaza Diversificada")])

    with td2:
        st.markdown("<div style='height:34px;'></div>", unsafe_allow_html=True)
        if not ds_f.empty:
            ip_all = ds_f.groupby(["nombre_establecimiento", "categoria", "tipo_institucion"], as_index=False).agg(medicos=("hcp_id", "nunique"), horas=("horas", "sum")).sort_values("horas", ascending=False)
            render_centered_table(
                pd.DataFrame({
                    "Establecimiento (Top 15)": ip_all["nombre_establecimiento"],
                    "Cat.": ip_all["categoria"],
                    "Tipo": ip_all["tipo_institucion"].map(lambda x: "Púb." if x == "PUBLICO" else "Priv."),
                    "Médicos": ip_all["medicos"].map(_fmt_int),
                    "Horas": ip_all["horas"].map(_fmt_int),
                    "% Horas": (100 * ip_all["horas"] // max(tot_horas, 1)).map(lambda x: f"{int(x)}%"),
                }),
                max_rows=15,
                truncate_len=26,
            )
            render_demo_export_button(key="v2t_dl_ipress")
            render_table_legend([("Top 15 Sedes", "Ordenado de mayor a menor horas programadas; pasa el cursor sobre nombres recortados para ver el texto completo")])

    # Audited Schedule Explorer (Integer values + Demo CSV button)
    st.markdown("### Explorador de Programación Médica (Especialistas, Sedes y Turnos)")
    ex1, ex2, ex3, ex4 = st.columns(4)
    exp_f = ds_f.copy()
    with ex1:
        exp_dep = st.selectbox("Departamento (Explorador)", ["Todos"] + sorted(exp_f["departamento"].dropna().unique().tolist()), key="v2t_exp_dep")
    if exp_dep != "Todos":
        exp_f = exp_f.loc[exp_f["departamento"] == exp_dep]
    with ex2:
        exp_dist = st.selectbox("Distrito (Explorador)", ["Todos"] + sorted(exp_f["distrito"].dropna().unique().tolist()), key="v2t_exp_dist")
    if exp_dist != "Todos":
        exp_f = exp_f.loc[exp_f["distrito"] == exp_dist]
    with ex3:
        exp_seg = st.selectbox("Segmento (Explorador)", ["Todos", "Target A High", "Target B Medium", "Target C Low"], key="v2t_exp_seg")
    if exp_seg != "Todos":
        exp_f = exp_f.loc[exp_f["segmento_negocio"] == exp_seg]
    with ex4:
        exp_tipo = st.selectbox("Tipo (Explorador)", ["Todos", "PUBLICO", "PRIVADO"], key="v2t_exp_tipo")
    if exp_tipo != "Todos":
        exp_f = exp_f.loc[exp_f["tipo_institucion"] == exp_tipo]

    if not exp_f.empty:
        aud_agg = (
            exp_f.groupby(["hcp_id", "departamento", "distrito", "nombre_establecimiento", "segmento_negocio", "tipo_institucion", "servicio_hcp"], as_index=False)
            .agg(turnos=("horas", "size"), horas=("horas", "sum"))
            .sort_values("horas", ascending=False)
        )
        render_centered_table(
            pd.DataFrame({
                "Especialista (ID)": aud_agg["hcp_id"],
                "Departamento": aud_agg["departamento"],
                "Distrito": aud_agg["distrito"],
                "Establecimiento": aud_agg["nombre_establecimiento"],
                "Segmento": aud_agg["segmento_negocio"],
                "Tipo": aud_agg["tipo_institucion"],
                "Servicio": aud_agg["servicio_hcp"],
                "Turnos": aud_agg["turnos"].map(_fmt_int),
                "Horas": aud_agg["horas"].map(_fmt_int),
            }),
            max_rows=20,
            truncate_len=24,
        )
        render_demo_export_button(key="v2t_dl_explorer")
        render_table_legend([("Programación Demo", "Identificadores sintéticos HCP-XXXXX sin datos personales reales")])
