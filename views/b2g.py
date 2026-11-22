"""Page B2G : architecture du microgrid, plateforme et modèle économique.

Cette page complète la démonstration énergétique avec les éléments attendus
dans un projet Building-to-Grid. Les éléments d'intégration restent des
propositions d'architecture : aucun équipement réel n'est connecté.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.header import render_header
from components.ui import demo_notice, panel_head, section_heading, stat_tiles, status_pill
from data import repository
from data.repository import ScenarioContext
from services.battery_simulation import BatteryParams, summarize_dispatch
from services.economic_analysis import EconomicAssumptions, analyze
from services.energy_calculations import energy_kpis
from utils import formatting as fmt
from utils.config import currency_symbol


def _money(value: float | None, symbol: str) -> str:
    if value is None:
        return "—"
    return f"{fmt.fr_number(value, 0)} {symbol}"


def _battery_params(config: dict[str, Any]) -> BatteryParams:
    return BatteryParams(
        capacity_kwh=float(config.get("battery_capacity_kwh", 200.0)),
        initial_soc_pct=float(config.get("battery_initial_soc", 50.0)),
        max_charge_kw=float(config.get("battery_max_charge_kw", 50.0)),
        max_discharge_kw=float(config.get("battery_max_discharge_kw", 50.0)),
        charge_efficiency=float(config.get("battery_charge_efficiency", 0.95)),
        discharge_efficiency=float(config.get("battery_discharge_efficiency", 0.95)),
        min_soc_pct=float(config.get("battery_min_soc", 10.0)),
        max_soc_pct=float(config.get("battery_max_soc", 95.0)),
    )


def _architecture_card(title: str, subtitle: str, state: str, tone: str) -> str:
    return f"""
<div style="border:1px solid #DCE4EF;border-radius:12px;padding:14px 16px;
background:#FFFFFF;min-height:105px;box-shadow:0 1px 2px rgba(15,23,42,.04)">
  <div style="font-weight:700;color:#0B2545;margin-bottom:6px">{title}</div>
  <div style="font-size:12px;color:#64748B;line-height:1.45">{subtitle}</div>
  <div style="margin-top:10px">{status_pill(state, tone)}</div>
</div>
"""


def _render_microgrid(ctx: ScenarioContext, config: dict[str, Any]) -> None:
    section_heading(
        "Production en microgrid",
        "Composants, flux d'énergie et principaux défis d'un bâtiment connecté au réseau.",
        right_html=status_pill("ARCHITECTURE CONCEPTUELLE", "purple"),
        kicker="PARTIE 1",
    )

    with st.container(border=True):
        panel_head("Chaîne énergétique proposée", "Flux de référence pour le scénario B2G", icon_name="layers")
        cols = st.columns(5, gap="small")
        cards = [
            ("Production PV", "151,3 kWc configurables<br>Production historique", "Données réelles", "good"),
            ("EMS / contrôleur", "Arbitrage PV, charge et réseau<br>Règles de dispatch", "À intégrer", "warn"),
            ("Batterie", "SOC, charge, décharge<br>Rendements configurables", "Simulée", "warn"),
            ("Bâtiment", "Charges tertiaires<br>Consommation horaire", "Données réelles", "good"),
            ("Réseau", "Import, export, tarif<br>Mode connecté", "Modélisé", "purple"),
        ]
        for column, (title, subtitle, state, tone) in zip(cols, cards):
            with column:
                st.markdown(_architecture_card(title, subtitle, state, tone), unsafe_allow_html=True)
        st.caption("Architecture fonctionnelle proposée : le projet actuel simule les flux et ne pilote aucun équipement.")

    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            panel_head("Composants à prévoir", "Périmètre matériel et logiciel", icon_name="layers")
            st.markdown(
                """
                - panneaux photovoltaïques, onduleurs et protections ;
                - compteur bidirectionnel et analyseur de qualité d'énergie ;
                - batterie, BMS et convertisseur bidirectionnel ;
                - contrôleur EMS relié au BMS, aux charges et au réseau ;
                - capteurs de température, occupation et équipements CVC ;
                - passerelle de communication et supervision utilisateur.
                """
            )
    with right:
        with st.container(border=True):
            panel_head("Challenges techniques", "Points à traiter avant un déploiement réel", icon_name="alert")
            st.markdown(
                """
                - intermittence solaire et prévision de la demande ;
                - synchronisation des compteurs et qualité des données ;
                - limites de puissance, SOC et vieillissement batterie ;
                - fonctionnement en mode connecté ou îloté ;
                - protection électrique, sécurité et reprise après panne ;
                - cybersécurité des passerelles et contrôle des accès.
                """
            )


def _render_platform() -> None:
    section_heading(
        "Plateforme digitale du bâtiment",
        "Chemin recommandé entre les équipements physiques, les données et la décision énergétique.",
        right_html=status_pill("PRÊT POUR ÉVOLUTION", "good"),
        kicker="PARTIE 2",
    )
    with st.container(border=True):
        panel_head("Architecture numérique cible", "Les briques en bleu sont présentes dans la démo ; les autres sont à intégrer.", icon_name="cloud")
        steps = [
            ("Équipements", "Compteurs · PV · BMS · capteurs", "À connecter", "warn"),
            ("Gateway", "MQTT · Modbus TCP · BACnet/IP", "Préparé", "purple"),
            ("Données", "Base temporelle · API · qualité", "À développer", "warn"),
            ("EMS", "Règles · optimisation · alertes", "Partiellement simulé", "warn"),
            ("Dashboard", "Streamlit · KPI · export", "Disponible", "good"),
        ]
        cols = st.columns(len(steps), gap="small")
        for column, (title, subtitle, state, tone) in zip(cols, steps):
            with column:
                st.markdown(_architecture_card(title, subtitle, state, tone), unsafe_allow_html=True)

    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            panel_head("Fonctions digitales", "Ce que la plateforme doit apporter à l'exploitant", icon_name="activity")
            st.markdown(
                """
                - visualiser les consommations et les flux en temps réel ;
                - centraliser les données PV, réseau, batterie et CVC ;
                - déclencher des alertes et un journal d'événements ;
                - comparer les bâtiments et détecter les anomalies ;
                - produire des rapports d'énergie et de performance ;
                - exposer une API pour le BMS, l'ERP ou la facturation.
                """
            )
    with right:
        with st.container(border=True):
            panel_head("Sécurité et gouvernance", "Conditions nécessaires avant le temps réel", icon_name="shield")
            st.markdown(
                """
                - authentification et rôles exploitant / maintenance / administrateur ;
                - chiffrement des communications et rotation des secrets ;
                - journal d'audit des commandes et modifications ;
                - sauvegarde, rétention et qualité des données ;
                - séparation supervision / commande avant tout pilotage physique.
                """
            )


def _render_business(ctx: ScenarioContext, config: dict[str, Any]) -> None:
    section_heading(
        "Business models et rentabilité",
        "Trois modèles commerciaux possibles, illustrés par l'estimation du scénario courant.",
        right_html=status_pill("ESTIMATION", "warn"),
        kicker="PARTIE 3",
    )
    frame = ctx.frame
    params = _battery_params(config)
    result = repository.get_reference_battery_result(frame, params)
    before = energy_kpis(frame)
    after = summarize_dispatch(result, params)
    assumptions = EconomicAssumptions(
        import_price=float(config.get("energy_cost", 0.2516)),
        export_price=float(config.get("export_price", 0.05)),
        battery_cost_per_kwh=float(config.get("battery_cost_per_kwh", 350.0)),
        pv_cost_per_kwp=float(config.get("pv_cost_per_kwp", 900.0)),
        om_rate_pct=float(config.get("om_rate_pct", 1.0)),
        lifetime_years=int(config.get("lifetime_years", 15)),
    )
    economics = analyze(
        before,
        after,
        assumptions,
        hours=len(frame),
        capacity_kwh=params.capacity_kwh,
        pv_capacity_kwp=float(config.get("pv_capacity_kwp", 0.0)),
    )
    symbol = currency_symbol(config)
    stat_tiles(
        [
            {"label": "Économie annuelle", "value": _money(economics["annual_savings"], symbol), "sub": "projection sur 8 760 h", "accent": "green", "icon": "trend-up"},
            {"label": "Investissement indicatif", "value": _money(economics["investment"], symbol), "sub": "PV + batterie", "accent": "blue", "icon": "euro"},
            {"label": "Retour simple", "value": fmt.fr_number(economics["payback_years"], 1) if economics["payback_years"] is not None else "—", "unit": "ans", "sub": "hors actualisation", "accent": "amber", "icon": "clock"},
            {"label": "ROI durée de vie", "value": fmt.fr_number(economics["roi_pct"], 1) if economics["roi_pct"] is not None else "—", "unit": "%", "sub": "estimation", "accent": "purple", "icon": "activity"},
        ],
        columns=4,
    )

    with st.container(border=True):
        panel_head("Offres possibles", "La valeur vendue n'est pas uniquement le matériel", icon_name="euro")
        st.dataframe(
            [
                {"Modèle": "Prestation de service", "Client": "Exploitant / facility manager", "Revenus": "Audit + installation + maintenance", "Valeur": "Réduction de facture et suivi"},
                {"Modèle": "Cloud / SaaS", "Client": "Portefeuille de bâtiments", "Revenus": "Abonnement mensuel par site", "Valeur": "Supervision, alertes et rapports"},
                {"Modèle": "Energy-as-a-Service", "Client": "Entreprise sans CAPEX", "Revenus": "Contrat de performance / partage économies", "Valeur": "Solution financée et pilotée"},
                {"Modèle": "Matériel + logiciel", "Client": "Entreprise industrielle ou tertiaire", "Revenus": "Vente PV, batterie, EMS et licences", "Valeur": "Autonomie et maîtrise des ressources"},
            ],
            hide_index=True,
            width="stretch",
        )
    st.info(
        "Les montants sont des hypothèses configurables, pas des tarifs vérifiés. "
        "Une étude réelle devra ajouter les coûts de raccordement, installation, financement, maintenance, dégradation et fiscalité."
    )


def _render_deployment(ctx: ScenarioContext) -> None:
    section_heading(
        "Déploiement et démonstration",
        "Une feuille de route utilisable pour présenter la solution B2G au groupe et au jury.",
        right_html=status_pill("DÉMO LOCALE", "purple"),
        kicker="PARTIE 4",
    )
    phases = [
        ("1", "Audit", "Inventorier compteurs, PV, charges, contrats et contraintes électriques."),
        ("2", "Pilote données", "Connecter un site en lecture seule et vérifier qualité, fréquence et horodatage."),
        ("3", "Optimisation", "Comparer les scénarios PV, batterie, effacement et import réseau."),
        ("4", "Déploiement", "Étendre aux bâtiments, sécuriser les accès et documenter la maintenance."),
        ("5", "Performance", "Suivre économies, autoconsommation, disponibilité, confort et émissions."),
    ]
    cols = st.columns(len(phases), gap="small")
    for column, (number, title, description) in zip(cols, phases):
        with column:
            st.markdown(
                f"""
<div style="border-left:3px solid #2563EB;padding:4px 12px 8px 14px;min-height:150px">
  <div style="font-size:12px;color:#2563EB;font-weight:800">ÉTAPE {number}</div>
  <div style="font-weight:700;color:#0B2545;margin:7px 0">{title}</div>
  <div style="font-size:12px;color:#64748B;line-height:1.5">{description}</div>
</div>
""",
                unsafe_allow_html=True,
            )

    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            panel_head("Script de démonstration — 5 minutes", "Parcours conseillé pour votre présentation", icon_name="refresh")
            st.markdown(
                """
                1. sélectionner le bâtiment et expliquer la provenance des données ;
                2. montrer les KPI consommation, PV, import et autoconsommation ;
                3. ouvrir « Batterie & Réseau » et comparer les scénarios A/B ;
                4. ouvrir cette page pour relier technique, numérique et économie ;
                5. terminer par les limites et la feuille de route de déploiement.
                """
            )
    with right:
        with st.container(border=True):
            panel_head("Critères de succès", "Indicateurs à mesurer après installation réelle", icon_name="check")
            st.markdown(
                """
                - baisse de l'import réseau et de la pointe ;
                - hausse de l'autoconsommation et de l'autosuffisance ;
                - disponibilité des données et temps de détection des anomalies ;
                - économies nettes après maintenance et financement ;
                - maintien du confort et absence de commande dangereuse.
                """
            )
    demo_notice(
        "La démo utilise des historiques ASHRAE/PV et des calculs locaux. "
        "Aucun résultat ne constitue encore un retour d'expérience de déploiement physique."
    )


def _render_simple(ctx: ScenarioContext, config: dict[str, Any]) -> None:
    """Affichage court pour la démonstration en classe."""
    frame = ctx.frame
    kpis = energy_kpis(frame)
    params = _battery_params(config)
    battery_result = repository.get_reference_battery_result(frame, params)
    before = kpis
    after = summarize_dispatch(battery_result, params)
    economics = analyze(
        before,
        after,
        EconomicAssumptions(
            import_price=float(config.get("energy_cost", 0.2516)),
            export_price=float(config.get("export_price", 0.05)),
            battery_cost_per_kwh=float(config.get("battery_cost_per_kwh", 350.0)),
            pv_cost_per_kwp=float(config.get("pv_cost_per_kwp", 900.0)),
            om_rate_pct=float(config.get("om_rate_pct", 1.0)),
            lifetime_years=int(config.get("lifetime_years", 15)),
        ),
        hours=len(frame),
        capacity_kwh=params.capacity_kwh,
        pv_capacity_kwp=float(config.get("pv_capacity_kwp", 0.0)),
    )
    symbol = currency_symbol(config)

    stat_tiles(
        [
            {"label": "Consommation", "value": fmt.fr_number(kpis["consumption"], 0), "unit": "kWh", "sub": "réelle", "accent": "blue", "icon": "bolt"},
            {"label": "Production PV", "value": fmt.fr_number(kpis["solar"], 0), "unit": "kWh", "sub": "réelle ajustée", "accent": "green", "icon": "sun"},
            {"label": "Import réseau", "value": fmt.fr_number(kpis["grid_import"], 0), "unit": "kWh", "sub": "scénario", "accent": "sky", "icon": "grid"},
            {"label": "Autoconsommation", "value": fmt.fr_number(kpis["autoconsumption"], 1), "unit": "%", "sub": "PV utilisé sur place", "accent": "mint", "icon": "gauge"},
        ],
        columns=4,
    )

    tabs = st.tabs(["Microgrid", "Plateforme", "Business", "Déploiement"])
    with tabs[0]:
        with st.container(border=True):
            panel_head("Flux énergétique", "Le chemin principal de l'énergie", icon_name="layers")
            st.markdown("**PV → bâtiment → batterie → réseau**")
            st.caption("La batterie est simulée. Le réseau reste le secours et reçoit le surplus.")
            st.info("À surveiller : puissance, SOC, qualité des données et sécurité électrique.")
    with tabs[1]:
        with st.container(border=True):
            panel_head("Plateforme digitale", "Les briques essentielles", icon_name="cloud")
            st.markdown("**Capteurs → passerelle IoT → données → EMS → dashboard**")
            st.caption("Dashboard actuel : Streamlit + CSV. Évolution prévue : MQTT, Modbus, BACnet, base de données et API.")
            st.info("Avant le pilotage réel : ajouter authentification, rôles, chiffrement et journal d'audit.")
    with tabs[2]:
        with st.container(border=True):
            panel_head("Modèle économique", "Estimation du scénario courant", icon_name="euro")
            cols = st.columns(3)
            with cols[0]:
                st.metric("Économie annuelle", _money(economics["annual_savings"], symbol))
            with cols[1]:
                payback = economics["payback_years"]
                st.metric("Retour simple", f"{fmt.fr_number(payback, 1)} ans" if payback is not None else "—")
            with cols[2]:
                st.metric("Investissement", _money(economics["investment"], symbol))
            st.caption("Offres possibles : prestation de service, abonnement cloud ou matériel + logiciel.")
    with tabs[3]:
        with st.container(border=True):
            panel_head("Déploiement", "Les quatre étapes à présenter", icon_name="refresh")
            cols = st.columns(4)
            for column, title, text in zip(
                cols,
                ("1. Audit", "2. Pilote", "3. Optimisation", "4. Suivi"),
                ("Inventorier les équipements", "Connecter en lecture seule", "Comparer PV et batterie", "Mesurer les économies"),
            ):
                with column:
                    st.markdown(f"**{title}**")
                    st.caption(text)
            st.success("Démo recommandée : KPI → batterie A/B → économie → limites.")

    demo_notice("Mode simplifié : seules les informations utiles à la présentation sont affichées.")


def render(ctx: ScenarioContext, config: dict[str, Any]) -> None:
    render_header(
        "B2G · Architecture & Business",
        "Relier le microgrid, la plateforme digitale, la rentabilité et le déploiement.",
        config,
    )
    if ctx.frame.empty:
        st.error("Aucune donnée disponible pour construire la démonstration B2G.")
        return

    _render_simple(ctx, config)

