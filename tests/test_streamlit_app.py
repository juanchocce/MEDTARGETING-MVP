"""Automated Streamlit AppTest regression & Anti-HTML-Escape gate for all 8 MVP views (v9.1.0-mvp)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_PATH = str(ROOT_DIR / "app" / "streamlit_app.py")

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


def _assert_no_escaped_html_blocks(at: AppTest, context: str) -> None:
    """Verify no markdown block contains 4+ space indented HTML that CommonMark escapes as code."""
    for md in at.markdown:
        val = str(md.value)
        for line in val.splitlines():
            if line.startswith("    ") and ("<div" in line or "<span" in line or "<table" in line):
                raise AssertionError(f"Escaped HTML risk (4+ leading spaces) in {context}: {line!r}")
    for code_block in at.code:
        cval = str(code_block.value)
        assert "<div class=" not in cval and "<span class=" not in cval, (
            f"Raw HTML rendered inside st.code block in {context}: {cval[:120]}"
        )


def test_streamlit_all_8_mvp_views_controls_demo_export_and_anti_html() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception, f"Initial load failed: {at.exception}"

    # Verify exactly 8 vertical views (Vista 9 removed) and NO privacy mode radio
    nav_radio = at.radio(key="nav_section")
    assert list(nav_radio.options) == NAV_SECTIONS
    assert len(nav_radio.options) == 8
    radio_keys = [r.key for r in at.radio]
    assert "privacy_mode_radio" not in radio_keys, "Privacy toggle must be removed in MVP"

    # Default role & Lab Benchmarking selector (OcuPrime Pharma default, A -> Z ascending order, 10 generic demo labs)
    assert at.selectbox(key="role_selector").value == "Todos los Módulos (360° Completo)"
    lab_sel = at.selectbox(key="lab_selector")
    assert lab_sel.value == "OcuPrime Pharma"
    assert lab_sel.options == sorted(lab_sel.options), "Lab selector must be sorted A -> Z"
    assert len(lab_sel.options) == 10

    # Click Demo Export Button on Vista 1 and confirm disabled MVP notice appears
    at.button(key="v1_dl_terr").click().run()
    assert not at.exception, f"Demo export button failed: {at.exception}"
    info_texts = [str(i.value) for i in at.info]
    assert any("Exportación CSV deshabilitada" in txt for txt in info_texts), (
        f"Expected disabled CSV notice in st.info, got: {info_texts}"
    )

    # Switch Lab to Low Price Tier (AndesGen Pharma) & exercise Vista 1 2024-2027 horizon filters
    at.selectbox(key="lab_selector").set_value("AndesGen Pharma").run()
    assert not at.exception, f"Exception switching lab to AndesGen Pharma on Vista 1: {at.exception}"
    at.selectbox(key="v1_horiz").set_value("Proyección 2027 (12m)").run()
    at.selectbox(key="v1_dep").set_value("LIMA").run()
    assert not at.exception, f"Exception in Vista 1 filters: {at.exception}"
    _assert_no_escaped_html_blocks(at, "Vista 1 Cockpit AndesGen Pharma 2027")

    # Restore default OcuPrime Pharma & Vista 1 filters, then traverse all 8 views with Anti-HTML gate
    at.selectbox(key="lab_selector").set_value("OcuPrime Pharma").run()
    at.selectbox(key="v1_dep").set_value("Todos").run()
    at.selectbox(key="v1_horiz").set_value("Últimos 12 Meses (2026)").run()
    for section in NAV_SECTIONS:
        at.radio(key="nav_section").set_value(section).run()
        assert not at.exception, f"Exception in {section}: {at.exception}"
        _assert_no_escaped_html_blocks(at, section)

    # Exercise Vista 2 (Torre de Control 2025-2026 & Red Bidireccional)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[1]).run()
    at.selectbox(key="v2t_mes").set_value("Últimos 12 Meses (2026)").run()
    at.selectbox(key="v2t_alc").set_value("Intra-Departamento").run()
    at.selectbox(key="v2t_exp_dep").set_value("LIMA").run()
    assert not at.exception, f"Exception in Vista 2 Tower interactive controls: {at.exception}"

    # Exercise Vista 3 (Horizonte Proyección 2027)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[2]).run()
    at.selectbox(key="v3_horiz").set_value("Proyección 2027 (12m)").run()
    assert not at.exception, f"Exception in Vista 3 2027 horizon filter: {at.exception}"

    # Exercise Vista 4 (Planificador Semanal de Rutas up to 2026-12 + Mon-Fri default + PF Pitch)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[3]).run()
    mes_sel = at.selectbox(key="v3r_mes")
    assert "2026-12" in mes_sel.options, f"2026-12 must be available in route planner: {mes_sel.options}"
    mes_sel.set_value("2026-12").run()
    dias_ms = at.multiselect(key="v3r_dias_lab")
    assert dias_ms.value == ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    at.selectbox(key="v3r_zona").set_value("Zona 1").run()
    assert not at.exception

    # Exercise Vista 5 (Targeting A -> Z synthetic HCP dropdown & Dual Mobility)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[4]).run()
    doc_sel = at.selectbox(key="v4t_doc_pick")
    assert doc_sel.options == sorted(doc_sel.options), "Doctor selector must be sorted A -> Z"
    assert len(doc_sel.options) == 180
    mov_sel = at.selectbox(key="v5m_mov_dual")
    if len(mov_sel.options) > 1:
        mov_sel.set_value(mov_sel.options[1]).run()
    assert not at.exception

    # Exercise Vista 6 (Deduplicated Impossible Corridors + GPS Anomaly Detector + 2025 vs 2026 YoY)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[5]).run()
    ip_sel = at.selectbox(key="v5h_ipress")
    assert ip_sel.options[1:] == sorted(ip_sel.options[1:]), "IPRESS dropdown must be sorted A -> Z"
    gps_sel = at.selectbox(key="v6_gps_diag")
    if len(gps_sel.options) > 1:
        gps_sel.set_value(gps_sel.options[1]).run()
    assert not at.exception, f"Exception in Vista 6 GPS Anomaly Detector: {at.exception}"
    _assert_no_escaped_html_blocks(at, "Vista 6 GPS Anomaly Detector")

    # Exercise Vista 7 (Grouped Promotional Grid + PF Sample ROI Elasticity Simulator)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[6]).run()
    at.slider(key="v7_sim_muestras").set_value(3).run()
    at.slider(key="v7_sim_costo").set_value(18).run()
    at.slider(key="v7_sim_conv").set_value(40).run()
    assert not at.exception, f"Exception in Vista 7 Sample ROI Simulator: {at.exception}"
    _assert_no_escaped_html_blocks(at, "Vista 7 PF Sample ROI Simulator")

    # Exercise Vista 8 (Financial Territory Impact 2027 + Load Optimal Proposal -> Reset)
    at.radio(key="nav_section").set_value(NAV_SECTIONS[7]).run()
    at.button(key="v7_load_optimal").click().run()
    assert "custom_territory_map" in at.session_state
    assert len(at.session_state["custom_territory_map"]) == 56
    assert not at.exception
    at.button(key="v7_reset_terr").click().run()
    assert "custom_territory_map" not in at.session_state
    assert not at.exception

    # Cycle all 4 Executive Roles
    for role in [
        "Gerente Regional (ROI & Territorio)",
        "Supervisor SFE (Auditoría & Cobertura)",
        "Visitador Médico (Ruta & Agenda Hoy)",
        "Todos los Módulos (360° Completo)",
    ]:
        at.selectbox(key="role_selector").set_value(role).run()
        assert not at.exception, f"Exception switching to role {role}: {at.exception}"
