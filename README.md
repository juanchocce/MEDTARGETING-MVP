# Med Targeting — Pharma Commercial Intelligence & SFE Platform (Commercial MVP)

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://medtargeting-mvp.streamlit.app)

> **Demo Interactiva en Vivo:** [https://medtargeting-mvp.streamlit.app](https://medtargeting-mvp.streamlit.app)  
> **Entorno Demostrativo MVP (`v9.1.0-mvp`) · Datos 100% simulados con fines de exhibición comercial · Horizonte `2024–2027` (`36m` históricos `2024–2026` + `12m` Proyección Comercial `2027`, Escenario Base Simulado) y Programación Asistencial & CRM `2025–2026` (`24m`).**

**Med Targeting** es una plataforma interactiva de **Inteligencia Comercial Farmacéutica, Analítica Geoespacial y Efectividad de Fuerza de Ventas (SFE)** diseñada para direcciones comerciales, gerentes regionales, supervisores SFE y visitadores médicos.

### Propuesta de Valor Diferencial (Ecosistema 360° en Perú)
El núcleo diferencial de la plataforma es la **inteligencia de programación asistencial médica en Perú** (horarios exactos día/mes/año y franja horaria por establecimiento de salud georreferenciado), arquitecturada para integrarse nativamente con:
- **Auditorías de mercado (`DDD / PMM`)** por Brick, molécula, presentación (`PF` vs `WP`) y laboratorio,
- **Auditorías de prescripción (`PBS`)** y análisis de fuga de receta hospital → farmacia retail,
- **Ventas internas (`Sell-In / Sell-Out`)** y seguimiento presupuestal,
- **Reportes `CRM` de visitas y muestras médicas**,

consolidando una vista **360° escalable a todas las especialidades médicas del país**.

> **Aviso de Privacidad y Propiedad Intelectual:** Esta edición **Commercial MVP** opera exclusivamente con un dataset sintético determinista (`seed = 2026`, `< 1 MB`) generado de manera autocontenida con métricas estrictamente enteras (`int64`). No contiene datos reales de ventas, registros médicos personales, códigos colegiados reales, bases clínicas privadas ni modelos propietarios. Las exportaciones CSV se muestran en modo demostración deshabilitado.

---

## Vista Principal — Cockpit Ejecutivo & Benchmarking Comercial 360°

![Cockpit Ejecutivo y Benchmarking Comercial 360°](img/m1.png)

---

## Galería Visual del Producto (8 Módulos Interactivos)

| Benchmarking Competitivo & Proyección 2027 | Torre de Control Asistencial & Red Bidireccional WebGL |
| :---: | :---: |
| ![Benchmarking Competitivo y Evolución 2024-2027](img/m2.png) | ![Torre de Control y Red Geoespacial Bidireccional WebGL](img/m3.png) |
| **Explorador Estructural & Evolución Asistencial 2025–2026** | **Radar Territorial, Mapa Dual & Adopción PF 2027** |
| ![Explorador Estructural de Oferta Asistencial](img/m4.png) | ![Radar Territorial y Mapa Dual de Bricks y Sedes](img/m5.png) |
| **Planificador Semanal de Rutas Pareto 80/20 (Gantt L–V)** | **Targeting Médico 360° & Matriz Partner/Grow** |
| ![Planificador Semanal de Rutas Pareto 80/20](img/m6.png) | ![Targeting Médico 360° Matriz Partner Grow](img/m7.png) |
| **Inteligencia Horaria IPRESS & Crecimiento 2025 vs 2026** | **Gestión CRM & Simulador ROI de Muestras PF** |
| ![Inteligencia Horaria IPRESS y Cobertura CRM](img/m8.png) | ![Simulador de Elasticidad ROI Muestras Médicas PF](img/m9.png) |

### Diseñador Editable de Territorios & Impacto Financiero ROI 2027

![Diseñador Editable de Territorios e Impacto Financiero ROI](img/m10.png)

---

## Módulos Interactivos (8 Vistas Verticales)

La aplicación utiliza el sistema visual **"Clinical Executive Light"** con navegación vertical guiada por **4 Roles Ejecutivos** (`Todos los Módulos 360°`, `Gerente Regional`, `Supervisor SFE`, `Visitador Médico`) y **Selector Dinámico de Laboratorio (`10` laboratorios genéricos simulados ordenados `A → Z`, `OcuPrime Pharma` por defecto)**:

1. **Resumen Ejecutivo & Benchmarking Comercial:** Cockpit directivo con filtros de horizonte (`Últimos 12 Meses 2026`, `Histórico 2024–2026 (36m)`, `Proyección 2027 (12m)`), benchmarking competitivo por Tier de Precio (`Premium Price Tier` vs `Low Price Tier`), Top 5 productos (`PF` vs `WP`), evolución mensual `2024–2027` y panorama territorial.
2. **Torre de Control Asistencial & Red Bidireccional:** Mapa WebGL a 60 FPS (**MapLibre GL JS + Deck.gl `TripsLayer`**) con controles nativos de zoom y pantalla completa, arcos 3D bidireccionales (`Ida A→B` vs `Vuelta B→A`), índice de concentración **HHI**, ranking de establecimientos y explorador asistencial `2025–2026`.
3. **Radar Territorial, Mapa Dual & Fuga de Receta:** Mapa geoespacial dual (`56` Bricks comerciales y `68` sedes demo), horizonte `2024–2027`, balance neto de recetas (`Importadores` vs `Exportadores`) y matriz territorial por Brick.
4. **Planificador Semanal de Rutas Pareto 80/20:** Motor determinista de agenda semanal (`Lunes–Viernes` configurable, `Sábado` opcional) con cobertura completa hasta **Diciembre 2026 (`2026-12`)**, tiempos realistas de espera por canal, traslados geodésicos Haversine 3D, regla anti-repetición semanal y **Pitch Inteligente hacia Innovación `PF`** adaptado al laboratorio activo.
5. **Targeting Médico 360°, Matriz Partner/Grow & Público→Privado:** Matriz comercial estándar (`Partner`, `Grow`, `Maintain`, `Prospect`), selector de `180` especialistas sintéticos (`HCP-20410`..`HCP-20589`, orden `A → Z`), timeline semanal horario vs CRM y radar de conversión de especialistas con doble sede (`Público → Privado`).
6. **Inteligencia Horaria IPRESS, Movilidad & Auditoría GPS:** Mapa de calor horario (`Lunes–Sábado`, `07:00–20:00`), bullet charts de cobertura CRM en Top 10 sedes, crecimiento asistencial interanual completo (**`2025` vs `2026`**), tabla deduplicada de corredores imposibles y detector automático de anomalías GPS.
7. **CRM Pitcher: Cobertura, Parrilla CLM & Simulador ROI Muestras PF:** Frecuencia de visita por decil (`D1–D10`), parrilla promocional agrupada (`Posición 1 Ancla` vs `Posición 2 Respaldo`), **Simulador interactivo de Elasticidad Inversión-Receta de Muestras PF** con rendimientos decrecientes y auditoría de alertas de campo.
8. **Diseñador Editable de Territorios & Impacto Financiero ROI:** Comparativa *Antes vs. Después Óptimo* sobre la **Proyección Comercial 2027** (reducción de dispersión, balance de saturación, horas ahorradas y venta incremental anual) con editor vivo (`st.data_editor`) que propaga reasignaciones de distritos en tiempo real al Planificador de Rutas.

---

## Arquitectura del Repositorio MVP

```text
.
├── .streamlit/
│   └── config.toml                     # Tema nativo claro "Clinical Executive Light"
├── app/
│   ├── streamlit_app.py                # Aplicación principal (8 vistas verticales · v9.1.0-mvp)
│   ├── susalud_tower_view.py           # Vista 2: Torre de Control WebGL (MapLibre + Deck.gl)
│   └── ui_theme.py                     # Sistema de diseño, tablas con hover completo y botón demo CSV
├── data/
│   └── processed/                      # 13 archivos .parquet sintéticos ligeros (< 1 MB total, métricas int64)
├── img/                                # Capturas comerciales de los 8 módulos (m1.png..m10.png)
├── src/
│   ├── demo/
│   │   └── generate_mvp_demo_data.py   # Generador determinista autocontenido 2024–2027 (seed = 2026)
│   └── models/
│       └── route_optimizer.py          # Optimizador determinista de rutas semanales & Pitch PF
├── tests/
│   ├── test_mvp_demo_data.py           # Escáner forense IP, horizonte 2024–2027 y enteros estrictos
│   └── test_streamlit_app.py           # Gate automatizado Streamlit AppTest (8 vistas + Anti-HTML)
├── requirements.txt                    # Dependencias ligeras para despliegue cloud
└── README.md
```

---

## Ejecución Local y Pruebas

### 1. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 2. (Opcional) Regenerar el dataset sintético demo (`2024–2027`)
```bash
python src/demo/generate_mvp_demo_data.py
```

### 3. Ejecutar la aplicación Streamlit
```bash
streamlit run app/streamlit_app.py
```

### 4. Ejecutar la suite automatizada de pruebas (`pytest` + `AppTest` + Escáner IP)
```bash
python -m pytest tests/ -v
```

---

## Despliegue en Streamlit Community Cloud

- **Live App:** [https://medtargeting-mvp.streamlit.app](https://medtargeting-mvp.streamlit.app)
- **Repository:** `juanchocce/MEDTARGETING-MVP`
- **Branch:** `main`
- **Main file path:** `app/streamlit_app.py`

Streamlit instala automáticamente `requirements.txt` y carga los 13 `.parquet` sintéticos de `data/processed/` (`0.366 MB`) con arranque instantáneo.

---

## Stack Tecnológico

- **Frontend & Visualización:** Streamlit, Plotly (toolbar completo con Zoom y Full Screen), MapLibre GL JS + Deck.gl (`TripsLayer` WebGL 60 FPS), CSS modular `"Clinical Executive Light"`.
- **Datos & Optimización:** Python 3.12, Pandas, NumPy, PyArrow (`Parquet + zstd`), ruteo determinista Haversine 3D.
- **Calidad & Seguridad:** `pytest`, `streamlit.testing.v1.AppTest`, escáner forense automatizado anti-fugas IP.
