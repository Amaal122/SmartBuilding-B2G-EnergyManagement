"""Barre latérale : marque, navigation et rappel du mode démonstration."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from data.csv_loader import (
    DEFAULT_BUILDING_ID,
    get_available_buildings,
    get_building_info,
    has_real_csv_data,
)
from utils.config import APP_NAME, APP_SHORT, APP_VERSION
from utils.formatting import fr_datetime
from utils.icons import icon

NAV_ITEMS: list[tuple[str, str]] = [
    ("overview", ":material/space_dashboard:  Vue Générale"),
    ("energy", ":material/bolt:  Surveillance Énergétique"),
    ("solar", ":material/solar_power:  Production Photovoltaïque"),
    ("battery", ":material/battery_charging_full:  Batterie & Réseau"),
    ("environment", ":material/thermostat:  Environnement & Équipements"),
    ("settings", ":material/folder_open:  Données & Configuration"),
]

PAGE_KEYS = {label: key for key, label in NAV_ITEMS}


def render_sidebar(latest_timestamp: pd.Timestamp | None = None) -> tuple[str, int]:
    """Affiche la navigation et retourne (page_key, building_id)."""
    with st.sidebar:
        st.markdown(
            f"""
<div class="sbems-brand">
  <div class="sbems-brand-logo">{icon("building", size=23)}</div>
  <div>
    <div class="sbems-brand-title">{APP_SHORT}</div>
    <div class="sbems-brand-sub">Smart Building EMS</div>
  </div>
</div>
<div class="side-section-label">Navigation</div>
""",
            unsafe_allow_html=True,
        )

        selection = st.radio(
            "Navigation",
            options=[label for _, label in NAV_ITEMS],
            label_visibility="collapsed",
            key="nav_page",
        )

        # --- Sélecteur de bâtiment (CSV uniquement) ---
        building_id = DEFAULT_BUILDING_ID
        csv_connected = has_real_csv_data()
        if csv_connected:
            buildings = get_available_buildings()
            labels = [b["label"] for b in buildings]
            ids = [b["id"] for b in buildings]
            default_idx = ids.index(DEFAULT_BUILDING_ID) if DEFAULT_BUILDING_ID in ids else 0

            st.markdown('<div class="side-section-label">Bâtiment analysé</div>', unsafe_allow_html=True)
            selected_label = st.selectbox(
                "Bâtiment",
                options=labels,
                index=default_idx,
                key="selected_building",
                label_visibility="collapsed",
                help="Choisir un bâtiment de bureaux ASHRAE avec 744 heures de données complètes.",
            )
            building_id = ids[labels.index(selected_label)]
            binfo = get_building_info(building_id)
            sqft_str = f"{binfo['sqft']:,} ft²" if binfo.get("sqft") else "—"
            st.markdown(
                f'<div class="side-status" style="margin-top:4px">'
                f'<div class="side-status-row"><span>ID</span><span class="val">#{building_id}</span></div>'
                f'<div class="side-status-row"><span>Surface</span><span class="val">{sqft_str}</span></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        last_measure = (
            fr_datetime(latest_timestamp) if latest_timestamp is not None else "—"
        )
        if csv_connected:
            banner = """
<div class="side-demo">
  <div class="side-demo-head"><span class="pulse-dot"></span> DONNÉES KAGGLE</div>
  <p>Séries énergétiques ASHRAE + PV Solar Plant 1.<br>
  Batterie et capteurs intérieurs estimés.</p>
</div>"""
            status_rows = """
  <div class="side-status-row"><span>Mode</span><span class="val">CSV préparés</span></div>
  <div class="side-status-row"><span>Source</span><span class="val">data/processed/</span></div>
  <div class="side-status-row"><span>Base CSV</span><span class="val">3 fichiers liés</span></div>
  <div class="side-status-row"><span>Passerelle IoT</span><span class="val off">Non connectée</span></div>"""
            measure_label = "Dernière mesure CSV"
        else:
            banner = """
<div class="side-demo">
  <div class="side-demo-head"><span class="pulse-dot"></span> DEMO MODE</div>
  <p>Données synthétiques générées localement. Aucun capteur, onduleur,
  compteur ou batterie physique n'est connecté.</p>
</div>"""
            status_rows = """
  <div class="side-status-row"><span>Mode</span><span class="val">Simulation</span></div>
  <div class="side-status-row"><span>Backend</span><span class="val off">Non connecté</span></div>
  <div class="side-status-row"><span>Base de données</span><span class="val off">Non configurée</span></div>
  <div class="side-status-row"><span>Passerelle IoT</span><span class="val off">Non connectée</span></div>"""
            measure_label = "Dernière mesure simulée"

        st.markdown(
            f"""
{banner}
<div class="side-status">
{status_rows}
</div>
<div class="side-footer">
  <div>{icon("clock", size=11)} {measure_label}</div>
  <div style="color:#A9C4E2;margin-top:2px">{last_measure}</div>
  <div style="margin-top:9px"><strong>{APP_NAME}</strong><br>Version {APP_VERSION}</div>
</div>
""",
            unsafe_allow_html=True,
        )

    return PAGE_KEYS.get(selection, "overview"), building_id
