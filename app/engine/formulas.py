"""
Reusable formulas for GHG calculations.
"""
from typing import Optional

from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


def convert_to_gco2eq_per_mj(
    value_kgco2eq: float,
    biomethane_injected_m3: float,
    constants=None,
) -> float:
    """
    Convert a value in kgCO2eq to gCO2eq/MJ of biomethane.

    Args:
        value_kgco2eq: Value in kgCO2eq
        biomethane_injected_m3: Volume of injected biomethane (m3)
        constants: Injected CalculationConstants (falls back to DEFAULT_CONSTANTS)

    Returns:
        Value in gCO2eq/MJ
    """
    c = _resolve_constants(constants)
    lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
    if biomethane_injected_m3 <= 0 or lhv_mj_per_m3 <= 0:
        return 0.0

    total_mj = biomethane_injected_m3 * lhv_mj_per_m3
    if total_mj <= 0:
        return 0.0

    # Conversion: kgCO2eq -> gCO2eq (*1000) then divide by MJ
    return (value_kgco2eq * 1000) / total_mj


def calculate_organic_matter_tons(
    quantity_tons: float,
    dry_matter_rate: float,
    organic_matter_rate: float
) -> float:
    """
    Calculate the quantity of organic matter in tonnes.

    Args:
        quantity_tons: Total quantity in tonnes
        dry_matter_rate: Dry matter rate (0-1)
        organic_matter_rate: Organic matter rate (0-1)

    Returns:
        Quantity of organic matter in tonnes
    """
    return quantity_tons * dry_matter_rate * organic_matter_rate


def calculate_aggregated_bmp_nm3ch4_per_tfm(
    bmp_m3ch4_per_tom: float,
    organic_matter_rate: float,
    dry_matter_rate: float
) -> float:
    """
    Calculate the aggregated BMP in Nm3CH4/tFM.

    Formula: BMP * %OM * %DM

    Args:
        bmp_m3ch4_per_tom: Methane potential in m3 CH4/tOM
        organic_matter_rate: Organic matter rate (0-1)
        dry_matter_rate: Dry matter rate (0-1)

    Returns:
        Aggregated BMP in Nm3CH4/tFM
    """
    return bmp_m3ch4_per_tom * organic_matter_rate * dry_matter_rate


def calculate_feedstock_transport_emission_kgco2eq(
    quantity_tons: float,
    distance_km: float,
    diesel_consumption_loaded_l_per_km: float,
    diesel_consumption_empty_l_per_km: float,
    truck_payload_tons: float,
    diesel_emission_factor_kgco2eq_per_l: float
) -> float:
    """
    Calculate transport emissions for a feedstock in kgCO2eq.

    Args:
        quantity_tons: Feedstock quantity (tonnes)
        distance_km: Transport distance (km)
        diesel_consumption_loaded_l_per_km: Diesel consumption loaded truck (l/km)
        diesel_consumption_empty_l_per_km: Diesel consumption empty truck (l/km)
        truck_payload_tons: Truck payload (tonnes)
        diesel_emission_factor_kgco2eq_per_l: Diesel emission factor (kgCO2eq/l)

    Returns:
        Transport emissions in kgCO2eq
    """
    if quantity_tons <= 0 or distance_km <= 0:
        return 0.0

    number_of_trips = quantity_tons / truck_payload_tons
    diesel_per_trip_l = (distance_km * diesel_consumption_loaded_l_per_km) + (distance_km * diesel_consumption_empty_l_per_km)
    total_diesel_l = number_of_trips * diesel_per_trip_l
    emission_kgco2eq = total_diesel_l * diesel_emission_factor_kgco2eq_per_l

    return emission_kgco2eq


def calculate_theoretical_biomethane_capacity(
    feedstocks: list,
    methane_content_in_biogas_percent: float = 0.5
) -> float:
    """
    Calculate the theoretical biomethane production capacity in Nm3.

    Args:
        feedstocks: List of feedstocks with quantity_tons, dry_matter_fraction,
                   organic_matter_fraction, methane_potential_m3_per_tom
        methane_content_in_biogas_percent: Methane content in biogas (%)

    Returns:
        Theoretical capacity in Nm3
    """
    total_capacity = 0.0

    for feedstock in feedstocks:
        om_tons = calculate_organic_matter_tons(
            feedstock.quantity_tons,
            feedstock.dry_matter_fraction,
            feedstock.organic_matter_fraction
        )
        ch4_m3 = om_tons * feedstock.methane_potential_m3_per_tom
        if methane_content_in_biogas_percent > 0:
            biomethane_nm3 = ch4_m3 / (methane_content_in_biogas_percent / 100.0)
            total_capacity += biomethane_nm3

    return total_capacity


def calculate_capacity_indicators(
    biomethane_injected_m3: float,
    production_period_hours: float,
    feedstocks: list,
    biogas_self_consumption_boiler_m3: float,
    biogas_self_consumption_chp_m3: float,
    biogas_flaring_m3: float,
    methane_content_in_biogas_percent: float = 0.5,
    constants=None,
) -> dict:
    """
    Calculate all capacity indicators.

    Args:
        constants: Injected CalculationConstants (falls back to DEFAULT_CONSTANTS)

    Returns:
        Dictionary with all indicators
    """
    c = _resolve_constants(constants)

    estimated_injection_capacity_nm3_per_h = (
        biomethane_injected_m3 / production_period_hours if production_period_hours > 0 else 0.0
    )

    theoretical_capacity_nm3 = calculate_theoretical_biomethane_capacity(
        feedstocks,
        methane_content_in_biogas_percent
    )

    total_self_consumption_biogas_m3 = (
        biogas_self_consumption_boiler_m3 +
        biogas_self_consumption_chp_m3 +
        biogas_flaring_m3
    )

    efficiency_ratio = (
        biomethane_injected_m3 / theoretical_capacity_nm3
        if theoretical_capacity_nm3 > 0 else 0.0
    )

    total_biogas_production_m3 = theoretical_capacity_nm3 / (methane_content_in_biogas_percent / 100.0)

    self_consumption_ratio_biogas = (
        (total_self_consumption_biogas_m3 / total_biogas_production_m3 * 100)
        if total_biogas_production_m3 > 0 else 0.0
    )

    injection_ratio = 100.0

    lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
    total_biomethane_capacity_m3 = biomethane_injected_m3
    total_energy_capacity_mj = total_biomethane_capacity_m3 * lhv_mj_per_m3

    return {
        "estimated_injection_capacity_nm3_per_h": estimated_injection_capacity_nm3_per_h,
        "theoretical_capacity_nm3": theoretical_capacity_nm3,
        "self_consumption_biogas_boiler_m3": biogas_self_consumption_boiler_m3,
        "self_consumption_biogas_chp_m3": biogas_self_consumption_chp_m3,
        "biogas_flaring_m3": biogas_flaring_m3,
        "total_self_consumption_biogas_m3": total_self_consumption_biogas_m3,
        "efficiency_ratio": efficiency_ratio,
        "self_consumption_ratio_biogas": self_consumption_ratio_biogas,
        "injection_ratio": injection_ratio,
        "total_biomethane_produced_m3": total_biomethane_capacity_m3,
        "total_biomethane_capacity_m3": total_biomethane_capacity_m3,
        "total_energy_mj": total_energy_capacity_mj,
        "total_energy_capacity_mj": total_energy_capacity_mj,
    }
