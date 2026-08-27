"""
Phase El : Émissions liées au changement d'affectation des terres
(land use change - retournement de prairies permanentes)

Toutes les émissions sont calculées en brut (kgCO₂eq) et normalisées à la fin par MJ.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.engine.formulas import calculate_aggregated_bmp_nm3ch4_per_tfm
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class ElCalculator:
    """Calculateur pour la phase El (changement d'affectation des terres)"""

    def calculate(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule les émissions El (changement d'affectation des terres) en kgCO₂eq (brut)
        et le coefficient El en gCO₂eq/MJ pour chaque feedstock
        
        Returns:
            {
                "total_kgco2eq": float,  # Total El (kgCO₂eq)
                "by_feedstock": [...]  # Détails par feedstock avec el_kgco2eq et el_coefficient_gco2eq_per_mj
            }
        """
        c = _resolve_constants(constants)
        total_el_kgco2eq = 0.0
        feedstock_details = []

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
            # A directly supplied El intensity REPLACES the area-based model.
            # It exists because an area is a STOCK, not a flow: charging
            # `converted_grassland_area_ha * EF` to January and again to
            # February multiplies the land use change over the year, and RED
            # III amortises it over 20 years, which this engine does not
            # implement. The amortisation is therefore done upstream, at
            # cultivation couple level, and reaches the engine as an intensity
            # per tonne. The schema forbids supplying both.
            direct_el_intensity = getattr(
                feedstock, "land_use_change_intensity_kgco2eq_per_tfm", None
            )
            grassland_area_ha = None
            if direct_el_intensity is not None:
                el_source = "direct_intensity"
                el_kgco2eq = direct_el_intensity * feedstock.quantity_tons
            else:
                el_source = "converted_area_model"

                # Vérifier si ce feedstock a des attributs de culture avec des prairies retournées
                if feedstock.crop_attributes and feedstock.crop_attributes.converted_grassland_area_ha:
                    grassland_area_ha = feedstock.crop_attributes.converted_grassland_area_ha

                # Si pas de prairie retournée pour ce feedstock, émissions = 0
                if grassland_area_ha is None or grassland_area_ha == 0:
                    feedstock_details.append({
                        "feedstock_index": idx,
                        "category_code": feedstock.category_code,
                        "el_kgco2eq": 0.0,
                        "el_coefficient_gco2eq_per_mj": 0.0,
                        "energy_produced_mj": 0.0,
                        "el_source": el_source,
                    })
                    continue

                # 1. Calculer les émissions El (kgCO₂eq)
                # Formule : surface (ha) × facteur d'émission (kgCO₂eq/ha)
                grassland_ef = c.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha
                el_kgco2eq = grassland_area_ha * grassland_ef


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
            
            # 5. Coefficient El en gCO₂eq/MJ (normalisé par l'énergie réalisée)
            if energy_real_mj_for_feedstock > 0:
                el_coefficient_gco2eq_per_mj = (el_kgco2eq * 1000.0) / energy_real_mj_for_feedstock
            else:
                el_coefficient_gco2eq_per_mj = 0.0
            
            total_el_kgco2eq += el_kgco2eq
            
            feedstock_details.append({
                "feedstock_index": idx,
                "category_code": feedstock.category_code,
                "el_kgco2eq": el_kgco2eq,
                "el_coefficient_gco2eq_per_mj": el_coefficient_gco2eq_per_mj,
                "energy_produced_mj": energy_theoretical_mj,  # Conserver l'énergie théorique pour référence
                "grassland_area_ha": grassland_area_ha,
                "el_source": el_source,
            })
        
        return {
            "total_kgco2eq": total_el_kgco2eq,
            "by_feedstock": feedstock_details,
        }

