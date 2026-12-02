"""Couche de chargement des jeux de données préparés sous Kaggle (CSV).

Lit les CSV dans ``data/processed/``.
- Pour le bâtiment de référence (#520) : ``smart_building.csv`` (fusion ASHRAE + PV).
- Pour n'importe quel autre bâtiment ASHRAE : reconstruction dynamique depuis
  ``electricity_office.csv`` + ``solar_final.csv``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

SMART_BUILDING_CSV = PROCESSED_DIR / "smart_building.csv"
SOLAR_FINAL_CSV = PROCESSED_DIR / "solar_final.csv"
ELECTRICITY_OFFICE_CSV = PROCESSED_DIR / "electricity_office.csv"
BUILDING_METADATA_CSV = RAW_DIR / "building_metadata (1).csv"

BATTERY_REFERENCE_KWH = 200.0
DEFAULT_SEED = 20261119
DEFAULT_BUILDING_ID = 520


@st.cache_data(show_spinner=False)
def get_available_buildings() -> list[dict]:
    """Retourne la liste des bâtiments complets (744 h) présents dans electricity_office.csv."""
    if not ELECTRICITY_OFFICE_CSV.exists():
        return [{"id": DEFAULT_BUILDING_ID, "label": f"Bâtiment #{DEFAULT_BUILDING_ID} (Smart Campus)"}]

    elec = pd.read_csv(ELECTRICITY_OFFICE_CSV)
    stats = elec.groupby("building_id").agg(
        rows=("meter_reading", "size"),
        total_kwh=("meter_reading", "sum"),
    ).reset_index()
    bons = stats[(stats["rows"] == 744)].sort_values("total_kwh", ascending=False)

    meta = pd.DataFrame()
    if BUILDING_METADATA_CSV.exists():
        meta = pd.read_csv(BUILDING_METADATA_CSV)[["building_id", "square_feet"]].drop_duplicates()

    result = []
    for _, row in bons.iterrows():
        bid = int(row["building_id"])
        kwh = int(row["total_kwh"])
        sqft_info = ""
        if not meta.empty:
            m = meta[meta["building_id"] == bid]
            if not m.empty and not pd.isna(m.iloc[0]["square_feet"]):
                sqft_info = f" · {int(m.iloc[0]['square_feet']):,} ft²"
        label = f"#{bid}{sqft_info} — {kwh:,} kWh/mois"
        result.append({"id": bid, "label": label})
    return result


def simulate_battery(
    consumption_kwh: np.ndarray,
    solar_kwh: np.ndarray,
    capacity_kwh: float = BATTERY_REFERENCE_KWH,
    rng: np.random.Generator | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calcule une trajectoire SOC illustrative à partir des séries énergétiques.

    Les CSV Kaggle ne contiennent pas de télémétrie de batterie ; cette série
    reste illustrative et n'altère pas ``grid_import_kwh`` ni ``grid_export_kwh``.
    """
    generator = rng or np.random.default_rng(DEFAULT_SEED)
    soc = np.zeros_like(consumption_kwh, dtype=float)
    charge = np.zeros_like(consumption_kwh, dtype=float)
    discharge = np.zeros_like(consumption_kwh, dtype=float)
    level = 64.0

    for i in range(len(consumption_kwh)):
        if solar_kwh[i] > 1.0:
            room_kwh = max(0.0, (94.0 - level) / 100.0 * capacity_kwh)
            charge_kwh = min(float(solar_kwh[i]) * 0.42, room_kwh)
            level += charge_kwh / capacity_kwh * 100.0
            charge[i] = charge_kwh
        else:
            available_kwh = max(0.0, (level - 12.0) / 100.0 * capacity_kwh)
            discharge_kwh = min(float(consumption_kwh[i]) * 0.33, available_kwh)
            level -= discharge_kwh / capacity_kwh * 100.0
            discharge[i] = discharge_kwh
        level = float(np.clip(level + generator.normal(0, 0.08), 0.0, 100.0))
        soc[i] = level

    return soc, charge, discharge


def _merge_from_source_csvs(building_id: int = DEFAULT_BUILDING_ID) -> pd.DataFrame:
    """Reconstruit le jeu horaire à partir de ``electricity_office.csv`` et ``solar_final.csv``."""
    solar = pd.read_csv(SOLAR_FINAL_CSV, parse_dates=["DATE_TIME"])
    elec = pd.read_csv(ELECTRICITY_OFFICE_CSV, parse_dates=["timestamp"])

    b = elec[elec["building_id"] == building_id][["timestamp", "meter_reading"]].copy()
    if b.empty:
        raise ValueError(f"Bâtiment {building_id} introuvable dans {ELECTRICITY_OFFICE_CSV.name}.")

    b["DATE_TIME"] = (b["timestamp"] + pd.Timedelta(days=2)).apply(
        lambda d: d.replace(year=2020)
    )
    b = b.rename(columns={"meter_reading": "CONSO_KWH"})[["DATE_TIME", "CONSO_KWH"]]

    merged = solar.merge(b, on="DATE_TIME", how="inner", validate="one_to_one")
    conso_tot = float(merged["CONSO_KWH"].sum())
    prod_tot = float(merged["ENERGIE_KWH"].sum())
    scale = 0.75 * conso_tot / prod_tot if prod_tot > 0 else 1.0

    merged["PROD_KWH"] = merged["ENERGIE_KWH"] * scale
    merged["ACHAT_RESEAU_KWH"] = (merged["CONSO_KWH"] - merged["PROD_KWH"]).clip(lower=0.0)
    merged["SURPLUS_KWH"] = (merged["PROD_KWH"] - merged["CONSO_KWH"]).clip(lower=0.0)
    merged["air_temperature"] = merged["AMBIENT_TEMPERATURE"]
    return merged


def _build_dashboard_dataframe(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalise le DataFrame Kaggle vers le schéma attendu par le dashboard."""
    work = raw.copy()
    work["DATE_TIME"] = pd.to_datetime(work["DATE_TIME"])
    work = work.sort_values("DATE_TIME").reset_index(drop=True)

    consumption = pd.to_numeric(work["CONSO_KWH"], errors="coerce").fillna(0.0).clip(lower=0.0)
    solar = pd.to_numeric(work["PROD_KWH"], errors="coerce").fillna(0.0).clip(lower=0.0)
    grid_import = pd.to_numeric(work["ACHAT_RESEAU_KWH"], errors="coerce").fillna(
        np.maximum(0.0, consumption - solar)
    ).clip(lower=0.0)
    grid_export = pd.to_numeric(work["SURPLUS_KWH"], errors="coerce").fillna(
        np.maximum(0.0, solar - consumption)
    ).clip(lower=0.0)

    if "air_temperature" in work.columns:
        temp_out = pd.to_numeric(work["air_temperature"], errors="coerce")
    else:
        temp_out = pd.Series(np.nan, index=work.index, dtype=float)
    if "AMBIENT_TEMPERATURE" in work.columns:
        temp_out = temp_out.fillna(pd.to_numeric(work["AMBIENT_TEMPERATURE"], errors="coerce"))
    temp_out = temp_out.ffill().bfill().fillna(20.0)

    soc, charge, discharge = simulate_battery(
        consumption.to_numpy(dtype=float),
        solar.to_numpy(dtype=float),
        BATTERY_REFERENCE_KWH,
    )

    # Indicateurs d'ambiance intérieure non fournis par les CSV (dérivés des profils horaires).
    ts = work["DATE_TIME"]
    hour = ts.dt.hour.to_numpy()
    is_weekend = (ts.dt.dayofweek >= 5).to_numpy()
    rng = np.random.default_rng(DEFAULT_SEED + 31)
    n = len(work)

    # Occupation corrélée au profil réel de consommation du bâtiment.
    conso_norm = np.clip(
        (consumption.to_numpy(dtype=float) - float(consumption.min()))
        / max(float(consumption.max() - consumption.min()), 1e-6),
        0.0,
        1.0,
    )
    daytime = (~is_weekend) & (hour >= 7) & (hour <= 19)
    occ_base = np.where(daytime, 25.0 + conso_norm * 140.0, np.where((hour >= 8) & (hour <= 18), 12.0 * conso_norm, 0.0))
    occupancy = np.clip(np.round(occ_base), 0, None).astype(int)

    temp_in = (
        21.2
        + 0.45 * np.sin((hour - 6) / 24.0 * 2 * np.pi)
        + 0.06 * np.clip(temp_out.to_numpy(dtype=float) - 20.0, -5.0, 10.0)
        + rng.normal(0, 0.15, n)
    )
    humidity = np.clip(
        50.0 + 6.0 * np.sin((hour - 4) / 24.0 * 2 * np.pi) + rng.normal(0, 1.2, n),
        32.0,
        76.0,
    )

    df = pd.DataFrame(
        {
            "timestamp": ts,
            "consumption_kwh": np.round(consumption, 3),
            "solar_production_kwh": np.round(solar, 3),
            "grid_import_kwh": np.round(grid_import, 3),
            "grid_export_kwh": np.round(grid_export, 3),
            "battery_soc": np.round(np.clip(soc, 0.0, 100.0), 2),
            "battery_charge_kwh": np.round(charge, 3),
            "battery_discharge_kwh": np.round(discharge, 3),
            "temperature_indoor": np.round(temp_in, 2),
            "temperature_outdoor": np.round(temp_out, 2),
            "humidity": np.round(humidity, 1),
            "occupancy": occupancy,
            "lighting_on": occupancy > 5,
            "hvac_active": occupancy > 10,
        }
    )
    return df


@st.cache_data(show_spinner=False)
def load_energy_from_csv(building_id: int = DEFAULT_BUILDING_ID) -> pd.DataFrame:
    """Charge les mesures énergétiques depuis les CSV préparés dans ``data/processed/``.

    Si ``building_id`` est le bâtiment de référence (#520) et que ``smart_building.csv``
    existe, il est chargé directement (plus rapide). Sinon, le jeu est reconstruit
    dynamiquement depuis ``electricity_office.csv`` + ``solar_final.csv``.
    """
    if building_id == DEFAULT_BUILDING_ID and SMART_BUILDING_CSV.exists():
        raw = pd.read_csv(SMART_BUILDING_CSV, parse_dates=["DATE_TIME"])
        return _build_dashboard_dataframe(raw)

    if SOLAR_FINAL_CSV.exists() and ELECTRICITY_OFFICE_CSV.exists():
        raw = _merge_from_source_csvs(building_id=building_id)
        return _build_dashboard_dataframe(raw)

    raise FileNotFoundError(
        f"Aucun CSV préparé trouvé dans {PROCESSED_DIR}."
    )


def get_building_info(building_id: int = DEFAULT_BUILDING_ID) -> dict:
    """Retourne les métadonnées du bâtiment sélectionné."""
    info = {"id": building_id, "sqft": None, "site_id": None, "year_built": None}
    if BUILDING_METADATA_CSV.exists():
        meta = pd.read_csv(BUILDING_METADATA_CSV)
        row = meta[meta["building_id"] == building_id]
        if not row.empty:
            r = row.iloc[0]
            info["sqft"] = None if pd.isna(r.get("square_feet")) else int(r["square_feet"])
            info["site_id"] = None if pd.isna(r.get("site_id")) else int(r["site_id"])
            info["year_built"] = None if pd.isna(r.get("year_built")) else int(r["year_built"])
    return info


def has_real_csv_data() -> bool:
    """Indique si les fichiers CSV préparés sont disponibles."""
    return SMART_BUILDING_CSV.exists() or (
        SOLAR_FINAL_CSV.exists() and ELECTRICITY_OFFICE_CSV.exists()
    )


@st.cache_data(show_spinner=False)
def get_processed_datasets_info() -> list[dict[str, Any]]:
    """Retourne les métadonnées réelles des 3 CSV préparés sous Kaggle."""
    specs = [
        (
            "smart_building",
            "Smart Building — Jeu fusionné (bâtiment #520)",
            "Consommation ASHRAE + PV mis à l'échelle + bilan réseau + météo",
            SMART_BUILDING_CSV,
            "Horaire",
        ),
        (
            "electricity_office",
            "ASHRAE — Bureaux (electricity_office.csv)",
            "Relevés horaires des bâtiments de type Office préparés sous Kaggle",
            ELECTRICITY_OFFICE_CSV,
            "Horaire",
        ),
        (
            "solar_final",
            "Photovoltaïque — Production & météo (solar_final.csv)",
            "Production PV nettoyée, irradiance et températures ambiante/module",
            SOLAR_FINAL_CSV,
            "Horaire",
        ),
    ]

    datasets: list[dict[str, Any]] = []
    for key, name, description, path, frequency in specs:
        if path.exists():
            df_meta = pd.read_csv(path)
            rows, cols = int(df_meta.shape[0]), int(df_meta.shape[1])
            status = "Connecté"
            source = f"data/processed/{path.name}"
        else:
            rows, cols = 0, 0
            status = "Absent"
            source = f"Introuvable : {path.name}"

        datasets.append(
            {
                "key": key,
                "name": name,
                "description": description,
                "rows": rows,
                "columns": cols,
                "frequency": frequency,
                "source": source,
                "status": status,
            }
        )
    return datasets
