"""Forensic IP-protection, 2024-2027 horizon, strict integer schema, and route tests (v9.1.0-mvp)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from src.models.route_optimizer import (
    build_optimal_brick_zone_map,
    build_weekly_rep_schedule,
    get_available_months_and_weeks,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

EXPECTED_PARQUETS = {
    "dim_laboratorio_perfil.parquet",
    "dim_producto_demo.parquet",
    "dim_establecimiento_demo.parquet",
    "fact_ddd_venta_demo.parquet",
    "mart_brick_360_demo.parquet",
    "mart_territorios_optimizados_demo.parquet",
    "mart_medico_targeting_360_demo.parquet",
    "fact_horarios_demo.parquet",
    "fact_visitas_crm_demo.parquet",
    "mart_corredores_bidireccionales_demo.parquet",
    "mart_movilidad_y_gps_demo.parquet",
    "mart_oportunidad_dual_demo.parquet",
    "mart_yoy_plazas_demo.parquet",
}

COORD_COLUMNS = {
    "latitud",
    "longitud",
    "lat_a",
    "lon_a",
    "lat_b",
    "lon_b",
    "lat_origen",
    "lon_origen",
    "lat_destino",
    "lon_destino",
}

FORBIDDEN_PII_COLUMNS = {
    "nombre_completo_medico",
    "apellido_paterno",
    "apellido_materno",
    "nombres",
    "telefono",
    "correo",
    "email",
    "dni",
    "cmp",
    "rep_nombre",
}

# Assembled programmatically so the test source itself contains zero forbidden literal substrings
FORBIDDEN_REAL_FIGURES_TEXT = [
    "".join(["257", "561", "809"]),
    "".join(["257,", "561,", "809"]),
    "".join(["404", "207"]),
    "".join(["404,", "207"]),
    "".join(["1757", "865"]),
    "".join(["1,757,", "865"]),
    "".join(["13", "02"]),
    "".join(["1,3", "02"]),
    "".join(["7", "02"]),
    "".join(["5", "88"]),
    "".join(["939", "475", "06"]),
    "".join(["93,", "947,", "506"]),
    "".join(["170", "730", "7"]),
    "".join(["1,707,", "307"]),
    "".join(["546", "578", "32"]),
    "".join(["54,", "657,", "832"]),
]

FORBIDDEN_REAL_TOTALS_PARQUET = [
    "".join(["257", "561", "809"]),
    "".join(["404", "207"]),
    "".join(["1757", "865"]),
    "".join(["939", "475", "06"]),
    "".join(["170", "730", "7"]),
    "".join(["546", "578", "32"]),
]

FORBIDDEN_ML_AND_RAW_TOKENS = [
    "".join(["Light", "GBM"]),
    "".join(["Walk-", "Forward"]),
    "".join(["WM", "APE"]),
    "".join(["base_", "informativa"]),
    "".join(["st.", "download_button"]),
    "".join(["Prem", "iun"]),
]

FORBIDDEN_REAL_LAB_TRADEMARKS = [
    "".join(["Alc", "on"]),
    "".join(["Aller", "gan"]),
    "".join(["Soph", "ia"]),
    "".join(["San", "ten"]),
    "".join(["Novar", "tis"]),
    "".join(["Baus", "ch"]),
    "".join(["John", "son"]),
    "".join(["Abb", "ott"]),
    "".join(["Lans", "ier"]),
]


def test_ip_purge_no_models_and_no_sensitive_docs() -> None:
    assert not (ROOT_DIR / "models").exists(), "Root models/ directory must be deleted in MVP"
    joblib_ext = "*" + "." + "job" + "lib"
    joblib_files = list(ROOT_DIR.rglob(joblib_ext))
    assert not joblib_files, f"No binary ML artifacts allowed in MVP: {joblib_files}"

    for rel in [
        "DOCUMENTACION.md",
        "docs/DATA_AUDIT_REPORT.md",
        "docs/ARCHITECTURE.md",
        "docs/MODEL_CARDS.md",
        "docs/DOCUMENTACION_TECNICA_COMPLETA.md",
    ]:
        assert not (ROOT_DIR / rel).exists(), f"Sensitive real-data doc still exists: {rel}"


def test_processed_parquets_compact_integer_only_and_zero_pii() -> None:
    actual = {p.name for p in PROCESSED_DIR.glob("*.parquet")}
    assert actual == EXPECTED_PARQUETS, f"Unexpected parquet set: {actual ^ EXPECTED_PARQUETS}"

    total_bytes = sum(p.stat().st_size for p in PROCESSED_DIR.glob("*.parquet"))
    total_mb = total_bytes / (1024 * 1024)
    assert total_mb < 3.0, f"MVP demo parquets must stay < 3 MB, got {total_mb:.3f} MB"

    for pq_name in sorted(EXPECTED_PARQUETS):
        df = pd.read_parquet(PROCESSED_DIR / pq_name)
        assert not df.empty, f"{pq_name} should not be empty"

        lower_cols = {c.lower() for c in df.columns}
        leaked_pii = lower_cols & FORBIDDEN_PII_COLUMNS
        assert not leaked_pii, f"Forbidden PII columns in {pq_name}: {leaked_pii}"

        for col in df.columns:
            dtype = df[col].dtype
            if pd.api.types.is_float_dtype(dtype):
                assert col in COORD_COLUMNS, (
                    f"Non-coordinate float column '{col}' ({dtype}) found in {pq_name}; "
                    "all MVP business metrics must be strictly int64."
                )
            elif pd.api.types.is_integer_dtype(dtype):
                assert str(dtype) == "int64", f"Integer column '{col}' in {pq_name} should be int64, got {dtype}"


def test_temporal_horizon_2024_2027_and_business_invariants() -> None:
    # 1. Exact 48 months (2024-01..2027-12): 36 historical + 12 projected 2027
    ddd = pd.read_parquet(PROCESSED_DIR / "fact_ddd_venta_demo.parquet")
    months = sorted(ddd["year_month"].unique().tolist())
    expected_48 = [str(p) for p in pd.period_range("2024-01", "2027-12", freq="M")]
    assert months == expected_48, f"Expected exact 48 months 2024-01..2027-12, got {len(months)}"
    hist_m = sorted(ddd.loc[ddd["is_projected"] == 0, "year_month"].unique().tolist())
    proj_m = sorted(ddd.loc[ddd["is_projected"] == 1, "year_month"].unique().tolist())
    ltm_m = sorted(ddd.loc[ddd["is_ltm"] == 1, "year_month"].unique().tolist())
    assert len(hist_m) == 36 and hist_m[0] == "2024-01" and hist_m[-1] == "2026-12"
    assert len(proj_m) == 12 and proj_m[0] == "2027-01" and proj_m[-1] == "2027-12"
    assert len(ltm_m) == 12 and ltm_m[0] == "2026-01" and ltm_m[-1] == "2026-12"

    # 2. Schedules & CRM coverage 2025-01..2026-12
    fh = pd.read_parquet(PROCESSED_DIR / "fact_horarios_demo.parquet")
    fh_months = sorted(fh["year_month"].unique().tolist())
    expected_24 = [str(p) for p in pd.period_range("2025-01", "2026-12", freq="M")]
    assert fh_months == expected_24, f"Schedules must span 2025-01..2026-12, got {fh_months[0]}..{fh_months[-1]}"

    crm = pd.read_parquet(PROCESSED_DIR / "fact_visitas_crm_demo.parquet")
    assert crm["year_month"].max() == "2026-12"
    assert crm["year_month"].min().startswith("2025-")

    # 3. Labs, Bricks (ventas_2027 + balance == 0), Territories (demanda_2027), Doctors, Routes
    labs = pd.read_parquet(PROCESSED_DIR / "dim_laboratorio_perfil.parquet")
    assert len(labs) == 10 and "ventas_2027" in labs.columns
    assert labs["laboratorio"].tolist() == sorted(labs["laboratorio"].tolist()), "Labs must be sorted A -> Z"
    assert int(labs.loc[labs["laboratorio"] == "OcuPrime Pharma", "share_mercado_pct"].iloc[0]) == 22

    bricks = pd.read_parquet(PROCESSED_DIR / "mart_brick_360_demo.parquet")
    assert len(bricks) == 56 and "ventas_2027" in bricks.columns
    assert int(bricks["balance_neto_rx"].sum()) == 0, "Synthetic Rx balance must sum to exact 0"
    assert bricks["id_brick"].str.match(r"^BRK-\d{3}$").all()

    docs = pd.read_parquet(PROCESSED_DIR / "mart_medico_targeting_360_demo.parquet")
    assert len(docs) == 180
    assert docs["hcp_id"].tolist() == sorted(docs["hcp_id"].tolist()), "Doctors must be sorted A -> Z"
    assert docs["hcp_id"].str.match(r"^HCP-20\d{3}$").all()

    terr = pd.read_parquet(PROCESSED_DIR / "mart_territorios_optimizados_demo.parquet")
    assert {"demanda_2027", "demanda_premium_2027", "demanda_low_2027"}.issubset(set(terr.columns))
    opt_map = build_optimal_brick_zone_map(terr)
    assert len(opt_map) == len(bricks)

    est = pd.read_parquet(PROCESSED_DIR / "dim_establecimiento_demo.parquet")
    assert len(est) == 68
    mw = get_available_months_and_weeks(fh)
    assert "2026-12" in mw and len(mw["2026-12"]) >= 4

    route_df, summary = build_weekly_rep_schedule(
        fact_hor=fh,
        mtarg=docs,
        dim_est=est,
        rep_zona="Zona 1",
        year_month="2026-12",
        week_num=1,
        solo_pareto_80=True,
        max_visitas_dia=8,
        dias_laborables=[1, 2, 3, 4, 5],
        lab_seleccionado="OcuPrime Pharma",
    )
    assert not route_df.empty
    assert route_df["hcp_id"].nunique() == len(route_df), "No doctor should be visited twice in the same week"
    assert isinstance(summary["total_visitas"], int) and summary["total_visitas"] == len(route_df)
    assert isinstance(summary["distancia_total_km"], int)
    assert "producto_pos1" in route_df.columns and route_df["producto_pos1"].str.contains("PF").any()


def test_forensic_ip_scanner_zero_leaks_across_code_docs_and_parquets() -> None:
    """Exhaustive forensic IP scan over app/, src/, tests/, .streamlit/, README.md, and data/processed/*.parquet."""
    text_targets: list[Path] = (
        list((ROOT_DIR / "app").rglob("*.py"))
        + list((ROOT_DIR / "src").rglob("*.py"))
        + list((ROOT_DIR / "tests").rglob("*.py"))
        + list((ROOT_DIR / ".streamlit").rglob("*"))
        + [ROOT_DIR / "README.md"]
    )
    text_targets = [p for p in text_targets if p.is_file()]

    win_abs_pat = re.compile(r"[A-Za-z]:\\" + "Users" + r"\\")
    mac_abs_pat = re.compile("/" + "Users" + "/")

    for file_path in text_targets:
        content = file_path.read_text(encoding="utf-8")
        content_lower = content.lower()

        assert not win_abs_pat.search(content) and not mac_abs_pat.search(content), (
            f"Absolute OS path detected in {file_path.relative_to(ROOT_DIR)}"
        )

        for token in FORBIDDEN_ML_AND_RAW_TOKENS + FORBIDDEN_REAL_LAB_TRADEMARKS:
            assert token.lower() not in content_lower, (
                f"Forbidden token '{token}' detected in {file_path.relative_to(ROOT_DIR)}"
            )

        for fig in FORBIDDEN_REAL_FIGURES_TEXT:
            # Word-boundary match so normal coordinates or unrelated IDs don't false-trigger
            pat = re.compile(rf"(?<!\d){re.escape(fig)}(?!\d)")
            assert not pat.search(content), (
                f"Forbidden real historical figure '{fig}' detected in {file_path.relative_to(ROOT_DIR)}"
            )

    # Scan serialized parquet contents for unmistakable historical totals and real entity counts
    for pq_path in sorted(PROCESSED_DIR.glob("*.parquet")):
        df = pd.read_parquet(pq_path)
        assert len(df) not in {int("".join(["404", "207"])), int("".join(["13", "02"])), int("".join(["7", "02"])), int("".join(["5", "88"]))}, (
            f"Suspicious real row count in {pq_path.name}: {len(df)}"
        )
        # Check string columns and integer sums for forbidden historical totals
        str_blob = " ".join(
            df.select_dtypes(include=["object", "string"]).astype(str).fillna("").agg(" ".join, axis=1).tolist()
        ).lower()
        for token in FORBIDDEN_ML_AND_RAW_TOKENS + FORBIDDEN_REAL_LAB_TRADEMARKS:
            assert token.lower() not in str_blob, f"Forbidden token '{token}' in {pq_path.name}"
        num_sums = " ".join(str(int(df[c].sum())) for c in df.select_dtypes(include=["int64"]).columns)
        for total_str in FORBIDDEN_REAL_TOTALS_PARQUET:
            assert total_str not in str_blob and total_str not in num_sums, (
                f"Forbidden historical total '{total_str}' detected in {pq_path.name}"
            )
