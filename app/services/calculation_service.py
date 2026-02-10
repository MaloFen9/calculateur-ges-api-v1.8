"""
Service de calcul GES
"""
from app.schemas.calculation_input import CalculationInputSchema
from app.schemas.calculation_output import CalculationOutputSchema
from app.engine.ghg_calculator import GHGECalculator


class CalculationService:
    """Service principal pour les calculs GES"""
    
    def __init__(self):
        self.calculator = GHGECalculator()
    
    def calculate_ghg(self, input_data: CalculationInputSchema) -> CalculationOutputSchema:
        """
        Calcule les émissions GES selon la méthode RED-CI
        
        Args:
            input_data: Formulaire complet avec toutes les données
            
        Returns:
            Résultat complet du calcul
        """
        return self.calculator.calculate(input_data)

