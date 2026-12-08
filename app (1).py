import re
import unicodedata
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Dashboard Mayores Contables LUX", page_icon="📊", layout="wide")

SHEET_ID = "1Yu1UTf6LvdGTmlUsFgmwkDHsNckUoDv1tZDK1V9V0mE"
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

CENTROS_COSTO = ["Vtas 0 Km", "Vtas Usado", "PPAA", "Repuestos", "Tl. Mec.", "Finanzas", "Mayorista", "ChapyPintu", "Central", "Administr."]
CENTROS_POSVENTA = ["Repuestos", "Tl. Mec.", "Mayorista", "ChapyPintu"]

# Columnas físicas Q:Z del mayor: porcentajes originales de imputación.
# Se copian a campos internos al cargar la base para no confundirlas con
# columnas posteriores que pueden repetir nombres y contener importes.
IMPUTACION_PCT_ETIQUETAS = ["Vtas 0 Km", "Vtas Usado", "PPAA", "Repuestos", "Tl. Mec.", "KINTO", "Mayorista", "ChapyPintu", "Central", "Administr."]

SIGNO_RUBRO = {
    "VENTAS":"-", "INCENTIVOS":"-", "COMIS. P/VTA DIRECTA":"-", "INGRESO EXTRAORDIN":"-",
    "OTROS ING FINANCIERO":"-", "INGRESOS SEGUROS":"-", "COMIS CONSIGNACIONES":"-", "SOBRANTES DE INV.":"-",
    "INTERESES IMPOSITIVO":"+", "MERMAS DE INVENTARIO":"+", "GTOS GESTIO JUDICIAL":"+", "COMISION CHANGO CAR":"+",
    "UTILES Y MAT. DE OFI":"+", "Adm Ctral (No Usar)":"+", "COMIS. A VENDEDORES":"+", "SUELDOS ADM. Y CS.SS":"+",
    "SEGUROS":"+", "SUELDOS ADM CENTRAL":"+", "GTOS ATENCION CLIENT":"+", "UTILES Y MAT DE OFIC":"+",
    "EGRESO EXTRAORDINARI":"+", "TELEFONO E INTERNET":"+", "MANT. RODADOS":"+", "IMPUESTOS Y TASAS":"+",
    "OTROS GTOS FIJOS":"+", "PREPARAC. Y PREENTRE":"+", "SEGURIDAD Y VIGILANC":"+", "HERRAM. MAT. Y FLETE":"+",
    "EGRESOS GESTORIA":"+", "MOVILIDAD Y VIATICOS":"+", "ALQUILERES":"+", "LUZ,AGUA Y GAS":"+",
    "HONORARIOS PROFESION":"+", "Serv. Limpieza":"+", "PUBLICIDAD Y PROMOC.":"+", "COSTO DE REAC. Y ACC":"+",
    "MANTENIM. BS. DE USO":"+", "SERV LUZ.TEL.SUSCRIP":"+", "COM. Y GTOS BANCARIO":"+", "INGRESOS GESTORIA":"+",
    "SS. GRAT. Y CS. INT.":"+", "AMORTIZACIONES":"+", "OTROS EGR. FINANCIER":"+", "IMPUESTOS FINANCIAC":"+",
    "INT. FINANC. VEHICUL":"+", "DESCUENTOS S/ VTAS.":"+", "COSTO DE VENTAS":"+"
}

PNL = [
    ("mas","Ventas",["4-1"],"Margen Bruto Gestión Comercial"),("menos","Descuentos sobre ventas",["4-2"],"Margen Bruto Gestión Comercial"),
    ("menos","Costo de Ventas",["5-1"],"Margen Bruto Gestión Comercial"),("menos","Rdo. Neto Gestoría",["6-1","6-2"],"Margen Bruto Gestión Comercial"),
    ("igual","Margen Bruto Gestión Comercial",[],"Margen Bruto Gestión Comercial"),("menos","Costo Reacondic. y Acces.",["5-2"],"Margen Bruto Secundario"),
    ("igual","Margen Bruto Primario",[],"Margen Bruto Secundario"),("mas","Incentivos",["4-3"],"Margen Bruto Secundario"),
    ("mas","Incentivo Devengado",["4-4"],"Margen Bruto Secundario"),("mas","Comisión Consignaciones",["6-3"],"Margen Bruto Secundario"),
    ("menos","Comisión Pagadas",["6-6"],"Margen Bruto Secundario"),("mas","Comisión P/Vta Directa",["10-1"],"Margen Bruto Secundario"),
    ("igual","Margen Bruto Secundario",[],"Margen Bruto Secundario"),("menos","Mermas de Inventarios",["5-3"],"Otros Ingresos / Egresos"),
    ("menos","Sobrantes de Inventarios",["5-4"],"Otros Ingresos / Egresos"),("menos","Pérdida IVA Usados",["5-5"],"Otros Ingresos / Egresos"),
    ("menos","Horas no aplicadas mecánicos",["6-4"],"Otros Ingresos / Egresos"),("mas","Resultado Venta de PPAA MS",["6-5"],"Otros Ingresos / Egresos"),
    ("mas","Ingresos Seguros y Comis Gestión Vta",["10-4"],"Otros Ingresos / Egresos"),("menos","Egresos Seguros",["11-5"],"Otros Ingresos / Egresos"),
    ("igual","Utilidad Bruta",[],"Utilidad Bruta"),("menos","Comisiones sobre Ventas",["7-2"],"Costos Controlables"),
    ("menos","Sueldos y Cargas Sociales",["8-1"],"Costos Controlables"),("menos","Sueldos Administración y C. Soc.",["8-4"],"Costos Controlables"),
    ("menos","Gastos de Atención clientes",["7-1"],"Costos Controlables"),("menos","Servicios gratuitos y Cargos internos",["7-4"],"Costos Controlables"),
    ("menos","Herramientas, materiales y fletes",["7-6"],"Costos Controlables"),("menos","Publicidad y Promoción",["8-2"],"Costos Controlables"),
    ("menos","Mantenimiento rodados y equipos",["8-3"],"Costos Controlables"),("menos","Movilidad y Viáticos",["8-6"],"Costos Controlables"),
    ("menos","Mantenimiento Bienes de Uso",["8-8"],"Costos Controlables"),("menos","Fuerza motriz, luz, agua y gas",["8-9"],"Costos Controlables"),
    ("menos","Teléfonos e internet",["8-10"],"Costos Controlables"),("menos","Serv. Limpieza",["8-11"],"Costos Controlables"),
    ("menos","Útiles y materiales de oficina",["8-12"],"Costos Controlables"),("menos","Otros Gastos Fijos",["8-13"],"Costos Controlables"),
    ("menos","Alquileres",["8-14"],"Costos Controlables"),("menos","Previsiones Varias",["8-17"],"Costos Controlables"),
    ("menos","Deudores Incobrables",["8-19"],"Costos Controlables"),("menos","Preparación y entrega",["7-3"],"Costos Controlables"),
    ("menos","Seguridad y vigilancia",["8-20"],"Costos Controlables"),("menos","Impuestos",["7-5"],"Costos No Controlables"),
    ("menos","Honorarios profesionales",["8-5"],"Costos No Controlables"),("menos","Recupero de Gastos Toyota",["8-7"],"Costos No Controlables"),
    ("menos","Amortizaciones",["8-15"],"Costos No Controlables"),("menos","Seguros",["8-16"],"Costos No Controlables"),
    ("menos","Impuestos y tasas",["8-18"],"Costos No Controlables"),("igual","Utilidad Operativa Sucursal",[],"Utilidad Operativa Sucursal"),
    ("menos","Sueldos Gtes y Jefes Suc.",["9-1"],"Controlables de Estructura"),("menos","Sueldos Adm. Central",["9-2"],"Controlables de Estructura"),
    ("menos","Prestaciones La Luz",["9-3"],"Controlables de Estructura"),("menos","Movilidad y Viáticos Central",["9-4"],"Controlables de Estructura"),
    ("menos","Mantenimiento Bs Uso Central",["9-5"],"Controlables de Estructura"),("menos","Útiles y materiales de oficina Central",["9-6"],"Controlables de Estructura"),
    ("menos","Serv., Energía, Suscripciones Adm Central",["9-7"],"Controlables de Estructura"),("menos","Alquileres Adm Central",["9-9"],"Controlables de Estructura"),
    ("menos","Amortizaciones Estructura",["9-8"],"Costos no Controlables de Estructura"),("igual","Utilidad Operativa",[],"Utilidad Operativa"),
    ("mas","Intereses Financiación Vehículos",["10-2"],"Ingresos Financieros"),("mas","Otros Ingresos Financieros",["10-3"],"Ingresos Financieros"),
    ("menos","Impuestos Financiación",["11-1"],"Egresos Financieros"),("menos","Intereses Impositivos",["11-2"],"Egresos Financieros"),
    ("menos","Comisiones y gastos bancarios",["11-3"],"Egresos Financieros"),("menos","Financiación cap trab",["11-4"],"Egresos Financieros"),
    ("igual","Resultado antes de Impuestos",[],"Resultado antes de Impuestos"),("menos","Impuesto a las Ganancias",[],"Impuesto a las Ganancias"),
    ("igual","Resultado después de Impuestos",[],"Resultado después de Impuestos"),
    ("info","Egresos Dirección",["9-10"],"Fuera del Resultado Modelado"),
    ("info","Ingresos Extraordinarios",["12-1"],"Fuera del Resultado Modelado"),
    ("info","Egresos Extraordinarios",["12-2"],"Fuera del Resultado Modelado")
]

# ---------- formatos y limpieza ----------
def limpiar_numero(x):
    if pd.isna(x): return 0.0
    if isinstance(x, (int, float, np.number)): return float(x)
    s = str(x).strip().replace("$", "").replace(" ", "").replace("\xa0", "")
    if s == "": return 0.0
    if "," in s and "." in s: s = s.replace(".", "").replace(",", ".")
    elif "," in s: s = s.replace(",", ".")
    try: return float(s)
    except Exception: return 0.0

def limpiar_porcentaje(x):
    if pd.isna(x): return 0.0
    if isinstance(x, (int, float, np.number)): return float(x)
    s = str(x).strip().replace("%", "").replace(" ", "").replace("\xa0", "")
    if s == "": return 0.0
    if "," in s and "." in s: s = s.replace(".", "").replace(",", ".")
    elif "," in s: s = s.replace(",", ".")
    try: return float(s)
    except Exception: return 0.0

def limpiar_texto(x): return "" if pd.isna(x) else str(x).strip()
def normalizar_rubro(x): return "" if pd.isna(x) else str(x).strip().replace(".0", "").replace(" ", "")

def etiqueta_rubro(codigo, nombre):
    """Etiqueta visible única: código Rub-SRub + descripción registrada en el mayor."""
    codigo = limpiar_texto(codigo)
    nombre = limpiar_texto(nombre)
    if codigo and nombre: return f"{codigo} {nombre}"
    return codigo or nombre or "Sin clasificar"

def etiqueta_concepto_pnl(concepto, grupo, rubros):
    """Agrega la codificación sin alterar el concepto interno usado por la lógica."""
    codigos = " + ".join(rubros)
    return f"{codigos} {concepto}" if codigos else concepto

def fmt_money(x):
    try: x = float(x)
    except Exception: x = 0
    return "$ {:,.0f}".format(x).replace(",", ".")

def fmt_money_short(x):
    # Se conserva el nombre por compatibilidad, pero se muestra el importe completo:
    # las abreviaturas M/K dificultaban leer y comparar cifras ejecutivas.
    return fmt_money(x)

def fmt_int(x):
    try: return f"{int(round(float(x))):,}".replace(",", ".")
    except Exception: return "0"

def fmt_pct(x):
    try:
        if pd.isna(x): return ""
        return "{:.1%}".format(float(x))
    except Exception: return ""

def formatear_tabla(df, moneda=(), enteros=(), porcentajes=(), puntos_pct=()):
    """Mantiene tipos numéricos; el formato se aplica con configurar_columnas."""
    return df.copy()

def configurar_columnas(moneda=(), enteros=(), porcentajes=(), puntos_pct=()):
    """Formato visual con miles sin convertir las columnas numéricas a texto."""
    config = {}
    for col in moneda:
        config[col] = st.column_config.NumberColumn(format="$ %,.0f")
    for col in enteros:
        config[col] = st.column_config.NumberColumn(format="%,d")
    for col in porcentajes:
        config[col] = st.column_config.NumberColumn(format="percent")
    for col in puntos_pct:
        config[col] = st.column_config.NumberColumn(format="%.1f%%")
    return config

def signo_factor_por_rubro(nombre_rubro): return -1 if SIGNO_RUBRO.get(limpiar_texto(nombre_rubro), "+") == "-" else 1

def mapa_rubro_a_pnl():
    return pd.DataFrame([
        {
            "Rubro_calc": r,
            "Concepto_PNL_base": concepto,
            "Concepto_PNL": etiqueta_concepto_pnl(concepto, grupo, rubros),
            "Grupo_PNL": grupo,
            "Logica_PNL": logica,
        }
        for logica, concepto, rubros, grupo in PNL for r in rubros
    ])

# ---------- proveedor ----------
def extraer_factura_texto(texto):
    if pd.isna(texto): return ""
    texto = str(texto).upper()
    for patron in [r'\bF[A-Z]\s?\d{4}[- ]?\d{4,8}\b', r'\b[A-Z]{1,2}\s?\d{4}[- ]?\d{4,8}\b', r'\b[A-Z]\d{10,14}\b', r'\b\d{4}[- ]\d{6,8}\b']:
        m = re.search(patron, texto)
        if m: return m.group(0).strip()
    return ""

def extraer_factura(row): return extraer_factura_texto(" ".join([str(row.get(c, "")) for c in ["Detalle", "des res", "Detalle 2"]]))

def _texto_limpio(x):
    if pd.isna(x): return ""
    return re.sub(r"\s+", " ", str(x)).strip()

def _clave_texto(x):
    texto = unicodedata.normalize("NFKD", _texto_limpio(x).upper())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]+", " ", texto).strip()

ALIAS_PROVEEDORES = {
    "LOZANO ROQUE JUAN": "ROQUE JUAN LOZANO", "ROQUE JUAN LOZANO": "ROQUE JUAN LOZANO",
    "TOYOTA ARGENTINA": "TOYOTA ARGENTINA S.A.", "TOYOTA ENTINA": "TOYOTA ARGENTINA S.A.",
    "OVERSOFT": "OVERSOFT S.A.", "ATIEMPO SEGURIDAD": "ATIEMPO SEGURIDAD S.R.L.",
    "CHANGO TRUCK": "CHANGO TRUCK S.A.", "BETA SERVICIO LIMPIEZA": "BETA S.R.L.",
    "BETA SRL": "BETA S.R.L.", "BETA S R L": "BETA S.R.L.", "EJESA": "EJESA",
    "EDESA": "EDESA S.A.", "YPF": "YPF S.A.", "KAESER COMPRESORES": "KAESER COMPRESORES ARGENTINA",
    "HABITAT ECOLOGICO": "HABITAT ECOLOGICO S.A.", "TELECOM ARGENTINA": "TELECOM ARGENTINA S.A.",
    "WURTH ARGENTINA": "WURTH ARGENTINA S.A.", "MANGO360": "MANGO360 S.A.S.",
    "MERCADO LIBRE": "MERCADO LIBRE", "MERCADOLIBRE": "MERCADO LIBRE",
    "MERCADO PAGO": "MERCADO LIBRE", "LOGISTICA Y SERVICIOS": "LOGISTICA Y SERVICIOS AMBIENTALES",
    "ANTONIO ATENOR E HIJOS": "ANTONIO B. ATENOR E HIJOS", "GASNOR": "GASNOR S.A.",
}

NO_PROVEEDOR = [
    "ANUL REINTEGRO", "PRORRATEO", "MOV ", "LICENCIAS SALESFORCE", "SOPORTE EVOLUTIVO",
    "DIFERENCIA RECLAMO", "EGRESOS DE CAJA", "INGRESOS DE CAJA", "SIN IDENTIFICAR",
    "RESUMEN VISA", "DEV PRORRATEO", "CARGO INTERNO"
]

def normalizar_proveedor_nombre(proveedor):
    """Consolida alias evidentes sin recortar la razón social."""
    original = _texto_limpio(proveedor).upper().strip(" -.;,")
    clave = _clave_texto(original)
    for alias, canonico in ALIAS_PROVEEDORES.items():
        if _clave_texto(alias) in clave: return canonico
    return original if original else "PROVEEDOR NO IDENTIFICADO"

def detectar_proveedor(row):
    """Prioriza la razón social de la factura y evita confundir rendidores con proveedores."""
    d2 = _texto_limpio(row.get("Detalle 2", ""))
    des = _texto_limpio(row.get("des res", ""))
    det = _texto_limpio(row.get("Detalle", ""))

    for campo, fuente in [(des, "Descripción del asiento"), (det, "Detalle")]:
        m = re.search(r"(?:F|FC|FA|FB)\s*:?\s*[A-Z]?\d{4,5}[- ]?\d{5,12}\s*[-:]\s*(.+)$", campo, flags=re.I)
        if m:
            candidato = m.group(1).strip(" -.;,")
            if candidato: return normalizar_proveedor_nombre(candidato), fuente, "Alta"

    if d2 and d2 not in {".", "-", "0"} and re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]", d2):
        clave = _clave_texto(d2)
        es_codigo = re.fullmatch(r"(?:VI|MOV|OR|ORO|CR)\s*\d+", clave)
        if not any(_clave_texto(marca) in clave for marca in NO_PROVEEDOR) and not es_codigo:
            return normalizar_proveedor_nombre(d2), "Detalle 2", "Alta"

    if "CAJA" in _clave_texto(des) or "RENDIC" in _clave_texto(det):
        return "PROVEEDOR NO IDENTIFICADO — RENDICIÓN", "Rendición de caja", "Baja"
    return "PROVEEDOR NO IDENTIFICADO", "Sin dato estructurado", "Baja"

def extraer_proveedor(row): return detectar_proveedor(row)[0]

def categoria_proveedor(proveedor, detalle):
    texto = f"{proveedor} {detalle}".upper()
    reglas = {"Marketing digital":["META","GOOGLE","FACEBOOK","INSTAGRAM","ADS","PUBLICIDAD"], "Marketplace / plataformas":["MERCADO LIBRE","MERCADOLIBRE","MERCADO PAGO"], "Combustible / movilidad":["YPF","SHELL","AXION","COMBUSTIBLE","NAFTA","GASOIL"], "Telecomunicaciones":["TELECOM","PERSONAL","MOVISTAR","CLARO","INTERNET","TELEFONO"], "Energía / servicios":["EDESA","EJESA","GASNOR","LUZ","GAS","AGUA","ENERGIA"], "Seguros":["SEGURO","SANCOR","FEDERACION","MAPFRE","ZURICH","SWISS MEDICAL"], "Limpieza":["LIMPIEZA","BETA S.R.L","TAYKA"], "Seguridad":["SEGURIDAD","VIGILANC","ATIEMPO"], "Residuos / ambiente":["HABITAT ECOLOGICO","LOGISTICA Y SERVICIOS AMBIENTALES","RESIDUOS"], "Herramientas / mantenimiento":["KAESER","WURTH","VINCERE","COMPRESOR"], "Toyota / terminal":["TOYOTA"], "Sistemas / software":["OVERSOFT","SIAC","SISTEMA","SOFTWARE","SALESFORCE","MANGO360"], "Alquileres":["LOZANO","ALQUILER","ALQ","FIDEICOMISO"], "Honorarios / profesionales":["HONORARIO","ESTUDIO","ASESOR","CONSULT"]}
    for cat, keys in reglas.items():
        if any(k in texto for k in keys): return cat
    return "Otros / no clasificado"

# ---------- lógica de gestión ----------
def semaforo_variacion(var):
    if pd.isna(var): return "⚪ Sin comparación"
    if var > 0: return "🔴 Aumentó costo"
    if var < 0: return "🟢 Bajó costo"
    return "🟡 Sin cambio"

def severidad_y_motivo(row):
    var_abs = abs(row.get("Variación $", row.get("Evolución $", 0))) if not pd.isna(row.get("Variación $", row.get("Evolución $", np.nan))) else 0
    var_pct_raw = row.get("Variación %", row.get("Evolución %", np.nan)); var_pct = abs(var_pct_raw) if not pd.isna(var_pct_raw) else 0
    actual = abs(row.get("Mes actual", 0)) if not pd.isna(row.get("Mes actual", np.nan)) else 0
    anterior = abs(row.get("Mes anterior", 0)) if not pd.isna(row.get("Mes anterior", np.nan)) else 0
    score, motivos = 0, []
    if anterior == 0 and actual > 0: score += 20; motivos.append("sin gasto en mes anterior")
    if var_abs >= 5_000_000: score += 40; motivos.append("variación mayor a $5M")
    elif var_abs >= 1_000_000: score += 25; motivos.append("variación mayor a $1M")
    elif var_abs >= 300_000: score += 10; motivos.append("variación mayor a $300K")
    if var_pct >= 1: score += 35; motivos.append("variación superior al 100%")
    elif var_pct >= 0.4: score += 20; motivos.append("variación superior al 40%")
    elif var_pct >= 0.15: score += 10; motivos.append("variación superior al 15%")
    if actual >= 5_000_000: score += 20; motivos.append("importe actual mayor a $5M")
    elif actual >= 1_000_000: score += 10; motivos.append("importe actual mayor a $1M")
    sev = "🔴 Crítico" if score >= 70 else "🟠 Alto" if score >= 45 else "🟡 Medio" if score >= 20 else "🟢 Bajo"
    return sev, "; ".join(motivos or ["impacto bajo o sin variación relevante"])

def tipo_evento(row):
    ant, act = row.get("Mes anterior", 0), row.get("Mes actual", 0)
    var = row.get("Variación $", row.get("Evolución $", 0)); var_pct = row.get("Variación %", row.get("Evolución %", np.nan))
    if ant == 0 and act > 0: return "🆕 Nuevo / sin histórico"
    if not pd.isna(var_pct) and var_pct > 1: return "📈 Crecimiento abrupto"
    if var > 0: return "🔴 Mayor presión"
    if var < 0: return "🟢 Mejora"
    return "🟡 Estable"

def preparar_para_labels(fig):
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(uniformtext_minsize=8, uniformtext_mode="hide")
    return fig


def ordenar_categorias_por_total(df, categoria_col, valor_col):
    if df.empty or categoria_col not in df.columns or valor_col not in df.columns:
        return []
    return (
        df.groupby(categoria_col, as_index=False, observed=True)[valor_col]
        .sum()
        .sort_values(valor_col, ascending=False)[categoria_col]
        .astype(str)
        .tolist()
    )

def centros_disponibles(df): return list(dict.fromkeys([x for x in CENTROS_POSVENTA + CENTROS_COSTO if f"{x}_Gestion" in df.columns]))
def default_centros(disponibles, modo="repuestos"):
    if modo == "posventa":
        p = [c for c in CENTROS_POSVENTA if c in disponibles]
        return p if p else disponibles[:1]
    return ["Repuestos"] if "Repuestos" in disponibles else disponibles[:1]
def label_centros(centros_sel):
    if not centros_sel: return "Sin centros"
    p = [c for c in CENTROS_POSVENTA if c in centros_sel]
    if len(centros_sel) == len(p) and len(p) > 1: return "Todos Posventa"
    return " + ".join(centros_sel)
def campo_centros_gestion(df, centros_sel):
    cols = [f"{c}_Gestion" for c in centros_sel if f"{c}_Gestion" in df.columns]
    return df[cols].sum(axis=1) if cols else pd.Series(0, index=df.index)

def normalizar_departamento(x):
    texto = limpiar_texto(x).upper()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c)).strip()

def provincia_desde_sucursal(x):
    texto = normalizar_departamento(x)
    if "JUJUY" in texto: return "Jujuy"
    if any(k in texto for k in ["SALTA", "TARTAGAL", "LAJITAS"]): return "Salta"
    return "Sin provincia identificada"

def construir_ranking_cuentas(base):
    """Combina magnitud, variación, recurrencia y salto para priorizar cuentas."""
    columnas = ["Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Grupo_PNL"]
    if base.empty: return pd.DataFrame()
    mensual = base.groupby(columnas + ["Mes"], as_index=False, observed=True)["Importe_CC"].sum()
    meses = sorted(mensual["Mes"].dropna().unique())
    piv = mensual.pivot_table(index=columnas, columns="Mes", values="Importe_CC", aggfunc="sum", fill_value=0, observed=True).reset_index()
    valores = piv[meses].astype(float) if meses else pd.DataFrame(index=piv.index)
    actual = meses[-1] if meses else None
    anterior = meses[-2] if len(meses) >= 2 else None
    piv["Monto actual"] = piv[actual] if actual else 0.0
    piv["Monto anterior"] = piv[anterior] if anterior else np.nan
    piv["Variación $"] = piv["Monto actual"] - piv["Monto anterior"] if anterior else np.nan
    piv["Variación %"] = np.where(piv["Monto anterior"].abs() > 0, piv["Variación $"] / piv["Monto anterior"].abs(), np.nan)
    historicos = meses[:-1]
    piv["Promedio histórico"] = valores[historicos].mean(axis=1) if historicos else piv["Monto actual"]
    piv["Mediana histórica"] = valores[historicos].median(axis=1) if historicos else piv["Monto actual"]
    if historicos:
        desviacion_mediana = valores[historicos].sub(piv["Mediana histórica"], axis=0).abs()
        piv["MAD histórico"] = desviacion_mediana.median(axis=1)
    else: piv["MAD histórico"] = 0.0
    piv["Total período"] = valores.sum(axis=1) if meses else 0.0
    piv["Meses con gasto"] = (valores.abs() > 0).sum(axis=1) if meses else 0
    piv["Recurrencia"] = piv["Meses con gasto"] / max(len(meses), 1)
    total_actual = piv["Monto actual"].abs().sum()
    piv["Participación"] = np.where(total_actual > 0, piv["Monto actual"].abs() / total_actual, 0)
    umbral_material = max(float(piv["Variación $"].abs().quantile(.75)) if len(piv) else 0, 1.0)
    desvio_robusto = (piv["Monto actual"] - piv["Mediana histórica"]).abs()
    salto_robusto = (len(historicos) >= 2) & (desvio_robusto > 3 * piv["MAD histórico"]) & (desvio_robusto >= umbral_material)
    salto_mensual = (piv["Variación $"].abs() >= umbral_material) & (piv["Variación %"].abs() >= .50)
    piv["Salto abrupto"] = salto_robusto | salto_mensual
    piv["Monto alto estable"] = (piv["Participación"] >= .03) & (piv["Variación %"].abs().fillna(0) <= .15) & (piv["Recurrencia"] >= .50)
    piv["Gasto nuevo"] = (piv["Monto anterior"].fillna(0).abs() == 0) & (piv["Monto actual"].abs() >= umbral_material)
    piv["Puntaje prioridad"] = (
        piv["Participación"].clip(0, .25) / .25 * 35
        + (piv["Variación $"].abs() / max(piv["Variación $"].abs().max(), 1)) * 30
        + piv["Salto abrupto"].astype(int) * 20
        + piv["Recurrencia"] * 10
        + piv["Gasto nuevo"].astype(int) * 5
    ).round(1)
    piv["Clasificación"] = np.select(
        [piv["Salto abrupto"], piv["Monto alto estable"], piv["Gasto nuevo"], piv["Variación $"] > 0],
        ["Salto abrupto", "Monto alto estable", "Gasto nuevo", "Desvío creciente"],
        default="Monitorear"
    )
    return piv.sort_values(["Puntaje prioridad", "Monto actual"], ascending=[False, False])

def construir_flujos_distribucion(base, centros_sel):
    """Abre cada movimiento en origen (Sucursal/Dpto.) y destino (centro de costo)."""
    partes = []
    for centro in centros_sel:
        col = f"{centro}_Gestion"
        if col not in base.columns: continue
        tmp = base[["Mes", "Sucursal", "Dpto", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", col]].copy()
        tmp = tmp.rename(columns={col: "Importe"})
        tmp["Centro destino"] = centro
        partes.append(tmp[tmp["Importe"] != 0])
    if not partes: return pd.DataFrame()
    flujo = pd.concat(partes, ignore_index=True)
    flujo["Departamento origen"] = flujo["Dpto"].apply(lambda x: normalizar_departamento(x).title() or "Sin departamento")
    flujo["Tipo de asignación"] = np.where(
        flujo["Departamento origen"].str.upper().eq("DISTRIBUCION"), "Recibido por distribución", "Asignación directa / sector originante"
    )
    flujo["Provincia"] = flujo["Sucursal"].apply(provincia_desde_sucursal)
    return flujo

@st.cache_data(ttl=600)
def cargar_datos():
    df = pd.read_csv(CSV_URL)
    df.columns = [str(c).strip() for c in df.columns]
    # Guardar las columnas físicas Q:Z como porcentajes antes de tratar importes.
    # Esto evita confundir, por nombres repetidos, el % de imputación con las columnas monetarias posteriores.
    if len(df.columns) >= 26:
        columnas_pct_fisicas = list(df.columns[16:26])
        for posicion, etiqueta in enumerate(IMPUTACION_PCT_ETIQUETAS):
            df[f"Pct_imputacion__{etiqueta}"] = df.iloc[:, 16 + posicion].apply(limpiar_porcentaje).astype("float32")
    else:
        columnas_pct_fisicas = []
    if "Fecha" in df.columns:
        df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce", dayfirst=True)
        df["Mes"] = df["Fecha"].dt.to_period("M").astype(str)
    else:
        df["Fecha"] = pd.NaT; df["Mes"] = "Sin fecha"
    for col in ["Debe", "Haber", "Parcial"]:
        df[col] = df[col].apply(limpiar_numero) if col in df.columns else 0.0
    columnas_originales = [c for c in df.columns if not c.startswith("Pct_imputacion__")]
    columnas_importe_fuente = []
    for centro in CENTROS_COSTO:
        aliases = [centro] + (["KINTO"] if centro == "Finanzas" else [])
        candidatos = [c for c in columnas_originales if any(c == a or c.startswith(f"{a}.") for a in aliases)]
        # Si existen nombres duplicados, pandas agrega .1 a las columnas monetarias: se toma la última.
        origen_importe = candidatos[-1] if candidatos else None
        if origen_importe: columnas_importe_fuente.append(origen_importe)
        df[f"{centro}_Importe"] = df[origen_importe].apply(limpiar_numero) if origen_importe else 0.0
    if "Rub" in df.columns and "SRub" in df.columns:
        df["Rubro_calc"] = df["Rub"].apply(normalizar_rubro) + "-" + df["SRub"].apply(normalizar_rubro)
    elif "union" in df.columns:
        df["Rubro_calc"] = df["union"].apply(normalizar_rubro)
    else: df["Rubro_calc"] = ""
    for col in ["Sucursal", "Nombre cuenta", "Cuenta:", "Cuenta", "Nombre del rubro", "Detalle", "des res", "Detalle 2", "Dpto", "Nro."]:
        if col not in df.columns: df[col] = ""
    if "Cuenta:" not in df.columns and "Cuenta" in df.columns: df["Cuenta:"] = df["Cuenta"]
    df["Sucursal"] = df["Sucursal"].fillna("Sin sucursal").astype(str)
    df["Dpto"] = df["Dpto"].fillna("Sin departamento").astype(str).str.strip()
    df["Cuenta:"] = df["Cuenta:"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    df["Nombre cuenta"] = df["Nombre cuenta"].fillna("Sin nombre de cuenta").astype(str).str.strip()
    df["Nombre del rubro"] = df["Nombre del rubro"].apply(limpiar_texto)
    df["Rubro_etiqueta"] = [etiqueta_rubro(c, n) for c, n in zip(df["Rubro_calc"], df["Nombre del rubro"])]
    df["Signo_rubro"] = df["Nombre del rubro"].map(SIGNO_RUBRO).fillna("+")
    df["Factor_signo"] = df["Nombre del rubro"].apply(signo_factor_por_rubro)
    df["Parcial_Gestion"] = df["Parcial"] * df["Factor_signo"]
    for col in CENTROS_COSTO: df[f"{col}_Gestion"] = df[f"{col}_Importe"] * df["Factor_signo"]
    df = df.merge(mapa_rubro_a_pnl(), on="Rubro_calc", how="left")
    df["Grupo_PNL"] = df["Grupo_PNL"].fillna("Sin clasificar")
    df["Concepto_PNL_base"] = df["Concepto_PNL_base"].fillna("Sin clasificar")
    df["Concepto_PNL"] = df["Concepto_PNL"].fillna(df["Rubro_etiqueta"])
    df["Logica_PNL"] = df["Logica_PNL"].fillna("sin lógica")
    # Extracción vectorizada: evita crear cientos de miles de diccionarios durante el arranque.
    detalle = df["Detalle"].fillna("").astype(str)
    descripcion = df["des res"].fillna("").astype(str)
    detalle2 = df["Detalle 2"].fillna("").astype(str).str.strip()
    texto_movimiento = detalle + " " + descripcion + " " + detalle2
    df["Factura_detectada"] = texto_movimiento.str.extract(
        r"\b((?:F|FC|FA|FB)?\s*[A-Z]?\d{4,5}[- ]\d{5,12})\b", expand=False
    ).fillna("").str.strip()
    # Los mayores usan varios prefijos (F, Ft, FC, NC, ND, CI, etc.) y el
    # número suele venir concatenado. Capturamos la razón social posterior al
    # comprobante y evitamos interpretar códigos internos como proveedores.
    patron_proveedor = r"(?:F(?:T|C)?|FA|FB|NC|ND|NCI|NDI|FG|CI)\s*:?\s*[A-Z]?\d{4,16}(?:[- ]?\d{4,12})?\s*[-:]\s*(.+)$"
    prov_des = descripcion.str.extract(patron_proveedor, flags=re.I, expand=False)
    prov_det = detalle.str.extract(patron_proveedor, flags=re.I, expand=False)
    claves_alias = "|".join(re.escape(_clave_texto(x)) for x in ALIAS_PROVEEDORES)
    d2_clave = detalle2.map(_clave_texto)
    d2_parece_codigo = d2_clave.str.fullmatch(
        r"(?:NVO|REP|OR|ORO|MOVA?|VI|CR|LC|OT|INT|TALLER|USADO|PPAA|KINTO)[A-Z0-9 -]*",
        na=False,
    )
    d2_excluido = d2_clave.str.contains(
        "|".join(re.escape(_clave_texto(x)) for x in NO_PROVEEDOR), na=False, regex=True
    )
    d2_dos_palabras = d2_clave.str.count(r"\b[A-Z]{3,}\b").ge(2)
    d2_alias_conocido = d2_clave.str.contains(claves_alias, na=False, regex=True)
    d2_valido = detalle2.where(
        detalle2.str.len().ge(3)
        & ~detalle2.isin([".", "-", "0"])
        & detalle2.str.contains(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]", regex=True, na=False)
        & ~d2_parece_codigo
        & ~d2_excluido
        & (d2_dos_palabras | d2_alias_conocido)
    )
    proveedor_base = prov_des.combine_first(prov_det).combine_first(d2_valido).fillna("PROVEEDOR NO IDENTIFICADO")
    unicos = proveedor_base.astype(str).unique()
    mapa_proveedores = {p: normalizar_proveedor_nombre(p) for p in unicos}
    df["Proveedor_detectado"] = proveedor_base.map(mapa_proveedores).fillna("PROVEEDOR NO IDENTIFICADO")
    df["Proveedor_fuente"] = np.select(
        [prov_des.notna(), prov_det.notna(), d2_valido.notna()],
        ["Descripción del asiento", "Detalle", "Detalle 2"], default="Sin dato estructurado"
    )
    df["Confianza_proveedor"] = np.select(
        [prov_des.notna() | prov_det.notna(), d2_valido.notna()],
        ["Alta", "Media"], default="Baja"
    )
    texto_categoria = (df["Proveedor_detectado"].astype(str) + " " + texto_movimiento).str.upper()
    reglas_categoria = {
        "Marketing digital":["META","GOOGLE","FACEBOOK","INSTAGRAM","ADS","PUBLICIDAD"],
        "Marketplace / plataformas":["MERCADO LIBRE","MERCADOLIBRE","MERCADO PAGO"],
        "Combustible / movilidad":["YPF","SHELL","AXION","COMBUSTIBLE","NAFTA","GASOIL"],
        "Telecomunicaciones":["TELECOM","PERSONAL","MOVISTAR","CLARO","INTERNET","TELEFONO"],
        "Energía / servicios":["EDESA","EJESA","GASNOR","LUZ","GAS","AGUA","ENERGIA"],
        "Seguros":["SEGURO","SANCOR","FEDERACION","MAPFRE","ZURICH","SWISS MEDICAL"],
        "Limpieza":["LIMPIEZA","BETA S.R.L","TAYKA"], "Seguridad":["SEGURIDAD","VIGILANC","ATIEMPO"],
        "Residuos / ambiente":["HABITAT ECOLOGICO","LOGISTICA Y SERVICIOS AMBIENTALES","RESIDUOS"],
        "Herramientas / mantenimiento":["KAESER","WURTH","VINCERE","COMPRESOR"],
        "Toyota / terminal":["TOYOTA"], "Sistemas / software":["OVERSOFT","SIAC","SISTEMA","SOFTWARE","SALESFORCE","MANGO360"],
        "Alquileres":["LOZANO","ALQUILER","ALQ","FIDEICOMISO"],
        "Honorarios / profesionales":["HONORARIO","ESTUDIO","ASESOR","CONSULT"],
    }
    condiciones = [texto_categoria.str.contains("|".join(re.escape(k) for k in claves), na=False) for claves in reglas_categoria.values()]
    df["Categoria_proveedor"] = np.select(condiciones, list(reglas_categoria.keys()), default="Otros / no clasificado")
    # Las columnas físicas ya fueron preservadas en campos internos; quitarlas evita duplicar memoria.
    columnas_descartar = list(dict.fromkeys(columnas_pct_fisicas + columnas_importe_fuente))
    df = df.drop(columns=[c for c in columnas_descartar if c in df.columns], errors="ignore")
    for col in ["Mes", "Sucursal", "Dpto", "Cuenta:", "Nombre cuenta", "Rubro_calc", "Rubro_etiqueta", "Grupo_PNL", "Concepto_PNL_base", "Concepto_PNL", "Signo_rubro", "Proveedor_detectado", "Proveedor_fuente", "Confianza_proveedor", "Categoria_proveedor"]:
        if col in df.columns: df[col] = df[col].astype("category")
    return df

def preparar_costos(df, centros_sel, grupos, meses):
    base = df[(df["Grupo_PNL"].isin(grupos)) & (df["Mes"].isin(meses))].copy()
    base["Importe_CC"] = campo_centros_gestion(base, centros_sel)
    return base[base["Importe_CC"] != 0].copy()

def auditar_imputacion_horizontal(df, tolerancia=0.0001):
    """Controla exclusivamente los porcentajes originales de las columnas Q:Z."""
    pct_cols = [f"Pct_imputacion__{x}" for x in IMPUTACION_PCT_ETIQUETAS]
    if all(c in df.columns for c in pct_cols):
        porcentajes = df[pct_cols].apply(pd.to_numeric, errors="coerce").fillna(0)
    elif len(df.columns) >= 26:
        porcentajes = df.iloc[:, 16:26].applymap(limpiar_porcentaje)
    else:
        return df.iloc[0:0].copy(), []
    suma_imputacion = porcentajes.sum(axis=1)
    mascara = suma_imputacion > 100 + tolerancia
    control = df.loc[mascara].copy()
    porcentajes_detectados = porcentajes.loc[mascara]
    for posicion, etiqueta in enumerate(IMPUTACION_PCT_ETIQUETAS):
        control[f"Imputación · {etiqueta}"] = porcentajes_detectados.iloc[:, posicion]
    control["Suma imputación %"] = suma_imputacion.loc[mascara]
    control["Exceso %"] = control["Suma imputación %"] - 100
    columnas_mostrar = [f"Imputación · {x}" for x in IMPUTACION_PCT_ETIQUETAS]
    return control.sort_values(["Mes", "Suma imputación %"], ascending=[False, False]), columnas_mostrar

def tabla_variaciones(base, index_cols):
    meses = sorted(base["Mes"].dropna().unique())
    piv = base.pivot_table(index=index_cols, columns="Mes", values="Importe_CC", aggfunc="sum", fill_value=0, observed=True).reset_index()
    if len(meses) >= 2:
        ant, act = meses[-2], meses[-1]
        piv["Mes anterior"] = piv[ant]; piv["Mes actual"] = piv[act]
        piv["Variación $"] = piv["Mes actual"] - piv["Mes anterior"]
        piv["Variación %"] = np.where(piv["Mes anterior"].abs() > 0, piv["Variación $"] / piv["Mes anterior"].abs(), np.nan)
    elif len(meses) == 1:
        act = meses[-1]; piv["Mes anterior"] = np.nan; piv["Mes actual"] = piv[act]; piv["Variación $"] = np.nan; piv["Variación %"] = np.nan
    else:
        piv["Mes anterior"] = np.nan; piv["Mes actual"] = np.nan; piv["Variación $"] = np.nan; piv["Variación %"] = np.nan
    sev = piv.apply(severidad_y_motivo, axis=1)
    piv["Severidad"] = [x[0] for x in sev]; piv["Motivo severidad"] = [x[1] for x in sev]
    piv["Tipo evento"] = piv.apply(tipo_evento, axis=1)
    piv["Semáforo"] = piv["Variación $"].apply(semaforo_variacion)
    piv["Impacto_abs"] = piv["Variación $"].abs()
    return piv.sort_values("Impacto_abs", ascending=False)


def _importe_rubros_mes(df, mes, rubros, centros_sel, magnitud=True):
    """
    Devuelve el importe imputado a los centros seleccionados para los rubros indicados.
    Usa las columnas monetarias de centro de costo, no Parcial_Gestion.
    """
    dmes = df[(df["Mes"] == mes) & (df["Rubro_calc"].isin(rubros))].copy()
    if dmes.empty:
        return 0.0
    valor = campo_centros_gestion(dmes, centros_sel).sum()
    return abs(valor) if magnitud else float(valor)


def _importe_texto_mes(df, mes, centros_sel, palabras_todas=None, palabras_alguna=None):
    """
    Busca movimientos no identificados por Rub/SRub a partir de Detalle/des res/Detalle 2/Nombre cuenta/Nombre rubro.
    Sirve para líneas especiales como Ajuste Costo de Reposición y Transferencia repuestos a taller.
    """
    dmes = df[df["Mes"] == mes].copy()
    if dmes.empty:
        return 0.0

    texto = (
        dmes["Detalle"].astype(str) + " " +
        dmes["des res"].astype(str) + " " +
        dmes["Detalle 2"].astype(str) + " " +
        dmes["Nombre cuenta"].astype(str) + " " +
        dmes["Nombre del rubro"].astype(str)
    ).str.upper()

    mask = pd.Series(True, index=dmes.index)
    if palabras_todas:
        for p in palabras_todas:
            mask &= texto.str.contains(str(p).upper(), na=False, regex=False)
    if palabras_alguna:
        mask_alguna = pd.Series(False, index=dmes.index)
        for p in palabras_alguna:
            mask_alguna |= texto.str.contains(str(p).upper(), na=False, regex=False)
        mask &= mask_alguna

    encontrados = dmes[mask].copy()
    if encontrados.empty:
        return 0.0
    return float(campo_centros_gestion(encontrados, centros_sel).sum())


def construir_pnl_mensual_validado(df, meses, centros_sel):
    """
    Replica la lógica validada contra la cuenta de resultados compartida:
    Margen Bruto Gestión Comercial
    -> Margen Bruto Primario
    -> Margen Bruto Secundario
    -> Otros Ingresos / Egresos
    -> Utilidad Bruta
    -> Transferencia Repuestos a Taller
    -> Costos Controlables / No Controlables
    -> Utilidad Operativa Sucursal
    -> Costos de Estructura
    -> Utilidad Operativa
    -> Resultado Financiero Operativo
    -> Resultado antes de Impuestos
    -> Impuesto a las Ganancias
    -> Resultado después de Impuestos

    Importante:
    - Los gastos se muestran como magnitud positiva, igual que en el modelo validado.
    - Descuentos e Impuesto a las Ganancias se muestran negativos.
    - La transferencia conserva signo según el/los centros seleccionados y se neutraliza al consolidar
      Repuestos + Taller, si la base contiene el movimiento explícito.
    - 9-10 / 12-1 / 12-2 se muestran aparte y NO se incorporan al resultado validado.
    """
    filas = []

    def add(concepto, grupo, rubros="", logica="", valores=None, tipo="detalle"):
        fila = {
            "Grupo": grupo,
            "Concepto": concepto,
            "Concepto visible": f"{rubros} {concepto}" if rubros else concepto,
            "Rubros": rubros,
            "Lógica": logica,
            "Tipo": tipo,
        }
        for m in meses:
            fila[m] = float(valores.get(m, 0.0)) if valores else 0.0
        fila["Acumulado"] = sum(fila[m] for m in meses)
        filas.append(fila)

    # Diccionarios mensuales para subtotales
    ventas = {}
    descuentos = {}
    costo_ventas = {}
    gestoria = {}
    mb_gestion = {}
    ajuste_repos = {}
    reacond = {}
    mb_primario = {}
    incentivos = {}
    incentivo_dev = {}
    consignaciones = {}
    comisiones_pagadas = {}
    com_vta_directa = {}
    mb_secundario = {}

    mermas = {}
    sobrantes = {}
    perdida_iva = {}
    horas_no_aplicadas = {}
    resultado_ppaa = {}
    ingresos_seguros = {}
    egresos_seguros = {}
    otros_ie = {}
    utilidad_bruta = {}
    transferencia = {}

    # Controlables
    controlables_rubros = [
        ("Comisiones sobre Ventas", ["7-2"]),
        ("Sueldos y Cargas Sociales", ["8-1"]),
        ("Sueldos Administración y C. Soc.", ["8-4"]),
        ("Gastos de Atención clientes", ["7-1"]),
        ("Servicios gratuitos y Cargos internos", ["7-4"]),
        ("Herramientas, materiales y fletes", ["7-6"]),
        ("Publicidad y Promoción", ["8-2"]),
        ("Mantenimiento rodados y equipos", ["8-3"]),
        ("Movilidad y Viáticos", ["8-6"]),
        ("Mantenimiento Bienes de Uso", ["8-8"]),
        ("Fuerza motriz, luz, agua y gas", ["8-9"]),
        ("Teléfonos e internet", ["8-10"]),
        ("Serv. Limpieza", ["8-11"]),
        ("Útiles y materiales de oficina", ["8-12"]),
        ("Otros Gastos Fijos", ["8-13"]),
        ("Alquileres", ["8-14"]),
        ("Previsiones Varias", ["8-17"]),
        ("Deudores Incobrables", ["8-19"]),
        ("Preparación y entrega", ["7-3"]),
        ("Seguridad y vigilancia", ["8-20"]),
    ]

    no_controlables_rubros = [
        ("Impuestos", ["7-5"]),
        ("Honorarios profesionales", ["8-5"]),
        ("Recupero de Gastos Toyota", ["8-7"]),
        ("Amortizaciones", ["8-15"]),
        ("Seguros", ["8-16"]),
        ("Impuestos y tasas", ["8-18"]),
    ]

    estructura_controlable_rubros = [
        ("Sueldos Gtes y Jefes Suc.", ["9-1"]),
        ("Sueldos Adm. Central", ["9-2"]),
        ("Prestaciones La Luz", ["9-3"]),
        ("Movilidad y Viáticos", ["9-4"]),
        ("Mantenimiento Bs Uso Central", ["9-5"]),
        ("Útiles y materiales de oficina", ["9-6"]),
        ("Serv., Energía, Suscripciones Adm Central", ["9-7"]),
        ("Alquileres Adm Central", ["9-9"]),
    ]

    estructura_no_controlable_rubros = [
        ("Amortizaciones", ["9-8"]),
    ]

    controlables_detalle = {nombre: {} for nombre, _ in controlables_rubros}
    no_controlables_detalle = {nombre: {} for nombre, _ in no_controlables_rubros}
    est_ctrl_detalle = {nombre: {} for nombre, _ in estructura_controlable_rubros}
    est_noctrl_detalle = {nombre: {} for nombre, _ in estructura_no_controlable_rubros}

    total_controlables = {}
    total_no_controlables = {}
    total_control_no_control = {}
    utilidad_operativa_sucursal = {}
    total_est_ctrl = {}
    total_est_noctrl = {}
    total_estructura = {}
    utilidad_operativa = {}

    int_fin_veh = {}
    otros_ing_fin = {}
    total_ing_fin = {}
    imp_fin = {}
    int_impositivos = {}
    com_gastos_banc = {}
    fin_cap_trab = {}
    total_egr_fin = {}
    resultado_fin_operativo = {}
    resultado_antes_imp = {}
    imp_ganancias = {}
    resultado_despues_imp = {}

    egresos_direccion = {}
    ingresos_extra = {}
    egresos_extra = {}

    for m in meses:
        ventas[m] = _importe_rubros_mes(df, m, ["4-1"], centros_sel, magnitud=True)
        descuentos[m] = -_importe_rubros_mes(df, m, ["4-2"], centros_sel, magnitud=True)
        costo_ventas[m] = _importe_rubros_mes(df, m, ["5-1"], centros_sel, magnitud=True)
        gestoria[m] = _importe_rubros_mes(df, m, ["6-1", "6-2"], centros_sel, magnitud=True)

        mb_gestion[m] = ventas[m] + descuentos[m] - costo_ventas[m] - gestoria[m]

        # Sin Rub/SRub fijo en el esquema compartido: se intenta localizar por texto.
        ajuste_repos[m] = abs(_importe_texto_mes(
            df, m, centros_sel,
            palabras_todas=["AJUSTE", "COSTO"],
            palabras_alguna=["REPOSICION", "REPOSICIÓN"]
        ))
        reacond[m] = _importe_rubros_mes(df, m, ["5-2"], centros_sel, magnitud=True)
        mb_primario[m] = mb_gestion[m] - ajuste_repos[m] - reacond[m]

        incentivos[m] = _importe_rubros_mes(df, m, ["4-3"], centros_sel, magnitud=True)
        incentivo_dev[m] = _importe_rubros_mes(df, m, ["4-4"], centros_sel, magnitud=True)
        consignaciones[m] = _importe_rubros_mes(df, m, ["6-3"], centros_sel, magnitud=True)
        comisiones_pagadas[m] = _importe_rubros_mes(df, m, ["6-6"], centros_sel, magnitud=True)
        com_vta_directa[m] = _importe_rubros_mes(df, m, ["10-1"], centros_sel, magnitud=True)

        mb_secundario[m] = (
            mb_primario[m]
            + incentivos[m]
            + incentivo_dev[m]
            + consignaciones[m]
            - comisiones_pagadas[m]
            + com_vta_directa[m]
        )

        mermas[m] = _importe_rubros_mes(df, m, ["5-3"], centros_sel, magnitud=True)
        sobrantes[m] = _importe_rubros_mes(df, m, ["5-4"], centros_sel, magnitud=True)
        perdida_iva[m] = _importe_rubros_mes(df, m, ["5-5"], centros_sel, magnitud=True)
        horas_no_aplicadas[m] = _importe_rubros_mes(df, m, ["6-4"], centros_sel, magnitud=True)
        resultado_ppaa[m] = _importe_rubros_mes(df, m, ["6-5"], centros_sel, magnitud=True)
        ingresos_seguros[m] = _importe_rubros_mes(df, m, ["10-4"], centros_sel, magnitud=True)
        egresos_seguros[m] = _importe_rubros_mes(df, m, ["11-5"], centros_sel, magnitud=True)

        otros_ie[m] = (
            - mermas[m]
            - sobrantes[m]
            - perdida_iva[m]
            - horas_no_aplicadas[m]
            + resultado_ppaa[m]
            + ingresos_seguros[m]
            - egresos_seguros[m]
        )
        utilidad_bruta[m] = mb_secundario[m] + otros_ie[m]

        # Línea especial. Mantiene el signo que traen los centros seleccionados.
        transferencia[m] = _importe_texto_mes(
            df, m, centros_sel,
            palabras_todas=["REPUEST"],
            palabras_alguna=["TRANSFER", "TALLER"]
        )

        tc = 0.0
        for nombre, rubros in controlables_rubros:
            val = _importe_rubros_mes(df, m, rubros, centros_sel, magnitud=True)
            controlables_detalle[nombre][m] = val
            tc += val
        total_controlables[m] = tc

        tnc = 0.0
        for nombre, rubros in no_controlables_rubros:
            val = _importe_rubros_mes(df, m, rubros, centros_sel, magnitud=True)
            no_controlables_detalle[nombre][m] = val
            tnc += val
        total_no_controlables[m] = tnc
        total_control_no_control[m] = tc + tnc

        utilidad_operativa_sucursal[m] = (
            utilidad_bruta[m]
            + transferencia[m]
            - total_controlables[m]
            - total_no_controlables[m]
        )

        tec = 0.0
        for nombre, rubros in estructura_controlable_rubros:
            val = _importe_rubros_mes(df, m, rubros, centros_sel, magnitud=True)
            est_ctrl_detalle[nombre][m] = val
            tec += val
        total_est_ctrl[m] = tec

        tenc = 0.0
        for nombre, rubros in estructura_no_controlable_rubros:
            val = _importe_rubros_mes(df, m, rubros, centros_sel, magnitud=True)
            est_noctrl_detalle[nombre][m] = val
            tenc += val
        total_est_noctrl[m] = tenc
        total_estructura[m] = tec + tenc

        utilidad_operativa[m] = utilidad_operativa_sucursal[m] - total_estructura[m]

        int_fin_veh[m] = _importe_rubros_mes(df, m, ["10-2"], centros_sel, magnitud=True)
        otros_ing_fin[m] = _importe_rubros_mes(df, m, ["10-3"], centros_sel, magnitud=True)
        total_ing_fin[m] = int_fin_veh[m] + otros_ing_fin[m]

        imp_fin[m] = _importe_rubros_mes(df, m, ["11-1"], centros_sel, magnitud=True)
        int_impositivos[m] = _importe_rubros_mes(df, m, ["11-2"], centros_sel, magnitud=True)
        com_gastos_banc[m] = _importe_rubros_mes(df, m, ["11-3"], centros_sel, magnitud=True)
        fin_cap_trab[m] = _importe_rubros_mes(df, m, ["11-4"], centros_sel, magnitud=True)
        total_egr_fin[m] = imp_fin[m] + int_impositivos[m] + com_gastos_banc[m] + fin_cap_trab[m]

        resultado_fin_operativo[m] = total_ing_fin[m] - total_egr_fin[m]
        resultado_antes_imp[m] = utilidad_operativa[m] + resultado_fin_operativo[m]

        # En la base de mayores puede no existir una línea calculada de impuesto a las ganancias.
        # Si existe rubro/cuenta explícito por texto, se toma; si no, queda 0 y no se inventa.
        imp_ganancias[m] = -abs(_importe_texto_mes(
            df, m, centros_sel,
            palabras_todas=["GANANCIAS"],
            palabras_alguna=["IMPUESTO", "IMP"]
        ))
        resultado_despues_imp[m] = resultado_antes_imp[m] + imp_ganancias[m]

        # Informativos: presentes en el modelo compartido, fuera del resultado mostrado.
        egresos_direccion[m] = _importe_rubros_mes(df, m, ["9-10"], centros_sel, magnitud=True)
        ingresos_extra[m] = _importe_rubros_mes(df, m, ["12-1"], centros_sel, magnitud=True)
        egresos_extra[m] = _importe_rubros_mes(df, m, ["12-2"], centros_sel, magnitud=True)

    # Construcción de la presentación en el mismo orden lógico del modelo validado
    add("Ventas", "Margen Bruto Gestión Comercial", "4-1", "más", ventas)
    add("Descuentos sobre ventas", "Margen Bruto Gestión Comercial", "4-2", "menos", descuentos)
    add("Costo de Ventas", "Margen Bruto Gestión Comercial", "5-1", "menos", costo_ventas)
    add("Rdo. Neto Gestoría", "Margen Bruto Gestión Comercial", "6-1 + 6-2", "menos", gestoria)
    add("Margen Bruto Gestión Comercial", "Margen Bruto Gestión Comercial", "", "igual", mb_gestion, "subtotal")

    add("Ajuste Costo de Reposición", "Margen Bruto Secundario", "", "menos", ajuste_repos)
    add("Costo Reacondic. y Acces.", "Margen Bruto Secundario", "5-2", "menos", reacond)
    add("Margen Bruto Primario", "Margen Bruto Secundario", "", "igual", mb_primario, "subtotal")
    add("Incentivos", "Margen Bruto Secundario", "4-3", "más", incentivos)
    add("Incentivo Devengado", "Margen Bruto Secundario", "4-4", "más", incentivo_dev)
    add("Comisión Consignaciones", "Margen Bruto Secundario", "6-3", "más", consignaciones)
    add("Comisión Pagadas", "Margen Bruto Secundario", "6-6", "menos", comisiones_pagadas)
    add("Comisión P/Vta Directa", "Margen Bruto Secundario", "10-1", "más", com_vta_directa)
    add("Margen Bruto Secundario", "Margen Bruto Secundario", "", "igual", mb_secundario, "subtotal")

    add("Otros Ingresos / Egresos", "Otros Ingresos / Egresos", "", "subtotal", otros_ie, "subtotal")
    add("Mermas de Inventarios", "Otros Ingresos / Egresos", "5-3", "menos", mermas)
    add("Sobrantes de Inventarios", "Otros Ingresos / Egresos", "5-4", "menos", sobrantes)
    add("Pérdida IVA Usados", "Otros Ingresos / Egresos", "5-5", "menos", perdida_iva)
    add("Horas no aplicadas mecánicos", "Otros Ingresos / Egresos", "6-4", "menos", horas_no_aplicadas)
    add("Resultado Venta de PPAA MS", "Otros Ingresos / Egresos", "6-5", "más", resultado_ppaa)
    add("Ingresos Seguros y Comis Gestión Vta", "Otros Ingresos / Egresos", "10-4", "más", ingresos_seguros)
    add("Egresos Seguros", "Otros Ingresos / Egresos", "11-5", "menos", egresos_seguros)
    add("Utilidad Bruta", "Utilidad Bruta", "", "igual", utilidad_bruta, "subtotal")

    add("Transferencia repuestos a taller", "Transferencia interna", "", "+/-", transferencia)
    add("Ctos Controlables y no Controlables", "Costos Operativos", "", "subtotal", total_control_no_control, "subtotal")

    add("Costos Controlables", "Costos Controlables", "", "grupo", {m: 0 for m in meses}, "encabezado")
    for nombre, rubros in controlables_rubros:
        add(nombre, "Costos Controlables", " + ".join(rubros), "menos", controlables_detalle[nombre])
    add("Total costos controlables", "Costos Controlables", "", "total", total_controlables, "subtotal")

    add("Costos No Controlables", "Costos No Controlables", "", "grupo", {m: 0 for m in meses}, "encabezado")
    for nombre, rubros in no_controlables_rubros:
        add(nombre, "Costos No Controlables", " + ".join(rubros), "menos", no_controlables_detalle[nombre])
    add("Total costos no controlables", "Costos No Controlables", "", "total", total_no_controlables, "subtotal")

    add("Utilidad Operativa Sucursal", "Utilidad Operativa Sucursal", "", "igual", utilidad_operativa_sucursal, "subtotal")

    add("Costos Estruct. Adm. Central", "Estructura", "", "subtotal", total_estructura, "subtotal")
    for nombre, rubros in estructura_controlable_rubros:
        add(nombre, "Controlables de Estructura", " + ".join(rubros), "menos", est_ctrl_detalle[nombre])
    add("Total costos Controlables de Estructura", "Controlables de Estructura", "", "total", total_est_ctrl, "subtotal")
    for nombre, rubros in estructura_no_controlable_rubros:
        add(nombre, "Costos no Controlables de Estructura", " + ".join(rubros), "menos", est_noctrl_detalle[nombre])
    add("Total costos no Controlables de Estructura", "Costos no Controlables de Estructura", "", "total", total_est_noctrl, "subtotal")

    add("Utilidad Operativa", "Utilidad Operativa", "", "igual", utilidad_operativa, "subtotal")

    add("Ingresos Financieros", "Ingresos Financieros", "", "subtotal", total_ing_fin, "subtotal")
    add("Intereses Financiación Vehículos", "Ingresos Financieros", "10-2", "más", int_fin_veh)
    add("Otros Ingresos Financieros", "Ingresos Financieros", "10-3", "más", otros_ing_fin)

    add("Egresos Financieros", "Egresos Financieros", "", "subtotal", total_egr_fin, "subtotal")
    add("Impuestos Financiación", "Egresos Financieros", "11-1", "menos", imp_fin)
    add("Intereses Impositivos", "Egresos Financieros", "11-2", "menos", int_impositivos)
    add("Comisiones y gastos bancarios", "Egresos Financieros", "11-3", "menos", com_gastos_banc)
    add("Financiación cap trab", "Egresos Financieros", "11-4", "menos", fin_cap_trab)

    add("Resultado Financiero Operativo", "Resultado Financiero Operativo", "", "igual", resultado_fin_operativo, "subtotal")
    add("Resultado antes de Impuestos", "Resultado antes de Impuestos", "", "igual", resultado_antes_imp, "subtotal")
    add("Impuesto a las Ganancias", "Impuesto a las Ganancias", "", "menos", imp_ganancias)
    add("Resultado después de Impuestos", "Resultado después de Impuestos", "", "igual", resultado_despues_imp, "subtotal")

    add("Egresos Dirección (fuera del resultado validado)", "Fuera del Resultado Modelado", "9-10", "informativo", egresos_direccion)
    add("Ingresos Extraordinarios (fuera del resultado validado)", "Fuera del Resultado Modelado", "12-1", "informativo", ingresos_extra)
    add("Egresos Extraordinarios (fuera del resultado validado)", "Fuera del Resultado Modelado", "12-2", "informativo", egresos_extra)

    return pd.DataFrame(filas)


def construir_pnl_porcentajes(pnl_df, meses):
    """Calcula cada línea como % de Ventas del mismo mes, igual que el modelo de validación."""
    out = pnl_df[["Grupo", "Concepto", "Concepto visible", "Rubros", "Lógica", "Tipo"]].copy()
    for m in meses:
        ventas_rows = pnl_df[pnl_df["Concepto"] == "Ventas"]
        ventas = float(ventas_rows[m].iloc[0]) if not ventas_rows.empty else 0.0
        out[m] = np.where(
            ventas != 0,
            pnl_df[m].astype(float) / abs(ventas),
            np.nan
        )
    return out

def styled_heatmap_percent(df_num):
    row_totals = df_num.abs().sum(axis=1).replace(0, np.nan)
    pct = df_num.abs().div(row_totals, axis=0)
    df_display = df_num.copy().astype(str)
    for idx in df_num.index:
        for col in df_num.columns:
            val, p = df_num.loc[idx, col], pct.loc[idx, col]
            df_display.loc[idx, col] = f"{fmt_money(val)} ({0 if pd.isna(p) else p:.1%})"
    def color_cell(v):
        try: p = float(str(v).split("(")[1].replace("%)", "").replace(",", ".")) / 100
        except Exception: p = 0
        if p >= 0.50: return "background-color: #ffb3b3; color: #111;"
        if p >= 0.30: return "background-color: #ffd6a5; color: #111;"
        if p >= 0.15: return "background-color: #fff3b0; color: #111;"
        if p > 0: return "background-color: #d8f3dc; color: #111;"
        return "background-color: #f5f5f5; color: #777;"
    styler = df_display.style
    return styler.map(color_cell) if hasattr(styler, "map") else styler.applymap(color_cell)

# ---------- Dirección 2.0 ----------
def controlabilidad_concepto(concepto, grupo):
    alta = ["Publicidad y Promoción", "Movilidad y Viáticos", "Útiles y materiales de oficina",
            "Teléfonos e internet", "Serv. Limpieza", "Herramientas, materiales y fletes",
            "Otros Gastos Fijos", "Gastos de Atención clientes", "Mantenimiento rodados y equipos",
            "Mantenimiento Bienes de Uso", "Seguridad y vigilancia", "Servicios gratuitos y Cargos internos"]
    media = ["Alquileres", "Honorarios profesionales", "Seguros", "Fuerza motriz, luz, agua y gas"]
    if concepto in alta: return "Alta"
    if concepto in media: return "Media / negociable"
    if grupo == "Costos No Controlables": return "Baja"
    return "Media"

def accion_recomendada(concepto, controlabilidad):
    reglas = {
        "Publicidad y Promoción": "Exigir objetivo, campaña y retorno; pausar acciones sin resultado medible.",
        "Movilidad y Viáticos": "Abrir viajes y combustible; validar necesidad, frecuencia, autorización y rendición.",
        "Útiles y materiales de oficina": "Definir cupos por sector, centralizar pedidos y evitar compras extraordinarias.",
        "Teléfonos e internet": "Revisar líneas, planes, usuarios activos y servicios duplicados.",
        "Serv. Limpieza": "Separar servicio e insumos; controlar frecuencia, consumo y precio por unidad.",
        "Herramientas, materiales y fletes": "Abrir por artículo/flete; comparar cotizaciones, urgencias y stock disponible.",
        "Otros Gastos Fijos": "Reclasificar conceptos y exigir autorización para gastos no recurrentes.",
        "Gastos de Atención clientes": "Definir presupuesto, motivo y costo por atención; controlar excepciones.",
        "Mantenimiento rodados y equipos": "Aplicar mantenimiento preventivo, tres cotizaciones y seguimiento por unidad.",
        "Mantenimiento Bienes de Uso": "Abrir por activo y trabajo; validar urgencia, recurrencia y presupuesto.",
        "Seguridad y vigilancia": "Revisar horas cubiertas, adicionales, tarifa y alcance contractual.",
        "Servicios gratuitos y Cargos internos": "Abrir por orden, causa y responsable; limitar autorizaciones excepcionales.",
        "Alquileres": "Revisar cláusulas, ajustes y ocupación; renegociar cuando venza el contrato.",
        "Honorarios profesionales": "Validar entregables, recurrencia, tarifa y superposición de servicios.",
        "Seguros": "Comparar cobertura, siniestralidad, franquicias y cotizaciones alternativas.",
        "Fuerza motriz, luz, agua y gas": "Separar consumo y tarifa; revisar distribución, potencia y medidas de eficiencia.",
        "Impuestos": "Validar base, imputación y recuperos posibles; no tratar como recorte operativo.",
        "Impuestos y tasas": "Validar base, imputación y recuperos posibles; no tratar como recorte operativo.",
        "Amortizaciones": "Monitorear e identificar altas/bajas de activos; no tratar como ahorro de caja inmediato.",
    }
    if concepto in reglas: return reglas[concepto]
    if controlabilidad == "Baja": return "Monitorear y validar imputación; buscar optimización indirecta."
    if controlabilidad == "Media / negociable": return "Revisar contrato, alcance, tarifa y condiciones de renovación."
    return "Abrir movimientos, recurrencia y proveedor; definir responsable y próxima acción."

def hipotesis_desvio(concepto, variacion, anterior, actual):
    if anterior == 0 and actual > 0: return "Gasto nuevo o sin movimiento en el mes anterior."
    if variacion < 0: return "Mejora observada: validar ahorro real, estacionalidad o diferimiento de factura."
    texto = concepto.lower()
    if any(k in texto for k in ["mantenimiento", "herramientas", "fletes", "otros gastos"]):
        return "Posible compra o reparación extraordinaria; revisar movimientos de mayor importe."
    if any(k in texto for k in ["limpieza", "seguridad", "alquiler", "teléfono", "luz", "agua", "gas"]):
        return "Posible cambio de tarifa, alcance, consumo o período facturado."
    if any(k in texto for k in ["atención", "movilidad", "publicidad", "servicios gratuitos"]):
        return "Posible aumento de frecuencia, autorizaciones o actividad puntual."
    return "Revisar importe, frecuencia, proveedor e imputación contable."

def construir_matriz_direccion(base):
    claves = ["Grupo_PNL", "Concepto_PNL", "Concepto_PNL_base"]
    matriz = tabla_variaciones(base, claves)
    meses = sorted(base["Mes"].dropna().unique())
    if not meses: return matriz
    actual = meses[-1]
    historicos = meses[:-1]
    if historicos:
        hist_mes = base[base["Mes"].isin(historicos)].groupby(claves + ["Mes"], as_index=False, observed=True)["Importe_CC"].sum()
        hist = hist_mes.groupby(claves, observed=True)["Importe_CC"].mean().rename("Promedio histórico").reset_index()
        matriz = matriz.merge(hist, on=claves, how="left")
    else: matriz["Promedio histórico"] = np.nan
    matriz["Promedio histórico"] = matriz["Promedio histórico"].fillna(0)
    matriz["Desvío vs promedio"] = matriz["Mes actual"] - matriz["Promedio histórico"]
    matriz["Controlabilidad"] = [controlabilidad_concepto(c, g) for c, g in zip(matriz["Concepto_PNL_base"], matriz["Grupo_PNL"])]
    matriz["Hipótesis"] = [hipotesis_desvio(c, v, a, x) for c, v, a, x in zip(matriz["Concepto_PNL_base"], matriz["Variación $"], matriz["Mes anterior"], matriz["Mes actual"])]
    matriz["Acción recomendada"] = [accion_recomendada(c, ctrl) for c, ctrl in zip(matriz["Concepto_PNL_base"], matriz["Controlabilidad"])]
    matriz["Prioridad"] = np.select(
        [
            (matriz["Variación $"] > 0) & matriz["Severidad"].isin(["🔴 Crítico", "🟠 Alto"]) & matriz["Controlabilidad"].ne("Baja"),
            (matriz["Variación $"] > 0) & matriz["Controlabilidad"].ne("Baja"),
            (matriz["Variación $"] < 0),
            matriz["Controlabilidad"].eq("Baja"),
        ],
        ["1 · Actuar", "2 · Revisar", "4 · Validar mejora", "3 · Monitorear"],
        default="3 · Monitorear"
    )
    matriz["Var_pct_visual"] = matriz["Variación %"].clip(-2, 2).fillna(0)
    matriz["Tamaño"] = matriz["Impacto_abs"].clip(lower=1)
    return matriz.sort_values(["Prioridad", "Impacto_abs"], ascending=[True, False])

def aplicar_estilo_figura(fig, altura=390):
    fig.update_layout(
        height=altura, margin=dict(l=15, r=15, t=55, b=15),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Arial", color="#263238"),
        title_font=dict(size=17, color="#173A2B"), legend_title_text="",
        separators=",."
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E8EEE9", zerolinecolor="#B7C7BD")
    fig.update_yaxes(showgrid=False, zerolinecolor="#B7C7BD")
    return fig

def tarjeta_kpi(titulo, valor, detalle="", tono="neutro"):
    colores = {"bien": ("#E8F5EE", "#0B6B3A"), "mal": ("#FDECEC", "#B42318"), "alerta": ("#FFF6DF", "#9A6700"), "neutro": ("#F3F6F4", "#173A2B")}
    fondo, color = colores.get(tono, colores["neutro"])
    st.markdown(f"""
    <div class="lux-kpi" style="background:{fondo};">
      <div class="lux-kpi-title">{titulo}</div>
      <div class="lux-kpi-value" style="color:{color};">{valor}</div>
      <div class="lux-kpi-detail">{detalle}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("""
<style>
:root {--lux-green:#0B6B3A; --lux-dark:#173A2B; --lux-soft:#E8F5EE; --lux-line:#DCE7E0;}
.stApp {background: linear-gradient(180deg, #F7FAF8 0%, #FFFFFF 280px);}
.block-container {padding-top: 1.15rem; padding-bottom: 3rem; max-width: 1550px;}
h1 {font-weight: 800 !important; color: var(--lux-dark) !important; letter-spacing:-0.03em;}
h2, h3 {color: var(--lux-dark) !important; letter-spacing:-0.015em;}
[data-testid="stSidebar"] {background:#F2F7F4; border-right:1px solid var(--lux-line);}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {color:var(--lux-green) !important;}
[data-testid="stMetric"] {background:#FFFFFF; border:1px solid var(--lux-line); padding:16px 18px; border-radius:16px; box-shadow:0 5px 18px rgba(20,60,40,.05);}
[data-testid="stMetricValue"] {font-size:25px; color:var(--lux-dark); font-weight:750;}
[data-testid="stMetricDelta"] {font-size:13px;}
[data-baseweb="tab-list"] {gap:6px; overflow-x:auto; padding-bottom:6px;}
[data-baseweb="tab"] {height:42px; border-radius:12px 12px 0 0; padding:0 14px; white-space:nowrap;}
[aria-selected="true"][data-baseweb="tab"] {background:#E8F5EE; color:#0B6B3A; font-weight:700;}
.lux-kpi {min-height:122px; border-radius:18px; padding:18px 20px; border:1px solid rgba(11,107,58,.10); box-shadow:0 7px 22px rgba(20,60,40,.06);}
.lux-kpi-title {font-size:12px; font-weight:750; text-transform:uppercase; letter-spacing:.055em; color:#597065;}
.lux-kpi-value {font-size:29px; line-height:1.2; font-weight:820; margin-top:8px; letter-spacing:-.035em;}
.lux-kpi-detail {font-size:12px; color:#66756D; margin-top:7px; line-height:1.35;}
.lux-hero {background:linear-gradient(135deg,#0B6B3A 0%,#174F36 100%); color:white; border-radius:22px; padding:25px 28px; margin-bottom:18px; box-shadow:0 12px 30px rgba(11,107,58,.16);}
.lux-hero h2 {color:white !important; margin:0; font-size:27px;}
.lux-hero p {margin:8px 0 0 0; color:#DCEFE4; font-size:14px;}
.lux-section {font-size:17px; font-weight:800; color:#173A2B; margin:17px 0 8px; padding-left:11px; border-left:4px solid #0B6B3A;}
.lux-note {background:#EFF7F2; border:1px solid #D6E9DD; border-radius:14px; padding:14px 16px; color:#274B38; line-height:1.45;}
.lux-alert {background:#FFF6DF; border:1px solid #F0D99B; border-radius:14px; padding:14px 16px; color:#6D5200;}
div[data-testid="stDataFrame"] {border:1px solid var(--lux-line); border-radius:14px; overflow:hidden;}
div[data-testid="stPlotlyChart"] {background:#FFFFFF; border:1px solid var(--lux-line); border-radius:18px; padding:7px; box-shadow:0 5px 18px rgba(20,60,40,.04);}
.stDownloadButton button, .stButton button {border-radius:12px; border-color:#9AC5AA;}
</style>
""", unsafe_allow_html=True)

st.title("Mayores Contables · Gestión de Gastos")
st.caption("Qué cambió · qué pesa aunque no cambie · cómo se distribuyó · dónde actuar")

try: df = cargar_datos()
except Exception as e:
    st.error("No se pudo cargar la base desde Google Sheets."); st.exception(e); st.stop()
if df.empty: st.warning("La base está vacía."); st.stop()

with st.sidebar:
    st.header("Alcance general")
    sucursales = sorted(df["Sucursal"].dropna().astype(str).unique())
    suc_sel = st.multiselect("Sucursal", sucursales, default=sucursales, help="Este filtro se aplica a todas las vistas del tablero.")
    st.caption("Los filtros específicos de centro, costo y período aparecen dentro de cada vista.")

df_filtrado = df[df["Sucursal"].isin(suc_sel)].copy() if suc_sel else df.copy()
meses_all = sorted(df_filtrado["Mes"].dropna().unique())
centros_base = centros_disponibles(df_filtrado)

with st.sidebar:
    st.divider()
    st.subheader("Filtros ejecutivos")
    meses_global = st.multiselect("Meses del análisis", meses_all, default=meses_all[-6:], key="global_meses")
    centros_global = st.multiselect(
        "Centros de costo", centros_base,
        default=default_centros(centros_base, "posventa"), key="global_centros"
    )
    grupos_global = st.multiselect(
        "Categorías", ["Costos Controlables", "Costos No Controlables"],
        default=["Costos Controlables", "Costos No Controlables"], key="global_grupos"
    )
    dptos_disponibles = sorted(df_filtrado["Dpto"].dropna().astype(str).unique())
    dptos_global = st.multiselect("Departamento de origen", dptos_disponibles, default=dptos_disponibles, key="global_dptos")
    comparacion_global = st.selectbox(
        "Comparación principal",
        ["Último mes vs mes anterior", "Último mes vs promedio histórico", "Evolución completa"],
        key="global_comparacion"
    )
    st.caption("Estos filtros alimentan las nuevas vistas ejecutivas. Las vistas históricas conservan sus controles específicos.")

df_global = df_filtrado[df_filtrado["Dpto"].astype(str).isin(dptos_global)].copy() if dptos_global else df_filtrado.copy()
base_global = preparar_costos(df_global, centros_global, grupos_global, meses_global)
ranking_global = construir_ranking_cuentas(base_global) if not base_global.empty else pd.DataFrame()
if not ranking_global.empty and comparacion_global == "Último mes vs promedio histórico":
    ranking_global["Monto anterior"] = ranking_global["Promedio histórico"]
    ranking_global["Variación $"] = ranking_global["Monto actual"] - ranking_global["Promedio histórico"]
    ranking_global["Variación %"] = np.where(
        ranking_global["Promedio histórico"].abs() > 0,
        ranking_global["Variación $"] / ranking_global["Promedio histórico"].abs(), np.nan
    )
    ranking_global["Monto alto estable"] = (
        (ranking_global["Participación"] >= .03)
        & (ranking_global["Variación %"].abs().fillna(0) <= .15)
        & (ranking_global["Recurrencia"] >= .50)
    )
    ranking_global["Clasificación"] = np.select(
        [ranking_global["Salto abrupto"], ranking_global["Monto alto estable"], ranking_global["Gasto nuevo"], ranking_global["Variación $"] > 0],
        ["Salto abrupto", "Monto alto estable", "Gasto nuevo", "Desvío creciente"], default="Monitorear"
    )

tab_resumen, tab_focos, tab_cuentas, tab_distribucion, tab_acciones, tab_resultados, tab_auditoria = st.tabs([
    "🧭 Resumen", "🎯 Focos", "📒 Cuentas", "🔀 Distribución", "🤝 Proveedores y acciones", "📑 Resultados", "🛡️ Auditoría"
])

# ---------- Nuevas vistas orientadas a decisiones ----------
with tab_resumen:
    st.markdown('<div class="lux-section">Radar automático de cuentas</div>', unsafe_allow_html=True)
    if ranking_global.empty:
        st.info("No hay datos para los filtros ejecutivos seleccionados.")
    else:
        meses_g = sorted(base_global["Mes"].dropna().unique())
        mes_g = meses_g[-1]
        gasto_g = base_global.loc[base_global["Mes"] == mes_g, "Importe_CC"].sum()
        anterior_g = meses_g[-2] if len(meses_g) > 1 else None
        gasto_ant_g = base_global.loc[base_global["Mes"] == anterior_g, "Importe_CC"].sum() if anterior_g else np.nan
        variacion_g = gasto_g - gasto_ant_g if anterior_g else np.nan
        estable_g = ranking_global[ranking_global["Monto alto estable"]]
        saltos_g = ranking_global[ranking_global["Salto abrupto"]]
        mayor_cuenta_g = ranking_global.sort_values("Monto actual", ascending=False).iloc[0]
        r1, r2, r3, r4, r5 = st.columns(5)
        with r1: tarjeta_kpi(f"Gasto {mes_g}", fmt_money(gasto_g), label_centros(centros_global))
        with r2: tarjeta_kpi("Variación", fmt_money(variacion_g), f"contra {anterior_g or 'sin comparación'}", "mal" if variacion_g > 0 else "bien")
        with r3: tarjeta_kpi("Cuentas de monto alto estable", fmt_int(len(estable_g)), "No presentan gran desvío, pero concentran costo", "alerta")
        with r4: tarjeta_kpi("Saltos abruptos", fmt_int(len(saltos_g)), "Cambio material contra patrón histórico", "mal" if len(saltos_g) else "bien")
        with r5: tarjeta_kpi("Cuenta de mayor peso", fmt_money(mayor_cuenta_g["Monto actual"]), f"{mayor_cuenta_g['Cuenta:']} · {mayor_cuenta_g['Nombre cuenta']}")
        mensajes = []
        if not estable_g.empty:
            x = estable_g.sort_values("Monto actual", ascending=False).iloc[0]
            mensajes.append(f"**Oportunidad estructural:** {x['Cuenta:']} · {x['Nombre cuenta']} concentra {fmt_money(x['Monto actual'])} aunque su variación mensual es baja.")
        if not saltos_g.empty:
            x = saltos_g.sort_values("Variación $", key=lambda s: s.abs(), ascending=False).iloc[0]
            mensajes.append(f"**Salto principal:** {x['Cuenta:']} · {x['Nombre cuenta']} varió {fmt_money(x['Variación $'])}.")
        if mensajes: st.markdown(f'<div class="lux-alert">{" ".join(mensajes)}</div>', unsafe_allow_html=True)
        radar = ranking_global.head(8).copy()
        st.dataframe(
            formatear_tabla(
                radar[["Puntaje prioridad", "Clasificación", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Monto actual", "Variación $", "Variación %", "Participación", "Recurrencia"]],
                moneda=["Monto actual", "Variación $"], enteros=["Puntaje prioridad"],
                porcentajes=["Variación %", "Participación", "Recurrencia"],
            ),
            use_container_width=True, hide_index=True, height=330,
            column_config=configurar_columnas(
                moneda=["Monto actual", "Variación $"], enteros=["Puntaje prioridad"],
                porcentajes=["Variación %", "Participación", "Recurrencia"],
            ),
        )

with tab_focos:
    st.subheader("🎯 Un solo tablero para decidir dónde mirar")
    st.caption("Combina desvío, magnitud, recurrencia y comportamiento histórico. Una cuenta puede ser foco aunque no haya variado.")
    if not ranking_global.empty:
        tipo_foco = st.radio(
            "Tipo de atención",
            ["Todos", "Monto alto estable", "Salto abrupto", "Gasto nuevo", "Desvío creciente"],
            index=0, horizontal=True, key="tipo_foco_nuevo"
        )
        foco = ranking_global.copy() if tipo_foco == "Todos" else ranking_global[ranking_global["Clasificación"] == tipo_foco].copy()
        foco["Variación visual"] = foco["Variación %"].clip(-2, 2).fillna(0)
        foco["Monto visual"] = foco["Monto actual"].abs()
        if foco.empty:
            st.success("No se detectaron cuentas dentro de este tipo de alerta para la selección actual.")
        else:
            fig_foco = px.scatter(
                foco, x="Variación visual", y="Monto visual", size="Participación", color="Clasificación",
                hover_name="Nombre cuenta", hover_data={"Cuenta:":True, "Rubro_etiqueta":True, "Monto actual":":,.0f", "Variación $":":,.0f", "Variación %":":.1%", "Puntaje prioridad":True, "Variación visual":False, "Monto visual":False, "Participación":":.1%"},
                title="Matriz de atención: monto alto vs variación",
                color_discrete_map={"Salto abrupto":"#C62828", "Monto alto estable":"#E38B16", "Gasto nuevo":"#7B61A8", "Desvío creciente":"#D9A400", "Monitorear":"#607D8B"}
            )
            fig_foco.add_vline(x=0, line_dash="dash", line_color="#9BAAA1")
            fig_foco.update_xaxes(tickformat=".0%", title="Variación mensual")
            fig_foco.update_yaxes(tickformat=",.0f", tickprefix="$ ", title="Monto del último mes")
            aplicar_estilo_figura(fig_foco, 500)
            st.plotly_chart(fig_foco, use_container_width=True)
            st.dataframe(
                formatear_tabla(
                    foco[["Puntaje prioridad", "Clasificación", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Monto anterior", "Monto actual", "Variación $", "Variación %", "Promedio histórico", "Participación", "Recurrencia"]].head(40),
                    moneda=["Monto anterior", "Monto actual", "Variación $", "Promedio histórico"],
                    enteros=["Puntaje prioridad"], porcentajes=["Variación %", "Participación", "Recurrencia"],
                ),
                use_container_width=True, hide_index=True, height=480,
                column_config=configurar_columnas(
                    moneda=["Monto anterior", "Monto actual", "Variación $", "Promedio histórico"],
                    enteros=["Puntaje prioridad"], porcentajes=["Variación %", "Participación", "Recurrencia"],
                ),
            )

with tab_cuentas:
    st.subheader("📒 Cuentas contables: magnitud, recurrencia y explicación")
    st.caption("Prioriza cuentas de mayor peso aunque su importe sea parecido al mes anterior.")
    if ranking_global.empty:
        st.info("No hay datos para analizar cuentas.")
    else:
        cuentas_rank = ranking_global.sort_values("Monto actual", ascending=False).copy()
        cuentas_rank["Acumulado participación"] = cuentas_rank["Participación"].cumsum()
        patrones_seguimiento = ["TARJETA", "HONORARIOS", "25413", "MANTENIMIENTO SISTEM", "MOVILIDAD", "PUBLICIDAD", "SEGURIDAD"]
        mascara_seguimiento = pd.Series(False, index=cuentas_rank.index)
        texto_cuentas = (cuentas_rank["Cuenta:"].astype(str) + " " + cuentas_rank["Nombre cuenta"].astype(str)).str.upper()
        for patron in patrones_seguimiento:
            mascara_seguimiento |= texto_cuentas.str.contains(patron, na=False, regex=False)
        seguimiento = cuentas_rank[mascara_seguimiento].copy()
        if not seguimiento.empty:
            with st.expander("Cuentas sugeridas para seguimiento permanente", expanded=True):
                st.caption("Se identifican por el número y nombre realmente presentes en la base; no se hardcodean códigos dudosos.")
                st.dataframe(
                    formatear_tabla(
                        seguimiento[["Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Monto actual", "Variación $", "Participación", "Clasificación"]],
                        moneda=["Monto actual", "Variación $"], porcentajes=["Participación"],
                    ),
                    use_container_width=True, hide_index=True,
                    column_config=configurar_columnas(
                        moneda=["Monto actual", "Variación $"], porcentajes=["Participación"],
                    ),
                )
        top_pareto = cuentas_rank.head(20).copy()
        top_pareto["Etiqueta"] = top_pareto["Monto actual"].apply(fmt_money_short)
        fig_pareto = px.bar(top_pareto, x="Cuenta:", y="Monto actual", text="Etiqueta", color="Clasificación", title="Cuentas que concentran el gasto del último mes")
        fig_pareto.update_xaxes(tickangle=-45)
        fig_pareto.update_yaxes(tickformat=",.0f", tickprefix="$ ")
        aplicar_estilo_figura(fig_pareto, 420)
        st.plotly_chart(fig_pareto, use_container_width=True)
        opciones_cuenta = (cuentas_rank["Cuenta:"].astype(str) + " · " + cuentas_rank["Nombre cuenta"].astype(str)).tolist()
        cuenta_elegida = st.selectbox("Cuenta para explicar", opciones_cuenta, key="cuenta_analitica_nueva")
        codigo_elegido = cuenta_elegida.split(" · ", 1)[0]
        detalle_cuenta = base_global[base_global["Cuenta:"].astype(str) == codigo_elegido].copy()
        fila_cuenta = cuentas_rank[cuentas_rank["Cuenta:"].astype(str) == codigo_elegido].iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Monto actual", fmt_money(fila_cuenta["Monto actual"]))
        c2.metric("Participación", fmt_pct(fila_cuenta["Participación"]))
        c3.metric("Variación", fmt_money(fila_cuenta["Variación $"]), fmt_pct(fila_cuenta["Variación %"]))
        c4.metric("Diagnóstico", fila_cuenta["Clasificación"])
        evo_cta = detalle_cuenta.groupby("Mes", as_index=False, observed=True)["Importe_CC"].sum().sort_values("Mes")
        evo_cta["Etiqueta"] = evo_cta["Importe_CC"].apply(fmt_money_short)
        fig_cta = px.line(evo_cta, x="Mes", y="Importe_CC", markers=True, text="Etiqueta", title=f"Evolución mensual · {cuenta_elegida}", color_discrete_sequence=["#0B6B3A"])
        fig_cta.update_traces(textposition="top center", line=dict(width=3))
        fig_cta.update_yaxes(tickformat=",.0f", tickprefix="$ ")
        aplicar_estilo_figura(fig_cta, 360)
        st.plotly_chart(fig_cta, use_container_width=True)
        a1, a2, a3 = st.columns(3)
        with a1:
            por_suc = detalle_cuenta.groupby("Sucursal", as_index=False, observed=True)["Importe_CC"].sum().sort_values("Importe_CC", ascending=False)
            fig = px.bar(por_suc, x="Sucursal", y="Importe_CC", title="Por sucursal", color_discrete_sequence=["#0B6B3A"]); fig.update_yaxes(tickformat=",.0f", tickprefix="$ "); aplicar_estilo_figura(fig, 320); st.plotly_chart(fig, use_container_width=True)
        with a2:
            por_prov = detalle_cuenta.groupby("Proveedor_detectado", as_index=False, observed=True)["Importe_CC"].sum().sort_values("Importe_CC", ascending=False).head(10)
            fig = px.bar(por_prov.sort_values("Importe_CC"), x="Importe_CC", y="Proveedor_detectado", orientation="h", title="Por proveedor", color_discrete_sequence=["#2D7FB8"]); fig.update_xaxes(tickformat=",.0f", tickprefix="$ "); aplicar_estilo_figura(fig, 320); st.plotly_chart(fig, use_container_width=True)
        with a3:
            por_dpto = detalle_cuenta.groupby("Dpto", as_index=False, observed=True)["Importe_CC"].sum().sort_values("Importe_CC", ascending=False).head(10)
            fig = px.bar(por_dpto.sort_values("Importe_CC"), x="Importe_CC", y="Dpto", orientation="h", title="Por departamento de origen", color_discrete_sequence=["#D98C10"]); fig.update_xaxes(tickformat=",.0f", tickprefix="$ "); aplicar_estilo_figura(fig, 320); st.plotly_chart(fig, use_container_width=True)
        mov_cta = detalle_cuenta.copy(); mov_cta["Impacto_abs"] = mov_cta["Importe_CC"].abs(); mov_cta = mov_cta.sort_values("Impacto_abs", ascending=False)
        with st.expander("Movimientos principales de la cuenta"):
            st.dataframe(
                formatear_tabla(
                    mov_cta[[c for c in ["Mes", "Fecha", "Sucursal", "Dpto", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Proveedor_detectado", "Detalle", "des res", "Detalle 2", "Importe_CC"] if c in mov_cta.columns]].head(250),
                    moneda=["Importe_CC"],
                ),
                use_container_width=True, hide_index=True, height=500,
                column_config=configurar_columnas(moneda=["Importe_CC"]),
            )

with tab_distribucion:
    st.subheader("🔀 Origen, distribución y destino del gasto")
    st.caption("Distingue gasto asignado directamente de gasto recibido por distribución y compara criterios entre sucursales/provincias.")
    flujo_global = construir_flujos_distribucion(base_global, centros_global)
    if flujo_global.empty:
        st.info("No hay importes distribuidos para los filtros seleccionados.")
    else:
        por_tipo = flujo_global.groupby("Tipo de asignación", as_index=False, observed=True)["Importe"].sum()
        directo = por_tipo.loc[por_tipo["Tipo de asignación"] == "Asignación directa / sector originante", "Importe"].sum()
        distribuido = por_tipo.loc[por_tipo["Tipo de asignación"] == "Recibido por distribución", "Importe"].sum()
        total_flujo = directo + distribuido
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Costo analizado", fmt_money(total_flujo))
        d2.metric("Asignación directa", fmt_money(directo), fmt_pct(directo / total_flujo if total_flujo else np.nan))
        d3.metric("Recibido por distribución", fmt_money(distribuido), fmt_pct(distribuido / total_flujo if total_flujo else np.nan))
        d4.metric("Centros receptores", fmt_int(flujo_global["Centro destino"].nunique()))
        col_a, col_b = st.columns(2)
        with col_a:
            suc_tipo = flujo_global.groupby(["Sucursal", "Tipo de asignación"], as_index=False, observed=True)["Importe"].sum()
            fig = px.bar(suc_tipo, x="Sucursal", y="Importe", color="Tipo de asignación", barmode="stack", title="Asignación directa y distribución por sucursal", color_discrete_sequence=["#0B6B3A", "#D98C10"])
            fig.update_xaxes(tickangle=-30); fig.update_yaxes(tickformat=",.0f", tickprefix="$ "); aplicar_estilo_figura(fig, 420); st.plotly_chart(fig, use_container_width=True)
        with col_b:
            sankey_base = flujo_global.groupby(["Departamento origen", "Centro destino"], as_index=False, observed=True)["Importe"].sum()
            sankey_base = sankey_base[sankey_base["Importe"].abs() > 0]
            origenes = sankey_base["Departamento origen"].astype(str).unique().tolist()
            destinos = sankey_base["Centro destino"].astype(str).unique().tolist()
            nodos = origenes + [d for d in destinos if d not in origenes]
            mapa_nodos = {n:i for i,n in enumerate(nodos)}
            fig_sankey = go.Figure(go.Sankey(
                node=dict(label=nodos, pad=15, thickness=16, color="#B7D9C4"),
                link=dict(source=[mapa_nodos[x] for x in sankey_base["Departamento origen"]], target=[mapa_nodos[x] for x in sankey_base["Centro destino"]], value=sankey_base["Importe"].abs().tolist(), color="rgba(11,107,58,.25)")
            ))
            fig_sankey.update_layout(title="Departamento de origen → centro receptor", height=420, margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig_sankey, use_container_width=True)

        st.markdown("### Criterios de imputación por cuenta y provincia")
        cuentas_dist = sorted(base_global["Cuenta:"].dropna().astype(str).unique())
        cuenta_dist = st.selectbox("Cuenta para comparar criterios", cuentas_dist, key="cuenta_criterio_distribucion")
        criterio = base_global[base_global["Cuenta:"].astype(str) == cuenta_dist].copy()
        criterio["Provincia"] = criterio["Sucursal"].apply(provincia_desde_sucursal)
        pct_cols = [f"Pct_imputacion__{x}" for x in IMPUTACION_PCT_ETIQUETAS if f"Pct_imputacion__{x}" in criterio.columns]
        if pct_cols:
            criterio_prov = criterio.groupby("Provincia", as_index=False, observed=True)[pct_cols].mean()
            criterio_prov = criterio_prov.rename(columns={c:c.replace("Pct_imputacion__", "") for c in pct_cols})
            st.dataframe(criterio_prov, use_container_width=True, hide_index=True, column_config={c.replace("Pct_imputacion__", ""): st.column_config.NumberColumn(format="%.1f%%") for c in pct_cols})
            if len(criterio_prov) > 1:
                rangos = criterio_prov.drop(columns="Provincia").max() - criterio_prov.drop(columns="Provincia").min()
                diferencias = rangos[rangos >= 10].sort_values(ascending=False)
                if not diferencias.empty:
                    st.warning("Se detectaron diferencias de al menos 10 puntos porcentuales entre provincias en: " + ", ".join([f"{c} ({v:.1f} pp)" for c,v in diferencias.items()]))
                else: st.success("No se detectan diferencias provinciales superiores a 10 puntos porcentuales para esta cuenta.")
        else: st.info("La base no contiene disponibles las columnas físicas Q:Z para comparar criterios.")

        st.markdown("### Sucursal 1: qué origina, qué distribuye y hacia dónde")
        col_suc = "Suc." if "Suc." in base_global.columns else None
        if col_suc:
            cod_suc = base_global[col_suc].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
            base_s1 = base_global[cod_suc == "1"].copy()
        else:
            base_s1 = base_global[base_global["Sucursal"].astype(str).str.contains("Casa Central|Sucursal 1|Suc. 1", case=False, na=False)].copy()
        if base_s1.empty:
            st.info("No se identificaron movimientos de Sucursal 1 con los filtros actuales.")
        else:
            flujo_s1 = construir_flujos_distribucion(base_s1, centros_global)
            resumen_s1 = flujo_s1.groupby(["Tipo de asignación", "Centro destino"], as_index=False, observed=True)["Importe"].sum().sort_values("Importe", ascending=False)
            st.dataframe(
                formatear_tabla(resumen_s1, moneda=["Importe"]),
                use_container_width=True, hide_index=True,
                column_config=configurar_columnas(moneda=["Importe"]),
            )

# ---------- Proveedores y plan de acción ----------
with tab_acciones:
    st.subheader("🤝 Proveedores y acciones concretas")
    st.caption("Concentra gasto, recurrencia y capacidad de intervención. La recomendación distingue comprar menos, pagar menos, renegociar o controlar.")
    if base_global.empty:
        st.info("No hay datos para los filtros ejecutivos seleccionados.")
    else:
        acciones_base = base_global.copy()
        acciones_base["Proveedor_detectado"] = acciones_base["Proveedor_detectado"].fillna("PROVEEDOR NO IDENTIFICADO")
        proveedor_identificado = ~acciones_base["Proveedor_detectado"].astype(str).str.startswith("PROVEEDOR NO IDENTIFICADO")
        base_identificada = acciones_base[proveedor_identificado].copy()
        base_sin_proveedor = acciones_base[~proveedor_identificado].copy()
        gasto_total_prov = acciones_base["Importe_CC"].abs().sum()
        gasto_identificado = base_identificada["Importe_CC"].abs().sum()
        gasto_sin_proveedor = base_sin_proveedor["Importe_CC"].abs().sum()
        cobertura_proveedor = gasto_identificado / gasto_total_prov if gasto_total_prov else 0
        prov = base_identificada.groupby(["Proveedor_detectado", "Categoria_proveedor"], as_index=False, observed=True).agg(
            Gasto=("Importe_CC", "sum"),
            Movimientos=("Importe_CC", "size"),
            Meses=("Mes", "nunique"),
            Cuentas=("Cuenta:", "nunique"),
            Sucursales=("Sucursal", "nunique"),
        )
        prov["Participación"] = np.where(prov["Gasto"].abs().sum() > 0, prov["Gasto"].abs() / prov["Gasto"].abs().sum(), 0)
        prov["Acción sugerida"] = np.select(
            [
                prov["Categoria_proveedor"].isin(["Toyota / terminal", "Sistemas / software"]),
                prov["Movimientos"] >= prov["Movimientos"].quantile(.75),
                prov["Sucursales"] > 1,
                prov["Participación"] >= .05,
            ],
            [
                "Validar contrato, alcance y uso; monitorear antes de recortar.",
                "Comprar menos: revisar frecuencia, consumo, autorizaciones y pedidos repetidos.",
                "Consolidar compras entre sucursales y negociar volumen.",
                "Pagar menos: cotizar alternativas y renegociar tarifa/condiciones.",
            ],
            default="Revisar necesidad, precio, recurrencia y proveedor alternativo."
        )
        prov = prov.sort_values("Gasto", ascending=False)
        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Proveedores identificados", fmt_int(prov["Proveedor_detectado"].nunique()))
        p2.metric("Top 10 · concentración", fmt_pct(prov.head(10)["Participación"].sum()))
        p3.metric("Proveedor principal", prov.iloc[0]["Proveedor_detectado"] if not prov.empty else "Sin datos")
        p4.metric("Gasto proveedor principal", fmt_money(prov.iloc[0]["Gasto"] if not prov.empty else 0))
        st.markdown(
            f'<div class="lux-note"><b>Cobertura de identificación:</b> {fmt_pct(cobertura_proveedor)} del gasto. '
            f'Quedan {fmt_money(gasto_sin_proveedor)} sin proveedor identificable; ese importe se informa por separado y no distorsiona el ranking.</div>',
            unsafe_allow_html=True,
        )
        if prov.empty:
            st.warning("No se identificaron proveedores confiables para los filtros seleccionados. Revisá el detalle de movimientos sin proveedor.")
            st.dataframe(
                formatear_tabla(
                    base_sin_proveedor[[c for c in ["Mes", "Fecha", "Sucursal", "Cuenta:", "Nombre cuenta", "Detalle", "des res", "Detalle 2", "Importe_CC"] if c in base_sin_proveedor.columns]].head(250),
                    moneda=["Importe_CC"],
                ),
                use_container_width=True, hide_index=True, height=500,
                column_config=configurar_columnas(moneda=["Importe_CC"]),
            )
            st.stop()
        top_prov = prov.head(15).copy()
        top_prov["Etiqueta"] = top_prov["Gasto"].apply(fmt_money_short)
        fig_prov = px.bar(
            top_prov.sort_values("Gasto"), x="Gasto", y="Proveedor_detectado", orientation="h",
            color="Categoria_proveedor", text="Etiqueta", title="Proveedores con mayor representación"
        )
        preparar_para_labels(fig_prov)
        fig_prov.update_xaxes(tickformat=",.0f", tickprefix="$ ")
        aplicar_estilo_figura(fig_prov, 500)
        st.plotly_chart(fig_prov, use_container_width=True)
        st.dataframe(
            formatear_tabla(
                prov[["Proveedor_detectado", "Categoria_proveedor", "Gasto", "Participación", "Movimientos", "Meses", "Cuentas", "Sucursales", "Acción sugerida"]].head(60),
                moneda=["Gasto"], porcentajes=["Participación"], enteros=["Movimientos", "Meses", "Cuentas", "Sucursales"],
            ),
            use_container_width=True, hide_index=True, height=500,
            column_config=configurar_columnas(
                moneda=["Gasto"], porcentajes=["Participación"], enteros=["Movimientos", "Meses", "Cuentas", "Sucursales"],
            ),
        )
        proveedor_sel = st.selectbox("Proveedor para revisar", prov["Proveedor_detectado"].tolist(), key="proveedor_accion_nuevo")
        mov_prov = acciones_base[acciones_base["Proveedor_detectado"] == proveedor_sel].copy()
        por_cuenta = mov_prov.groupby(["Cuenta:", "Nombre cuenta", "Rubro_etiqueta"], as_index=False, observed=True)["Importe_CC"].sum().sort_values("Importe_CC", ascending=False)
        st.markdown("#### Cuentas y movimientos relacionados")
        st.dataframe(
            formatear_tabla(por_cuenta.head(30), moneda=["Importe_CC"]),
            use_container_width=True, hide_index=True,
            column_config=configurar_columnas(moneda=["Importe_CC"]),
        )
        mov_prov["Impacto_abs"] = mov_prov["Importe_CC"].abs()
        st.dataframe(
            formatear_tabla(
                mov_prov.sort_values("Impacto_abs", ascending=False)[[c for c in ["Mes", "Fecha", "Sucursal", "Dpto", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Detalle", "des res", "Detalle 2", "Importe_CC"] if c in mov_prov.columns]].head(150),
                moneda=["Importe_CC"],
            ),
            use_container_width=True, hide_index=True, height=430,
            column_config=configurar_columnas(moneda=["Importe_CC"]),
        )

# ---------- Resultados ----------
with tab_resultados:
    st.subheader("📑 Resultados y estructura mensual")
    st.caption("Cuenta de resultados reconstruida desde los mayores para los centros y meses de los filtros ejecutivos.")
    if not centros_global or not meses_global:
        st.warning("Seleccioná al menos un centro de costo y un mes.")
    else:
        pnl_nuevo = construir_pnl_mensual_validado(df_global, sorted(meses_global), centros_global)
        ultimo = sorted(meses_global)[-1]
        subtotales = pnl_nuevo[pnl_nuevo["Tipo"] == "subtotal"].copy()
        r1, r2, r3, r4 = st.columns(4)
        def valor_resultado(nombre):
            x = pnl_nuevo.loc[pnl_nuevo["Concepto"] == nombre, ultimo]
            return float(x.iloc[0]) if not x.empty else 0.0
        ventas_r = valor_resultado("Ventas")
        ub_r = valor_resultado("Utilidad Bruta")
        uo_r = valor_resultado("Utilidad Operativa")
        rai_r = valor_resultado("Resultado antes de Impuestos")
        r1.metric("Ventas", fmt_money(ventas_r))
        r2.metric("Utilidad Bruta", fmt_money(ub_r), fmt_pct(ub_r / ventas_r if ventas_r else np.nan))
        r3.metric("Utilidad Operativa", fmt_money(uo_r), fmt_pct(uo_r / ventas_r if ventas_r else np.nan))
        r4.metric("Resultado antes de impuestos", fmt_money(rai_r), fmt_pct(rai_r / ventas_r if ventas_r else np.nan))
        pnl_mostrar = pnl_nuevo[["Grupo", "Concepto visible", "Lógica", "Tipo"] + sorted(meses_global) + ["Acumulado"]].rename(columns={"Concepto visible": "Concepto"}).copy()
        st.dataframe(
            formatear_tabla(pnl_mostrar, moneda=sorted(meses_global) + ["Acumulado"]),
            use_container_width=True, hide_index=True, height=760,
            column_config=configurar_columnas(moneda=sorted(meses_global) + ["Acumulado"]),
        )
        if not subtotales.empty:
            evo_resultados = subtotales.melt(id_vars=["Concepto"], value_vars=sorted(meses_global), var_name="Mes", value_name="Importe")
            fig_res = px.line(evo_resultados, x="Mes", y="Importe", color="Concepto", markers=True, title="Evolución de resultados y subtotales")
            fig_res.update_yaxes(tickformat=",.0f", tickprefix="$ ")
            aplicar_estilo_figura(fig_res, 420)
            st.plotly_chart(fig_res, use_container_width=True)

# ---------- Auditoría y movimientos ----------
with tab_auditoria:
    st.subheader("🛡️ Auditoría contable y trazabilidad")
    aud_signos, aud_mov, aud_pct, aud_modelo = st.tabs(["Signos", "Movimientos", "Imputaciones >100%", "Modelo"])
    with aud_signos:
        signos = df_global.groupby(["Rubro_etiqueta", "Signo_rubro"], as_index=False, observed=True).agg(
            Parcial_original=("Parcial", "sum"), Parcial_gestion=("Parcial_Gestion", "sum"), Movimientos=("Parcial", "size")
        )
        st.dataframe(
            formatear_tabla(signos, moneda=["Parcial_original", "Parcial_gestion"], enteros=["Movimientos"]),
            use_container_width=True, hide_index=True, height=600,
            column_config=configurar_columnas(moneda=["Parcial_original", "Parcial_gestion"], enteros=["Movimientos"]),
        )
    with aud_mov:
        buscar_nuevo = st.text_input("Buscar cuenta, proveedor, factura, detalle o rubro", key="buscar_movimientos_nuevo")
        if not buscar_nuevo:
            st.info("Ingresá un texto para consultar movimientos. La búsqueda se ejecuta bajo demanda.")
        else:
            texto = buscar_nuevo.lower()
            mascara = pd.Series(False, index=df_global.index)
            for col in ["Cuenta:", "Nombre cuenta", "Detalle", "des res", "Detalle 2", "Rubro_etiqueta", "Proveedor_detectado", "Factura_detectada"]:
                if col in df_global.columns:
                    mascara |= df_global[col].astype(str).str.lower().str.contains(texto, na=False, regex=False)
            resultado_mov = df_global[mascara].copy()
            st.metric("Movimientos encontrados", fmt_int(len(resultado_mov)))
            st.dataframe(
                formatear_tabla(
                    resultado_mov[[c for c in ["Fecha", "Mes", "Sucursal", "Dpto", "Cuenta:", "Nombre cuenta", "Rubro_etiqueta", "Proveedor_detectado", "Factura_detectada", "Detalle", "des res", "Detalle 2", "Parcial_Gestion"] if c in resultado_mov.columns]].head(500),
                    moneda=["Parcial_Gestion"],
                ),
                use_container_width=True, hide_index=True, height=620,
                column_config=configurar_columnas(moneda=["Parcial_Gestion"]),
            )
            st.download_button("Descargar búsqueda", resultado_mov.to_csv(index=False).encode("utf-8-sig"), "movimientos_filtrados.csv", "text/csv")
    with aud_pct:
        mes_aud = st.selectbox("Mes a revisar", ["Todos"] + sorted(df_global["Mes"].dropna().unique(), reverse=True), key="mes_aud_nuevo")
        if st.button("Analizar columnas Q:Z", key="boton_aud_nuevo"):
            base_aud = df_global if mes_aud == "Todos" else df_global[df_global["Mes"] == mes_aud]
            sospechosos, pct_mostrar = auditar_imputacion_horizontal(base_aud)
            a1, a2, a3 = st.columns(3)
            a1.metric("Renglones revisados", fmt_int(len(base_aud)))
            a2.metric("Superiores al 100%", fmt_int(len(sospechosos)))
            a3.metric("Máxima imputación", (f"{sospechosos['Suma imputación %'].max():.1f}%".replace(".", ",")) if not sospechosos.empty else "0%")
            if sospechosos.empty:
                st.success("No se detectaron renglones cuya suma horizontal supere el 100%.")
            else:
                cols_aud = [c for c in ["Fecha", "Mes", "Sucursal", "Cuenta:", "Nombre cuenta", "Nro.", "Detalle", "Dpto", "Rubro_etiqueta"] + pct_mostrar + ["Suma imputación %", "Exceso %"] if c in sospechosos.columns]
                st.dataframe(sospechosos[cols_aud], use_container_width=True, hide_index=True, height=600)
                st.download_button("Descargar inconsistencias", sospechosos[cols_aud].to_csv(index=False).encode("utf-8-sig"), "imputaciones_superiores_100.csv", "text/csv")
        else:
            st.info("El control se ejecuta al presionar el botón para no sobrecargar el tablero.")
    with aud_modelo:
        st.markdown("""
        **Reglas principales**

        - Q:Z se interpretan exclusivamente como porcentajes originales de imputación.
        - Las columnas monetarias posteriores se utilizan para calcular el impacto por centro de costo.
        - Los rubros se muestran con código y descripción.
        - Una cuenta puede ser prioritaria por desvío, magnitud, recurrencia, gasto nuevo o salto abrupto.
        - La distribución se identifica por el campo Departamento y se abre hacia los centros receptores.
        - Las auditorías pesadas se ejecutan bajo demanda.
        """)
