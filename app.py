import streamlit as st
import json
import os
import pandas as pd
from io import BytesIO

# Dateiname für die Speicherung
SAVE_FILE = "n_data.json"

# --- FUNKTIONEN FÜR DATEN ---
def load_data():
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, "r") as f:
            return json.load(f)
    return []

def save_data():
    with open(SAVE_FILE, "w") as f:
        json.dump(st.session_state.historie, f)

# --- INITIALISIERUNG ---
if "historie" not in st.session_state:
    st.session_state.historie = load_data()

PLANT_DATA = {
    "Winterweizen": {"bedarf": 230, "ertrag": 80},
    "Wintergerste": {"bedarf": 180, "ertrag": 70},
    "Winterraps": {"bedarf": 200, "ertrag": 40},
    "Körnermais": {"bedarf": 200, "ertrag": 90},
    "Zuckerrüben": {"bedarf": 170, "ertrag": 650},
    "Kartoffeln": {"bedarf": 180, "ertrag": 400}
}

st.set_page_config(page_title="N-AutoPilot Pro", layout="centered")
st.title("🚜 N-AutoPilot: Fachgerechte Bilanz")

# --- SIDEBAR & BEDARF ---
st.sidebar.header("Feldeinstellungen")
field_name = st.sidebar.text_input("Name des Schlags", "Hinterm Hof")
crop = st.sidebar.selectbox("Kultur wählen", list(PLANT_DATA.keys()))

base_demand = PLANT_DATA[crop]["bedarf"]
base_yield = PLANT_DATA[crop]["ertrag"]

st.subheader(f"Düngebedarf für {crop}")
actual_yield = st.number_input(f"Dein erwarteter Ertrag (dt/ha)", value=float(base_yield), step=1.0)

yield_diff = actual_yield - base_yield
adjusted_demand = base_demand + (yield_diff * 1.2)

st.info(f"Gesetzlicher Bedarf: **{adjusted_demand:.1f} kg N/ha**")

# --- NEUE GABE HINZUFÜGEN ---
with st.expander("Neue Gabe hinzufügen", expanded=True):
    col_date, col_type, col_amount = st.columns([2, 2, 1])
    with col_date:
        datum = st.date_input("Datum")
    with col_type:
        art = st.selectbox("Düngerart", ["KAS", "Harnstoff", "Gülle", "Gärrest", "AHL"])
    with col_amount:
        menge = st.number_input("Menge (kg N/ha)", min_value=0, step=1)
    
    if st.button("Gabe speichern"):
        st.session_state.historie.append({"Datum": str(datum), "Art": art, "N_Menge": menge})
        save_data() # Hier wird die Datei auf die Festplatte geschrieben
        st.rerun()

# --- HISTORIE & SALDO ---
total_n = sum(item["N_Menge"] for item in st.session_state.historie)

if st.session_state.historie:
    st.write("### Deine bisherigen Gaben")
    st.table(st.session_state.historie)
    if st.button("Historie löschen"):
        st.session_state.historie = []
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)
        st.rerun()

st.divider()
saldo = total_n - adjusted_demand

col_a, col_b = st.columns(2)
col_a.metric("Summe Düngung", f"{total_n} kg N")
col_b.metric("N-Saldo", f"{saldo:.1f} kg N", delta=f"{saldo:.1f} kg", delta_color="inverse")

# --- EXPORT ---
if st.session_state.historie:
    df_export = pd.DataFrame(st.session_state.historie)
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_export.to_excel(writer, index=False)
    st.download_button("📥 Excel-Bericht", output.getvalue(), f"N-Bilanz_{field_name}.xlsx")