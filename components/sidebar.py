"""Barre latérale : marque, navigation, sélection du scénario et statuts."""

from __future__ import annotations

import streamlit as st

from data.repository import get_building_options
from utils.config import APP_SHORT
from utils.icons import icon

NAV_ITEMS: list[tuple[str, str]] = [
    ("overview", ":material/space_dashboard:  Vue Générale"),
    ("energy", ":material/bolt:  Surveillance Énergétique"),
    ("solar", ":material/solar_power:  Production Photovoltaïque"),
    ("battery", ":material/battery_charging_full:  Batterie & Réseau"),
    ("environment", ":material/thermostat:  Environnement & Équipements"),
    ("settings", ":material/folder_open:  Données & Configuration"),
]

NAV_ITEMS.append(("b2g", ":material/account_tree:  B2G · Architecture & Business"))

# Navigation simple : les pages avancées restent disponibles dans le code,
# mais ne surchargent pas l'interface de démonstration.
NAV_ITEMS = [item for item in NAV_ITEMS if item[0] not in {"environment", "settings"}]

PAGE_KEYS = {label: key for key, label in NAV_ITEMS}


def render_sidebar() -> str:
    """Affiche la navigation et retourne la clé de page sélectionnée."""
    options = get_building_options()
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

        st.markdown('<div class="side-section-label">Scénario de données</div>', unsafe_allow_html=True)
        if options:
            labels = [option["label"] for option in options]
            ids = [option["id"] for option in options]
            current_id = int(st.session_state.get("scenario_building", 520))
            index = ids.index(current_id) if current_id in ids else ids.index(520) if 520 in ids else 0
            chosen = st.selectbox(
                "Bâtiment (données ASHRAE réelles)",
                options=ids,
                format_func=lambda value: next(
                    (option["label"] for option in options if option["id"] == value),
                    f"Bâtiment {value}",
                ),
                index=index,
                key="scenario_building",
                help="174 bâtiments de bureaux disposant de 744 heures de mesures complètes.",
            )
            st.number_input(
                "Couverture PV modélisée (%)",
                min_value=10.0,
                max_value=150.0,
                value=float(st.session_state.get("pv_ratio", 0.75)) * 100.0,
                step=5.0,
                key="pv_ratio_pct",
                help=(
                    "La production réelle de la centrale est mise à l'échelle pour "
                    "représenter ce pourcentage de la consommation du bâtiment. "
                    "Ce bilan est modélisé, pas mesuré."
                ),
            )
            st.session_state["pv_ratio"] = float(st.session_state["pv_ratio_pct"]) / 100.0
            st.session_state["building_id"] = int(chosen)
        else:
            st.warning("Aucun jeu de données réel trouvé dans data/.")
            st.session_state["building_id"] = 520
            st.session_state["pv_ratio"] = 0.75

    return PAGE_KEYS.get(selection, "overview")
