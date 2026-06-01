import streamlit as st
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# ── Configuración de página ───────────────────────────────────────────────────

st.set_page_config(
    page_title="MMM Plug & Play",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Media Mix Modelling — Plug & Play")
st.markdown("Sube tu archivo de datos, mapea tus columnas y obtén un análisis de contribución por canal.")

# ── Transformaciones MMM ──────────────────────────────────────────────────────

def adstock(x, decay=0.5):
    """Efecto carryover: el impacto de la publicidad persiste en el tiempo."""
    result = np.zeros_like(x, dtype=float)
    result[0] = x[0]
    for i in range(1, len(x)):
        result[i] = x[i] + decay * result[i - 1]
    return result


def diminishing_returns(x, alpha=0.5):
    """Retornos decrecientes: más gasto no siempre = más ventas."""
    x = np.array(x, dtype=float)
    x_min = x.min()
    x_max = x.max()
    if x_max == x_min:
        return x
    x_norm = (x - x_min) / (x_max - x_min)
    return np.power(x_norm + 1e-6, alpha)


# ── Paso 1: Cargar archivo ────────────────────────────────────────────────────

st.markdown("---")
st.header("1️⃣  Sube tu archivo")

uploaded_file = st.file_uploader(
    "Acepta CSV o Excel (.xlsx)",
    type=["csv", "xlsx"]
)

if uploaded_file:
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        st.success(f"✅ Archivo cargado: {df.shape[0]} filas × {df.shape[1]} columnas")
        with st.expander("Vista previa del archivo"):
            st.dataframe(df.head(10))
    except Exception as e:
        st.error(f"Error al leer el archivo: {e}")
        st.stop()

    columnas = df.columns.tolist()

    # ── Paso 2: Mapeo de columnas ─────────────────────────────────────────────

    st.markdown("---")
    st.header("2️⃣  Mapea tus columnas")
    st.markdown("Indica qué representa cada columna para construir el modelo.")

    col1, col2 = st.columns(2)

    with col1:
        col_fecha = st.selectbox(
            "📅 Columna de fecha",
            options=["(ninguna)"] + columnas
        )
        col_kpi = st.selectbox(
            "🎯 KPI objetivo (ventas, leads, etc.)",
            options=columnas
        )

    with col2:
        col_canales = st.multiselect(
            "📣 Canales de media (gasto o impresiones)",
            options=[c for c in columnas if c != col_kpi],
        )
        col_control = st.multiselect(
            "🎛️  Variables de control (precio, estacionalidad, competencia)",
            options=[c for c in columnas if c != col_kpi and c not in col_canales],
        )

    # ── Paso 3: Parámetros del modelo ─────────────────────────────────────────

    st.markdown("---")
    st.header("3️⃣  Parámetros del modelo")

    col3, col4 = st.columns(2)
    with col3:
        adstock_decay = st.slider(
            "Adstock decay (efecto carryover de medios)",
            min_value=0.0, max_value=0.9, value=0.5, step=0.1,
            help="Qué tanto persiste el efecto de la publicidad semana a semana"
        )
    with col4:
        dr_alpha = st.slider(
            "Diminishing returns (saturación)",
            min_value=0.1, max_value=1.0, value=0.5, step=0.1,
            help="Qué tan rápido se satura el impacto de invertir más en un canal"
        )

    # ── Paso 4: Correr modelo ─────────────────────────────────────────────────

    st.markdown("---")
    st.header("4️⃣  Resultados")

    if not col_canales:
        st.warning("⚠️  Selecciona al menos un canal de media para continuar.")
        st.stop()

    # Preparar datos
    df_model = df.copy()
    df_model = df_model.dropna(subset=[col_kpi] + col_canales)

    y = df_model[col_kpi].values.astype(float)

    # Transformar canales con adstock + diminishing returns
    X_media = pd.DataFrame()
    for canal in col_canales:
        vals = df_model[canal].fillna(0).values.astype(float)
        vals_adstock = adstock(vals, decay=adstock_decay)
        vals_dr      = diminishing_returns(vals_adstock, alpha=dr_alpha)
        X_media[canal] = vals_dr

    # Agregar variables de control sin transformación
    X_control = pd.DataFrame()
    for ctrl in col_control:
        X_control[ctrl] = df_model[ctrl].fillna(0).values.astype(float)

    X = pd.concat([X_media, X_control], axis=1)

    # Escalar y ajustar modelo
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = LinearRegression()
    model.fit(X_scaled, y)
    y_pred = model.predict(X_scaled)
    r2     = r2_score(y, y_pred)

    # ── Métricas generales ────────────────────────────────────────────────────

    st.subheader("📈 Ajuste del modelo")
    m1, m2, m3 = st.columns(3)
    m1.metric("R² del modelo", f"{r2:.2%}")
    m2.metric("Canales analizados", len(col_canales))
    m3.metric("Semanas de datos", len(y))

    # ── Contribución por canal ────────────────────────────────────────────────

    st.subheader("🥧 Contribución por canal")

    coefs       = model.coef_[:len(col_canales)]
    contribucion = np.abs(coefs)
    contribucion_pct = contribucion / contribucion.sum() * 100

    df_contrib = pd.DataFrame({
        "Canal":          col_canales,
        "Contribución %": contribucion_pct.round(1),
        "Coeficiente":    coefs.round(4)
    }).sort_values("Contribución %", ascending=False)

    col_pie, col_bar = st.columns(2)

    with col_pie:
        fig_pie = px.pie(
            df_contrib,
            names="Canal",
            values="Contribución %",
            title="Distribución de contribución",
            hole=0.4
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_bar:
        fig_bar = px.bar(
            df_contrib,
            x="Contribución %",
            y="Canal",
            orientation="h",
            title="Contribución por canal",
            color="Contribución %",
            color_continuous_scale="Blues"
        )
        fig_bar.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── ROI estimado ──────────────────────────────────────────────────────────

    st.subheader("💰 ROI estimado por canal")

    roi_data = []
    for i, canal in enumerate(col_canales):
        gasto_total = df_model[canal].sum()
        ventas_atribuidas = contribucion_pct[i] / 100 * y.sum()
        roi = ventas_atribuidas / gasto_total if gasto_total > 0 else 0
        roi_data.append({
            "Canal": canal,
            "Gasto total": round(gasto_total, 0),
            "Ventas atribuidas": round(ventas_atribuidas, 0),
            "ROI estimado": round(roi, 2)
        })

    df_roi = pd.DataFrame(roi_data).sort_values("ROI estimado", ascending=False)
    st.dataframe(df_roi, use_container_width=True)

    fig_roi = px.bar(
        df_roi,
        x="Canal",
        y="ROI estimado",
        title="ROI estimado por canal",
        color="ROI estimado",
        color_continuous_scale="Greens"
    )
    st.plotly_chart(fig_roi, use_container_width=True)

    # ── Predicción vs Real ────────────────────────────────────────────────────

    st.subheader("📉 Predicción vs Real")

    df_pred = pd.DataFrame({"Real": y, "Predicción": y_pred})
    if col_fecha != "(ninguna)":
        df_pred.index = pd.to_datetime(df_model[col_fecha].values)
        df_pred.index.name = "Fecha"

    fig_pred = go.Figure()
    fig_pred.add_trace(go.Scatter(y=df_pred["Real"],       name="Real",       line=dict(color="#1a1a2e")))
    fig_pred.add_trace(go.Scatter(y=df_pred["Predicción"], name="Predicción", line=dict(color="#f7c948", dash="dash")))
    fig_pred.update_layout(title=f"Real vs Predicción (R²={r2:.2%})", xaxis_title="Período", yaxis_title=col_kpi)
    st.plotly_chart(fig_pred, use_container_width=True)

    # ── Recomendación de presupuesto ──────────────────────────────────────────

    st.subheader("🎯 Recomendación de presupuesto")
    st.markdown("Basado en el ROI estimado, así distribuiríamos el presupuesto actual:")

    presupuesto_actual = df_roi["Gasto total"].sum()
    df_roi["Presupuesto recomendado"] = (df_roi["ROI estimado"] / df_roi["ROI estimado"].sum() * presupuesto_actual).round(0)

    fig_budget = px.bar(
        df_roi,
        x="Canal",
        y=["Gasto total", "Presupuesto recomendado"],
        barmode="group",
        title="Gasto actual vs Presupuesto recomendado",
        color_discrete_map={"Gasto total": "#94a3b8", "Presupuesto recomendado": "#f7c948"}
    )
    st.plotly_chart(fig_budget, use_container_width=True)

    # ── Descarga de reporte ───────────────────────────────────────────────────

    st.markdown("---")
    st.header("5️⃣  Descarga tu reporte")

    df_reporte = pd.concat([
        df_contrib.set_index("Canal")[["Contribución %"]],
        df_roi.set_index("Canal")[["Gasto total", "Ventas atribuidas", "ROI estimado", "Presupuesto recomendado"]]
    ], axis=1).reset_index()

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_reporte.to_excel(writer, sheet_name="Reporte MMM", index=False)
        df_roi.to_excel(writer, sheet_name="ROI por canal", index=False)
        df_contrib.to_excel(writer, sheet_name="Contribución", index=False)

    st.download_button(
        label="📥 Descargar reporte Excel",
        data=buffer.getvalue(),
        file_name="reporte_mmm.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

else:
    st.info("👆 Sube un archivo CSV o Excel para comenzar.")
    st.markdown("""
    **¿Qué necesita tu archivo?**
    - Una columna de **fecha** (semanal o mensual)
    - Una columna de **KPI** (ventas, leads, conversiones)
    - Al menos una columna de **gasto por canal** (TV, digital, radio, etc.)
    - Columnas opcionales de **variables de control** (precio, estacionalidad, competencia)
    """)
