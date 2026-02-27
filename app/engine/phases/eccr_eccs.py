"""
Phases ECCR et ECCS : CO2 capture and replacement / storage

Calculé uniquement si un bloc de capture de CO2 existe.
Valeurs négatives (crédit carbone) car c'est du CO2 biogénique capturé.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.engine.phases.ep import EpCalculator
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class EccrEccsCalculator:
    """Calculateur pour les phases ECCR (CO2 capture and replacement) et ECCS (CO2 capture and storage)"""

    def __init__(self):
        self.ep_calculator = EpCalculator()

    def _calculate_co2_captured_tons(self, input_data: CalculationInputSchema, c=None) -> float:
        """
        Calcule la quantité de CO2 capturé (en tonnes) au niveau de l'épurateur
        
        Principe :
        - On ne peut capturer que le CO2 au niveau de l'épurateur
        - On part uniquement du volume de CH4 injecté (biométhane injecté)
        - On remonte au CO2 contenu dans le biogaz en entrée d'épurateur
        
        Deux méthodes :
        1. Mesurée : tonnes de CO2 valorisé directement
        2. Calculée : 
           - Volume CH4 injecté → volume biogaz en entrée d'épurateur (via taux CH4 moyen)
           - Volume CO2 dans le biogaz = biogaz × (1 - taux CH4 moyen)
           - Appliquer taux de capture
        
        Returns:
            Quantité de CO2 capturé (tCO₂)
        """
        if c is None:
            c = _resolve_constants()
        # Si pas de bloc de capture CO2, retourner 0
        if not input_data.site_data.co2_capture_enabled:
            return 0.0

        co2_capture_data = input_data.site_data.co2_capture_data
        
        if co2_capture_data.volume_method == "measured":
            # Méthode mesurée : utiliser directement les tonnes de CO2 capturé
            co2_captured_tons = co2_capture_data.volume_captured_tonnes_per_year or 0.0
            
        elif co2_capture_data.volume_method == "calculated":
            # Méthode calculée
            # 1. Volume de CH4 injecté (biométhane injecté uniquement)
            biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
            
            if biomethane_injected_m3 <= 0:
                return 0.0
            
            # 2. Calculer le taux de CH4 moyen dans le biogaz
            avg_ch4_content_percent = self.ep_calculator._calculate_average_ch4_content(input_data, c=c)
            
            # 3. Remonter au volume de biogaz en entrée d'épurateur
            # Le biogaz total = CH4 injecté / (taux CH4 moyen)
            biogas_total_m3 = biomethane_injected_m3 / (avg_ch4_content_percent / 100.0)
            
            # 4. Calculer le CO2 contenu dans le biogaz en entrée d'épurateur (m³)
            # CO2 = biogaz × (1 - taux CH4 moyen)
            co2_content_percent = 1.0 - (avg_ch4_content_percent / 100.0)
            co2_available_m3 = biogas_total_m3 * co2_content_percent
            
            # 5. Convertir m³ CO2 → tonnes CO2
            # Masse volumique CO2 depuis DEFAULT_CONSTANTS
            co2_density_kg_per_m3 = c.physical.co2_volumic_mass_kg_per_m3
            co2_available_tons = (co2_available_m3 * co2_density_kg_per_m3) / 1000.0
            
            # 6. Appliquer le taux de capture
            capture_rate = (co2_capture_data.capture_rate_percent or 0.0) / 100.0
            co2_captured_tons = co2_available_tons * capture_rate
        else:
            # Méthode non spécifiée, retourner 0
            return 0.0
        
        return co2_captured_tons
    
    def calculate_eccr(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule le coefficient ECCR (CO2 capture and replacement)

        Utilise la quantité de CO2 capturé et applique le taux de remplacement.
        Valeur négative (crédit carbone).

        Returns:
            {
                "coefficient_gco2eq_per_mj": float (négatif ou 0)
            }
        """
        c = _resolve_constants(constants)
        # Calculer la quantité de CO2 capturé
        co2_captured_tons = self._calculate_co2_captured_tons(input_data, c)
        
        if co2_captured_tons <= 0:
            return {"coefficient_gco2eq_per_mj": 0.0}
        
        # Appliquer le taux de remplacement
        if not input_data.site_data.co2_capture_enabled or input_data.site_data.co2_capture_data is None:
            return {"coefficient_gco2eq_per_mj": 0.0}
        
        replacement_rate = (input_data.site_data.co2_capture_data.replacement_rate_percent or 0.0) / 100.0
        co2_replaced_tons = co2_captured_tons * replacement_rate
        
        # Calculer l'énergie totale produite en MJ (biométhane injecté uniquement)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
        total_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3

        if total_energy_mj <= 0:
            return {"coefficient_gco2eq_per_mj": 0.0}

        # Convertir tonnes CO2 → kg CO2
        co2_replaced_kg = co2_replaced_tons * 1000.0

        # Coefficient en gCO₂eq/MJ (négatif car crédit carbone)
        # Note : Le CO2 biogénique capturé évite l'émission de CO2 fossile
        coefficient_gco2eq_per_mj = -(co2_replaced_kg * 1000.0) / total_energy_mj

        return {
            "coefficient_gco2eq_per_mj": coefficient_gco2eq_per_mj
        }

    def calculate_eccs(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule le coefficient ECCS (CO2 capture and storage)

        Utilise la quantité de CO2 capturé et applique le taux de stockage.
        Valeur négative (crédit carbone).

        Returns:
            {
                "coefficient_gco2eq_per_mj": float (négatif ou 0)
            }
        """
        c = _resolve_constants(constants)
        # Calculer la quantité de CO2 capturé
        co2_captured_tons = self._calculate_co2_captured_tons(input_data, c)
        
        if co2_captured_tons <= 0:
            return {"coefficient_gco2eq_per_mj": 0.0}
        
        # Appliquer le taux de stockage
        if not input_data.site_data.co2_capture_enabled or input_data.site_data.co2_capture_data is None:
            return {"coefficient_gco2eq_per_mj": 0.0}
        
        storage_rate = (input_data.site_data.co2_capture_data.storage_rate_percent or 0.0) / 100.0
        co2_stored_tons = co2_captured_tons * storage_rate
        
        # Calculer l'énergie totale produite en MJ (biométhane injecté uniquement)
        biomethane_injected_m3 = input_data.site_data.biomethane_injected_volume_m3
        lhv_mj_per_m3 = c.physical.biomethane_lower_heating_value_mj_per_m3
        total_energy_mj = biomethane_injected_m3 * lhv_mj_per_m3

        if total_energy_mj <= 0:
            return {"coefficient_gco2eq_per_mj": 0.0}

        # Convertir tonnes CO2 → kg CO2
        co2_stored_kg = co2_stored_tons * 1000.0

        # Coefficient en gCO₂eq/MJ (négatif car crédit carbone)
        # Note : Le CO2 biogénique capturé évite l'émission de CO2 fossile
        coefficient_gco2eq_per_mj = -(co2_stored_kg * 1000.0) / total_energy_mj

        return {
            "coefficient_gco2eq_per_mj": coefficient_gco2eq_per_mj
        }

