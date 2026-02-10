"""
Formules réutilisables pour les calculs GES
"""
from typing import Optional


def convert_to_gco2eq_per_mj(
    value_kgco2eq: float,
    biomethane_injected_m3: float,
    # biomethane_lower_heating_value_mj_per_m3 retiré - vient de DEFAULT_CONSTANTS.physical
) -> float:
    """
    Convertit une valeur en kgCO₂eq en gCO₂eq/MJ de biométhane
    
    Args:
        value_kgco2eq: Valeur en kgCO₂eq
        biomethane_injected_m3: Volume de biométhane injecté (m³)
        # biomethane_lower_heating_value_mj_per_m3: Vient de DEFAULT_CONSTANTS.physical
    
    Returns:
        Valeur en gCO₂eq/MJ
    """
    from app.utils.calculation_constants import DEFAULT_CONSTANTS
    lhv_mj_per_m3 = DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3
    if biomethane_injected_m3 <= 0 or lhv_mj_per_m3 <= 0:
        return 0.0
    
    total_mj = biomethane_injected_m3 * lhv_mj_per_m3
    if total_mj <= 0:
        return 0.0
    
    # Conversion : kgCO₂eq -> gCO₂eq (×1000) puis division par MJ
    return (value_kgco2eq * 1000) / total_mj


def calculate_organic_matter_tons(
    quantity_tons: float,
    dry_matter_rate: float,
    organic_matter_rate: float
) -> float:
    """
    Calcule la quantité de matière organique en tonnes
    
    Args:
        quantity_tons: Quantité totale en tonnes
        dry_matter_rate: Taux de matière sèche (0-1)
        organic_matter_rate: Taux de matière organique (0-1)
    
    Returns:
        Quantité de matière organique en tonnes
    """
    return quantity_tons * dry_matter_rate * organic_matter_rate


def calculate_aggregated_bmp_nm3ch4_per_tfm(
    bmp_m3ch4_per_tom: float,
    organic_matter_rate: float,
    dry_matter_rate: float
) -> float:
    """
    Calcule le BMP agrégé en Nm³CH₄/tFM
    
    Formule : BMP * %MO * %MS
    
    Args:
        bmp_m3ch4_per_tom: Potentiel méthane en m³ CH₄/tOM (tonne de matière organique)
        organic_matter_rate: Taux de matière organique (0-1)
        dry_matter_rate: Taux de matière sèche (0-1)
    
    Returns:
        BMP agrégé en Nm³CH₄/tFM (tonne de matière fraîche)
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
    Calcule les émissions de transport d'une matière première (feedstock) vers le site en kgCO₂eq
    
    Formule :
    1. Calculer le nombre de trajets nécessaires : quantité / payload (décimal)
    2. Pour chaque trajet : aller chargé + retour vide
       - Aller chargé : distance × consommation_chargé
       - Retour vide : distance × consommation_vide
    3. Consommation diesel totale = nombre_trajets × (conso_aller + conso_retour)
    4. Émissions = consommation_diesel_totale × facteur_émission_diesel
    
    Args:
        quantity_tons: Quantité de matière première (tonnes)
        distance_km: Distance de transport (km)
        diesel_consumption_loaded_l_per_km: Consommation diesel camion chargé (l/km)
        diesel_consumption_empty_l_per_km: Consommation diesel camion vide (l/km)
        truck_payload_tons: Payload du camion (tonnes)
        diesel_emission_factor_kgco2eq_per_l: Facteur d'émission diesel (kgCO₂eq/l)
    
    Returns:
        Émissions de transport en kgCO₂eq
    """
    if quantity_tons <= 0 or distance_km <= 0:
        return 0.0
    
    # Calculer le nombre de trajets nécessaires (décimal, pas d'arrondi)
    number_of_trips = quantity_tons / truck_payload_tons
    
    # Pour chaque trajet : aller chargé + retour vide
    diesel_per_trip_l = (distance_km * diesel_consumption_loaded_l_per_km) + (distance_km * diesel_consumption_empty_l_per_km)
    
    # Consommation diesel totale pour tous les trajets
    total_diesel_l = number_of_trips * diesel_per_trip_l
    
    # Émissions totales en kgCO₂eq
    emission_kgco2eq = total_diesel_l * diesel_emission_factor_kgco2eq_per_l
    
    return emission_kgco2eq


def calculate_theoretical_biomethane_capacity(
    feedstocks: list,
    methane_content_in_biogas_percent: float = 0.5
) -> float:
    """
    Calcule la capacité théorique de production de biométhane en Nm³
    
    Args:
        feedstocks: Liste de feedstocks avec quantity_tons, dry_matter_fraction,
                   organic_matter_fraction, methane_potential_m3_per_tom
        methane_content_in_biogas_percent: Teneur en méthane dans le biogaz (%)
    
    Returns:
        Capacité théorique en Nm³
    """
    total_capacity = 0.0
    
    for feedstock in feedstocks:
        # Calculer la matière organique
        om_tons = calculate_organic_matter_tons(
            feedstock.quantity_tons,
            feedstock.dry_matter_fraction,
            feedstock.organic_matter_fraction
        )
        
        # Potentiel méthane en m³ CH₄
        ch4_m3 = om_tons * feedstock.methane_potential_m3_per_tom
        
        # Conversion en biométhane (Nm³) : CH₄ / teneur en méthane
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
    methane_content_in_biogas_percent: float = 0.5
) -> dict:
    """
    Calcule tous les indicateurs de capacité
    
    Returns:
        Dictionnaire avec tous les indicateurs
    """
    # Capacité estimée d'injection (Nm³/h)
    estimated_injection_capacity_nm3_per_h = (
        biomethane_injected_m3 / production_period_hours if production_period_hours > 0 else 0.0
    )
    
    # Capacité théorique (Nm³)
    theoretical_capacity_nm3 = calculate_theoretical_biomethane_capacity(
        feedstocks,
        methane_content_in_biogas_percent
    )
    
    # Autoconsommation totale
    total_self_consumption_biogas_m3 = (
        biogas_self_consumption_boiler_m3 +
        biogas_self_consumption_chp_m3 +
        biogas_flaring_m3
    )
    
    # Ratios
    efficiency_ratio = (
        biomethane_injected_m3 / theoretical_capacity_nm3
        if theoretical_capacity_nm3 > 0 else 0.0
    )
    
    # Production biogaz totale (approximation)
    # Note: Cette valeur devrait être calculée plus précisément
    total_biogas_production_m3 = theoretical_capacity_nm3 / (methane_content_in_biogas_percent / 100.0)
    
    self_consumption_ratio_biogas = (
        (total_self_consumption_biogas_m3 / total_biogas_production_m3 * 100)
        if total_biogas_production_m3 > 0 else 0.0
    )
    
    # Production biométhane totale (injecté + autoconsommation convertie)
    # Approximation : on suppose que l'autoconsommation est en biogaz, pas en biométhane
    injection_ratio = 100.0  # Par défaut, tout est injecté
    
    # Calculer la capacité totale de biométhane (injecté + autoconsommation convertie en biométhane)
    # Approximation : on suppose que l'autoconsommation biogaz peut être convertie en biométhane
    # avec le même taux de CH4 que le biogaz moyen
    from app.utils.calculation_constants import DEFAULT_CONSTANTS
    lhv_mj_per_m3 = DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3
    
    # Capacité totale de biométhane (injecté + autoconsommation convertie)
    # On suppose que l'autoconsommation biogaz est convertie en biométhane avec le taux CH4 moyen
    total_biomethane_capacity_m3 = biomethane_injected_m3  # Pour l'instant, on prend juste l'injecté
    
    # Capacité énergétique totale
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

