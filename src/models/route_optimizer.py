"""Deterministic Spatio-Temporal Field Route Optimizer for Med Targeting Commercial MVP (v9.1.0-mvp).

Operates strictly on synthetic integer MVP demo datasets (zero real data / zero PII):
  - Enforces realistic field constraints (40 min hospital/Target A-B vs 25 min private clinic buffer,
    5 min clinical speech, 3D Haversine travel times at 22/32 km/h + 10 min parking/access).
  - Anti-repetition: max 1 visit per HCP per week.
  - Configurable workdays (Mon-Fri default, Saturday optional) + Pareto 80/20 focus.
  - Intelligent Preservative-Free (PF) Anchor Pitch adapted to the selected laboratory.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0
DIA_LABEL = {1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves", 5: "Viernes", 6: "Sábado", 7: "Domingo"}

PHARMA_PRIORITY_BONUS = {
    "Grow": 30,
    "Partner": 26,
    "Maintain": 10,
    "Prospect": 0,
}

LAB_PF_DEMO_CATALOG: dict[str, tuple[str, str]] = {
    "AndesGen Pharma": ("AndesZero PF", "AndesZero PF"),
    "BioOcular Labs": ("OptiClear Dual PF", "OptiClear Dual PF"),
    "Claridad Médica": ("ClaridadFresh PF", "ClaridadFresh PF"),
    "DeltaVisión Pharma": ("DeltaHydra PF", "DeltaHydra PF"),
    "FarmaCosta Genéricos": ("CostaTears PF", "CostaTears PF"),
    "Horizonte BioPharma": ("Horizonte Shield PF", "Horizonte Shield PF"),
    "LuminaOftal Labs": ("LuminaLub PF", "LuminaLub PF"),
    "OcuPrime Pharma": ("VisioTears Ultra PF", "OcuDrop Hydration PF"),
    "PrismaSalud Biotech": ("PrismaPure PF 0.3%", "PrismaGlauco PF"),
    "Solarix Oftálmica": ("LagriPure PF 0.4%", "HialuDrop PF"),
}


def haversine_km_int(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    r1, o1, r2, o2 = np.radians([lat1, lon1, lat2, lon2])
    dlat, dlon = r2 - r1, o2 - o1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(r1) * np.cos(r2) * np.sin(dlon / 2.0) ** 2
    return int(round(2.0 * EARTH_RADIUS_KM * float(np.arcsin(np.clip(np.sqrt(a), 0.0, 1.0)))))


def recommend_pos1_with_reason(share_pf_pct: int, lab_seleccionado: str = "OcuPrime Pharma") -> tuple[str, str]:
    pf_conv, pf_lead = LAB_PF_DEMO_CATALOG.get(lab_seleccionado, (f"{lab_seleccionado} Línea PF", f"{lab_seleccionado} Líder PF"))
    if int(share_pf_pct) < 35:
        return pf_conv, "Conversión WP → Innovación PF"
    return pf_lead, "Profundización Marca Líder PF"


def get_available_months_and_weeks(fact_hor: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    """Derive available months and calendar weeks dynamically from fact_horarios_demo."""
    valid = fact_hor.loc[fact_hor["dia_semana"].between(1, 6), ["year_month", "fecha"]].drop_duplicates()
    out: dict[str, list[dict[str, Any]]] = {}
    for ym, grp in valid.groupby("year_month"):
        dates = sorted(pd.to_datetime(grp["fecha"]).unique())
        weeks_map: dict[tuple[int, int], list[pd.Timestamp]] = {}
        for d in dates:
            ts = pd.Timestamp(d)
            iso = ts.isocalendar()
            weeks_map.setdefault((int(iso.year), int(iso.week)), []).append(ts)
        week_list = []
        for idx, (_, w_dates) in enumerate(sorted(weeks_map.items()), start=1):
            d_min, d_max = min(w_dates), max(w_dates)
            week_list.append(
                {
                    "week_num": idx,
                    "label": f"Semana {idx} ({d_min.strftime('%d %b')} – {d_max.strftime('%d %b %Y')})",
                    "start_date": d_min.strftime("%Y-%m-%d"),
                    "end_date": d_max.strftime("%Y-%m-%d"),
                    "days_count": len(w_dates),
                }
            )
        out[str(ym)] = week_list
    return dict(sorted(out.items()))


def build_optimal_brick_zone_map(opt_df: pd.DataFrame) -> dict[str, str]:
    """Expand district-level mart_territorios_optimizados_demo into an id_brick -> zona dict."""
    mapping: dict[str, str] = {}
    for r in opt_df[["brick_ids", "zona_optima_algoritmo"]].itertuples(index=False):
        for bid in str(r.brick_ids).split(","):
            bid_c = bid.strip()
            if bid_c:
                mapping[bid_c] = str(r.zona_optima_algoritmo)
    return mapping


def build_weekly_rep_schedule(
    fact_hor: pd.DataFrame,
    mtarg: pd.DataFrame,
    dim_est: pd.DataFrame,
    rep_zona: str,
    year_month: str,
    week_num: int = 1,
    solo_pareto_80: bool = True,
    max_visitas_dia: int = 6,
    custom_brick_zone_map: dict[str, str] | None = None,
    dias_laborables: list[int] | None = None,
    lab_seleccionado: str = "OcuPrime Pharma",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build an optimal collision-free weekly field route with integer metrics."""
    months_weeks = get_available_months_and_weeks(fact_hor)
    weeks = months_weeks.get(year_month, [])
    if not weeks:
        return pd.DataFrame(), {"error": f"Sin semanas para {year_month}", "total_visitas": 0}
    wk = weeks[min(max(week_num - 1, 0), len(weeks) - 1)]
    d_start = pd.Timestamp(wk["start_date"])
    d_end = pd.Timestamp(wk["end_date"])

    allowed_days = sorted({int(d) for d in (dias_laborables if dias_laborables else [1, 2, 3, 4, 5]) if 1 <= int(d) <= 6})
    if not allowed_days:
        allowed_days = [1, 2, 3, 4, 5]

    sub = fact_hor.loc[
        (fact_hor["year_month"] == year_month)
        & (fact_hor["fecha"] >= d_start)
        & (fact_hor["fecha"] <= d_end)
        & (fact_hor["es_teleconsulta"] == 0)
        & (fact_hor["es_administrativo"] == 0)
        & (fact_hor["tiene_solapamiento"] == 0)
        & (fact_hor["dia_semana"].isin(allowed_days))
    ].copy()
    if sub.empty:
        return pd.DataFrame(), {"week_label": wk["label"], "total_visitas": 0}

    if custom_brick_zone_map:
        sub["eff_zona"] = sub["id_brick"].map(custom_brick_zone_map).fillna(sub["zona_comercial"])
    else:
        sub["eff_zona"] = sub["zona_comercial"]

    sub = sub.loc[sub["eff_zona"] == rep_zona].copy()
    if sub.empty:
        return pd.DataFrame(), {"week_label": wk["label"], "total_visitas": 0}

    doc_cols = [
        "hcp_id",
        "hcp_label",
        "sfe_score",
        "segmento_pharma_matriz",
        "es_pareto_80",
        "decile_total",
        "valor_prescrito",
        "share_pf_pct",
    ]
    sub = sub.merge(mtarg[doc_cols], on="hcp_id", how="left")
    sub = sub.merge(dim_est[["codigo_ipress", "latitud", "longitud"]], on="codigo_ipress", how="left")

    if solo_pareto_80 and (sub["es_pareto_80"] == 1).any():
        sub = sub.loc[sub["es_pareto_80"] == 1].copy()

    sub["sh_start_min"] = (sub["hora_inicio_num"] * 60).clip(lower=450, upper=1140)
    sub["sh_end_min"] = (sub["hora_fin_num"] * 60).clip(lower=480, upper=1170)
    sub = (
        sub.sort_values(["fecha", "hcp_id", "sh_start_min", "sh_end_min"], ascending=[True, True, True, False])
        .drop_duplicates(subset=["fecha", "hcp_id", "codigo_ipress"])
        .copy()
    )

    is_congested = (sub["es_publico"] == 1) | (sub["segmento_negocio"].isin(["Target A High", "Target B Medium"]))
    sub["slot_total_min"] = np.where(is_congested, 40, 25).astype(int)
    sub["espera_min"] = sub["slot_total_min"] - 5
    sub = sub.loc[(sub["sh_end_min"] - sub["sh_start_min"]) >= sub["slot_total_min"]].copy()
    if sub.empty:
        return pd.DataFrame(), {"week_label": wk["label"], "total_visitas": 0}

    visited_week: set[str] = set()
    rows: list[dict[str, Any]] = []

    for fecha_val in sorted(sub["fecha"].unique()):
        day_df = sub.loc[(sub["fecha"] == fecha_val) & (~sub["hcp_id"].isin(visited_week))]
        if day_df.empty:
            continue
        cands = day_df.to_dict(orient="records")
        curr_t: int | None = None
        curr_ip: str | None = None
        curr_lat = 0.0
        curr_lon = 0.0
        day_cnt = 0

        while day_cnt < max_visitas_dia:
            best_sc = -1e9
            best_ch = None
            for cand in cands:
                hid = str(cand["hcp_id"])
                if hid in visited_week:
                    continue
                slot_m = int(cand["slot_total_min"])
                sh_s = int(cand["sh_start_min"])
                sh_e = int(cand["sh_end_min"])
                if curr_t is None:
                    tr_m = 0
                    dkm = 0
                    v_s = max(450, sh_s)
                else:
                    if str(cand["codigo_ipress"]) == curr_ip:
                        dkm = 0
                        tr_m = 5
                    else:
                        dkm = haversine_km_int(curr_lat, curr_lon, float(cand["latitud"]), float(cand["longitud"]))
                        spd = 22 if str(cand["departamento"]) in {"LIMA", "CALLAO"} else 32
                        tr_m = int(np.ceil((dkm / spd) * 60.0)) + 10
                    v_s = max(curr_t + tr_m, sh_s)
                v_e = v_s + slot_m
                if v_e > sh_e or v_e > 1170:
                    continue
                idle = 0 if curr_t is None else max(v_s - (curr_t + tr_m), 0)
                base_v = float(cand["sfe_score"]) + PHARMA_PRIORITY_BONUS.get(str(cand["segmento_pharma_matriz"]), 0)
                if int(cand["es_publico"]) == 0:
                    base_v += 6.0
                if int(cand["es_pareto_80"]) == 1:
                    base_v += 12.0
                sc = base_v / (1.0 + 0.045 * tr_m + 0.015 * idle)
                if curr_t is None:
                    sc -= 0.03 * max(v_s - 480, 0)
                if sc > best_sc:
                    best_sc = sc
                    best_ch = (cand, v_s, v_e, tr_m, dkm)

            if best_ch is None:
                break
            cand, v_s, v_e, tr_m, dkm = best_ch
            hid = str(cand["hcp_id"])
            visited_week.add(hid)
            curr_t = v_e
            curr_ip = str(cand["codigo_ipress"])
            curr_lat = float(cand["latitud"])
            curr_lon = float(cand["longitud"])
            day_cnt += 1

            prod_p1, motivo_p = recommend_pos1_with_reason(int(cand.get("share_pf_pct", 25)), lab_seleccionado=lab_seleccionado)
            ts_f = pd.Timestamp(fecha_val)
            rows.append(
                {
                    "dia_num": int(cand["dia_semana"]),
                    "dia": DIA_LABEL.get(int(cand["dia_semana"]), ""),
                    "fecha": ts_f.strftime("%Y-%m-%d"),
                    "orden_dia": day_cnt,
                    "start_min": v_s,
                    "end_min": v_e,
                    "ventana_visita": f"{v_s // 60:02d}:{v_s % 60:02d} – {v_e // 60:02d}:{v_e % 60:02d}",
                    "slot_total_min": int(cand["slot_total_min"]),
                    "speech_espera": f"5m speech + {int(cand['espera_min'])}m fila/reg.",
                    "traslado_min": int(tr_m),
                    "traslado_km": int(dkm),
                    "traslado_fmt": "Inicio de ruta" if day_cnt == 1 else f"{int(tr_m)} min ({int(dkm)} km)",
                    "hcp_id": hid,
                    "medico_display": str(cand["hcp_id"]),
                    "segmento_pharma": str(cand["segmento_pharma_matriz"]),
                    "establecimiento": str(cand["nombre_establecimiento"]),
                    "canal": "Público" if int(cand["es_publico"]) == 1 else "Privado",
                    "producto_pos1": prod_p1,
                    "motivo_pitch": motivo_p,
                    "sfe_score": int(cand["sfe_score"]),
                    "valor_prescrito": int(cand["valor_prescrito"]),
                    "shift_end_min": int(cand["sh_end_min"]),
                }
            )

    sched_df = pd.DataFrame(rows)
    if sched_df.empty:
        return sched_df, {"week_label": wk["label"], "total_visitas": 0}

    tot_f = int(sched_df["slot_total_min"].sum())
    tot_tr = int(sched_df["traslado_min"].sum())
    pg_n = int(sched_df["segmento_pharma"].isin(["Partner", "Grow"]).sum())
    summary = {
        "week_label": wk["label"],
        "total_visitas": int(len(sched_df)),
        "visitas_partner": int((sched_df["segmento_pharma"] == "Partner").sum()),
        "visitas_grow": int((sched_df["segmento_pharma"] == "Grow").sum()),
        "visitas_partner_grow_pct": int(round(100.0 * pg_n / len(sched_df))),
        "visitas_privado_pct": int(round(100.0 * float((sched_df["canal"] == "Privado").mean()))),
        "tiempo_campo_min": tot_f,
        "tiempo_traslado_min": tot_tr,
        "eficiencia_campo_pct": int(round(100.0 * tot_f / max(tot_f + tot_tr, 1))),
        "distancia_total_km": int(sched_df["traslado_km"].sum()),
        "potencial_cubierto_soles": int(sched_df["valor_prescrito"].sum()),
    }
    return sched_df, summary
