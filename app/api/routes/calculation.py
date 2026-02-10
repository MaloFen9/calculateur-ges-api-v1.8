"""
Routes pour les calculs GES
"""
from fastapi import APIRouter, HTTPException
from app.schemas.calculation_input import CalculationInputSchema
from app.schemas.calculation_output import CalculationOutputSchema
from app.services.calculation_service import CalculationService

router = APIRouter(prefix="/calculate", tags=["calculation"])

calculation_service = CalculationService()


@router.post("", response_model=CalculationOutputSchema)
async def calculate_ghg(input_data: CalculationInputSchema) -> CalculationOutputSchema:
    """
    Calcule les émissions GES selon la méthode RED-CI
    
    Reçoit un formulaire complet avec :
    - Données du site
    - Données des matières premières
    - Facteurs d'émission (cultivation, energy, transport, site)
    
    Retourne un résultat complet avec :
    - Résultat final (gCO₂eq/MJ)
    - Coefficients réglementaires RED
    - Postes CFP_RED-CI
    - Indicateurs de capacité
    """
    try:
        result = calculation_service.calculate_ghg(input_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors du calcul : {str(e)}")

