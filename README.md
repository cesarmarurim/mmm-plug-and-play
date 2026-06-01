# 📊 MMM Plug & Play

App web para realizar **Media Mix Modelling** sin escribir una sola línea de código. Sube tu archivo de datos, mapea tus columnas y obtén un análisis completo de contribución por canal, ROI estimado y recomendación de presupuesto.

🔗 **[Demo en vivo](https://mmm-plug-and-play-xfgbvrtslwygsx3gw52era.streamlit.app/)**

---

## ✨ ¿Qué hace?

1. **Sube tu archivo** — acepta CSV o Excel con cualquier estructura
2. **Mapea tus columnas** — indica cuál es tu KPI, canales de media y variables de control
3. **Configura el modelo** — ajusta parámetros de Adstock y Diminishing Returns
4. **Obtén resultados:**
   - Contribución por canal (gráfica de pastel y barras)
   - ROI estimado por canal
   - Predicción vs Real del KPI
   - Recomendación de distribución de presupuesto
5. **Descarga tu reporte** en Excel

---

## 🧠 El modelo

El núcleo es una **regresión lineal con transformaciones de marketing**:

### Adstock (efecto carryover)
El impacto de la publicidad no desaparece inmediatamente — persiste en el tiempo. El parámetro `decay` controla qué tanto:
```
adstock[t] = spend[t] + decay × adstock[t-1]
```

### Diminishing Returns (saturación)
Invertir más en un canal no siempre produce resultados proporcionales. El parámetro `alpha` controla la curva de saturación:
```
dr(x) = x ^ alpha
```

---

## 📋 Requisitos del archivo

Tu archivo necesita al menos:

| Columna | Descripción | Ejemplo |
|---|---|---|
| Fecha | Período (semanal/mensual) | `2024-01-07` |
| KPI | Lo que quieres explicar | `Unit Sales`, `Revenue` |
| Canal(es) | Gasto o impresiones por medio | `TV Spend`, `Digital Spend` |
| Control (opcional) | Variables externas | `Price Index`, `Seasonality` |

---

## 🚀 Correr localmente

```bash
git clone https://github.com/cesarmarurim/mmm-plug-and-play.git
cd mmm-plug-and-play
pip install -r requirements.txt
streamlit run app.py
```

---

## 📦 Dataset de prueba

El proyecto incluye compatibilidad con el dataset **Synthetic Market Mix Modelling Dummy Dataset** de Kaggle:

```
KPI:      Unit Sales
Canales:  Door to Door Advertising, Promotion A/B/C Spend
Control:  Seasonality, Own price, Competitor advertising
```

---

## 🛠️ Tecnologías

- **Streamlit** — interfaz web interactiva
- **Pandas / NumPy** — procesamiento de datos
- **Scikit-learn** — modelo de regresión lineal
- **Plotly** — visualizaciones interactivas
- **OpenPyXL** — generación de reporte Excel

---

## 📄 Licencia

MIT License — libre para usar, modificar y distribuir.

---

<p align="center">hecho por: cesarmaruri@gmail.com</p>
