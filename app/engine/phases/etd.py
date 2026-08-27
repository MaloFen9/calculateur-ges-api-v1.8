"""
Phase Etd : Émissions de transport des matières premières vers le site

Toutes les émissions sont calculées en brut (kgCO₂eq) et normalisées à la fin par MJ.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.engine.formulas import (
    calculate_feedstock_transport_emission_kgco2eq,
    calculate_aggregated_bmp_nm3ch4_per_tfm
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class EtdCalculator:
    """Calculateur pour la phase Etd (transport des matières premières)"""

    def calculate(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule les émissions Etd (transport des feedstocks) en kgCO₂eq (brut)
        et le coefficient Etd en gCO₂eq/MJ pour chaque feedstock
        
        Returns:
            {
                "total_kgco2eq": float,  # Total Etd (kgCO₂eq)
                "by_feedstock": [...]  # Détails par feedstock avec etd_kgco2eq et etd_coefficient_gco2eq_per_mj
            }
        """
        c = _resolve_constants(constants)
        total_etd_kgco2eq = 0.0
        feedstock_details = []

        # Récupérer les facteurs de transport
        transport_factors = self._get_transport_factors(input_data.emission_factors.transport, c)

        # Récupérer le LHV depuis site_data (on assimile biométhane à CH₄)
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
        
        # Calculer l'énergie totale réalisée (biométhane injecté × LHV)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        total_real_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3
        
        # Calculer les énergies théoriques par intrant et la somme totale théorique
        feedstock_theoretical_energies = []
        total_theoretical_energy_mj = 0.0
        for feedstock in input_data.feedstock_data:
            bmp_aggregated = calculate_aggregated_bmp_nm3ch4_per_tfm(
                bmp_m3ch4_per_tom=feedstock.methane_potential_m3_per_tom,
                organic_matter_rate=feedstock.organic_matter_fraction,
                dry_matter_rate=feedstock.dry_matter_fraction
            )
            ch4_production_nm3 = feedstock.quantity_tons * bmp_aggregated
            energy_theoretical_mj = ch4_production_nm3 * lhv_mj_per_m3
            feedstock_theoretical_energies.append(energy_theoretical_mj)
            total_theoretical_energy_mj += energy_theoretical_mj
        
        # Calculer les émissions pour chaque feedstock
        for idx, feedstock in enumerate(input_data.feedstock_data):
            # 1. Calculer les émissions de transport (kgCO₂eq)
            # A trader can contractually supply its own Etd per tonne. When it
            # does, it REPLACES the distance-based truck model; the schema
            # forbids supplying both a non-zero distance and an intensity, so
            # this branch is never a silent preference between two inputs.
            direct_etd_intensity = getattr(
                feedstock, "transport_intensity_kgco2eq_per_tfm", None
            )
            if direct_etd_intensity is not None:
                etd_source = "direct_intensity"
                etd_kgco2eq = direct_etd_intensity * feedstock.quantity_tons
            else:
                etd_source = "distance_model"
                etd_kgco2eq = calculate_feedstock_transport_emission_kgco2eq(
                    quantity_tons=feedstock.quantity_tons,
                    distance_km=feedstock.transport_distance_km,
                    diesel_consumption_loaded_l_per_km=transport_factors["diesel_consumption_loaded_l_per_km"],
                    diesel_consumption_empty_l_per_km=transport_factors["diesel_consumption_empty_l_per_km"],
                    truck_payload_tons=transport_factors["truck_payload_tons"],
                    diesel_emission_factor_kgco2eq_per_l=transport_factors["diesel_emission_factor_kgco2eq_per_l"]
                )

            # 2. Calculer l'énergie théorique produite en MJ à partir de ce feedstock (pour Sn)
            energy_theoretical_mj = feedstock_theoretical_energies[idx]
            
            # 3. Calculer Sn (fraction énergétique) basée sur l'énergie théorique
            if total_theoretical_energy_mj > 0:
                sn = energy_theoretical_mj / total_theoretical_energy_mj
            else:
                sn = 0.0
            
            # 4. Énergie réalisée associée à cet intrant : biométhane injecté × Sn
            if total_real_energy_mj > 0 and sn > 0:
                energy_real_mj_for_feedstock = total_real_energy_mj * sn
            else:
                energy_real_mj_for_feedstock = energy_theoretical_mj  # Fallback sur théorique
            
            # 5. Coefficient Etd en gCO₂eq/MJ (normalisé par l'énergie réalisée)
            if energy_real_mj_for_feedstock > 0:
                etd_coefficient_gco2eq_per_mj = (etd_kgco2eq * 1000.0) / energy_real_mj_for_feedstock
            else:
                etd_coefficient_gco2eq_per_mj = 0.0
            
            total_etd_kgco2eq += etd_kgco2eq
            
            feedstock_details.append({
                "feedstock_index": idx,
                "category_code": feedstock.category_code,
                "etd_kgco2eq": etd_kgco2eq,
                "etd_coefficient_gco2eq_per_mj": etd_coefficient_gco2eq_per_mj,
                "energy_produced_mj": energy_theoretical_mj,  # Conserver l'énergie théorique pour référence
                "etd_source": etd_source,
            })
        
        return {
            "total_kgco2eq": total_etd_kgco2eq,
            "by_feedstock": feedstock_details,
        }
    
    def _get_transport_factors(self, transport_factors: list, c=None) -> dict:
        """
        Extrait les facteurs de transport nécessaires depuis la liste de facteurs

        Recherche dans emission_factors.transport avec les codes :
        - "truck_diesel_consumption_loaded" ou "truck_diesel_loaded" → consommation chargé
        - "truck_diesel_consumption_empty" ou "truck_diesel_empty" → consommation vide
        - "truck_payload" → payload
        - "diesel_emission_factor" → facteur d'émission diesel

        Si non trouvés, utilise les valeurs par défaut depuis les constantes injectées
        """
        if c is None:
            c = _resolve_constants()
        factors = {
            "diesel_consumption_loaded_l_per_km": c.calculation_coefficients.transport_diesel_consumption_loaded_l_per_km,
            "diesel_consumption_empty_l_per_km": c.calculation_coefficients.transport_diesel_consumption_empty_l_per_km,
            "truck_payload_tons": c.calculation_coefficients.transport_truck_payload_tons,
            "diesel_emission_factor_kgco2eq_per_l": c.calculation_coefficients.transport_diesel_emission_factor_kgco2eq_per_l,
        }
        
        # Chercher dans les facteurs fournis
        for factor in transport_factors:
            code_lower = factor.transport_type_code.lower()
            
            # Consommation chargé
            if "loaded" in code_lower and "consumption" in code_lower:
                if factor.unit and "l/km" in factor.unit.lower():
                    factors["diesel_consumption_loaded_l_per_km"] = factor.value
                elif factor.unit and "l" in factor.unit.lower() and "km" in factor.unit.lower():
                    factors["diesel_consumption_loaded_l_per_km"] = factor.value
            
            # Consommation vide
            elif "empty" in code_lower and "consumption" in code_lower:
                if factor.unit and "l/km" in factor.unit.lower():
                    factors["diesel_consumption_empty_l_per_km"] = factor.value
                elif factor.unit and "l" in factor.unit.lower() and "km" in factor.unit.lower():
                    factors["diesel_consumption_empty_l_per_km"] = factor.value
            
            # Payload
            elif "payload" in code_lower:
                if factor.unit and "ton" in factor.unit.lower():
                    factors["truck_payload_tons"] = factor.value
            
            # Facteur d'émission diesel
            elif "diesel" in code_lower and "emission" in code_lower:
                if factor.unit and "kgco2eq/l" in factor.unit.lower():
                    factors["diesel_emission_factor_kgco2eq_per_l"] = factor.value
                elif factor.unit and "gco2eq/l" in factor.unit.lower():
                    factors["diesel_emission_factor_kgco2eq_per_l"] = factor.value / 1000.0
        
        return factors

