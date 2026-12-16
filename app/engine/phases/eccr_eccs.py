"""
Phases ECCR et ECCS : CO2 capture and replacement / storage

Règle (NEO-DEM-107) : aucun crédit CO2 sur une valeur estimée. Seul le CO2
exporté, saisi d'après les pesées, est crédité, au prorata de sa destination.
Valeurs négatives (crédit carbone) car c'est du CO2 biogénique capturé.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema
from app.utils.calculation_constants import DEFAULT_CONSTANTS


def _resolve_constants(constants=None):
    """Return the provided constants or fall back to DEFAULT_CONSTANTS."""
    return constants if constants is not None else DEFAULT_CONSTANTS


class EccrEccsCalculator:
    """Calculateur pour les phases ECCR (CO2 capture and replacement) et ECCS (CO2 capture and storage)"""

    @staticmethod
    def _credit_gco2eq_per_mj(
        input_data: CalculationInputSchema, share_percent: float, c
    ) -> float:
        """
        Ramène au MJ injecté une part du CO2 exporté.

        Args:
            input_data: Données d'entrée du calcul
            share_percent: Part du CO2 exporté qui donne ce crédit (%)
            c: Constantes de calcul

        Returns:
            Crédit en gCO₂eq/MJ : négatif, ou 0 sans CO2 exporté saisi
        """
        exported_tonnes = input_data.site_data.co2_capture_data.exported_tonnes or 0.0
        credited_grams = exported_tonnes * (share_percent / 100.0) * 1_000_000.0
        if credited_grams <= 0:
            return 0.0

        # Énergie produite : biométhane injecté uniquement
        total_energy_mj = (
            input_data.site_data.biomethane_injected_volume_m3
            * c.physical.biomethane_lower_heating_value_mj_per_m3
        )
        if total_energy_mj <= 0:
            return 0.0
        return -credited_grams / total_energy_mj

    def calculate_eccr(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule le coefficient ECCR : CO2 exporté en remplacement de CO2 fossile.

        Returns:
            {
                "coefficient_gco2eq_per_mj": float (négatif ou 0)
            }
        """
        co2_data = input_data.site_data.co2_capture_data
        if not input_data.site_data.co2_capture_enabled or co2_data is None:
            return {"coefficient_gco2eq_per_mj": 0.0}
        return {
            "coefficient_gco2eq_per_mj": self._credit_gco2eq_per_mj(
                input_data, co2_data.replacement_rate_percent, _resolve_constants(constants)
            )
        }

    def calculate_eccs(self, input_data: CalculationInputSchema, constants=None) -> Dict[str, float]:
        """
        Calcule le coefficient ECCS : CO2 exporté en séquestration géologique.

        Returns:
            {
                "coefficient_gco2eq_per_mj": float (négatif ou 0)
            }
        """
        co2_data = input_data.site_data.co2_capture_data
        if not input_data.site_data.co2_capture_enabled or co2_data is None:
            return {"coefficient_gco2eq_per_mj": 0.0}
        return {
            "coefficient_gco2eq_per_mj": self._credit_gco2eq_per_mj(
                input_data, co2_data.storage_rate_percent, _resolve_constants(constants)
            )
        }
