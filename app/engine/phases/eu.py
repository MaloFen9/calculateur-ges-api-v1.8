"""
Phase EU : Fuel in use (utilisation du carburant)

Coefficient nul par défaut car on ne sait pas quel sera l'usage du biométhane en aval
(chaudière, transport, feedstock). En sortie de méthaniseur, ce coefficient est à 0.
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema


class EuCalculator:
    """Calculateur pour la phase EU (fuel in use)"""
    
    def calculate(self, input_data: CalculationInputSchema) -> Dict[str, float]:
        """
        Calcule le coefficient EU (toujours 0 par défaut)
        
        Justification : On ne sait pas quel sera l'usage du biométhane en aval
        (chaudière, transport, feedstock). En sortie de méthaniseur, ce coefficient est à 0.
        
        Returns:
            {
                "coefficient_gco2eq_per_mj": 0.0
            }
        """
        return {
            "coefficient_gco2eq_per_mj": 0.0
        }

