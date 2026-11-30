"""Self-contained deterministic synthetic data generator for Med Targeting Commercial MVP (v9.1.0-mvp).

IP-Protection Guarantees:
  - ZERO external files read (100% standalone deterministic synthetic generator).
  - ZERO PII, ZERO real doctor names, ZERO real CMPs, ZERO real establishment/Brick codes.
  - 100% integer business metrics (`int64`) across every table; only `latitud` / `longitud`
    store decimal WGS84 coordinates in Peru for map rendering.
  - Full 4-year commercial horizon: 2024-01..2026-12 historical (36m) + 2027-01..2027-12 projected (12m),
    plus 2025-01..2026-12 medical schedules & CRM coverage (< 3 MB compressed with zstd).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
RANDOM_SEED = 2026
EARTH_RADIUS_KM = 6371.0

DIA_LABEL = {1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves", 5: "Viernes", 6: "Sábado"}


def _haversine_km_int(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    r1, o1, r2, o2 = np.radians([lat1, lon1, lat2, lon2])
    dlat, dlon = r2 - r1, o2 - o1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(r1) * np.cos(r2) * np.sin(dlon / 2.0) ** 2
    return int(round(2.0 * EARTH_RADIUS_KM * float(np.arcsin(np.clip(np.sqrt(a), 0.0, 1.0)))))


def _build_dim_labs_and_products() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build 10 generic fictional benchmark labs (sorted A -> Z, OcuPrime Pharma = 22% share) and 24 synthetic products."""
    labs_spec = [
        # (laboratorio, tier_precio, share_mercado_pct, precio_promedio, adopcion_pf_pct)
        ("AndesGen Pharma", "Low Price Tier", 8, 22, 18),
        ("BioOcular Labs", "Premium Price Tier", 11, 56, 38),
        ("Claridad Médica", "Low Price Tier", 14, 18, 12),
        ("DeltaVisión Pharma", "Premium Price Tier", 7, 52, 42),
        ("FarmaCosta Genéricos", "Low Price Tier", 9, 20, 15),
        ("Horizonte BioPharma", "Premium Price Tier", 6, 58, 48),
        ("LuminaOftal Labs", "Premium Price Tier", 8, 60, 46),
        ("OcuPrime Pharma", "Premium Price Tier", 22, 62, 54),
        ("PrismaSalud Biotech", "Premium Price Tier", 6, 65, 76),
        ("Solarix Oftálmica", "Premium Price Tier", 9, 64, 72),
    ]
    assert sum(x[2] for x in labs_spec) == 100

    total_mkt_ltm = 72_000_000  # Clean integer synthetic annual market (S/ 72,000,000)
    lab_rows = []
    for lab, tier, share_pct, price_u, pf_pct in labs_spec:
        v_ltm = int(total_mkt_ltm * share_pct // 100)
        u_ltm = int(v_ltm // price_u)
        growth_pct = 8 if tier == "Premium Price Tier" else 5
        v_2027 = int(v_ltm * (100 + growth_pct) // 100)
        seg_obj = (
            "Premium Price Tier + Preservative-Free (PF)"
            if tier == "Premium Price Tier"
            else "Low Price Tier (Volumen & Precio)"
        )
        lab_rows.append(
            {
                "laboratorio": lab,
                "tier_precio": tier,
                "segmento_benchmark_objetivo": seg_obj,
                "ventas_ltm": v_ltm,
                "ventas_2027": v_2027,
                "share_mercado_pct": share_pct,
                "precio_promedio": price_u,
                "adopcion_pf_pct": pf_pct,
                "unidades_ltm": u_ltm,
            }
        )
    dim_labs = pd.DataFrame(lab_rows).sort_values("laboratorio", ascending=True).reset_index(drop=True)
    tier_totals = dim_labs.groupby("tier_precio")["ventas_ltm"].transform("sum")
    dim_labs["share_tier_pct"] = (100 * dim_labs["ventas_ltm"] // tier_totals).astype("int64")
    for c in ["ventas_ltm", "ventas_2027", "share_mercado_pct", "share_tier_pct", "precio_promedio", "adopcion_pf_pct", "unidades_ltm"]:
        dim_labs[c] = dim_labs[c].astype("int64")

    products_spec = [
        ("OcuPrime Pharma", "VisioTears Ultra PF", "Ojo Seco", "Preservative-Free (PF)", 68),
        ("OcuPrime Pharma", "OcuDrop Hydration PF", "Ojo Seco", "Preservative-Free (PF)", 72),
        ("OcuPrime Pharma", "LumiGel Forte WP", "Ojo Seco", "With Preservative (WP)", 54),
        ("OcuPrime Pharma", "AlergiCalm PF", "Alergia Ocular", "Preservative-Free (PF)", 64),
        ("OcuPrime Pharma", "GlaucoStop 0.5%", "Glaucoma", "With Preservative (WP)", 58),
        ("OcuPrime Pharma", "RetinaVit Plus", "Soluciones", "With Preservative (WP)", 48),
        ("Claridad Médica", "BioTears Classic WP", "Ojo Seco", "With Preservative (WP)", 18),
        ("Claridad Médica", "ClaridadFresh PF", "Ojo Seco", "Preservative-Free (PF)", 26),
        ("Claridad Médica", "OcuGuard Gotas", "Antiinfecciosos", "With Preservative (WP)", 16),
        ("BioOcular Labs", "OptiClear Dual PF", "Ojo Seco", "Preservative-Free (PF)", 62),
        ("BioOcular Labs", "AquaSoft Classic WP", "Ojo Seco", "With Preservative (WP)", 50),
        ("Solarix Oftálmica", "LagriPure PF 0.4%", "Ojo Seco", "Preservative-Free (PF)", 66),
        ("Solarix Oftálmica", "HialuDrop PF", "Ojo Seco", "Preservative-Free (PF)", 64),
        ("FarmaCosta Genéricos", "CostaTears WP", "Ojo Seco", "With Preservative (WP)", 20),
        ("FarmaCosta Genéricos", "CostaCalm Alergia", "Alergia Ocular", "With Preservative (WP)", 22),
        ("AndesGen Pharma", "AndesComfort WP", "Ojo Seco", "With Preservative (WP)", 22),
        ("AndesGen Pharma", "AndesZero PF", "Ojo Seco", "Preservative-Free (PF)", 28),
        ("LuminaOftal Labs", "LuminaLub PF", "Ojo Seco", "Preservative-Free (PF)", 62),
        ("LuminaOftal Labs", "LuminaPress Glaucoma", "Glaucoma", "With Preservative (WP)", 58),
        ("DeltaVisión Pharma", "DeltaHydra PF", "Ojo Seco", "Preservative-Free (PF)", 54),
        ("DeltaVisión Pharma", "LenteSol Multi", "Soluciones", "With Preservative (WP)", 46),
        ("Horizonte BioPharma", "Horizonte Shield PF", "Ojo Seco", "Preservative-Free (PF)", 60),
        ("PrismaSalud Biotech", "PrismaPure PF 0.3%", "Ojo Seco", "Preservative-Free (PF)", 68),
        ("PrismaSalud Biotech", "PrismaGlauco PF", "Glaucoma", "Preservative-Free (PF)", 64),
    ]
    dim_prod = pd.DataFrame(
        products_spec,
        columns=["laboratorio", "presentacion", "mercado", "wp_pf", "precio_unitario"],
    )
    dim_prod["precio_unitario"] = dim_prod["precio_unitario"].astype("int64")
    assert len(dim_labs) == 10 and len(dim_prod) == 24
    return dim_labs, dim_prod


def _build_bricks_and_establishments(rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build 56 synthetic Bricks (BRK-101..BRK-156) and 68 fictitious establishments (IPR-9901..IPR-9968)."""
    # (nombre_brick, departamento, provincia, distrito, zona_comercial, lat, lon, demanda_peso, rol_tipo)
    brick_blueprints = [
        # Zona 1 (Lima Centro/Oeste - 8 Bricks)
        ("Lima Cercado Norte", "LIMA", "LIMA", "LIMA", "Zona 1", -12.046, -77.043, 28, "exportador"),
        ("Lima Cercado Sur", "LIMA", "LIMA", "LIMA", "Zona 1", -12.062, -77.041, 24, "exportador"),
        ("Jesús María Clínico", "LIMA", "LIMA", "JESUS MARIA", "Zona 1", -12.078, -77.049, 26, "exportador"),
        ("Lince Comercial", "LIMA", "LIMA", "LINCE", "Zona 1", -12.085, -77.035, 22, "importador"),
        ("Pueblo Libre", "LIMA", "LIMA", "PUEBLO LIBRE", "Zona 1", -12.077, -77.066, 18, "neutro"),
        ("Magdalena del Mar", "LIMA", "LIMA", "MAGDALENA", "Zona 1", -12.092, -77.068, 16, "importador"),
        ("San Miguel Costa", "LIMA", "LIMA", "SAN MIGUEL", "Zona 1", -12.077, -77.092, 20, "importador"),
        ("Breña Hospitalaria", "LIMA", "LIMA", "BRENA", "Zona 1", -12.060, -77.053, 18, "exportador"),
        # Zona 2 (Lima Este/Sur + Sierra Centro - OVERLOADED 152% initially - 10 Bricks)
        ("La Victoria Centro", "LIMA", "LIMA", "LA VICTORIA", "Zona 2", -12.074, -77.020, 22, "exportador"),
        ("San Luis Clínico", "LIMA", "LIMA", "SAN LUIS", "Zona 2", -12.076, -76.996, 15, "neutro"),
        ("Ate Vitarte", "LIMA", "LIMA", "ATE", "Zona 2", -12.045, -76.930, 21, "importador"),
        ("La Molina Residencial", "LIMA", "LIMA", "LA MOLINA", "Zona 2", -12.076, -76.938, 25, "importador"),
        ("Santa Anita", "LIMA", "LIMA", "SANTA ANITA", "Zona 2", -12.044, -76.971, 16, "neutro"),
        ("San Juan de Lurigancho Sur", "LIMA", "LIMA", "SJL", "Zona 2", -12.012, -77.001, 22, "importador"),
        ("San Juan de Lurigancho Norte", "LIMA", "LIMA", "SJL", "Zona 2", -11.976, -76.992, 18, "importador"),
        ("San Juan de Miraflores", "LIMA", "LIMA", "SJM", "Zona 2", -12.159, -76.970, 19, "importador"),
        ("Chorrillos Sur", "LIMA", "LIMA", "CHORRILLOS", "Zona 2", -12.189, -77.008, 18, "importador"),
        ("Huancayo Anexo Z2", "JUNIN", "HUANCAYO", "HUANCAYO", "Zona 2", -12.065, -75.205, 19, "exportador"),
        # Zona 3 (Lima Norte/Callao - 8 Bricks)
        ("Callao Puerto", "CALLAO", "CALLAO", "CALLAO", "Zona 3", -12.035, -77.125, 20, "exportador"),
        ("Bellavista Salud", "CALLAO", "CALLAO", "BELLAVISTA", "Zona 3", -12.060, -77.108, 23, "exportador"),
        ("La Perla", "CALLAO", "CALLAO", "LA PERLA", "Zona 3", -12.067, -77.118, 14, "neutro"),
        ("Los Olivos Comercial", "LIMA", "LIMA", "LOS OLIVOS", "Zona 3", -11.971, -77.075, 24, "importador"),
        ("Independencia Norte", "LIMA", "LIMA", "INDEPENDENCIA", "Zona 3", -11.993, -77.049, 17, "importador"),
        ("Comas Centro", "LIMA", "LIMA", "COMAS", "Zona 3", -11.932, -77.049, 21, "exportador"),
        ("San Martín de Porres", "LIMA", "LIMA", "SMP", "Zona 3", -12.017, -77.076, 20, "importador"),
        ("Rímac Histórico", "LIMA", "LIMA", "RIMAC", "Zona 3", -12.028, -77.034, 14, "neutro"),
        # Zona 4 (Lima Moderna - 8 Bricks)
        ("San Isidro Financiero", "LIMA", "LIMA", "SAN ISIDRO", "Zona 4", -12.096, -77.036, 32, "exportador"),
        ("San Isidro Oeste", "LIMA", "LIMA", "SAN ISIDRO", "Zona 4", -12.103, -77.048, 25, "importador"),
        ("Miraflores Centro", "LIMA", "LIMA", "MIRAFLORES", "Zona 4", -12.121, -77.028, 30, "importador"),
        ("Miraflores Costa", "LIMA", "LIMA", "MIRAFLORES", "Zona 4", -12.128, -77.034, 24, "importador"),
        ("Surquillo Salud", "LIMA", "LIMA", "SURQUILLO", "Zona 4", -12.112, -77.015, 24, "exportador"),
        ("San Borja Clínico", "LIMA", "LIMA", "SAN BORJA", "Zona 4", -12.096, -77.000, 29, "exportador"),
        ("Surco Comercial", "LIMA", "LIMA", "SANTIAGO DE SURCO", "Zona 4", -12.128, -76.989, 28, "importador"),
        ("Barranco Cultural", "LIMA", "LIMA", "BARRANCO", "Zona 4", -12.143, -77.019, 15, "importador"),
        # Zona Norte (8 Bricks)
        ("Trujillo Centro", "LA LIBERTAD", "TRUJILLO", "TRUJILLO", "Zona Norte", -8.111, -79.029, 27, "exportador"),
        ("Trujillo Víctor Larco", "LA LIBERTAD", "TRUJILLO", "VICTOR LARCO", "Zona Norte", -8.136, -79.048, 20, "importador"),
        ("Chiclayo Centro", "LAMBAYEQUE", "CHICLAYO", "CHICLAYO", "Zona Norte", -6.771, -79.841, 25, "exportador"),
        ("Chiclayo La Victoria", "LAMBAYEQUE", "CHICLAYO", "LA VICTORIA LAMB", "Zona Norte", -6.794, -79.839, 16, "importador"),
        ("Piura Centro", "PIURA", "PIURA", "PIURA", "Zona Norte", -5.194, -80.633, 24, "exportador"),
        ("Piura Castilla", "PIURA", "PIURA", "CASTILLA", "Zona Norte", -5.202, -80.618, 16, "importador"),
        ("Cajamarca Plaza", "CAJAMARCA", "CAJAMARCA", "CAJAMARCA", "Zona Norte", -7.161, -78.513, 15, "neutro"),
        ("Chimbote Urbano", "ANCASH", "SANTA", "CHIMBOTE", "Zona Norte", -9.074, -78.594, 16, "neutro"),
        # Zona Sur (8 Bricks)
        ("Arequipa Yanahuara", "AREQUIPA", "AREQUIPA", "YANAHUARA", "Zona Sur", -16.389, -71.542, 26, "exportador"),
        ("Arequipa Cercado", "AREQUIPA", "AREQUIPA", "AREQUIPA", "Zona Sur", -16.399, -71.537, 24, "importador"),
        ("Arequipa Cayma", "AREQUIPA", "AREQUIPA", "CAYMA", "Zona Sur", -16.373, -71.545, 19, "importador"),
        ("Cusco Centro", "CUSCO", "CUSCO", "CUSCO", "Zona Sur", -13.516, -71.978, 22, "exportador"),
        ("Cusco Wanchaq", "CUSCO", "CUSCO", "WANCHAQ", "Zona Sur", -13.529, -71.961, 17, "importador"),
        ("Tacna Comercial", "TACNA", "TACNA", "TACNA", "Zona Sur", -18.014, -70.251, 17, "importador"),
        ("Puno Altiplano", "PUNO", "PUNO", "PUNO", "Zona Sur", -15.840, -70.022, 13, "neutro"),
        ("Moquegua Centro", "MOQUEGUA", "MARISCAL NIETO", "MOQUEGUA", "Zona Sur", -17.193, -70.935, 11, "neutro"),
        # Resto País (6 Bricks)
        ("El Tambo Junín", "JUNIN", "HUANCAYO", "EL TAMBO", "Resto País", -12.047, -75.218, 15, "importador"),
        ("Ica Comercial", "ICA", "ICA", "ICA", "Resto País", -14.068, -75.728, 20, "importador"),
        ("Chincha Alta", "ICA", "CHINCHA", "CHINCHA ALTA", "Resto País", -13.410, -76.132, 14, "neutro"),
        ("Tarapoto Selva", "SAN MARTIN", "SAN MARTIN", "TARAPOTO", "Resto País", -6.483, -76.360, 14, "neutro"),
        ("Iquitos Loreto", "LORETO", "MAYNAS", "IQUITOS", "Resto País", -3.749, -73.254, 15, "neutro"),
        ("Huánuco Centro", "HUANUCO", "HUANUCO", "HUANUCO", "Resto País", -9.930, -76.242, 13, "neutro"),
    ]
    assert len(brick_blueprints) == 56

    rep_by_zona = {
        "Zona 1": "Representante Zona 1",
        "Zona 2": "Representante Zona 2",
        "Zona 3": "Representante Zona 3",
        "Zona 4": "Representante Zona 4",
        "Zona Norte": "Representante Norte",
        "Zona Sur": "Representante Sur",
        "Resto País": "Representante Regiones",
    }
    sat_by_zona = {
        "Zona 1": 102,
        "Zona 2": 152,
        "Zona 3": 108,
        "Zona 4": 86,
        "Zona Norte": 96,
        "Zona Sur": 82,
        "Resto País": 78,
    }

    total_w = sum(b[7] for b in brick_blueprints)
    total_mkt_ltm = 72_000_000

    bricks_rows = []
    for idx, (nom, dep, prov, dist, zona, lat, lon, w, rol) in enumerate(brick_blueprints, start=101):
        v_ltm = int(round(total_mkt_ltm * w / total_w / 1000.0)) * 1000
        v_2027 = int(round(v_ltm * 1.08 / 1000.0)) * 1000
        rx_gen = int(w * 280 + rng.integers(-60, 120))
        if rol == "exportador":
            fuga = -int(rng.integers(14, 34))
        elif rol == "importador":
            fuga = int(rng.integers(10, 30))
        else:
            fuga = int(rng.integers(-6, 7))
        bricks_rows.append(
            {
                "id_brick": f"BRK-{idx}",
                "nombre_brick": nom,
                "departamento": dep,
                "provincia": prov,
                "distrito": dist,
                "zona_comercial": zona,
                "representante": rep_by_zona[zona],
                "latitud": round(lat, 5),
                "longitud": round(lon, 5),
                "ventas_ltm": v_ltm,
                "ventas_2027": v_2027,
                "rx_generadas": rx_gen,
                "fuga_raw_pct": fuga,
                "saturacion_zona_pct": sat_by_zona[zona],
                "rol_fuga": "Polo Exportador Clínico" if rol == "exportador" else ("Polo Importador Retail" if rol == "importador" else "Equilibrado"),
            }
        )
    bricks_df = pd.DataFrame(bricks_rows)

    # Exact mass conservation: sum(rx_dispensadas) == sum(rx_generadas) -> sum(balance_neto_rx) == 0
    raw_disp = np.maximum((bricks_df["rx_generadas"] * (100 + bricks_df["fuga_raw_pct"]) // 100).to_numpy(), 100)
    diff = int(bricks_df["rx_generadas"].sum() - raw_disp.sum())
    # Distribute residual cleanly across top importadores
    imp_idx = bricks_df.index[bricks_df["rol_fuga"] == "Polo Importador Retail"].to_numpy()
    raw_disp[imp_idx[0]] += diff
    bricks_df["rx_dispensadas"] = raw_disp.astype("int64")
    bricks_df["balance_neto_rx"] = (bricks_df["rx_dispensadas"] - bricks_df["rx_generadas"]).astype("int64")
    assert int(bricks_df["balance_neto_rx"].sum()) == 0
    bricks_df["fuga_pct"] = (
        100 * bricks_df["balance_neto_rx"] // bricks_df["rx_generadas"].clip(lower=1)
    ).astype("int64")
    bricks_df = bricks_df.drop(columns=["fuga_raw_pct"])

    # Build 68 fictitious establishments (at least 1 per Brick + 12 extra major clinics/hospitals)
    est_prefixes = [
        ("Instituto Oftálmico", "Target A High", "III-2", "PUBLICO", 1),
        ("Clínica Visual", "Target A High", "II-E", "PRIVADO", 0),
        ("Hospital Regional", "Target B Medium", "II-2", "PUBLICO", 1),
        ("Centro Ocular", "Target B Medium", "II-1", "PRIVADO", 0),
        ("Consultorio Especializado", "Target C Low", "I-4", "PRIVADO", 0),
        ("Policlínico de Salud", "Target C Low", "I-3", "PUBLICO", 1),
    ]
    est_rows = []
    est_counter = 9901
    for i, r in enumerate(bricks_df.itertuples(index=False)):
        n_sedes = 2 if i < 12 else 1
        for k in range(n_sedes):
            pref, seg, cat, tipo, es_pub = est_prefixes[(i + k) % len(est_prefixes)]
            suffix = "Demo" if k == 0 else "Sede Sur Demo"
            est_rows.append(
                {
                    "codigo_ipress": f"IPR-{est_counter}",
                    "nombre_establecimiento": f"{pref} {r.nombre_brick} {suffix}",
                    "departamento": r.departamento,
                    "provincia": r.provincia,
                    "distrito": r.distrito,
                    "id_brick": r.id_brick,
                    "zona_comercial": r.zona_comercial,
                    "segmento_negocio": seg,
                    "categoria": cat,
                    "tipo_institucion": tipo,
                    "es_publico": es_pub,
                    "latitud": round(float(r.latitud) + float(rng.uniform(-0.008, 0.008)), 5),
                    "longitud": round(float(r.longitud) + float(rng.uniform(-0.008, 0.008)), 5),
                }
            )
            est_counter += 1
    est_df = pd.DataFrame(est_rows)
    est_df["es_publico"] = est_df["es_publico"].astype("int64")
    assert len(est_df) == 68
    return bricks_df, est_df


def _build_fact_ddd_demo(
    rng: np.random.Generator,
    dim_labs: pd.DataFrame,
    dim_prod: pd.DataFrame,
    bricks_df: pd.DataFrame,
) -> pd.DataFrame:
    """Build 48-month (2024-01..2027-12) integer sales series across 56 Bricks & 10 Labs.

    - 2024-01..2026-12 (36 months): simulated historical series (is_projected = 0)
    - 2026-01..2026-12 (12 months): latest 12-month historical window (is_ltm = 1)
    - 2027-01..2027-12 (12 months): full-year 2027 commercial projection (is_projected = 1)
    """
    months = [str(p) for p in pd.period_range("2024-01", periods=48, freq="M")]
    # Smooth seasonal pattern + moderate growth into 2027
    season = np.array([0.94, 0.92, 1.02, 1.04, 1.01, 0.98, 0.97, 1.00, 1.03, 1.06, 1.05, 1.08])

    lab_share = dim_labs.set_index("laboratorio")["share_mercado_pct"].to_dict()
    prod_groups = dim_prod.groupby("laboratorio")
    # Assign within-lab product weights
    prod_weights: list[tuple[str, str, str, str, int, float]] = []
    for lab, grp in prod_groups:
        n_p = len(grp)
        raw_w = np.linspace(1.6, 0.7, n_p)
        raw_w = raw_w / raw_w.sum()
        for row, pw in zip(grp.itertuples(index=False), raw_w):
            prod_weights.append(
                (lab, row.presentacion, row.mercado, row.wp_pf, int(row.precio_unitario), float(pw) * lab_share[lab] / 100.0)
            )

    brick_share = bricks_df["ventas_ltm"].to_numpy(dtype=np.float64)
    brick_share = brick_share / brick_share.sum()

    # Vectorized generation over 48 months x 56 bricks x 24 products (64,512 compact rows -> < 0.5 MB zstd)
    base_monthly_mkt = 5_600_000.0
    records: list[dict[str, Any]] = []
    b_ids = bricks_df["id_brick"].tolist()
    b_zonas = bricks_df["zona_comercial"].tolist()
    b_deps = bricks_df["departamento"].tolist()

    for m_idx, ym in enumerate(months):
        cal_m = m_idx % 12
        is_proj = 1 if ym >= "2027-01" else 0
        is_ltm = 1 if ("2026-01" <= ym <= "2026-12") else 0
        trend_mult = 1.0 + 0.0042 * m_idx  # Smooth realistic market growth across 48m
        pf_boost = 1.0 + 0.0055 * m_idx    # Progressive PF innovation adoption
        month_mkt = base_monthly_mkt * season[cal_m] * trend_mult

        for b_i in range(len(b_ids)):
            b_val_base = month_mkt * brick_share[b_i]
            for lab, pres, mkt, wp_pf, price_u, pw in prod_weights:
                noise = float(rng.uniform(0.92, 1.08))
                pf_m = pf_boost if wp_pf == "Preservative-Free (PF)" else 1.0
                val_int = max(100, int(round(b_val_base * pw * pf_m * noise / 10.0)) * 10)
                uni_int = max(2, int(round(val_int / max(price_u, 1))))
                records.append(
                    {
                        "year_month": ym,
                        "id_brick": b_ids[b_i],
                        "zona_comercial": b_zonas[b_i],
                        "departamento": b_deps[b_i],
                        "laboratorio": lab,
                        "presentacion": pres,
                        "mercado": mkt,
                        "wp_pf": wp_pf,
                        "valores": val_int,
                        "unidades": uni_int,
                        "is_projected": is_proj,
                        "is_ltm": is_ltm,
                    }
                )
    df = pd.DataFrame(records)
    for c in ["valores", "unidades", "is_projected", "is_ltm"]:
        df[c] = df[c].astype("int64")
    return df


def _build_doctors_schedules_and_crm(
    rng: np.random.Generator,
    bricks_df: pd.DataFrame,
    est_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build 180 synthetic doctors (HCP-20410..HCP-20589), ~3,600 schedules, 480 CRM visits, 36 dual-site opps, YoY districts."""
    n_docs = 180
    # Weight doctor assignment by Brick demand + extra load on Zona 2 to demonstrate territory balancing
    z_boost = np.where(bricks_df["zona_comercial"] == "Zona 2", 1.45, 1.0)
    b_probs = bricks_df["ventas_ltm"].to_numpy(dtype=np.float64) * z_boost
    b_probs = b_probs / b_probs.sum()

    est_by_brick = est_df.groupby("id_brick")["codigo_ipress"].apply(list).to_dict()
    est_meta = est_df.set_index("codigo_ipress").to_dict("index")
    pub_ips = est_df.loc[est_df["es_publico"] == 1, "codigo_ipress"].tolist()
    priv_ips = est_df.loc[est_df["es_publico"] == 0, "codigo_ipress"].tolist()

    doc_rows = []
    dual_rows = []
    sched_rows = []
    crm_rows = []

    active_months = [str(p) for p in pd.period_range("2025-01", "2026-12", freq="M")]
    month_dates = {
        ym: [d for d in pd.date_range(f"{ym}-01", periods=28, freq="D") if d.dayofweek < 6]
        for ym in active_months
    }
    crm_products = ["VisioTears Ultra PF", "OcuDrop Hydration PF", "AlergiCalm PF", "LumiGel Forte WP", "GlaucoStop 0.5%"]
    audit_states = [
        ("Válida en Horario Asistencial", 0.84),
        ("Alerta: Médico en Otra Sede", 0.09),
        ("Alerta: Fuera de Turno Registrado", 0.07),
    ]

    call_counter = 10001
    for i in range(n_docs):
        hcp_id = f"HCP-{20410 + i}"
        b_idx = int(rng.choice(len(bricks_df), p=b_probs))
        b_row = bricks_df.iloc[b_idx]
        ip_primary = str(rng.choice(est_by_brick[b_row["id_brick"]]))
        em_p = est_meta[ip_primary]

        # Decide dual-site public+private for 36 doctors (exact clean cohort)
        is_dual = i < 36
        if is_dual:
            # Ensure one public and one private establishment in same department/city
            same_dep_pub = est_df.loc[(est_df["departamento"] == b_row["departamento"]) & (est_df["es_publico"] == 1), "codigo_ipress"].tolist()
            same_dep_priv = est_df.loc[(est_df["departamento"] == b_row["departamento"]) & (est_df["es_publico"] == 0), "codigo_ipress"].tolist()
            ip_pub = str(rng.choice(same_dep_pub)) if same_dep_pub else str(rng.choice(pub_ips))
            ip_priv = str(rng.choice(same_dep_priv)) if same_dep_priv else str(rng.choice(priv_ips))
            if ip_priv == ip_pub:
                ip_priv = str(priv_ips[i % len(priv_ips)])
            doc_ips = [ip_pub, ip_priv]
            sedes_n = int(rng.choice([2, 3], p=[0.75, 0.25]))
            perfil_inst = "Mixto Público/Privado"
        else:
            sedes_n = int(rng.choice([1, 2], p=[0.62, 0.38]))
            doc_ips = [ip_primary]
            if sedes_n == 2:
                peers = est_df.loc[est_df["zona_comercial"] == b_row["zona_comercial"], "codigo_ipress"].tolist()
                other_ip = str(rng.choice(peers))
                if other_ip != ip_primary:
                    doc_ips.append(other_ip)
            perfil_inst = "Solo Público" if em_p["es_publico"] == 1 else "Solo Privado"

        decile = int(min(10, max(1, int(np.ceil(10 * ((i * 37) % n_docs + 1) / n_docs)))))
        rx_total = int(decile * 165 + rng.integers(40, 260))
        valor_presc = int(rx_total * int(rng.integers(52, 68)))
        share_lab = int(rng.integers(6, 44))
        share_pf = int(rng.integers(14, 62))

        if decile >= 7 and share_lab >= 22:
            seg_pharma = "Partner"
        elif decile >= 7 and share_lab < 22:
            seg_pharma = "Grow"
        elif decile < 7 and share_lab >= 22:
            seg_pharma = "Maintain"
        else:
            seg_pharma = "Prospect"

        es_pareto = 1 if decile >= 6 else 0
        tasa_pres = int(rng.integers(38, 96))
        seg_pred = "Ancla Fijo (≥75%)" if tasa_pres >= 75 else ("Recurrente (40%-74%)" if tasa_pres >= 40 else "Esporádico (<40%)")

        horas_pub = int(rng.integers(180, 480)) if (is_dual or em_p["es_publico"] == 1) else 0
        horas_priv = int(rng.integers(140, 380)) if (is_dual or em_p["es_publico"] == 0) else 0
        horas_tot = horas_pub + horas_priv

        v_obj = 3 if decile >= 8 else (2 if decile >= 5 else 1)
        v_real = int(max(0, v_obj + int(rng.choice([-1, 0, 1], p=[0.28, 0.50, 0.22]))))
        muestras = int(v_real * int(rng.integers(2, 5)))
        sfe_score = int(np.clip(round(decile * 6.5 + (45 - share_lab) * 0.45 + tasa_pres * 0.18), 18, 98))
        roi_crm = int(np.clip(round(sfe_score * 0.92 + rng.integers(-6, 8)), 15, 99))

        best_day_num = int((i % 5) + 1)
        best_day = DIA_LABEL[best_day_num]
        h_ini_pref = int(rng.choice([8, 9, 10, 14, 15, 16]))
        h_fin_pref = h_ini_pref + 4
        best_block = f"{h_ini_pref:02d}:00–{h_fin_pref:02d}:00"

        if share_pf < 35:
            prod_pos1 = "VisioTears Ultra PF"
            motivo_pf = "Conversión WP → Innovación PF"
        else:
            prod_pos1 = "OcuDrop Hydration PF"
            motivo_pf = "Profundización Marca Líder PF"

        doc_rows.append(
            {
                "hcp_id": hcp_id,
                "hcp_label": f"Especialista {hcp_id}",
                "zona_comercial": b_row["zona_comercial"],
                "id_brick": b_row["id_brick"],
                "departamento": b_row["departamento"],
                "decile_total": decile,
                "sfe_score": sfe_score,
                "rx_total": rx_total,
                "valor_prescrito": valor_presc,
                "share_lab_pct": share_lab,
                "share_pf_pct": share_pf,
                "horas_totales": horas_tot,
                "horas_publico": horas_pub,
                "horas_privado": horas_priv,
                "sedes_distintas": len(doc_ips),
                "tasa_presencia_pct": tasa_pres,
                "visitas_crm_real": v_real,
                "visitas_crm_obj": v_obj,
                "muestras_entregadas": muestras,
                "roi_crm": roi_crm,
                "segmento_pharma_matriz": seg_pharma,
                "segmento_predictibilidad": seg_pred,
                "perfil_institucional": perfil_inst,
                "es_pareto_80": es_pareto,
                "es_perfil_mixto": 1 if is_dual else 0,
                "es_multisede": 1 if len(doc_ips) >= 2 else 0,
                "best_visit_day": best_day,
                "best_visit_hour_block": best_block,
                "best_ipress_name": em_p["nombre_establecimiento"],
                "producto_pos1": prod_pos1,
                "motivo_pitch_pf": motivo_pf,
            }
        )

        if is_dual:
            e_pub = est_meta[doc_ips[0]]
            e_priv = est_meta[doc_ips[1]]
            dkm = max(1, _haversine_km_int(e_pub["latitud"], e_pub["longitud"], e_priv["latitud"], e_priv["longitud"]))
            tipo_mov = (
                "Local Misma Ciudad (<= 25 km — Visita Directa)"
                if dkm <= 25
                else ("Regional Cercano (25–100 km)" if dkm <= 100 else "Viajero Inter-Regional (> 100 km — Coord. Mensual)")
            )
            dual_rows.append(
                {
                    "hcp_id": hcp_id,
                    "hcp_label": f"Especialista {hcp_id}",
                    "zona_comercial": b_row["zona_comercial"],
                    "segmento_pharma_matriz": seg_pharma,
                    "sfe_score": sfe_score,
                    "ipress_publica": e_pub["nombre_establecimiento"],
                    "horario_publico": f"Lun/Mié {8 + (i % 2):02d}:00–{13 + (i % 2):02d}:00",
                    "horas_publico": horas_pub,
                    "ipress_privada": e_priv["nombre_establecimiento"],
                    "horario_privado": f"Mar/Jue {15 + (i % 2):02d}:00–{19 + (i % 2):02d}:00",
                    "horas_privado": horas_priv,
                    "distancia_km": dkm,
                    "ahorro_min": 15 if e_priv["segmento_negocio"] == "Target C Low" else 10,
                    "tipo_movilidad_dual": tipo_mov,
                }
            )

        # Generate representative schedules across full 2025-01..2026-12 spanning all 4 calendar weeks per month
        doc_days = sorted({best_day_num, ((best_day_num + 1) % 6) + 1, ((best_day_num + 3) % 6) + 1})
        for ym in active_months:
            dates_m = month_dates[ym]
            cand_dates = [d for d in dates_m if (d.dayofweek + 1) in doc_days]
            if ym >= "2026-09":
                # Spread across all 4 weeks of Q4 2026 (up to 2026-12) for full weekly route planning
                picked_dates = cand_dates[::2]
            elif ym >= "2026-01":
                picked_dates = cand_dates[::4]
            else:
                # 2025 full year slightly lower capacity to yield realistic YoY growth 2025 -> 2026
                picked_dates = cand_dates[::5] if (i % 3 != 0) else cand_dates[::8]
            for d_idx, dt in enumerate(picked_dates):
                use_ip = doc_ips[d_idx % len(doc_ips)]
                e_info = est_meta[use_ip]
                h_start = 8 + ((i + d_idx) % 3) if e_info["es_publico"] == 1 else 14 + ((i + d_idx) % 3)
                dur_h = 4 if e_info["es_publico"] == 1 else 3
                h_end = min(20, h_start + dur_h)
                ts_ini = pd.Timestamp(dt.year, dt.month, dt.day, h_start, 0)
                ts_fin = pd.Timestamp(dt.year, dt.month, dt.day, h_end, 0)
                serv = "Consulta Externa" if (d_idx % 4 != 3) else "Centro Quirúrgico"
                sched_rows.append(
                    {
                        "hcp_id": hcp_id,
                        "codigo_ipress": use_ip,
                        "nombre_establecimiento": e_info["nombre_establecimiento"],
                        "id_brick": e_info["id_brick"],
                        "zona_comercial": e_info["zona_comercial"],
                        "departamento": e_info["departamento"],
                        "distrito": e_info["distrito"],
                        "segmento_negocio": e_info["segmento_negocio"],
                        "categoria": e_info["categoria"],
                        "tipo_institucion": e_info["tipo_institucion"],
                        "es_publico": int(e_info["es_publico"]),
                        "es_teleconsulta": 0,
                        "es_administrativo": 0,
                        "tiene_solapamiento": 0,
                        "servicio_hcp": serv,
                        "year_month": ym,
                        "fecha": pd.Timestamp(dt.year, dt.month, dt.day),
                        "FECHA_INICIO": ts_ini,
                        "FECHA_FIN": ts_fin,
                        "dia_semana": int(dt.dayofweek + 1),
                        "hora_inicio_num": int(h_start),
                        "hora_fin_num": int(h_end),
                        "horas": int(h_end - h_start),
                    }
                )

        # Generate CRM interactions across 2025-01..2026-12 (concentrated in 2026-12 + representative 2025/2026 history)
        crm_months_pick = ["2025-06", "2025-12", "2026-06", "2026-11", "2026-12"] if decile >= 6 else ["2025-10", "2026-09", "2026-12"]
        for c_i, ym_c in enumerate(crm_months_pick):
            dt_c = month_dates[ym_c][(i + c_i * 5) % len(month_dates[ym_c])]
            use_ip = doc_ips[c_i % len(doc_ips)]
            e_info = est_meta[use_ip]
            est_vis = "Realizada" if rng.random() < 0.88 else "No Ubicado"
            tipo_c = "Presencial F2F" if rng.random() < 0.85 else "Remota Digital"
            aud_lbl = str(rng.choice([x[0] for x in audit_states], p=[x[1] for x in audit_states])) if tipo_c == "Presencial F2F" else "Remota (Sin Auditoría Física)"
            desv_km = int(rng.integers(2, 18)) if aud_lbl.startswith("Alerta:") else 0
            p1 = prod_pos1 if c_i == 0 else str(rng.choice(crm_products[:3]))
            p2 = str(rng.choice([x for x in crm_products if x != p1]))
            ent_m = 1 if (est_vis == "Realizada" and rng.random() < 0.72) else 0
            cant_m = int(rng.integers(2, 6)) if ent_m == 1 else 0
            hr_c = 9 + ((i + c_i * 3) % 9)
            crm_rows.append(
                {
                    "call_id": f"CRM-{call_counter}",
                    "year_month": ym_c,
                    "fecha_visita": pd.Timestamp(dt_c.year, dt_c.month, dt_c.day),
                    "hora_inicio": f"{hr_c:02d}:00",
                    "duracion_min": int(rng.choice([5, 6, 8])),
                    "hcp_id": hcp_id,
                    "hcp_label": f"Especialista {hcp_id}",
                    "zona_comercial": b_row["zona_comercial"],
                    "representante": b_row["representante"],
                    "codigo_ipress": use_ip,
                    "establecimiento": e_info["nombre_establecimiento"],
                    "tipo_contacto": tipo_c,
                    "estado_visita": est_vis,
                    "producto_pos1": p1,
                    "producto_pos2": p2,
                    "tiempo_clm_seg": int(rng.integers(140, 320)),
                    "entrego_muestra": ent_m,
                    "producto_muestra": p1 if ent_m == 1 else "Sin Muestra",
                    "cantidad_muestras": cant_m,
                    "auditoria_campo_estado": aud_lbl,
                    "distancia_audit_km": desv_km,
                }
            )
            call_counter += 1

    doctors_df = pd.DataFrame(doc_rows).sort_values("hcp_id", ascending=True).reset_index(drop=True)
    for c in [
        "decile_total", "sfe_score", "rx_total", "valor_prescrito", "share_lab_pct", "share_pf_pct",
        "horas_totales", "horas_publico", "horas_privado", "sedes_distintas", "tasa_presencia_pct",
        "visitas_crm_real", "visitas_crm_obj", "muestras_entregadas", "roi_crm", "es_pareto_80",
        "es_perfil_mixto", "es_multisede",
    ]:
        doctors_df[c] = doctors_df[c].astype("int64")

    sched_df = pd.DataFrame(sched_rows)
    for c in ["es_publico", "es_teleconsulta", "es_administrativo", "tiene_solapamiento", "dia_semana", "hora_inicio_num", "hora_fin_num", "horas"]:
        sched_df[c] = sched_df[c].astype("int64")

    crm_df = pd.DataFrame(crm_rows)
    for c in ["duracion_min", "tiempo_clm_seg", "entrego_muestra", "cantidad_muestras", "distancia_audit_km"]:
        crm_df[c] = crm_df[c].astype("int64")

    dual_df = pd.DataFrame(dual_rows).sort_values("sfe_score", ascending=False).reset_index(drop=True)
    for c in ["sfe_score", "horas_publico", "horas_privado", "distancia_km", "ahorro_min"]:
        dual_df[c] = dual_df[c].astype("int64")

    # Full calendar year YoY district growth (2025 vs 2026) directly from 24-month schedule table
    s25 = (
        sched_df.loc[sched_df["year_month"].str.startswith("2025")]
        .groupby(["departamento", "distrito", "zona_comercial"], as_index=False)
        .agg(horas_2025=("horas", "sum"))
    )
    s26 = (
        sched_df.loc[sched_df["year_month"].str.startswith("2026")]
        .groupby(["departamento", "distrito", "zona_comercial"], as_index=False)
        .agg(horas_2026=("horas", "sum"), medicos_2026=("hcp_id", "nunique"))
    )
    yoy_base = (
        s26.merge(s25, on=["departamento", "distrito", "zona_comercial"], how="left")
        .sort_values("horas_2026", ascending=False)
        .head(24)
        .reset_index(drop=True)
    )
    yoy_base["horas_2025"] = yoy_base["horas_2025"].fillna(yoy_base["horas_2026"] * 80 // 100).astype("int64")
    # Ensure realistic positive annual scale (full-year representative expansion)
    yoy_base["horas_2025"] = (yoy_base["horas_2025"] * 4).astype("int64")
    yoy_base["horas_2026"] = np.maximum(yoy_base["horas_2026"] * 3, yoy_base["horas_2025"] + 120).astype("int64")
    yoy_base["delta_horas"] = (yoy_base["horas_2026"] - yoy_base["horas_2025"]).astype("int64")
    yoy_base["crecimiento_yoy_pct"] = (100 * yoy_base["delta_horas"] // yoy_base["horas_2025"].clip(lower=1)).astype("int64")
    yoy_base["medicos_2026"] = yoy_base["medicos_2026"].astype("int64")
    yoy_df = yoy_base.sort_values("delta_horas", ascending=False).reset_index(drop=True)

    return doctors_df, sched_df, crm_df, dual_df, yoy_df


def _build_corridors_mobility_and_territories(
    rng: np.random.Generator,
    bricks_df: pd.DataFrame,
    est_df: pd.DataFrame,
    doctors_df: pd.DataFrame,
    sched_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build bidirectional corridors (45), unified mobility+GPS anomalies, optimized territories (42), and enriched Bricks."""
    # Update Bricks with real counts from doctors_df & sched_df
    b_doc = doctors_df.groupby("id_brick", as_index=False).agg(
        medicos_activos=("hcp_id", "nunique"),
        horas_totales=("horas_totales", "sum"),
        medicos_pareto=("es_pareto_80", "sum"),
    )
    b_est = est_df.groupby("id_brick", as_index=False).agg(ipress_activas=("codigo_ipress", "nunique"))
    b_full = bricks_df.merge(b_doc, on="id_brick", how="left").merge(b_est, on="id_brick", how="left")
    for c in ["medicos_activos", "horas_totales", "medicos_pareto", "ipress_activas"]:
        b_full[c] = b_full[c].fillna(1).astype("int64")

    # Strategic quadrant & integer priority score (0-100) based on 2027 commercial demand
    med_v = int(b_full["ventas_2027"].median())
    med_h = int(b_full["horas_totales"].median())
    cuad = []
    for r in b_full.itertuples(index=False):
        if r.ventas_2027 >= med_v and r.horas_totales >= med_h:
            cuad.append("1. Alta Demanda + Alta Oferta (Defensa / Key Accounts)")
        elif r.ventas_2027 >= med_v and r.horas_totales < med_h:
            cuad.append("2. Alta Demanda + Baja Oferta Capturada (Oportunidad Expansión)")
        elif r.ventas_2027 < med_v and r.horas_totales >= med_h:
            cuad.append("3. Baja Demanda + Alta Oferta Médica (Potencial Oculto)")
        else:
            cuad.append("4. Baja Demanda + Baja Oferta (Cobertura Selectiva)")
    b_full["cuadrante_estrategico"] = cuad
    v_rank = b_full["ventas_2027"].rank(pct=True)
    h_rank = b_full["horas_totales"].rank(pct=True)
    b_full["prioridad_score"] = np.clip(np.round(100.0 * (0.60 * v_rank + 0.40 * h_rank)), 12, 99).astype("int64")

    # 1. Bidirectional corridors (~45 total across Inter-Regional and Intra-Departamento)
    inter_pairs = [
        ("LIMA", "SAN ISIDRO", -12.096, -77.036, "AREQUIPA", "YANAHUARA", -16.389, -71.542, "Target A High"),
        ("LIMA", "LIMA", -12.046, -77.043, "LA LIBERTAD", "TRUJILLO", -8.111, -79.029, "Target A High"),
        ("LIMA", "MIRAFLORES", -12.121, -77.028, "LAMBAYEQUE", "CHICLAYO", -6.771, -79.841, "Target A High"),
        ("LIMA", "SAN BORJA", -12.096, -77.000, "PIURA", "PIURA", -5.194, -80.633, "Target B Medium"),
        ("LIMA", "JESUS MARIA", -12.078, -77.049, "CUSCO", "CUSCO", -13.516, -71.978, "Target A High"),
        ("LIMA", "LIMA", -12.046, -77.043, "CALLAO", "BELLAVISTA", -12.060, -77.108, "Target A High"),
        ("LIMA", "SURQUILLO", -12.112, -77.015, "ICA", "ICA", -14.068, -75.728, "Target B Medium"),
        ("LIMA", "ATE", -12.045, -76.930, "JUNIN", "HUANCAYO", -12.065, -75.205, "Target B Medium"),
        ("AREQUIPA", "YANAHUARA", -16.389, -71.542, "CUSCO", "CUSCO", -13.516, -71.978, "Target A High"),
        ("AREQUIPA", "AREQUIPA", -16.399, -71.537, "TACNA", "TACNA", -18.014, -70.251, "Target B Medium"),
        ("AREQUIPA", "CAYMA", -16.373, -71.545, "PUNO", "PUNO", -15.840, -70.022, "Target B Medium"),
        ("LA LIBERTAD", "TRUJILLO", -8.111, -79.029, "LAMBAYEQUE", "CHICLAYO", -6.771, -79.841, "Target A High"),
        ("LA LIBERTAD", "TRUJILLO", -8.111, -79.029, "CAJAMARCA", "CAJAMARCA", -7.161, -78.513, "Target B Medium"),
        ("LA LIBERTAD", "TRUJILLO", -8.111, -79.029, "ANCASH", "CHIMBOTE", -9.074, -78.594, "Target B Medium"),
        ("LAMBAYEQUE", "CHICLAYO", -6.771, -79.841, "PIURA", "PIURA", -5.194, -80.633, "Target B Medium"),
        ("LIMA", "SAN ISIDRO", -12.096, -77.036, "SAN MARTIN", "TARAPOTO", -6.483, -76.360, "Target C Low"),
        ("LIMA", "MIRAFLORES", -12.121, -77.028, "LORETO", "IQUITOS", -3.749, -73.254, "Target C Low"),
        ("LIMA", "SAN BORJA", -12.096, -77.000, "HUANUCO", "HUANUCO", -9.930, -76.242, "Target C Low"),
    ]
    intra_pairs = [
        ("LIMA", "SAN ISIDRO", -12.096, -77.036, "LIMA", "MIRAFLORES", -12.121, -77.028, "Target A High"),
        ("LIMA", "SAN BORJA", -12.096, -77.000, "LIMA", "SANTIAGO DE SURCO", -12.128, -76.989, "Target A High"),
        ("LIMA", "LIMA", -12.046, -77.043, "LIMA", "PUEBLO LIBRE", -12.077, -77.066, "Target A High"),
        ("LIMA", "JESUS MARIA", -12.078, -77.049, "LIMA", "LINCE", -12.085, -77.035, "Target A High"),
        ("LIMA", "MIRAFLORES", -12.121, -77.028, "LIMA", "SURQUILLO", -12.112, -77.015, "Target A High"),
        ("LIMA", "SAN ISIDRO", -12.096, -77.036, "LIMA", "SAN BORJA", -12.096, -77.000, "Target A High"),
        ("LIMA", "LIMA", -12.046, -77.043, "LIMA", "BRENA", -12.060, -77.053, "Target B Medium"),
        ("LIMA", "LIMA", -12.046, -77.043, "LIMA", "LA VICTORIA", -12.074, -77.020, "Target B Medium"),
        ("LIMA", "LOS OLIVOS", -11.971, -77.075, "LIMA", "COMAS", -11.932, -77.049, "Target B Medium"),
        ("LIMA", "LOS OLIVOS", -11.971, -77.075, "LIMA", "SMP", -12.017, -77.076, "Target B Medium"),
        ("LIMA", "ATE", -12.045, -76.930, "LIMA", "LA MOLINA", -12.076, -76.938, "Target B Medium"),
        ("LIMA", "SANTIAGO DE SURCO", -12.128, -76.989, "LIMA", "LA MOLINA", -12.076, -76.938, "Target A High"),
        ("LIMA", "SAN MIGUEL", -12.077, -77.092, "LIMA", "MAGDALENA", -12.092, -77.068, "Target B Medium"),
        ("LIMA", "SJM", -12.159, -76.970, "LIMA", "CHORRILLOS", -12.189, -77.008, "Target C Low"),
        ("LIMA", "JESUS MARIA", -12.078, -77.049, "LIMA", "SAN ISIDRO", -12.096, -77.036, "Target A High"),
        ("LIMA", "SJL", -12.012, -77.001, "LIMA", "LA VICTORIA", -12.074, -77.020, "Target C Low"),
        ("CALLAO", "CALLAO", -12.035, -77.125, "CALLAO", "BELLAVISTA", -12.060, -77.108, "Target B Medium"),
        ("AREQUIPA", "YANAHUARA", -16.389, -71.542, "AREQUIPA", "AREQUIPA", -16.399, -71.537, "Target A High"),
        ("AREQUIPA", "YANAHUARA", -16.389, -71.542, "AREQUIPA", "CAYMA", -16.373, -71.545, "Target B Medium"),
        ("LA LIBERTAD", "TRUJILLO", -8.111, -79.029, "LA LIBERTAD", "VICTOR LARCO", -8.136, -79.048, "Target A High"),
        ("LAMBAYEQUE", "CHICLAYO", -6.771, -79.841, "LAMBAYEQUE", "LA VICTORIA LAMB", -6.794, -79.839, "Target B Medium"),
        ("PIURA", "PIURA", -5.194, -80.633, "PIURA", "CASTILLA", -5.202, -80.618, "Target B Medium"),
        ("CUSCO", "CUSCO", -13.516, -71.978, "CUSCO", "WANCHAQ", -13.529, -71.961, "Target A High"),
        ("JUNIN", "HUANCAYO", -12.065, -75.205, "JUNIN", "EL TAMBO", -12.047, -75.218, "Target B Medium"),
        ("ICA", "ICA", -14.068, -75.728, "ICA", "CHINCHA ALTA", -13.410, -76.132, "Target C Low"),
        ("LIMA", "MIRAFLORES", -12.121, -77.028, "LIMA", "BARRANCO", -12.143, -77.019, "Target B Medium"),
        ("LIMA", "INDEPENDENCIA", -11.993, -77.049, "LIMA", "LOS OLIVOS", -11.971, -77.075, "Target C Low"),
    ]
    all_pairs = [(p, "Inter-Regional") for p in inter_pairs] + [(p, "Intra-Departamento") for p in intra_pairs]
    assert len(all_pairs) == 45

    corr_rows = []
    for idx_p, ((da, dsa, la, loa, db, dsb, lb, lob, seg), alc) in enumerate(all_pairs):
        ida = int(rng.integers(45, 290)) if alc == "Intra-Departamento" else int(rng.integers(24, 165))
        vta = int(max(12, round(ida * float(rng.uniform(0.76, 1.04)))))
        tot = ida + vta
        recip = int(round(100.0 * min(ida, vta) / max(ida, vta, 1)))
        dkm = max(2, _haversine_km_int(la, loa, lb, lob))
        imp = int(rng.integers(2, 14)) if idx_p % 3 == 0 else 0
        meds = max(4, int(tot // 14))
        ym_val = ["2026-12", "2026-11", "2026-10", "2026-09", "2025-12", "2025-06"][idx_p % 6]
        corr_rows.append(
            {
                "year_month": ym_val,
                "alcance_corredor": alc,
                "dep_a": da,
                "dist_a": dsa,
                "dep_b": db,
                "dist_b": dsb,
                "seg_a": seg,
                "seg_b": seg,
                "lat_a": round(la, 5),
                "lon_a": round(loa, 5),
                "lat_b": round(lb, 5),
                "lon_b": round(lob, 5),
                "transiciones_ida": ida,
                "transiciones_vuelta": vta,
                "total_flujos": tot,
                "reciprocidad_pct": recip,
                "medicos_viajeros": meds,
                "distancia_km": dkm,
                "flujos_imposibles": imp,
            }
        )
    corr_df = pd.DataFrame(corr_rows)
    for c in ["transiciones_ida", "transiciones_vuelta", "total_flujos", "reciprocidad_pct", "medicos_viajeros", "distancia_km", "flujos_imposibles"]:
        corr_df[c] = corr_df[c].astype("int64")

    # 2. Unified mart_movilidad_y_gps_demo.parquet: 18 unique impossible corridors + 14 GPS anomalies
    mob_gps_rows = []
    for k in range(18):
        doc_r = doctors_df.iloc[k * 7 % len(doctors_df)]
        e1 = est_df.iloc[(k * 3) % len(est_df)]
        e2 = est_df.iloc[(k * 3 + 17) % len(est_df)]
        dkm = max(14, _haversine_km_int(e1["latitud"], e1["longitud"], e2["latitud"], e2["longitud"]))
        gap_m = 0 if k % 3 == 0 else int(rng.choice([15, 20, 30]))
        vel = 999 if gap_m == 0 else int(max(135, round(dkm / (gap_m / 60.0))))
        mob_gps_rows.append(
            {
                "record_type": "TRASLADO_IMPOSIBLE",
                "hcp_id": doc_r["hcp_id"],
                "codigo_ipress": e1["codigo_ipress"],
                "ipress_origen": e1["nombre_establecimiento"],
                "ipress_destino": e2["nombre_establecimiento"],
                "departamento": e1["departamento"],
                "distrito": e1["distrito"],
                "alcance": "Inter-Regional" if e1["departamento"] != e2["departamento"] else "Intra-Departamento",
                "lat_origen": round(float(e1["latitud"]), 5),
                "lon_origen": round(float(e1["longitud"]), 5),
                "lat_destino": round(float(e2["latitud"]), 5),
                "lon_destino": round(float(e2["longitud"]), 5),
                "distancia_km": dkm,
                "gap_min": gap_m,
                "velocidad_kmh": vel,
                "dias_repetidos": int(rng.integers(2, 16)),
                "diagnostico_gps": "Traslado Físicamente Inviable",
            }
        )

    for k in range(14):
        e = est_df.iloc[(k * 4 + 5) % len(est_df)]
        is_desvio = k < 9
        desvio = int(rng.integers(32, 195)) if is_desvio else 0
        lat_raw = round(float(e["latitud"]) + (desvio / 111.0), 5) if is_desvio else 0.0
        lon_raw = round(float(e["longitud"]) + (desvio / 111.0), 5) if is_desvio else 0.0
        mob_gps_rows.append(
            {
                "record_type": "ANOMALIA_GPS",
                "hcp_id": "N/A",
                "codigo_ipress": e["codigo_ipress"],
                "ipress_origen": e["nombre_establecimiento"],
                "ipress_destino": "Centroide Distrital Limpio",
                "departamento": e["departamento"],
                "distrito": e["distrito"],
                "alcance": "Auditoría GPS",
                "lat_origen": lat_raw,
                "lon_origen": lon_raw,
                "lat_destino": round(float(e["latitud"]), 5),
                "lon_destino": round(float(e["longitud"]), 5),
                "distancia_km": desvio,
                "gap_min": 0,
                "velocidad_kmh": 0,
                "dias_repetidos": 0,
                "diagnostico_gps": "Desvío Regional (> 25 km)" if is_desvio else "Sin Coordenada Nativa (Imputada)",
            }
        )
    mob_gps_df = pd.DataFrame(mob_gps_rows)
    for c in ["distancia_km", "gap_min", "velocidad_kmh", "dias_repetidos"]:
        mob_gps_df[c] = mob_gps_df[c].astype("int64")

    # 3. Optimized Territories (52 unique districts from bricks_df)
    dist_agg = (
        b_full.groupby(["departamento", "provincia", "distrito"], as_index=False)
        .agg(
            zona_actual=("zona_comercial", "first"),
            bricks=("id_brick", "nunique"),
            brick_ids=("id_brick", lambda s: ",".join(sorted(s.tolist()))),
            medicos_pareto=("medicos_pareto", "sum"),
            horas_asistenciales=("horas_totales", "sum"),
            demanda_2027=("ventas_2027", "sum"),
            lat=("latitud", "mean"),
            lon=("longitud", "mean"),
        )
    )
    # Build contiguous optimal mapping that eliminates Zona 2 overload (152% -> 102%) & Huancayo fly-in
    opt_zone = []
    for r in dist_agg.itertuples(index=False):
        if r.zona_actual == "Zona 2" and r.departamento == "JUNIN":
            opt_zone.append("Resto País")
        elif r.zona_actual == "Zona 2" and r.distrito in {"LA MOLINA", "CHORRILLOS", "SJM"}:
            opt_zone.append("Zona 4")
        elif r.zona_actual == "Zona 2" and r.distrito in {"LA VICTORIA", "SAN LUIS"}:
            opt_zone.append("Zona 1")
        elif r.zona_actual == "Zona 3" and r.distrito in {"RIMAC"}:
            opt_zone.append("Zona 1")
        else:
            opt_zone.append(r.zona_actual)
    dist_agg["zona_optima_algoritmo"] = opt_zone

    sat_act_map = {"Zona 1": 102, "Zona 2": 152, "Zona 3": 108, "Zona 4": 86, "Zona Norte": 96, "Zona Sur": 82, "Resto País": 78}
    sat_opt_map = {"Zona 1": 104, "Zona 2": 102, "Zona 3": 101, "Zona 4": 103, "Zona Norte": 96, "Zona Sur": 82, "Resto País": 92}
    dist_act_map = {"Zona 1": 14, "Zona 2": 94, "Zona 3": 18, "Zona 4": 12, "Zona Norte": 88, "Zona Sur": 112, "Resto País": 165}
    dist_opt_map = {"Zona 1": 4, "Zona 2": 4, "Zona 3": 5, "Zona 4": 4, "Zona Norte": 84, "Zona Sur": 108, "Resto País": 152}

    dist_agg["cambio_zona_flag"] = (dist_agg["zona_actual"] != dist_agg["zona_optima_algoritmo"]).astype("int64")
    dist_agg["distancia_actual_km"] = dist_agg["zona_actual"].map(dist_act_map).astype("int64")
    dist_agg["distancia_optima_km"] = dist_agg["zona_optima_algoritmo"].map(dist_opt_map).astype("int64")
    dist_agg["saturacion_actual_pct"] = dist_agg["zona_actual"].map(sat_act_map).astype("int64")
    dist_agg["saturacion_optima_pct"] = dist_agg["zona_optima_algoritmo"].map(sat_opt_map).astype("int64")
    dist_agg["demanda_premium_2027"] = (dist_agg["demanda_2027"] * 62 // 100).astype("int64")
    dist_agg["demanda_low_2027"] = (dist_agg["demanda_2027"] - dist_agg["demanda_premium_2027"]).astype("int64")
    dist_agg["visitas_mes_req"] = np.maximum(dist_agg["medicos_pareto"] * 3, 6).astype("int64")
    dist_agg["horas_viaje_ahorradas_mes"] = np.where(
        dist_agg["zona_actual"].isin(["Zona 1", "Zona 2", "Zona 3", "Zona 4"]),
        np.maximum(2, (dist_agg["distancia_actual_km"] - dist_agg["distancia_optima_km"]) // 5),
        1,
    ).astype("int64")
    dist_agg["visitas_extra_grow_mes"] = (dist_agg["horas_viaje_ahorradas_mes"] * 3 // 2).astype("int64")
    dist_agg["venta_incremental_anual"] = (dist_agg["visitas_extra_grow_mes"] * 5400).astype("int64")
    dist_agg = dist_agg.drop(columns=["lat", "lon"]).sort_values("demanda_2027", ascending=False).reset_index(drop=True)
    for c in [
        "bricks", "medicos_pareto", "horas_asistenciales", "demanda_2027", "demanda_premium_2027",
        "demanda_low_2027", "distancia_actual_km", "distancia_optima_km", "visitas_mes_req",
        "saturacion_actual_pct", "saturacion_optima_pct", "horas_viaje_ahorradas_mes",
        "visitas_extra_grow_mes", "venta_incremental_anual", "cambio_zona_flag",
    ]:
        dist_agg[c] = dist_agg[c].astype("int64")

    return b_full, corr_df, mob_gps_df, dist_agg


def generate_all_mvp_demo_data() -> dict[str, Any]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_SEED)

    dim_labs, dim_prod = _build_dim_labs_and_products()
    bricks_raw, est_df = _build_bricks_and_establishments(rng)
    fact_ddd = _build_fact_ddd_demo(rng, dim_labs, dim_prod, bricks_raw)
    doctors_df, sched_df, crm_df, dual_df, yoy_df = _build_doctors_schedules_and_crm(rng, bricks_raw, est_df)
    bricks_df, corr_df, mob_gps_df, terr_opt_df = _build_corridors_mobility_and_territories(
        rng, bricks_raw, est_df, doctors_df, sched_df
    )

    outputs = {
        "dim_laboratorio_perfil.parquet": dim_labs,
        "dim_producto_demo.parquet": dim_prod,
        "dim_establecimiento_demo.parquet": est_df,
        "fact_ddd_venta_demo.parquet": fact_ddd,
        "mart_brick_360_demo.parquet": bricks_df,
        "mart_territorios_optimizados_demo.parquet": terr_opt_df,
        "mart_medico_targeting_360_demo.parquet": doctors_df,
        "fact_horarios_demo.parquet": sched_df,
        "fact_visitas_crm_demo.parquet": crm_df,
        "mart_corredores_bidireccionales_demo.parquet": corr_df,
        "mart_movilidad_y_gps_demo.parquet": mob_gps_df,
        "mart_oportunidad_dual_demo.parquet": dual_df,
        "mart_yoy_plazas_demo.parquet": yoy_df,
    }

    total_bytes = 0
    for fname, df in outputs.items():
        path = PROCESSED_DIR / fname
        df.to_parquet(path, engine="pyarrow", compression="zstd", index=False)
        sz = path.stat().st_size
        total_bytes += sz
        print(f"  Generated {fname:46s} | {len(df):6,} rows | {sz / 1024:.1f} KB")

    total_mb = round(total_bytes / (1024 * 1024), 3)
    assert total_mb < 3.0, f"Demo parquet footprint {total_mb} MB exceeds 3 MB target"
    print(f"MVP Demo Data ready | {len(outputs)} parquets | Total: {total_mb:.3f} MB (< 3 MB)")
    return {"files": len(outputs), "total_mb": total_mb, "districts": len(terr_opt_df)}


if __name__ == "__main__":
    generate_all_mvp_demo_data()
