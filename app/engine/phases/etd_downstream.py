"""
Phase ETD downstream : Transport et distribution en aval

Coefficient nul selon JRC (European Commission, Solid and gaseous bioenergy pathways: 
input values and GHG emissions, 2017, p. 134, table 100) :
"The grid is considered to be neutral to the GHG emissions. 
Therefore, no emissions are accounted for the biomethane value chain when injected into the network."
"""
from typing import Dict
from app.schemas.calculation_input import CalculationInputSchema


class EtdDownstreamCalculator:
    """Calculateur pour la phase ETD downstream (transport et distribution en aval)"""
    
    def calculate(self, input_data: CalculationInputSchema) -> Dict[str, float]:
        """
        Calcule le coefficient ETD downstream (toujours 0)
        
        Source : JRC (European Commission, Solid and gaseous bioenergy pathways: 
        input values and GHG emissions, 2017, p. 134, table 100)
        "The grid is considered to be neutral to the GHG emissions. 
        Therefore, no emissions are accounted for the biomethane value chain when injected into the network."
        
        Returns:
            {
                "coefficient_gco2eq_per_mj": 0.0
            }
        """
        return {
            "coefficient_gco2eq_per_mj": 0.0
        }

