"""Med Targeting — Plataforma de Inteligencia Comercial Farmacéutica & SFE (Edición Comercial MVP).

Versión 9.1.0-mvp — Entorno Demostrativo 100% Simulado (Protección de Propiedad Intelectual):
  - 8 vistas comerciales verticales en estética "Clinical Executive Light" (sin Vista 9).
  - Horizonte de 4 años: Histórico Simulado 2024–2026 (36m) + Proyección Comercial 2027 (12m)
    y programación asistencial + CRM 2025–2026 (24m).
  - CERO datos reales, CERO nombres/CMP reales, CERO binarios ML y CERO descargas CSV activas.
  - 100% métricas enteras (int64, sin decimales) en KPIs, gráficos y tablas; orden A → Z en filtros
    textuales y Mayor → Menor en métricas numéricas; toolbar completo en todos los gráficos y mapas.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.susalud_tower_view import render_view_2_susalud_tower
from app.ui_theme import (
    PALETTE,
    PLOTLY_CONFIG,
    PLOTLY_MAP_CONFIG,
    _flat_html,
    apply_clinical_plotly_layout,
    inject_clinical_theme_css,
    render_centered_table,
    render_chart_header,
    render_demo_export_button,
    render_glossary_grid,
    render_guide_note,
    render_hero_banner,
    render_insight_callout,
    render_kpi_card,
    render_step_grid,
    render_table_legend,
)
from src.models.route_optimizer import (
    build_optimal_brick_zone_map,
    build_weekly_rep_schedule,
    get_available_months_and_weeks,
)

ASSET_CACHE_VERSION = "v9.1.0-mvp"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
MVP_BANNER_TEXT = "Entorno Demostrativo MVP · Datos 100% simulados con fines de exhibición comercial"

NAV_SECTIONS = [
    "1. Resumen Ejecutivo & Benchmarking Comercial",
    "2. Torre de Control Asistencial & Red Bidireccional",
    "3. Radar Territorial, Mapa Dual & Fuga de Receta",
    "4. Planificador Semanal de Rutas Pareto 80/20",
    "5. Targeting Médico 360°, Matriz Partner/Grow & Público→Privado",
    "6. Inteligencia Horaria IPRESS, Movilidad & Auditoría GPS",
    "7. CRM Pitcher: Cobertura, Parrilla CLM & Simulador ROI Muestras PF",
    "8. Diseñador Editable de Territorios & Impacto Financiero ROI",
]

ROLE_VIEWS: dict[str, list[str]] = {
    "Todos los Módulos (360° Completo)": NAV_SECTIONS,
    "Gerente Regional (ROI & Territorio)": [NAV_SECTIONS[0], NAV_SECTIONS[1], NAV_SECTIONS[2], NAV_SECTIONS[4], NAV_SECTIONS[7]],
    "Supervisor SFE (Auditoría & Cobertura)": [NAV_SECTIONS[0], NAV_SECTIONS[1], NAV_SECTIONS[3], NAV_SECTIONS[5], NAV_SECTIONS[6], NAV_SECTIONS[7]],
    "Visitador Médico (Ruta & Agenda Hoy)": [NAV_SECTIONS[1], NAV_SECTIONS[3], NAV_SECTIONS[4], NAV_SECTIONS[5], NAV_SECTIONS[6]],
}

DIA_LABEL = {1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves", 5: "Viernes", 6: "Sábado"}
DIA_NAME_TO_NUM = {v: k for k, v in DIA_LABEL.items()}
ZONAS_LIST = ["Zona 1", "Zona 2", "Zona 3", "Zona 4", "Zona Norte", "Zona Sur", "Resto País"]

PHARMA_COLORS = {
    "Partner": PALETTE["primary"],
    "Grow": PALETTE["coral"],
    "Maintain": PALETTE["secondary"],
    "Prospect": PALETTE["slate"],
}


def fmt_int(val: float | int) -> str:
    return f"{int(round(val)):,}"


def fmt_soles_int(val: float | int) -> str:
    return f"S/ {int(round(val)):,}"


@st.cache_data(show_spinner=False)
def load_mvp_assets(cache_version: str) -> dict[str, pd.DataFrame]:
    """Load ultra-light synthetic integer MVP parquets (< 1 MB total)."""
    _ = cache_version
    return {
        "dim_laboratorio_perfil": pd.read_parquet(PROCESSED_DIR / "dim_laboratorio_perfil.parquet"),
        "dim_producto_demo": pd.read_parquet(PROCESSED_DIR / "dim_producto_demo.parquet"),
        "dim_establecimiento_demo": pd.read_parquet(PROCESSED_DIR / "dim_establecimiento_demo.parquet"),
        "fact_ddd_venta_demo": pd.read_parquet(PROCESSED_DIR / "fact_ddd_venta_demo.parquet"),
        "mart_brick_360_demo": pd.read_parquet(PROCESSED_DIR / "mart_brick_360_demo.parquet"),
        "mart_territorios_optimizados_demo": pd.read_parquet(PROCESSED_DIR / "mart_territorios_optimizados_demo.parquet"),
        "mart_medico_targeting_360_demo": pd.read_parquet(PROCESSED_DIR / "mart_medico_targeting_360_demo.parquet"),
        "fact_horarios_demo": pd.read_parquet(PROCESSED_DIR / "fact_horarios_demo.parquet"),
        "fact_visitas_crm_demo": pd.read_parquet(PROCESSED_DIR / "fact_visitas_crm_demo.parquet"),
        "mart_corredores_bidireccionales_demo": pd.read_parquet(PROCESSED_DIR / "mart_corredores_bidireccionales_demo.parquet"),
        "mart_movilidad_y_gps_demo": pd.read_parquet(PROCESSED_DIR / "mart_movilidad_y_gps_demo.parquet"),
        "mart_oportunidad_dual_demo": pd.read_parquet(PROCESSED_DIR / "mart_oportunidad_dual_demo.parquet"),
        "mart_yoy_plazas_demo": pd.read_parquet(PROCESSED_DIR / "mart_yoy_plazas_demo.parquet"),
    }


@st.cache_data(show_spinner=False)
def build_schedule_cache(cache_version: str) -> dict[str, Any]:
    """Pre-compute schedule heatmap, bullet chart metrics, and calendar weeks."""
    _ = cache_version
    fh = pd.read_parquet(PROCESSED_DIR / "fact_horarios_demo.parquet")
    crm = pd.read_parquet(PROCESSED_DIR / "fact_visitas_crm_demo.parquet")
    est = pd.read_parquet(PROCESSED_DIR / "dim_establecimiento_demo.parquet")

    # Weekly schedule per doctor
    doc_sched = (
        fh.groupby(["hcp_id", "dia_semana", "hora_inicio_num", "hora_fin_num", "es_publico", "codigo_ipress", "nombre_establecimiento", "servicio_hcp"], as_index=False)
        .agg(frecuencia_turnos=("horas", "size"), horas_totales=("horas", "sum"))
    )

    # Heatmap base (Day x Hour)
    slot_rows = []
    uniq = fh[["hcp_id", "codigo_ipress", "nombre_establecimiento", "departamento", "dia_semana", "hora_inicio_num", "hora_fin_num", "es_publico"]].drop_duplicates()
    for hr in range(7, 21):
        hit = uniq.loc[(uniq["hora_inicio_num"] <= hr) & (uniq["hora_fin_num"] > hr)]
        if hit.empty:
            continue
        agg_h = hit.groupby(["codigo_ipress", "nombre_establecimiento", "departamento", "dia_semana", "es_publico"], as_index=False)["hcp_id"].nunique()
        agg_h["hora_slot"] = hr
        agg_h = agg_h.rename(columns={"hcp_id": "medicos_activos"})
        slot_rows.append(agg_h)
    heat_base = pd.concat(slot_rows, ignore_index=True)

    # Bullet chart coverage per establishment
    ip_tot = fh.groupby("codigo_ipress", as_index=False).agg(medicos_programados=("hcp_id", "nunique"), horas_totales=("horas", "sum"))
    crm_ok = crm.loc[crm["estado_visita"] == "Realizada"]
    ip_crm = crm_ok.groupby("codigo_ipress", as_index=False).agg(medicos_visitados=("hcp_id", "nunique"))
    bullet = ip_tot.merge(ip_crm, on="codigo_ipress", how="left").merge(est[["codigo_ipress", "nombre_establecimiento", "departamento", "es_publico"]], on="codigo_ipress", how="left")
    bullet["medicos_visitados"] = bullet["medicos_visitados"].fillna(0).astype("int64")
    bullet["medicos_visitados_cap"] = np.minimum(bullet["medicos_visitados"], bullet["medicos_programados"]).astype("int64")
    bullet["cobertura_pct"] = (100 * bullet["medicos_visitados_cap"] // bullet["medicos_programados"].clip(lower=1)).astype("int64")
    bullet = bullet.sort_values("medicos_programados", ascending=False).reset_index(drop=True)

    return {
        "months_weeks": get_available_months_and_weeks(fh),
        "doc_weekly_schedule": doc_sched,
        "heatmap_base": heat_base,
        "ipress_bullet": bullet,
    }


# =============================================================================
# VISTA 1: RESUMEN EJECUTIVO & BENCHMARKING COMERCIAL
# =============================================================================
def render_view_1(assets: dict[str, pd.DataFrame], selected_lab: str) -> None:
    dim_labs = assets["dim_laboratorio_perfil"]
    ddd = assets["fact_ddd_venta_demo"]
    mb = assets["mart_brick_360_demo"]
    mtarg = assets["mart_medico_targeting_360_demo"]
    fh = assets["fact_horarios_demo"]
    crm = assets["fact_visitas_crm_demo"]
    p = PALETTE

    lab_info = dim_labs.loc[dim_labs["laboratorio"] == selected_lab].iloc[0]
    tier_lbl = str(lab_info["tier_precio"])
    bench_lbl = str(lab_info["segmento_benchmark_objetivo"])

    render_hero_banner(
        f"Resumen Ejecutivo & Benchmarking Comercial 360° — Foco: {selected_lab}",
        (
            f"Cockpit comercial en {bench_lbl} construido sobre inteligencia de programación asistencial médica en Perú "
            "(horarios exactos día/mes/año y franja horaria por establecimiento georreferenciado), diseñado para integrarse "
            "con auditorías de mercado (DDD / PMM), prescripciones (PBS), ventas internas (Sell-In / Sell-Out) y reportes CRM "
            "de muestras médicas en una vista 360° escalable a todas las especialidades del país. Este MVP exhibe datos 100% simulados."
        ),
        pills=[(MVP_BANNER_TEXT, "sim"), ("Histórico 2024–2026 · Proyección Comercial 2027", "proj")],
    )

    fc1, fc2, fc3, fc4, fc5 = st.columns(5)
    with fc1:
        sel_horiz = st.selectbox(
            "Horizonte Comercial",
            ["Últimos 12 Meses (2026)", "Histórico 2024–2026 (36m)", "Proyección 2027 (12m)"],
            index=0,
            key="v1_horiz",
        )
    with fc2:
        sel_zona = st.selectbox("Zona Comercial", ["Todas"] + sorted(mb["zona_comercial"].unique().tolist()), index=0, key="v1_zona")
    with fc3:
        sel_dep = st.selectbox("Departamento (A→Z)", ["Todos"] + sorted(mb["departamento"].unique().tolist()), index=0, key="v1_dep")
    with fc4:
        sel_seg = st.selectbox("Segmento Sede", ["Todos", "Target A High", "Target B Medium", "Target C Low"], index=0, key="v1_seg")
    with fc5:
        sel_tipo = st.selectbox("Tipo Institución", ["Todos", "PUBLICO", "PRIVADO"], index=0, key="v1_tipo")

    # Apply filters
    ddd_f = ddd.copy()
    if sel_horiz == "Últimos 12 Meses (2026)":
        ddd_f = ddd_f.loc[ddd_f["is_ltm"] == 1]
    elif sel_horiz == "Histórico 2024–2026 (36m)":
        ddd_f = ddd_f.loc[ddd_f["is_projected"] == 0]
    else:
        ddd_f = ddd_f.loc[ddd_f["is_projected"] == 1]

    mb_f = mb.copy()
    fh_f = fh.copy()
    mt_f = mtarg.copy()
    crm_f = crm.copy()

    if sel_zona != "Todas":
        ddd_f = ddd_f.loc[ddd_f["zona_comercial"] == sel_zona]
        mb_f = mb_f.loc[mb_f["zona_comercial"] == sel_zona]
        fh_f = fh_f.loc[fh_f["zona_comercial"] == sel_zona]
        mt_f = mt_f.loc[mt_f["zona_comercial"] == sel_zona]
        crm_f = crm_f.loc[crm_f["zona_comercial"] == sel_zona]
    if sel_dep != "Todos":
        ddd_f = ddd_f.loc[ddd_f["departamento"] == sel_dep]
        mb_f = mb_f.loc[mb_f["departamento"] == sel_dep]
        fh_f = fh_f.loc[fh_f["departamento"] == sel_dep]
        mt_f = mt_f.loc[mt_f["departamento"] == sel_dep]
    if sel_seg != "Todos":
        fh_f = fh_f.loc[fh_f["segmento_negocio"] == sel_seg]
    if sel_tipo != "Todos":
        fh_f = fh_f.loc[fh_f["tipo_institucion"] == sel_tipo]

    mkt_val = int(ddd_f["valores"].sum())
    lab_val = int(ddd_f.loc[ddd_f["laboratorio"] == selected_lab, "valores"].sum())
    lab_share = int(round(100.0 * lab_val / max(mkt_val, 1)))
    pf_val = int(ddd_f.loc[(ddd_f["laboratorio"] == selected_lab) & (ddd_f["wp_pf"] == "Preservative-Free (PF)"), "valores"].sum())
    pf_pct = int(round(100.0 * pf_val / max(lab_val, 1)))

    partner_n = int((mt_f["segmento_pharma_matriz"] == "Partner").sum())
    grow_n = int((mt_f["segmento_pharma_matriz"] == "Grow").sum())
    pareto_n = int((mt_f["es_pareto_80"] == 1).sum())
    rx_gen = int(mb_f["rx_generadas"].sum())
    rx_exp = int(mb_f.loc[mb_f["balance_neto_rx"] < 0, "balance_neto_rx"].abs().sum())
    fuga_global = int(round(100.0 * rx_exp / max(rx_gen, 1)))

    crm_ok = crm_f.loc[crm_f["estado_visita"] == "Realizada"]
    f2f_ok = crm_ok.loc[crm_ok["tipo_contacto"] == "Presencial F2F"]
    valid_pct = int(round(100.0 * float((f2f_ok["auditoria_campo_estado"] == "Válida en Horario Asistencial").mean()))) if len(f2f_ok) else 0
    alert_n = int(f2f_ok["auditoria_campo_estado"].str.startswith("Alerta:").sum())

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(f"Mercado en Filtro · {selected_lab}", fmt_soles_int(mkt_val), f"{selected_lab}: {fmt_soles_int(lab_val)} ({lab_share}% share)", "real")
    with k2:
        render_kpi_card(f"Mix Innovación PF · {selected_lab}", f"{pf_pct}% PF", f"Segmento: {tier_lbl} · Precio medio S/ {int(lab_info['precio_promedio']):,}", "proj")
    with k3:
        render_kpi_card("Matriz Pharma: Partner · Grow", f"{fmt_int(partner_n)} Partner · {fmt_int(grow_n)} Grow", f"Oferta activa: {fmt_int(fh_f['hcp_id'].nunique())} HCP · {fmt_int(fh_f['codigo_ipress'].nunique())} sedes", "")

    k4, k5, k6 = st.columns(3)
    with k4:
        render_kpi_card("Fuga de Receta entre Bricks", f"{fuga_global}%", f"{fmt_int(rx_exp)} de {fmt_int(rx_gen)} recetas dispensadas fuera de origen", "sim")
    with k5:
        render_kpi_card("Actividad CRM Registrada", fmt_int(len(crm_ok)), f"{fmt_int(crm_f['cantidad_muestras'].sum())} muestras · {fmt_int(pareto_n)} médicos Pareto 80%", "sim")
    with k6:
        render_kpi_card("Validez de Campo vs Horarios", f"{valid_pct}%", f"{fmt_int(alert_n)} alertas presenciales (otra sede o fuera de turno)", "alert")

    roi_low = max(50_000, int(round(lab_val * 0.05 / 1000.0)) * 1000)
    roi_high = max(100_000, int(round(lab_val * 0.09 / 1000.0)) * 1000)
    render_insight_callout(
        f"Potencial Comercial / ROI SFE Estimado para {selected_lab}: {fmt_soles_int(roi_low)} a {fmt_soles_int(roi_high)} anuales",
        f"Enfocando las visitas semanales sobre los {fmt_int(grow_n)} especialistas Grow con pitch Preservative-Free (PF) y reequilibrando la sobrecarga territorial de Zona 2 (152% → 102%), se captura crecimiento incremental de cuota sin incrementar dotación.",
        kind="roi",
    )

    # 4 Executive Benchmarking Charts
    st.markdown(f"### Benchmarking Competitivo — `{selected_lab}` ({tier_lbl})")
    r1c1, r1c2 = st.columns(2)
    with r1c1:
        render_chart_header(f"1. Benchmarking Competitivo: {selected_lab} vs Top 6 Competidores", f"Ventas en Soles y participación de mercado destacando competidores en {tier_lbl}")
        tier_map = dim_labs.set_index("laboratorio")["tier_precio"].to_dict()
        ls = ddd_f.groupby("laboratorio", as_index=False)["valores"].sum().sort_values("valores", ascending=False)
        ls["share_pct"] = (100 * ls["valores"] // max(int(ls["valores"].sum()), 1)).astype("int64")
        ls["tier"] = ls["laboratorio"].map(tier_map)
        top_r = ls.loc[ls["laboratorio"] != selected_lab].head(6)
        sel_r = ls.loc[ls["laboratorio"] == selected_lab]
        bplot = pd.concat([sel_r, top_r], ignore_index=True).drop_duplicates("laboratorio").sort_values("valores", ascending=True)
        if not bplot.empty:
            cols = [p["primary"] if lb == selected_lab else (p["secondary"] if tr == tier_lbl else p["slate"]) for lb, tr in zip(bplot["laboratorio"], bplot["tier"])]
            fig1 = go.Figure(go.Bar(y=bplot["laboratorio"], x=bplot["valores"], orientation="h", marker=dict(color=cols), text=[f"{fmt_soles_int(v)} ({int(s)}%)" for v, s in zip(bplot["valores"], bplot["share_pct"])], textposition="outside"))
            fig1.update_xaxes(title_text="Ventas (S/)", range=[0, int(bplot["valores"].max() * 1.38) + 1])
            fig1.update_yaxes(title_text="")
            apply_clinical_plotly_layout(fig1, title=None, height=340, show_legend=False)
            st.plotly_chart(fig1, use_container_width=True, config=PLOTLY_CONFIG)
            render_guide_note(f"Azul = {selected_lab} | Verde = Competidores directos en {tier_lbl} | Gris = Otros competidores.")

    with r1c2:
        render_chart_header(f"2. Top 5 Productos de {selected_lab} (Ventas, Unidades y Mix PF/WP)", "Participación interna por presentación distinguiendo fórmulas Preservative-Free (PF)")
        lp = ddd_f.loc[ddd_f["laboratorio"] == selected_lab].groupby(["presentacion", "wp_pf"], as_index=False).agg(valores=("valores", "sum"), unidades=("unidades", "sum")).sort_values("valores", ascending=False).head(5)
        if not lp.empty:
            tot_lp = max(int(ddd_f.loc[ddd_f["laboratorio"] == selected_lab, "valores"].sum()), 1)
            lp["pct"] = (100 * lp["valores"] // tot_lp).astype("int64")
            lp = lp.sort_values("valores", ascending=True)
            cmap_pf = {"Preservative-Free (PF)": p["secondary"], "With Preservative (WP)": p["primary"]}
            fig2 = go.Figure(go.Bar(y=lp["presentacion"], x=lp["valores"], orientation="h", marker=dict(color=[cmap_pf.get(w, p["slate"]) for w in lp["wp_pf"]]), text=[f"{fmt_soles_int(v)} ({int(pc)}% · {int(u):,} u)" for v, pc, u in zip(lp["valores"], lp["pct"], lp["unidades"])], textposition="outside"))
            fig2.update_xaxes(title_text="Ventas (S/)", range=[0, int(lp["valores"].max() * 1.48) + 1])
            fig2.update_yaxes(title_text="")
            apply_clinical_plotly_layout(fig2, title=None, height=340, show_legend=False)
            st.plotly_chart(fig2, use_container_width=True, config=PLOTLY_CONFIG)
            render_guide_note("Verde = Preservative-Free (PF) | Azul = Con Preservante (WP).")

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        render_chart_header(
            f"3. Evolución Mensual {selected_lab} vs Competencia · Proyección Comercial 2027 (12m)",
            "Histórico Simulado 2024–2026 (36m) + Proyección Comercial 2027 (Escenario Base Simulado)",
        )
        m_src = ddd.copy()
        if sel_zona != "Todas":
            m_src = m_src.loc[m_src["zona_comercial"] == sel_zona]
        if sel_dep != "Todos":
            m_src = m_src.loc[m_src["departamento"] == sel_dep]
        m_src["v_lab"] = np.where(m_src["laboratorio"] == selected_lab, m_src["valores"], 0)
        m_agg = m_src.groupby(["year_month", "is_projected"], as_index=False).agg(mkt=("valores", "sum"), lab_v=("v_lab", "sum")).sort_values("year_month")
        m_agg["comp"] = (m_agg["mkt"] - m_agg["lab_v"]).clip(lower=0)
        mh = m_agg.loc[m_agg["is_projected"] == 0]
        mp = m_agg.loc[m_agg["is_projected"] == 1]
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(x=mh["year_month"], y=mh["lab_v"], mode="lines+markers", name=f"{selected_lab} Histórico 2024–2026", line=dict(color=p["primary"], width=2.5), marker=dict(size=4)))
        fig3.add_trace(go.Scatter(x=mh["year_month"], y=mh["comp"], mode="lines", name="Competencia 2024–2026", line=dict(color=p["slate"], width=2)))
        fig3.add_trace(go.Scatter(x=mp["year_month"], y=mp["lab_v"], mode="lines+markers", name=f"{selected_lab} Proyección 2027", line=dict(color=p["indigo"], width=2.5, dash="dash"), marker=dict(size=4)))
        fig3.add_trace(go.Scatter(x=mp["year_month"], y=mp["comp"], mode="lines", name="Competencia Proyección 2027", line=dict(color=p["amber"], width=2, dash="dot")))
        fig3.update_yaxes(title_text="Ventas Mensuales (S/)")
        fig3.update_xaxes(title_text="Mes")
        apply_clinical_plotly_layout(fig3, title=None, height=340, show_legend=True)
        st.plotly_chart(fig3, use_container_width=True, config=PLOTLY_CONFIG)

    with r2c2:
        render_chart_header(f"4. Mix por Mercado Terapéutico y Adopción PF: {selected_lab} vs Mercado", "Comparativa estructural en porcentaje de ventas por segmento terapéutico")
        pm_c = ddd_f.copy()
        pm_c["cat"] = np.where(pm_c["mercado"] == "Ojo Seco", np.where(pm_c["wp_pf"] == "Preservative-Free (PF)", "Ojo Seco · PF", "Ojo Seco · WP"), pm_c["mercado"])
        mm = pm_c.groupby("cat", as_index=False)["valores"].sum().rename(columns={"valores": "mkt_v"})
        lm = pm_c.loc[pm_c["laboratorio"] == selected_lab].groupby("cat", as_index=False)["valores"].sum().rename(columns={"valores": "lab_v"})
        mx = mm.merge(lm, on="cat", how="left").fillna({"lab_v": 0})
        mx["mkt_pct"] = (100 * mx["mkt_v"] // max(int(mx["mkt_v"].sum()), 1)).astype("int64")
        mx["lab_pct"] = (100 * mx["lab_v"] // max(int(mx["lab_v"].sum()), 1)).astype("int64")
        mx = mx.sort_values("mkt_pct", ascending=False)
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(x=mx["cat"], y=mx["lab_pct"], name=f"{selected_lab} (%)", marker_color=p["primary"], text=[f"{int(x)}%" for x in mx["lab_pct"]], textposition="outside"))
        fig4.add_trace(go.Bar(x=mx["cat"], y=mx["mkt_pct"], name="Mercado Total (%)", marker_color=p["secondary"], text=[f"{int(x)}%" for x in mx["mkt_pct"]], textposition="outside"))
        fig4.update_layout(barmode="group")
        fig4.update_yaxes(title_text="% del Portafolio", range=[0, min(115, int(max(mx["mkt_pct"].max(), mx["lab_pct"].max())) + 22)])
        fig4.update_xaxes(title_text="")
        apply_clinical_plotly_layout(fig4, title=None, height=340, show_legend=True)
        st.plotly_chart(fig4, use_container_width=True, config=PLOTLY_CONFIG)

    # Consolidated Territorial Table (sorted descending by 2027 Demand)
    st.markdown(f"### Panorama Consolidado por Territorio Comercial — Foco `{selected_lab}`")
    z_lab = ddd.loc[ddd["is_projected"] == 1].assign(lab_v=lambda d: np.where(d["laboratorio"] == selected_lab, d["valores"], 0)).groupby("zona_comercial", as_index=False).agg(mkt27=("valores", "sum"), lab27=("lab_v", "sum"))
    z_doc = mtarg.groupby("zona_comercial", as_index=False).agg(
        medicos=("hcp_id", "nunique"),
        pareto=("es_pareto_80", "sum"),
        partner=("segmento_pharma_matriz", lambda s: int((s == "Partner").sum())),
        grow=("segmento_pharma_matriz", lambda s: int((s == "Grow").sum())),
    )
    z_tbl = mb_f.groupby(["zona_comercial", "representante"], as_index=False).agg(
        bricks=("id_brick", "nunique"),
        v_ltm=("ventas_ltm", "sum"),
        sat=("saturacion_zona_pct", "first"),
    ).merge(z_lab, on="zona_comercial", how="left").merge(z_doc, on="zona_comercial", how="left").fillna(0)
    z_tbl["share_27"] = (100 * z_tbl["lab27"] // z_tbl["mkt27"].clip(lower=1)).astype("int64")
    z_tbl = z_tbl.sort_values("mkt27", ascending=False)

    render_centered_table(
        pd.DataFrame({
            "Zona Comercial": z_tbl["zona_comercial"],
            "Representante": z_tbl["representante"],
            "Bricks": z_tbl["bricks"].map(fmt_int),
            "Mercado 2026 (LTM)": z_tbl["v_ltm"].map(fmt_soles_int),
            "Proyección 2027": z_tbl["mkt27"].map(fmt_soles_int),
            f"Share {selected_lab}": z_tbl["share_27"].map(lambda x: f"{int(x)}%"),
            "Médicos (Pareto 80%)": [f"{int(m)} ({int(p8)})" for m, p8 in zip(z_tbl["medicos"], z_tbl["pareto"])],
            "Partner / Grow": [f"{int(a)} / {int(b)}" for a, b in zip(z_tbl["partner"], z_tbl["grow"])],
            "Saturación": z_tbl["sat"].map(lambda x: f"{int(x)}%"),
        }),
        max_rows=10,
    )
    render_demo_export_button(key="v1_dl_terr")
    render_table_legend([("Saturación", "Porcentaje de capacidad mensual estándar (160 visitas/mes); optimizable en Vista 8")])

    st.markdown("### Arquitectura Comercial en 4 Pilares")
    render_step_grid([
        ("Paso 1 · Oferta Asistencial", "Horarios Día/Mes/Año & Sedes Perú", "Inteligencia de programación médica por establecimiento georreferenciado, concentración HHI y corredores Ida y Vuelta WebGL.", "real"),
        ("Paso 2 · Prescripción & Fuga", "Integración PBS & Balance Neto", "Segmentación comercial Partner/Grow y cruce de polos hospitalarios exportadores frente a retail importadores.", "sim"),
        ("Paso 3 · Demanda & Proyección", "DDD / PMM & Proyección 2027", "Benchmarking por Tier de Precio (Premium vs Low Price), adopción Preservative-Free (PF) y Proyección Comercial 2027 (12m).", "proj"),
        ("Paso 4 · Rutas, CRM & ROI S/", "Sell-In/Out, Muestras & Territorios", "Ruteo semanal L–V con pitch PF hasta Dic 2026, simulador ROI de muestras CRM y rediseño territorial en vivo.", ""),
    ])


# =============================================================================
# VISTA 3: RADAR TERRITORIAL, MAPA DUAL & FUGA DE RECETA
# =============================================================================
def render_view_3_radar(assets: dict[str, pd.DataFrame], selected_lab: str) -> None:
    mb = assets["mart_brick_360_demo"].copy()
    est = assets["dim_establecimiento_demo"]
    ddd = assets["fact_ddd_venta_demo"]
    p = PALETTE

    # Compute dynamic lab share per Brick for 2027
    p27 = ddd.loc[ddd["is_projected"] == 1].assign(lab_v=lambda d: np.where(d["laboratorio"] == selected_lab, d["valores"], 0))
    b_sh = p27.groupby("id_brick", as_index=False).agg(mkt27=("valores", "sum"), lab27=("lab_v", "sum"))
    b_sh["lab_share_pct"] = (100 * b_sh["lab27"] // b_sh["mkt27"].clip(lower=1)).astype("int64")
    mb = mb.merge(b_sh[["id_brick", "lab_share_pct"]], on="id_brick", how="left").fillna({"lab_share_pct": 0})
    mb["lab_share_pct"] = mb["lab_share_pct"].astype("int64")

    render_hero_banner(
        f"Radar Territorial, Mapa Dual (Bricks + Sedes) & Fuga de Receta — {selected_lab}",
        "Explora los 56 Bricks y 68 sedes en cartografía interactiva, analiza el Histórico Simulado 2024–2026 junto a la Proyección Comercial 2027 (12m) y audita los polos exportadores vs importadores de receta.",
        pills=[(MVP_BANNER_TEXT, "sim"), ("Histórico 2024–2026 · Proyección 2027", "proj")],
    )

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        sel_horiz_v3 = st.selectbox(
            "Horizonte Serie",
            ["Histórico 2024–2026 + Proyección 2027 (48m)", "Últimos 12 Meses (2026)", "Proyección 2027 (12m)"],
            index=0,
            key="v3_horiz",
        )
    with f2:
        sel_zona = st.selectbox("Zona Comercial", ["Todas"] + sorted(mb["zona_comercial"].unique().tolist()), key="v3_zona")
    with f3:
        sel_dep = st.selectbox("Departamento (A→Z)", ["Todos"] + sorted(mb["departamento"].unique().tolist()), key="v3_dep")
    with f4:
        sel_cuad = st.selectbox("Cuadrante Estratégico", ["Todos"] + sorted(mb["cuadrante_estrategico"].unique().tolist()), key="v3_cuad")

    df_f = mb.copy()
    est_f = est.copy()
    if sel_zona != "Todas":
        df_f = df_f.loc[df_f["zona_comercial"] == sel_zona]
        est_f = est_f.loc[est_f["zona_comercial"] == sel_zona]
    if sel_dep != "Todos":
        df_f = df_f.loc[df_f["departamento"] == sel_dep]
        est_f = est_f.loc[est_f["departamento"] == sel_dep]
    if sel_cuad != "Todos":
        df_f = df_f.loc[df_f["cuadrante_estrategico"] == sel_cuad]
        est_f = est_f.loc[est_f["id_brick"].isin(set(df_f["id_brick"]))]

    share_opt = f"Participación {selected_lab} (%)"
    mc1, mc2 = st.columns([2.2, 1.0])
    with mc1:
        color_mode = st.radio("Colorear Bricks por:", ["Cuadrante Estratégico", share_opt, "Fuga Neta de Receta (%)", "Prioridad Territorial"], horizontal=True, key="v3_map_color")
    with mc2:
        show_est = st.checkbox("Superponer Sedes Asistenciales (68)", value=True, key="v3_show_est")

    map_df = df_f.copy()
    map_df["tam"] = np.clip(np.sqrt(np.maximum(map_df["ventas_2027"], 50000)) / 35.0, 8.0, 26.0)
    center_lat = float(map_df["latitud"].mean()) if len(map_df) else -10.5
    center_lon = float(map_df["longitud"].mean()) if len(map_df) else -75.5
    zoom_lvl = 4.9 if sel_dep == "Todos" else 7.6

    render_chart_header(f"Mapa Dual Geoespacial (Perú) · {color_mode}", "Burbujas proporcionales a Proyección Comercial 2027 (S/) + ubicación de establecimientos")
    if color_mode == "Cuadrante Estratégico":
        fig_map = px.scatter_map(
            map_df, lat="latitud", lon="longitud", color="cuadrante_estrategico", size="tam", size_max=24,
            hover_name="nombre_brick",
            hover_data={"id_brick": True, "zona_comercial": True, "ventas_2027": ":,", "lab_share_pct": True, "medicos_activos": True, "fuga_pct": True, "tam": False, "latitud": False, "longitud": False},
            color_discrete_map={
                "1. Alta Demanda + Alta Oferta (Defensa / Key Accounts)": p["primary"],
                "2. Alta Demanda + Baja Oferta Capturada (Oportunidad Expansión)": p["amber"],
                "3. Baja Demanda + Alta Oferta Médica (Potencial Oculto)": p["secondary"],
                "4. Baja Demanda + Baja Oferta (Cobertura Selectiva)": p["slate"],
            },
            map_style=p["map_style"], zoom=zoom_lvl, center=dict(lat=center_lat, lon=center_lon),
        )
    else:
        cfg = {
            share_opt: ("lab_share_pct", "Blues", f"Share {selected_lab} (%)"),
            "Fuga Neta de Receta (%)": ("fuga_pct", "RdBu", "Balance Receta (%)"),
            "Prioridad Territorial": ("prioridad_score", "Teal", "Prioridad (0–100)"),
        }
        col_c, scale_c, lbl_c = cfg[color_mode]
        fig_map = px.scatter_map(
            map_df, lat="latitud", lon="longitud", color=col_c, color_continuous_scale=scale_c, size="tam", size_max=24,
            hover_name="nombre_brick",
            hover_data={"id_brick": True, "zona_comercial": True, "ventas_2027": ":,", "medicos_activos": True, "tam": False, "latitud": False, "longitud": False},
            labels={col_c: lbl_c}, map_style=p["map_style"], zoom=zoom_lvl, center=dict(lat=center_lat, lon=center_lon),
        )
    if show_est and not est_f.empty:
        fig_map.add_trace(go.Scattermap(lat=est_f["latitud"], lon=est_f["longitud"], mode="markers", marker=dict(size=6, color=p["coral"], opacity=0.75), text=est_f["nombre_establecimiento"], hovertemplate="<b>Sede:</b> %{text}<extra></extra>", name=f"Sedes ({len(est_f)})"))
    apply_clinical_plotly_layout(fig_map, title=None, height=460, show_legend=True)
    st.plotly_chart(fig_map, use_container_width=True, config=PLOTLY_MAP_CONFIG)

    # 2024-2026 Historical + 2027 Commercial Projection + PF Trend (Zero ML jargon)
    st.markdown("### Histórico Simulado 2024–2026, Proyección Comercial 2027 (12m) & Adopción PF")
    ts_src = ddd.copy()
    if sel_horiz_v3 == "Últimos 12 Meses (2026)":
        ts_src = ts_src.loc[ts_src["is_ltm"] == 1]
    elif sel_horiz_v3 == "Proyección 2027 (12m)":
        ts_src = ts_src.loc[ts_src["is_projected"] == 1]
    if sel_zona != "Todas":
        ts_src = ts_src.loc[ts_src["zona_comercial"] == sel_zona]
    if sel_dep != "Todos":
        ts_src = ts_src.loc[ts_src["departamento"] == sel_dep]
    ts_src["lab_v"] = np.where(ts_src["laboratorio"] == selected_lab, ts_src["valores"], 0)
    ts_src["pf_v"] = np.where(ts_src["wp_pf"] == "Preservative-Free (PF)", ts_src["valores"], 0)
    ts_agg = ts_src.groupby(["year_month", "is_projected"], as_index=False).agg(mkt=("valores", "sum"), lab=("lab_v", "sum"), pf=("pf_v", "sum")).sort_values("year_month")
    ts_agg["pf_pct"] = (100 * ts_agg["pf"] // ts_agg["mkt"].clip(lower=1)).astype("int64")
    th = ts_agg.loc[ts_agg["is_projected"] == 0]
    tp = ts_agg.loc[ts_agg["is_projected"] == 1]

    c1, c2 = st.columns([1.45, 1.0])
    with c1:
        render_chart_header(f"Ventas Mensuales de Mercado Total y {selected_lab} (S/)", "Histórico Simulado 2024–2026 y Proyección Comercial 2027 (Escenario Base Simulado)")
        fig_ts = go.Figure()
        if not th.empty:
            fig_ts.add_trace(go.Scatter(x=th["year_month"], y=th["mkt"], mode="lines+markers", name="Mercado 2024–2026", line=dict(color=p["secondary"], width=2.5), marker=dict(size=4)))
            fig_ts.add_trace(go.Scatter(x=th["year_month"], y=th["lab"], mode="lines", name=f"{selected_lab} 2024–2026", line=dict(color=p["primary"], width=2.3)))
        if not tp.empty:
            fig_ts.add_trace(go.Scatter(x=tp["year_month"], y=tp["mkt"], mode="lines+markers", name="Mercado Proyección 2027", line=dict(color=p["indigo"], width=2.5, dash="dash"), marker=dict(size=4)))
            fig_ts.add_trace(go.Scatter(x=tp["year_month"], y=tp["lab"], mode="lines", name=f"{selected_lab} Proyección 2027", line=dict(color=p["amber"], width=2.2, dash="dashdot")))
        fig_ts.update_yaxes(title_text="Ventas Mensuales (S/)")
        fig_ts.update_xaxes(title_text="Mes")
        apply_clinical_plotly_layout(fig_ts, title=None, height=350, show_legend=True)
        st.plotly_chart(fig_ts, use_container_width=True, config=PLOTLY_CONFIG)

    with c2:
        render_chart_header("Adopción Preservative-Free (PF % sobre Ventas)", "Crecimiento sostenido 2024–2026 y escenario proyectado 2027")
        fig_pf = go.Figure()
        if not th.empty:
            fig_pf.add_trace(go.Scatter(x=th["year_month"], y=th["pf_pct"], mode="lines", name="PF % 2024–2026", line=dict(color=p["secondary"], width=2.5)))
        if not tp.empty:
            fig_pf.add_trace(go.Scatter(x=tp["year_month"], y=tp["pf_pct"], mode="lines", name="PF % Proyección 2027", line=dict(color=p["indigo"], width=2.5, dash="dash")))
        fig_pf.update_yaxes(title_text="Participación PF (%)")
        fig_pf.update_xaxes(title_text="Mes")
        apply_clinical_plotly_layout(fig_pf, title=None, height=350, show_legend=True)
        st.plotly_chart(fig_pf, use_container_width=True, config=PLOTLY_CONFIG)

    # Exporters vs Importers
    st.markdown("### Polos Exportadores Clínicos vs Importadores Retail de Receta")
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown("**Top Polos Exportadores (Hospitales / Clínicas)**")
        ex_df = df_f.sort_values("balance_neto_rx", ascending=True).head(8)
        render_centered_table(pd.DataFrame({"Brick": ex_df["nombre_brick"], "Zona": ex_df["zona_comercial"], "Rx Generadas": ex_df["rx_generadas"].map(fmt_int), "Rx Dispensadas": ex_df["rx_dispensadas"].map(fmt_int), "Balance": ex_df["balance_neto_rx"].map(fmt_int), "Fuga": ex_df["fuga_pct"].map(lambda x: f"{int(x)}%")}), max_rows=8)
    with tc2:
        st.markdown("**Top Polos Importadores (Retail Farmacéutico)**")
        im_df = df_f.sort_values("balance_neto_rx", ascending=False).head(8)
        render_centered_table(pd.DataFrame({"Brick": im_df["nombre_brick"], "Zona": im_df["zona_comercial"], "Rx Generadas": im_df["rx_generadas"].map(fmt_int), "Rx Dispensadas": im_df["rx_dispensadas"].map(fmt_int), "Balance": im_df["balance_neto_rx"].map(lambda x: f"+{fmt_int(x)}" if x > 0 else fmt_int(x)), "Captación": im_df["fuga_pct"].map(lambda x: f"+{int(x)}%" if x > 0 else f"{int(x)}%")}), max_rows=8)

    # Full Brick Table
    st.markdown(f"### Tabla Detallada de Demanda, Share `{selected_lab}` y Fuga Neta por Brick")
    br_s = df_f.sort_values("ventas_2027", ascending=False)
    render_centered_table(
        pd.DataFrame({
            "Código": br_s["id_brick"],
            "Brick": br_s["nombre_brick"],
            "Departamento": br_s["departamento"],
            "Zona": br_s["zona_comercial"],
            "Ventas 2026 (LTM)": br_s["ventas_ltm"].map(fmt_soles_int),
            "Proyección 2027": br_s["ventas_2027"].map(fmt_soles_int),
            f"Share {selected_lab}": br_s["lab_share_pct"].map(lambda x: f"{int(x)}%"),
            "Médicos": br_s["medicos_activos"].map(fmt_int),
            "Fuga %": br_s["fuga_pct"].map(lambda x: f"{int(x):+}%"),
            "Prioridad": br_s["prioridad_score"].map(fmt_int),
        }),
        max_rows=20,
        truncate_len=24,
    )
    render_demo_export_button(key="v3_dl_bricks")


# =============================================================================
# VISTA 4: PLANIFICADOR SEMANAL DE RUTAS PARETO 80/20
# =============================================================================
def render_view_4_route_planner(assets: dict[str, pd.DataFrame], sched_cache: dict[str, Any], selected_lab: str) -> None:
    mtarg = assets["mart_medico_targeting_360_demo"]
    est = assets["dim_establecimiento_demo"]
    fh = assets["fact_horarios_demo"]
    months_weeks = sched_cache["months_weeks"]
    custom_map: dict[str, str] | None = st.session_state.get("custom_territory_map")

    pills = [(MVP_BANNER_TEXT, "sim")]
    if custom_map:
        pills.append(("[TERRITORIOS PERSONALIZADOS ACTIVOS DESDE VISTA 8]", "alert"))

    render_hero_banner(
        f"Planificador Semanal Óptimo de Rutas (Pareto 80/20 · Pitch PF {selected_lab})",
        "Genera agendas semanales deterministas de Lunes a Viernes (con Sábado opcional) respetando tiempos de espera, traslados urbanos reales y recomendación Preservative-Free (PF).",
        pills=pills,
    )

    render_insight_callout(
        "Metodología Algorítmica Determinista (Cero Aleatoriedad)",
        f"Prioriza especialistas por Score SFE + Partner/Grow + Pareto 80/20 (cero repetición semanal), asigna 40 min en hospital vs 25 min en clínica privada más traslado geodésico (22/32 km/h + 10 min) y adapta el Producto Ancla Posición 1 hacia Preservative-Free (PF) de {selected_lab}.",
        kind="roi",
    )

    avail_months = sorted(months_weeks.keys(), reverse=True)
    r1, r2, r3, r4, r5 = st.columns([1.0, 1.0, 1.5, 1.1, 1.0])
    with r1:
        sel_zona = st.selectbox("Zona Comercial", ZONAS_LIST, index=1, key="v3r_zona")
    with r2:
        sel_mes = st.selectbox("Mes Activo", avail_months, index=0, key="v3r_mes")
    weeks_list = months_weeks.get(sel_mes, [])
    week_labels = [w["label"] for w in weeks_list]
    with r3:
        sel_week_lbl = st.selectbox("Semana del Mes", week_labels, index=0, key="v3r_sem")
    week_num = week_labels.index(sel_week_lbl) + 1 if sel_week_lbl in week_labels else 1
    with r4:
        solo_pareto = st.checkbox("Enfoque Pareto 80/20", value=True, key="v3r_pareto")
    with r5:
        max_v_dia = st.slider("Máx. visitas / día", min_value=4, max_value=8, value=6, step=1, key="v3r_maxdia")

    dias_sel = st.multiselect(
        "Días Laborables de Visita",
        ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"],
        default=["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"],
        key="v3r_dias_lab",
    )
    if not dias_sel:
        dias_sel = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    dias_nums = [DIA_NAME_TO_NUM[d] for d in dias_sel if d in DIA_NAME_TO_NUM]

    sched_df, summary = build_weekly_rep_schedule(
        fh, mtarg, est, rep_zona=sel_zona, year_month=sel_mes, week_num=week_num,
        solo_pareto_80=solo_pareto, max_visitas_dia=max_v_dia,
        custom_brick_zone_map=custom_map, dias_laborables=dias_nums, lab_seleccionado=selected_lab,
    )
    if sched_df.empty:
        st.warning("Sin turnos disponibles para la combinación seleccionada.")
        return

    conv_pf = int((sched_df["motivo_pitch"] == "Conversión WP → Innovación PF").sum())
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Visitas Programadas", fmt_int(summary["total_visitas"]), f"{summary['week_label']} · {summary['visitas_privado_pct']}% privado", "real")
    with k2:
        render_kpi_card("Cobertura Partner / Grow", f"{summary['visitas_partner_grow_pct']}%", f"{summary['visitas_partner']} Partner · {summary['visitas_grow']} Grow · {conv_pf} conversión PF", "")
    with k3:
        render_kpi_card("Campo vs Traslado", f"{summary['tiempo_campo_min']}m / {summary['tiempo_traslado_min']}m", f"Eficiencia: {summary['eficiencia_campo_pct']}% · {summary['distancia_total_km']} km", "proj")
    with k4:
        render_kpi_card("Potencial Cubierto", fmt_soles_int(summary["potencial_cubierto_soles"]), "Potencial anual de especialistas en ruta", "sim")

    days_order = [d for d in ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"] if d in dias_sel]
    render_chart_header(f"Agenda Semanal Optimizada · {sel_zona} · {summary['week_label']}", f"Días activos: {', '.join(days_order)} · Cero solapamientos")
    fig_g = go.Figure()
    for seg_name in ["Partner", "Grow", "Maintain", "Prospect"]:
        sub_s = sched_df.loc[sched_df["segmento_pharma"] == seg_name]
        if sub_s.empty:
            continue
        fig_g.add_trace(go.Bar(
            y=sub_s["dia"], x=(sub_s["end_min"] - sub_s["start_min"]) / 60.0, base=sub_s["start_min"] / 60.0,
            orientation="h", name=f"Matriz {seg_name}",
            marker=dict(color=PHARMA_COLORS[seg_name], line=dict(color="#FFFFFF", width=1.2)),
            customdata=np.stack([sub_s["medico_display"], sub_s["establecimiento"], sub_s["ventana_visita"], sub_s["producto_pos1"], sub_s["motivo_pitch"]], axis=-1),
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[2]})<br>Sede: %{customdata[1]}<br>Pos 1: %{customdata[3]} · %{customdata[4]}<extra></extra>",
        ))
    fig_g.update_layout(barmode="overlay")
    fig_g.update_yaxes(categoryorder="array", categoryarray=days_order[::-1], title_text="Día")
    fig_g.update_xaxes(range=[7.5, 19.8], dtick=1, ticksuffix=":00", title_text="Franja Horaria (07:30 – 19:30)")
    apply_clinical_plotly_layout(fig_g, title=None, height=360, show_legend=True)
    st.plotly_chart(fig_g, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown("### Hoja de Ruta Semanal Detallada (Lista para Tablet / CRM)")
    render_centered_table(
        pd.DataFrame({
            "Día": sched_df["dia"],
            "Fecha": sched_df["fecha"],
            "Ventana": sched_df["ventana_visita"],
            "Espera + Speech": sched_df["speech_espera"],
            "Traslado": sched_df["traslado_fmt"],
            "Especialista": sched_df["medico_display"],
            "Matriz": sched_df["segmento_pharma"],
            "Establecimiento": sched_df["establecimiento"],
            "Canal": sched_df["canal"],
            "Parrilla Pos 1": sched_df["producto_pos1"],
            "Motivo Pitch (Estrategia PF)": sched_df["motivo_pitch"],
            "Score": sched_df["sfe_score"].map(fmt_int),
        }),
        max_rows=40,
        truncate_len=24,
    )
    render_demo_export_button(key="v3r_download_csv")


# =============================================================================
# VISTA 5: TARGETING MÉDICO 360°, MATRIZ PARTNER/GROW & PÚBLICO→PRIVADO
# =============================================================================
def render_view_5_targeting(assets: dict[str, pd.DataFrame], sched_cache: dict[str, Any]) -> None:
    mtarg = assets["mart_medico_targeting_360_demo"]
    crm = assets["fact_visitas_crm_demo"]
    opp_pp = assets["mart_oportunidad_dual_demo"]
    doc_sched = sched_cache["doc_weekly_schedule"]
    p = PALETTE

    render_hero_banner(
        "Targeting Médico 360°, Matriz Partner/Grow & Conversión Público → Privado",
        "Segmentación Big Pharma (Partner / Grow / Maintain / Prospect), Timeline semanal Público vs Privado de cada especialista (orden A→Z) y Radar de doble sede.",
        pills=[(MVP_BANNER_TEXT, "sim")],
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        sel_pharma = st.selectbox("Matriz Pharma", ["Todos", "Partner", "Grow", "Maintain", "Prospect"], key="v4t_pharma")
    with c2:
        sel_dec = st.selectbox("Decil Prescriptor", ["Todos", "Top VIP (D7–D10)", "Medios (D4–D6)", "Cola Baja (D1–D3)"], key="v4t_dec")
    with c3:
        sel_pred = st.selectbox("Predictibilidad", ["Todas"] + sorted(mtarg["segmento_predictibilidad"].unique().tolist()), key="v4t_pred")
    with c4:
        sel_zona = st.selectbox("Zona Comercial", ["Todas"] + sorted(mtarg["zona_comercial"].unique().tolist()), key="v4t_zona")

    df_m = mtarg.copy()
    if sel_pharma != "Todos":
        df_m = df_m.loc[df_m["segmento_pharma_matriz"] == sel_pharma]
    if sel_dec == "Top VIP (D7–D10)":
        df_m = df_m.loc[df_m["decile_total"] >= 7]
    elif sel_dec == "Medios (D4–D6)":
        df_m = df_m.loc[df_m["decile_total"].between(4, 6)]
    elif sel_dec == "Cola Baja (D1–D3)":
        df_m = df_m.loc[df_m["decile_total"].between(1, 3)]
    if sel_pred != "Todas":
        df_m = df_m.loc[df_m["segmento_predictibilidad"] == sel_pred]
    if sel_zona != "Todas":
        df_m = df_m.loc[df_m["zona_comercial"] == sel_zona]

    render_chart_header("Quadrant Scatter Plot SFE (Matriz Partner / Grow / Maintain / Prospect)", f"Mostrando {len(df_m):,} especialistas según potencial prescriptivo vs visitas CRM")
    fig_q = px.scatter(
        df_m, x="valor_prescrito", y="visitas_crm_real", size="sfe_score", color="segmento_pharma_matriz",
        color_discrete_map=PHARMA_COLORS, hover_name="hcp_id",
        hover_data={"decile_total": True, "sfe_score": True, "share_lab_pct": True, "valor_prescrito": ":,", "best_visit_day": True},
        labels={"valor_prescrito": "Potencial Prescriptivo Anual (S/)", "visitas_crm_real": "Visitas CRM / Mes", "segmento_pharma_matriz": "Matriz"},
    )
    apply_clinical_plotly_layout(fig_q, title=None, height=390, show_legend=True)
    st.plotly_chart(fig_q, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown("### Ficha Ejecutiva 360° y Timeline Semanal (Público vs Privado)")
    if not df_m.empty:
        opts = sorted(df_m["hcp_id"].unique().tolist())
        sel_hcp = st.selectbox(f"Seleccionar Especialista ({len(opts):,} activos · Orden A→Z)", opts, index=0, key="v4t_doc_pick")
        doc = df_m.loc[df_m["hcp_id"] == sel_hcp].iloc[0]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Matriz · Decil", f"{doc['segmento_pharma_matriz']} · D{int(doc['decile_total'])}", f"Score SFE: {int(doc['sfe_score'])} · Pareto 80%: {'Sí' if int(doc['es_pareto_80'])==1 else 'No'}", "")
        with k2:
            render_kpi_card("Ventana Óptima · Pos 1", str(doc["best_visit_day"]), f"{doc['best_visit_hour_block']} · {doc['producto_pos1']}", "real")
        with k3:
            render_kpi_card("Perfil Institucional", str(doc["perfil_institucional"]), f"Público: {int(doc['horas_publico']):,} h · Privado: {int(doc['horas_privado']):,} h", "real")
        with k4:
            render_kpi_card("Visitas CRM · ROI", f"{int(doc['visitas_crm_real'])} / {int(doc['visitas_crm_obj'])} mes", f"ROI CRM: {int(doc['roi_crm'])} · Share: {int(doc['share_lab_pct'])}%", "sim")

        render_chart_header(f"Timeline Semanal de Disponibilidad y Visitas CRM · {sel_hcp}", "Agenda semanal simulada contrastada con visitas CRM")
        st.markdown(
            _flat_html(
                "<div class='ce-pill-row' style='margin:0 0 8px 0;'>"
                "<span class='tech-pill'>▬ Barra Azul = Turno Público</span>"
                "<span class='tech-pill real'>▬ Barra Teal = Turno Privado</span>"
                "<span class='tech-pill sim'>◆ Rombo Ámbar = Visita CRM Válida</span>"
                "<span class='tech-pill alert'>✕ Cruz Coral = Alerta Campo</span>"
                "<span class='tech-pill proj'>★ Franja = Ventana Óptima</span>"
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        s_doc = doc_sched.loc[doc_sched["hcp_id"] == sel_hcp].copy()
        crm_doc = crm.loc[(crm["hcp_id"] == sel_hcp) & (crm["estado_visita"] == "Realizada")].copy()
        days_order = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]
        fig_tl = go.Figure()
        if str(doc["best_visit_day"]) in days_order:
            idx_d = days_order[::-1].index(str(doc["best_visit_day"]))
            fig_tl.add_hrect(y0=idx_d - 0.44, y1=idx_d + 0.44, fillcolor="rgba(99, 102, 241, 0.10)", line_width=0, layer="below")
        if not s_doc.empty:
            s_doc["dia_lbl"] = s_doc["dia_semana"].map(DIA_LABEL)
            s_doc["dur"] = (s_doc["hora_fin_num"] - s_doc["hora_inicio_num"]).clip(1, 10)
            for is_pub, nm, hx in [(1, "Turno Público", p["primary"]), (0, "Turno Privado", p["secondary"])]:
                sub_s = s_doc.loc[s_doc["es_publico"] == is_pub]
                if not sub_s.empty:
                    fig_tl.add_trace(go.Bar(y=sub_s["dia_lbl"], x=sub_s["dur"], base=sub_s["hora_inicio_num"], orientation="h", name=nm, marker=dict(color=hx, opacity=0.82), customdata=np.stack([sub_s["nombre_establecimiento"], sub_s["servicio_hcp"]], axis=-1), hovertemplate="<b>%{y}</b> (%{base}:00 · %{x}h)<br>Sede: %{customdata[0]}<br>Servicio: %{customdata[1]}<extra></extra>"))
        if not crm_doc.empty:
            crm_doc["dia_lbl"] = crm_doc["fecha_visita"].dt.dayofweek.add(1).map(DIA_LABEL)
            crm_doc["hr"] = crm_doc["hora_inicio"].str.slice(0, 2).astype(int)
            ok_c = crm_doc.loc[~crm_doc["auditoria_campo_estado"].str.startswith("Alerta:")]
            al_c = crm_doc.loc[crm_doc["auditoria_campo_estado"].str.startswith("Alerta:")]
            if not ok_c.empty:
                fig_tl.add_trace(go.Scatter(x=ok_c["hr"], y=ok_c["dia_lbl"], mode="markers", name="Visita CRM Válida", marker=dict(symbol="diamond", size=10, color=p["amber"])))
            if not al_c.empty:
                fig_tl.add_trace(go.Scatter(x=al_c["hr"], y=al_c["dia_lbl"], mode="markers", name="Alerta CRM", marker=dict(symbol="x", size=11, color=p["coral"])))
        fig_tl.update_layout(barmode="overlay")
        fig_tl.update_yaxes(categoryorder="array", categoryarray=days_order[::-1], title_text="Día")
        fig_tl.update_xaxes(range=[7, 21], dtick=2, ticksuffix=":00", title_text="Franja Horaria")
        apply_clinical_plotly_layout(fig_tl, title=None, height=340, show_legend=True)
        st.plotly_chart(fig_tl, use_container_width=True, config=PLOTLY_CONFIG)
        render_demo_export_button(key="v5_dl_targ")

    # Public -> Private Conversion Radar
    st.markdown("### Radar de Conversión Público → Privado (36 Especialistas con Doble Sede)")
    opp_f = opp_pp.copy()
    if sel_zona != "Todas":
        opp_f = opp_f.loc[opp_f["zona_comercial"] == sel_zona]
    if sel_pharma != "Todos":
        opp_f = opp_f.loc[opp_f["segmento_pharma_matriz"] == sel_pharma]
    sel_mov = st.selectbox("Filtrar por Tipo de Movilidad Dual", ["Todos"] + sorted(opp_pp["tipo_movilidad_dual"].unique().tolist()), key="v5m_mov_dual")
    if sel_mov != "Todos":
        opp_f = opp_f.loc[opp_f["tipo_movilidad_dual"] == sel_mov]

    render_centered_table(
        pd.DataFrame({
            "Especialista": opp_f["hcp_id"],
            "Matriz": opp_f["segmento_pharma_matriz"],
            "Zona": opp_f["zona_comercial"],
            "Sede Pública": opp_f["ipress_publica"],
            "Horario Público": opp_f["horario_publico"],
            "Clínica Privada": opp_f["ipress_privada"],
            "Horario Privado": opp_f["horario_privado"],
            "Dist. (km)": opp_f["distancia_km"].map(lambda x: f"{int(x)} km"),
            "Ahorro": opp_f["ahorro_min"].map(lambda x: f"-{int(x)} min"),
        }),
        max_rows=15,
        truncate_len=24,
    )
    render_demo_export_button(key="v5_dl_opp_pp")


# =============================================================================
# VISTA 6: INTELIGENCIA HORARIA IPRESS, MOVILIDAD & AUDITORÍA GPS
# =============================================================================
def render_view_6_horaria(assets: dict[str, pd.DataFrame], sched_cache: dict[str, Any]) -> None:
    heat_base = sched_cache["heatmap_base"]
    bullet_df = sched_cache["ipress_bullet"]
    yoy_df = assets["mart_yoy_plazas_demo"]
    mob_gps = assets["mart_movilidad_y_gps_demo"]
    p = PALETTE

    imp_df = mob_gps.loc[mob_gps["record_type"] == "TRASLADO_IMPOSIBLE"].sort_values("distancia_km", ascending=False)
    gps_df = mob_gps.loc[mob_gps["record_type"] == "ANOMALIA_GPS"].sort_values("distancia_km", ascending=False)

    render_hero_banner(
        "Inteligencia Horaria IPRESS, Movilidad Deduplicada & Auditoría GPS",
        "Identifica ventanas pico por sede, cobertura CRM en Top 10 establecimientos, crecimiento asistencial YoY, corredores imposibles únicos y alertas automáticas de geocodificación.",
        pills=[(MVP_BANNER_TEXT, "sim")],
    )

    h1, h2, h3 = st.columns(3)
    with h1:
        sel_dep = st.selectbox("Departamento (A→Z)", ["Todos"] + sorted(heat_base["departamento"].unique().tolist()), key="v5h_dep")
    with h2:
        sel_tipo = st.selectbox("Tipo de Institución", ["Todos", "Sector Público", "Sector Privado"], key="v5h_tipo")
    hb_f = heat_base.copy()
    if sel_dep != "Todos":
        hb_f = hb_f.loc[hb_f["departamento"] == sel_dep]
    if sel_tipo == "Sector Público":
        hb_f = hb_f.loc[hb_f["es_publico"] == 1]
    elif sel_tipo == "Sector Privado":
        hb_f = hb_f.loc[hb_f["es_publico"] == 0]
    with h3:
        ips_az = sorted(hb_f["nombre_establecimiento"].unique().tolist())
        sel_ip = st.selectbox(f"Establecimiento ({len(ips_az)} sedes · A→Z)", ["Todos los Establecimientos"] + ips_az, key="v5h_ipress")
    if sel_ip != "Todos los Establecimientos":
        hb_f = hb_f.loc[hb_f["nombre_establecimiento"] == sel_ip]

    piv = hb_f.groupby(["dia_semana", "hora_slot"], as_index=False)["medicos_activos"].sum().pivot(index="dia_semana", columns="hora_slot", values="medicos_activos").reindex(index=[1, 2, 3, 4, 5, 6], columns=list(range(7, 21))).fillna(0).astype("int64")
    piv.index = [DIA_LABEL[d] for d in piv.index]
    piv.columns = [f"{h:02d}:00" for h in piv.columns]

    render_chart_header("Matriz de Calor Horaria de Disponibilidad Médica (Lunes–Sábado · 07:00–20:00)", "Conteo de especialistas activos por día y franja horaria")
    fig_hm = go.Figure(data=go.Heatmap(z=piv.to_numpy(), x=list(piv.columns), y=list(piv.index), colorscale=[[0.0, "#F8FAFC"], [0.25, "#CCFBF1"], [0.65, "#00A896"], [1.0, "#0F4C81"]], text=piv.to_numpy(), texttemplate="%{text}", textfont=dict(size=10), colorbar=dict(title="HCP", thickness=14)))
    fig_hm.update_yaxes(autorange="reversed", title_text="Día")
    fig_hm.update_xaxes(title_text="Hora")
    apply_clinical_plotly_layout(fig_hm, title=None, height=320, show_legend=False)
    st.plotly_chart(fig_hm, use_container_width=True, config=PLOTLY_CONFIG)

    bc1, bc2 = st.columns(2)
    with bc1:
        render_chart_header("Bullet Charts: Cobertura CRM en Top 10 Sedes", "Médicos activos (gris) vs impactados CRM (azul) frente a meta 85%")
        b_f = bullet_df.copy()
        if sel_dep != "Todos":
            b_f = b_f.loc[b_f["departamento"] == sel_dep]
        if sel_tipo == "Sector Público":
            b_f = b_f.loc[b_f["es_publico"] == 1]
        elif sel_tipo == "Sector Privado":
            b_f = b_f.loc[b_f["es_publico"] == 0]
        b_top = b_f.head(10).iloc[::-1]
        fig_bul = go.Figure()
        if not b_top.empty:
            sn = b_top["nombre_establecimiento"].str.slice(0, 28)
            fig_bul.add_trace(go.Bar(y=sn, x=b_top["medicos_programados"], orientation="h", name="Activos", marker=dict(color="#E2E8F0"), width=0.68))
            fig_bul.add_trace(go.Bar(y=sn, x=b_top["medicos_visitados_cap"], orientation="h", name="Impactados CRM", marker=dict(color=p["primary"]), width=0.38, text=[f"{int(v)}/{int(t)} ({int(pc)}%)" for v, t, pc in zip(b_top["medicos_visitados_cap"], b_top["medicos_programados"], b_top["cobertura_pct"])], textposition="outside"))
            fig_bul.add_trace(go.Scatter(y=sn, x=(b_top["medicos_programados"] * 85 // 100), mode="markers", name="Meta 85%", marker=dict(symbol="line-ns", size=14, color=p["amber"], line=dict(width=3, color=p["amber"]))))
        fig_bul.update_layout(barmode="overlay")
        fig_bul.update_xaxes(title_text="Especialistas (HCP)")
        fig_bul.update_yaxes(title_text="")
        apply_clinical_plotly_layout(fig_bul, title=None, height=375, show_legend=True)
        st.plotly_chart(fig_bul, use_container_width=True, config=PLOTLY_CONFIG)

    with bc2:
        render_chart_header("Top 12 Distritos con Mayor Crecimiento Asistencial Interanual (2025 vs 2026)", "Incremento de horas médicas programadas entre los años calendario completos 2025 y 2026")
        y_f = yoy_df if sel_dep == "Todos" else yoy_df.loc[yoy_df["departamento"] == sel_dep]
        y_top = y_f.head(12).iloc[::-1]
        fig_yoy = go.Figure(go.Bar(y=y_top["distrito"] + " (" + y_top["departamento"].str.slice(0, 4) + ")", x=y_top["delta_horas"], orientation="h", marker=dict(color=p["secondary"]), text=[f"+{int(d):,} h (+{int(pc)}%)" for d, pc in zip(y_top["delta_horas"], y_top["crecimiento_yoy_pct"])], textposition="outside"))
        fig_yoy.update_xaxes(title_text="Incremento de Horas")
        fig_yoy.update_yaxes(title_text="")
        apply_clinical_plotly_layout(fig_yoy, title=None, height=375, show_legend=False)
        st.plotly_chart(fig_yoy, use_container_width=True, config=PLOTLY_CONFIG)

    # Deduplicated Impossible Transfers (18 unique pairs)
    st.markdown("### Tabla Deduplicada de Corredores Imposibles Únicos (18 Pares)")
    render_centered_table(
        pd.DataFrame({
            "Especialista": imp_df["hcp_id"],
            "Sede Origen": imp_df["ipress_origen"],
            "Coords Origen": [f"{la:.4f}, {lo:.4f}" for la, lo in zip(imp_df["lat_origen"], imp_df["lon_origen"])],
            "Sede Destino": imp_df["ipress_destino"],
            "Coords Destino": [f"{la:.4f}, {lo:.4f}" for la, lo in zip(imp_df["lat_destino"], imp_df["lon_destino"])],
            "Distancia (km)": imp_df["distancia_km"].map(lambda x: f"{int(x):,} km"),
            "Gap (min)": imp_df["gap_min"].map(lambda x: f"{int(x)} min"),
            "Velocidad (km/h)": imp_df["velocidad_kmh"].map(lambda x: "∞ (gap 0)" if int(x) >= 999 else f"{int(x):,} km/h"),
            "Días Repetidos": imp_df["dias_repetidos"].map(fmt_int),
        }),
        max_rows=20,
        truncate_len=24,
    )
    render_demo_export_button(key="v6_dl_imp_coords")

    # GPS Anomaly Detector (14 flagged establishments)
    st.markdown("### Detector Automático de Anomalías GPS de Sedes (14 Alertas)")
    sel_diag = st.selectbox("Filtrar por Diagnóstico GPS", ["Todos"] + sorted(gps_df["diagnostico_gps"].unique().tolist()), key="v6_gps_diag")
    gf = gps_df if sel_diag == "Todos" else gps_df.loc[gps_df["diagnostico_gps"] == sel_diag]
    render_centered_table(
        pd.DataFrame({
            "Código": gf["codigo_ipress"],
            "Establecimiento": gf["ipress_origen"],
            "Departamento": gf["departamento"],
            "Distrito": gf["distrito"],
            "Coords Registradas": ["Sin dato" if la == 0.0 else f"{la:.4f}, {lo:.4f}" for la, lo in zip(gf["lat_origen"], gf["lon_origen"])],
            "Coords Sugeridas": [f"{la:.4f}, {lo:.4f}" for la, lo in zip(gf["lat_destino"], gf["lon_destino"])],
            "Desvío (km)": gf["distancia_km"].map(lambda x: f"{int(x):,} km"),
            "Diagnóstico": gf["diagnostico_gps"],
        }),
        max_rows=20,
        truncate_len=24,
    )
    render_demo_export_button(key="v6_dl_gps_anom")


# =============================================================================
# VISTA 7: CRM PITCHER — COBERTURA, PARRILLA CLM & SIMULADOR ROI MUESTRAS PF
# =============================================================================
def render_view_7_crm(assets: dict[str, pd.DataFrame]) -> None:
    crm = assets["fact_visitas_crm_demo"]
    mtarg = assets["mart_medico_targeting_360_demo"]
    p = PALETTE

    render_hero_banner(
        "CRM Pitcher: Cobertura por Decil, Parrilla CLM & Simulador ROI de Muestras PF",
        "Monitorea la frecuencia de visita D1–D10, parrilla promocional agrupada (Posición 1 vs Posición 2), auditoría de campo y elasticidad ROI de muestras Preservative-Free.",
        pills=[(MVP_BANNER_TEXT, "sim")],
    )

    render_glossary_grid([
        ("Decil Prescriptor (D1–D10)", "Estratificación por potencial: D7–D10 VIP (3 visitas/mes), D4–D6 medios (2/mes) y D1–D3 cola baja (1/mes).", ""),
        ("Parrilla Promocional (Pos 1 vs Pos 2)", "Posición 1 = Producto Ancla principal en los 5 min de visita; Posición 2 = Producto de respaldo complementario.", "real"),
        ("CLM (Closed Loop Marketing)", "Material interactivo en tablet que registra segundos de exposición y entrega de muestras PF.", "sim"),
        ("Auditoría de Campo", "Contrasta visitas F2F contra turnos programados para detectar desvíos ('Otra Sede' o 'Fuera de Turno').", "alert"),
    ])

    sel_z = st.selectbox("Filtrar por Zona Comercial:", ["Todas"] + sorted(crm["zona_comercial"].unique().tolist()), key="v6c_zona")
    crm_f = crm if sel_z == "Todas" else crm.loc[crm["zona_comercial"] == sel_z]
    m_f = mtarg if sel_z == "Todas" else mtarg.loc[mtarg["zona_comercial"] == sel_z]

    real_f = crm_f.loc[crm_f["estado_visita"] == "Realizada"]
    f2f_f = real_f.loc[real_f["tipo_contacto"] == "Presencial F2F"]
    val_rate = int(round(100.0 * float((f2f_f["auditoria_campo_estado"] == "Válida en Horario Asistencial").mean()))) if len(f2f_f) else 0
    al_otra = int((f2f_f["auditoria_campo_estado"] == "Alerta: Médico en Otra Sede").sum())
    al_fuera = int((f2f_f["auditoria_campo_estado"] == "Alerta: Fuera de Turno Registrado").sum())
    pf_samp = int(real_f.loc[real_f["producto_muestra"].str.contains("PF"), "cantidad_muestras"].sum())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Visitas Totales · Realizadas", f"{fmt_int(len(crm_f))} · {fmt_int(len(real_f))}", f"Efectividad: {int(round(100*len(real_f)/max(len(crm_f),1)))}%", "sim")
    with k2:
        render_kpi_card("Muestras (Total · PF)", f"{fmt_int(crm_f['cantidad_muestras'].sum())} · {fmt_int(pf_samp)} PF", f"Entrega en {int(round(100*real_f['entrego_muestra'].mean()))}% de visitas", "sim")
    with k3:
        render_kpi_card("Validez F2F en Horario", f"{val_rate}%", f"Sobre {fmt_int(len(f2f_f))} visitas presenciales", "real")
    with k4:
        render_kpi_card("Alertas de Campo", fmt_int(al_otra + al_fuera), f"{al_otra} otra sede · {al_fuera} fuera de turno", "alert")

    c1, c2 = st.columns(2)
    with c1:
        render_chart_header("Frecuencia Mensual Real vs Objetivo por Decil", "Comparativa de cobertura en visitas enteras por estrato D1–D10")
        dec_cov = m_f.groupby("decile_total", as_index=False).agg(freq_real=("visitas_crm_real", "mean"), freq_obj=("visitas_crm_obj", "mean"))
        dec_cov["freq_real"] = dec_cov["freq_real"].round(0).astype("int64")
        dec_cov["freq_obj"] = dec_cov["freq_obj"].round(0).astype("int64")
        dec_cov["Decil"] = dec_cov["decile_total"].map(lambda d: f"D{int(d)}")
        fig_cov = go.Figure()
        fig_cov.add_trace(go.Bar(x=dec_cov["Decil"], y=dec_cov["freq_obj"], name="Objetivo / Mes", marker_color="#CBD5E1"))
        fig_cov.add_trace(go.Bar(x=dec_cov["Decil"], y=dec_cov["freq_real"], name="Real / Mes", marker_color=p["primary"]))
        fig_cov.update_layout(barmode="group")
        fig_cov.update_yaxes(title_text="Visitas / Mes")
        apply_clinical_plotly_layout(fig_cov, title=None, height=340, show_legend=True)
        st.plotly_chart(fig_cov, use_container_width=True, config=PLOTLY_CONFIG)
        render_demo_export_button(key="v7_dl_cov")

    with c2:
        render_chart_header("Parrilla Promocional CLM: Posición 1 (Ancla) vs Posición 2", "Barras agrupadas midiendo el protagonismo en los 5 minutos de visita")
        p1 = real_f["producto_pos1"].value_counts().rename_axis("Producto").reset_index(name="Posición 1")
        p2 = real_f["producto_pos2"].value_counts().rename_axis("Producto").reset_index(name="Posición 2")
        parr = p1.merge(p2, on="Producto", how="outer").fillna(0)
        parr["Posición 1"] = parr["Posición 1"].astype("int64")
        parr["Posición 2"] = parr["Posición 2"].astype("int64")
        parr = parr.sort_values("Posición 1", ascending=False)
        fig_p = go.Figure()
        fig_p.add_trace(go.Bar(x=parr["Producto"], y=parr["Posición 1"], name="Posición 1: Producto Ancla (5 min)", marker_color=p["primary"], text=[f"{int(v):,}" for v in parr["Posición 1"]], textposition="outside"))
        fig_p.add_trace(go.Bar(x=parr["Producto"], y=parr["Posición 2"], name="Posición 2: Producto Respaldo", marker_color=p["secondary"], text=[f"{int(v):,}" for v in parr["Posición 2"]], textposition="outside"))
        fig_p.update_layout(barmode="group")
        fig_p.update_yaxes(title_text="Detallados CLM", range=[0, int(max(parr["Posición 1"].max(), parr["Posición 2"].max()) * 1.24) + 1])
        apply_clinical_plotly_layout(fig_p, title=None, height=340, show_legend=True)
        st.plotly_chart(fig_p, use_container_width=True, config=PLOTLY_CONFIG)

    # Sample ROI Elasticity Simulator (100% Integer values)
    st.markdown("### Simulador de Elasticidad Inversión-Receta (ROI de Muestras Médicas PF)")
    n_grow = int((m_f["segmento_pharma_matriz"] == "Grow").sum())
    sm1, sm2, sm3 = st.columns(3)
    with sm1:
        muestras_mes = st.slider("Muestras PF / mes por médico Grow", min_value=1, max_value=4, value=2, step=1, key="v7_sim_muestras")
    with sm2:
        costo_m = st.slider("Costo unitario muestra PF (S/)", min_value=8, max_value=35, value=16, step=1, key="v7_sim_costo")
    with sm3:
        conv_pct = st.slider("Tasa conversión muestra → receta (%)", min_value=15, max_value=60, value=32, step=1, key="v7_sim_conv")

    diminishing_pct = {1: 100, 2: 175, 3: 230, 4: 270}
    ticket_pf = 65

    def _roi_int(k: int) -> dict[str, int]:
        m_yr = n_grow * k * 12
        inv = m_yr * costo_m
        rx_inc = int(round((n_grow * diminishing_pct[k] * 12 / 100.0) * (conv_pct / 100.0) * 2.4))
        venta = rx_inc * ticket_pf
        roi_x = int(round(venta / max(inv, 1)))
        roi_pct = int(round(100.0 * (venta - inv) / max(inv, 1)))
        return {"k": k, "muestras_anio": m_yr, "inv": inv, "rx_inc": rx_inc, "venta": venta, "roi_x": roi_x, "roi_pct": roi_pct}

    cur = _roi_int(muestras_mes)
    rk1, rk2, rk3, rk4 = st.columns(4)
    with rk1:
        render_kpi_card("Médicos Grow Impactados", fmt_int(n_grow), f"{fmt_int(cur['muestras_anio'])} muestras/año (Inv.: {fmt_soles_int(cur['inv'])})", "real")
    with rk2:
        render_kpi_card("Recetas Incrementales / Año", fmt_int(cur["rx_inc"]), f"Conversión {conv_pct}% · Rendimiento decreciente", "proj")
    with rk3:
        render_kpi_card("Venta Adicional Proyectada", fmt_soles_int(cur["venta"]), f"Ticket medio PF: S/ {ticket_pf}", "sim")
    with rk4:
        render_kpi_card("ROI Bruto Estimado", f"{cur['roi_x']}x ({cur['roi_pct']:+}%)", "Retorno proyectado sobre inversión en muestras", "real" if cur["roi_x"] >= 2 else "alert")

    el_df = pd.DataFrame([_roi_int(k) for k in [1, 2, 3, 4]])
    render_chart_header("Curva de Elasticidad: Inversión vs Venta Incremental Anual (1–4 muestras/mes)", "Evaluación de sensibilidad para optimizar el presupuesto de muestras PF")
    fig_el = go.Figure()
    fig_el.add_trace(go.Bar(x=[f"{int(k)} / mes" for k in el_df["k"]], y=el_df["inv"], name="Inversión Muestras (S/)", marker_color="#CBD5E1"))
    fig_el.add_trace(go.Bar(x=[f"{int(k)} / mes" for k in el_df["k"]], y=el_df["venta"], name="Venta Incremental (S/)", marker_color=p["secondary"]))
    fig_el.update_layout(barmode="group")
    fig_el.update_yaxes(title_text="Soles Anuales (S/)")
    apply_clinical_plotly_layout(fig_el, title=None, height=300, show_legend=True)
    st.plotly_chart(fig_el, use_container_width=True, config=PLOTLY_CONFIG)

    # Field Audit Alerts
    st.markdown("### Auditoría Presencial de Campo & Alertas Prioritarias")
    alerts = f2f_f.loc[f2f_f["auditoria_campo_estado"].str.startswith("Alerta:")].sort_values("distancia_audit_km", ascending=False)
    render_centered_table(
        pd.DataFrame({
            "ID Visita": alerts["call_id"],
            "Fecha / Hora": [f"{f.strftime('%Y-%m-%d')} {h}" for f, h in zip(alerts["fecha_visita"], alerts["hora_inicio"])],
            "Especialista": alerts["hcp_id"],
            "Representante": alerts["representante"],
            "Establecimiento": alerts["establecimiento"],
            "Estado": alerts["auditoria_campo_estado"],
            "Desvío (km)": alerts["distancia_audit_km"].map(lambda x: f"{int(x)} km"),
        }),
        max_rows=12,
        truncate_len=24,
    )
    render_demo_export_button(key="v7_dl_alerts")


# =============================================================================
# VISTA 8: DISEÑADOR EDITABLE DE TERRITORIOS & IMPACTO FINANCIERO ROI
# =============================================================================
def render_view_8_territory_designer(assets: dict[str, pd.DataFrame], selected_lab: str) -> None:
    mb = assets["mart_brick_360_demo"]
    opt_df = assets["mart_territorios_optimizados_demo"]
    dim_labs = assets["dim_laboratorio_perfil"]
    p = PALETTE

    tier_lbl = str(dim_labs.loc[dim_labs["laboratorio"] == selected_lab, "tier_precio"].iloc[0])
    custom_map: dict[str, str] | None = st.session_state.get("custom_territory_map")

    render_hero_banner(
        f"Diseñador Editable de Territorios & Impacto Financiero ROI — {selected_lab}",
        "Compara la asignación vigente frente a la propuesta óptima por contigüidad espacial, carga la propuesta en un clic o ajusta distritos manualmente en el editor interactivo.",
        pills=[(MVP_BANNER_TEXT, "sim")],
    )

    tot_h_sav = int(opt_df["horas_viaje_ahorradas_mes"].sum())
    tot_v_grow = int(opt_df["visitas_extra_grow_mes"].sum())
    tot_inc = int(opt_df["venta_incremental_anual"].sum())
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Reducción Dispersión Lima", "94 km → 4 km", "Distritos contiguos sin saltos interprovinciales", "real")
    with k2:
        render_kpi_card("Saturación Máx. (Zona 2)", "152% → 104%", "Equilibrio de carga en las 4 zonas de Lima", "proj")
    with k3:
        render_kpi_card("Horas Ahorradas / Grow", f"{tot_h_sav:,} h/mes", f"+{tot_v_grow:,} visitas extra/mes a médicos Grow", "")
    with k4:
        render_kpi_card("Venta Incremental Anual", fmt_soles_int(tot_inc), f"Impacto financiero proyectado ({selected_lab})", "sim")

    # Zone Summary Table Before vs After
    tier_col = "demanda_premium_2027" if tier_lbl == "Premium Price Tier" else "demanda_low_2027"
    z_opt = (
        opt_df.groupby("zona_optima_algoritmo", as_index=False)
        .agg(
            distritos=("distrito", "count"),
            sat_act=("saturacion_actual_pct", "max"),
            sat_opt=("saturacion_optima_pct", "first"),
            d_act=("distancia_actual_km", "max"),
            d_opt=("distancia_optima_km", "first"),
            h_sav=("horas_viaje_ahorradas_mes", "sum"),
            v_grow=("visitas_extra_grow_mes", "sum"),
            dem_tier=(tier_col, "sum"),
            v_inc=("venta_incremental_anual", "sum"),
        )
        .sort_values("v_inc", ascending=False)
    )
    render_centered_table(
        pd.DataFrame({
            "Zona Comercial": z_opt["zona_optima_algoritmo"],
            "Distritos": z_opt["distritos"].map(fmt_int),
            "Saturación (Act → Ópt)": [f"{int(a)}% → {int(b)}%" for a, b in zip(z_opt["sat_act"], z_opt["sat_opt"])],
            "Disp. km (Act → Ópt)": [f"{int(a)} → {int(b)} km" for a, b in zip(z_opt["d_act"], z_opt["d_opt"])],
            "Horas Ahorradas/Mes": z_opt["h_sav"].map(lambda x: f"{int(x):,} h"),
            "Visitas Extra Grow/Mes": z_opt["v_grow"].map(lambda x: f"+{int(x):,}"),
            f"Proyección {tier_lbl} 2027": z_opt["dem_tier"].map(fmt_soles_int),
            "Venta Incremental Anual": z_opt["v_inc"].map(fmt_soles_int),
        }),
        max_rows=10,
    )

    c_opt1, c_opt2 = st.columns([1.2, 1.0])
    with c_opt1:
        if st.button("🚀 Cargar Propuesta Óptima en el Editor", key="v7_load_optimal", use_container_width=True):
            st.session_state["custom_territory_map"] = build_optimal_brick_zone_map(opt_df)
            st.success("Propuesta óptima cargada en el editor y propagada al Planificador Semanal (Vista 4).")
            st.rerun()
    with c_opt2:
        render_demo_export_button(key="v7_dl_opt")

    # Interactive st.data_editor per district
    st.markdown("### Editor Interactivo de Asignación Territorial por Distrito (`st.data_editor`)")
    mb_w = mb.copy()
    mb_w["zona_vigente"] = mb_w["id_brick"].map(custom_map).fillna(mb_w["zona_comercial"]) if custom_map else mb_w["zona_comercial"]
    ed_src = (
        mb_w.groupby(["departamento", "provincia", "distrito"], as_index=False)
        .agg(
            zona_asignada=("zona_vigente", lambda s: s.mode().iloc[0]),
            bricks=("id_brick", "nunique"),
            medicos_pareto=("medicos_pareto", "sum"),
            horas=("horas_totales", "sum"),
            demanda_2027=("ventas_2027", "sum"),
        )
        .sort_values("demanda_2027", ascending=False)
    )
    f_dep = st.selectbox("Filtrar Editor por Departamento (A→Z):", ["Todos"] + sorted(ed_src["departamento"].unique().tolist()), key="v7_dep_ed")
    ed_in = ed_src if f_dep == "Todos" else ed_src.loc[ed_src["departamento"] == f_dep]
    ed_disp = ed_in.rename(columns={
        "departamento": "Departamento",
        "provincia": "Provincia",
        "distrito": "Distrito",
        "zona_asignada": "Zona Asignada",
        "bricks": "Bricks",
        "medicos_pareto": "Médicos Pareto",
        "horas": "Horas",
        "demanda_2027": "Proyección 2027 (S/)",
    })
    edited_df = st.data_editor(
        ed_disp,
        use_container_width=True,
        hide_index=True,
        disabled=["Departamento", "Provincia", "Distrito", "Bricks", "Médicos Pareto", "Horas", "Proyección 2027 (S/)"],
        column_config={
            "Zona Asignada": st.column_config.SelectboxColumn("Zona Asignada", options=ZONAS_LIST, required=True),
            "Proyección 2027 (S/)": st.column_config.NumberColumn("Proyección 2027 (S/)", format="S/ %d"),
        },
        key="v7_territory_editor",
    )

    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("✅ Aplicar Territorios Editados", key="v7_apply_terr", use_container_width=True):
            d2z = {(r["Departamento"], r["Provincia"], r["Distrito"]): r["Zona Asignada"] for _, r in edited_df.iterrows()}
            new_map = dict(custom_map) if custom_map else mb.set_index("id_brick")["zona_comercial"].to_dict()
            for r in mb[["id_brick", "departamento", "provincia", "distrito"]].itertuples(index=False):
                k = (r.departamento, r.provincia, r.distrito)
                if k in d2z:
                    new_map[str(r.id_brick)] = str(d2z[k])
            st.session_state["custom_territory_map"] = new_map
            st.success("Territorios actualizados en vivo para toda la plataforma.")
            st.rerun()
    with b2:
        if st.button("↩️ Restaurar Territorios Base", key="v7_reset_terr", use_container_width=True):
            st.session_state.pop("custom_territory_map", None)
            st.info("Territorios restaurados a la asignación base.")
            st.rerun()
    with b3:
        render_demo_export_button(key="v7_download_terr")

    # Saturation comparison bar chart
    render_chart_header("Comparativa de Saturación Territorial: Base vs Propuesta Óptima (%)", "Objetivo operativo ≤ 105% · Sobrecarga crítica > 120%")
    fig_sat = go.Figure()
    fig_sat.add_trace(go.Bar(x=z_opt["zona_optima_algoritmo"], y=z_opt["sat_act"], name="Saturación Base (%)", marker_color="#CBD5E1", text=[f"{int(x)}%" for x in z_opt["sat_act"]], textposition="outside"))
    fig_sat.add_trace(go.Bar(x=z_opt["zona_optima_algoritmo"], y=z_opt["sat_opt"], name="Saturación Óptima (%)", marker_color=p["primary"], text=[f"{int(x)}%" for x in z_opt["sat_opt"]], textposition="outside"))
    fig_sat.add_hline(y=105, line_dash="dash", line_color=p["secondary"], annotation_text="Óptimo ≤105%")
    fig_sat.add_hline(y=120, line_dash="dot", line_color=p["coral"], annotation_text="Sobrecarga >120%")
    fig_sat.update_layout(barmode="group")
    fig_sat.update_yaxes(title_text="Saturación (%)", range=[0, 175])
    apply_clinical_plotly_layout(fig_sat, title=None, height=340, show_legend=True)
    st.plotly_chart(fig_sat, use_container_width=True, config=PLOTLY_CONFIG)


# =============================================================================
# MAIN APPLICATION ENTRYPOINT (8 COMMERCIAL MVP VIEWS)
# =============================================================================
def main() -> None:
    st.set_page_config(
        page_title="Med Targeting · Demo Comercial MVP",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_clinical_theme_css()

    assets = load_mvp_assets(ASSET_CACHE_VERSION)
    sched_cache = build_schedule_cache(ASSET_CACHE_VERSION)

    dim_labs = assets["dim_laboratorio_perfil"]
    labs_asc = sorted(dim_labs["laboratorio"].unique().tolist())
    default_lab_idx = labs_asc.index("OcuPrime Pharma") if "OcuPrime Pharma" in labs_asc else 0

    with st.sidebar:
        st.markdown(
            _flat_html("""
<div class="sidebar-brand">
<div class="sidebar-brand-title">🎯 Med Targeting · Perú</div>
<div class="sidebar-brand-sub">Edición Comercial MVP · v9.1</div>
</div>
"""),
            unsafe_allow_html=True,
        )

        role = st.selectbox("Rol Ejecutivo", list(ROLE_VIEWS.keys()), index=0, key="role_selector")
        allowed_views = ROLE_VIEWS.get(role, NAV_SECTIONS)

        selected_lab = st.selectbox("Laboratorio Farmacéutico (A→Z)", labs_asc, index=default_lab_idx, key="lab_selector")
        lab_row = dim_labs.loc[dim_labs["laboratorio"] == selected_lab].iloc[0]
        tier_active = str(lab_row["tier_precio"])
        seg_active = str(lab_row["segmento_benchmark_objetivo"])
        pill_cls = "proj" if tier_active == "Premium Price Tier" else "real"
        st.markdown(
            _flat_html(
                f"<div style='margin:-4px 0 10px 0;'>"
                f"<span class='tech-pill {pill_cls}' style='white-space:normal;line-height:1.35;'>"
                f"Benchmarking Activo: {seg_active}"
                f"</span></div>"
            ),
            unsafe_allow_html=True,
        )

        st.markdown(
            _flat_html(
                "<div style='margin:6px 0 8px 0;'>"
                "<span class='tech-pill sim' style='white-space:normal;line-height:1.35;'>"
                "🔒 Datos 100% Simulados · Edición Comercial MVP"
                "</span></div>"
            ),
            unsafe_allow_html=True,
        )

        st.markdown("---")
        nav = st.radio("Navegación de Vistas", allowed_views, index=0, key="nav_section")

        st.markdown("---")
        st.markdown(
            _flat_html(f"""
<div style="font-size:0.74rem; line-height:1.55; color:#475569;">
<strong style="color:#0F172A;">Aviso de Demostración:</strong><br/>
{MVP_BANNER_TEXT}.
</div>
"""),
            unsafe_allow_html=True,
        )

    if nav == NAV_SECTIONS[0]:
        render_view_1(assets, selected_lab)
    elif nav == NAV_SECTIONS[1]:
        render_view_2_susalud_tower(assets)
    elif nav == NAV_SECTIONS[2]:
        render_view_3_radar(assets, selected_lab)
    elif nav == NAV_SECTIONS[3]:
        render_view_4_route_planner(assets, sched_cache, selected_lab)
    elif nav == NAV_SECTIONS[4]:
        render_view_5_targeting(assets, sched_cache)
    elif nav == NAV_SECTIONS[5]:
        render_view_6_horaria(assets, sched_cache)
    elif nav == NAV_SECTIONS[6]:
        render_view_7_crm(assets)
    else:
        render_view_8_territory_designer(assets, selected_lab)


if __name__ == "__main__":
    main()
