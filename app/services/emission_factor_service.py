"""
Service pour charger les facteurs d'émission depuis la base de données
"""

from typing import List, Dict, Optional
from datetime import datetime
from app.schemas.calculation_input import (
    EmissionFactorCultivationInput,
    EmissionFactorEnergyInput,
    EmissionFactorTransportInput,
    EmissionFactorSiteInput,
    EmissionFactorsInput,
    FeedstockData
)


class EmissionFactorService:
    """Service pour charger les facteurs d'émission versionnés"""
    
    def __init__(self, db_session=None):
        """
        Initialise le service
        
        Args:
            db_session: Session SQLAlchemy (optionnel, pour chargement depuis DB)
        """
        self.db_session = db_session
    
    def load_emission_factors(
        self,
        methodology: str = "RED_II_2021",
        country_code: Optional[str] = None,
        feedstocks: Optional[List[FeedstockData]] = None
    ) -> EmissionFactorsInput:
        """
        Charge les facteurs d'émission depuis la base de données
        
        Args:
            methodology: Méthodologie de calcul ("RED_II_2021", "ISCC_2024", etc.)
            country_code: Code pays pour facteurs énergétiques (ISO 3166-1 alpha-2)
            feedstocks: Liste des feedstocks pour facteurs cultivation
            
        Returns:
            EmissionFactorsInput avec tous les facteurs nécessaires
        """
        return EmissionFactorsInput(
            cultivation=self._load_cultivation_factors(methodology, feedstocks),
            energy=self._load_energy_factors(methodology, country_code),
            transport=self._load_transport_factors(methodology),
            site=self._load_site_factors(methodology)
        )
    
    def _load_cultivation_factors(
        self,
        methodology: str,
        feedstocks: Optional[List[FeedstockData]]
    ) -> List[EmissionFactorCultivationInput]:
        """
        Charge les facteurs d'émission cultivation depuis la DB
        
        Args:
            methodology: Méthodologie de calcul
            feedstocks: Liste des feedstocks pour déterminer quels facteurs charger
            
        Returns:
            Liste des facteurs d'émission cultivation
        """
        if not self.db_session or not feedstocks:
            return []
        
        try:
            from app.models.database import EmissionFactorCultivation
            
            # Extraire les category_codes uniques des feedstocks
            category_codes = [f.category_code for f in feedstocks if f.category_code]
            if not category_codes:
                return []
            
            # Charger les facteurs depuis la DB
            # Filtrer par category_code et validité (valid_from <= now <= valid_to ou valid_to is None)
            now = datetime.utcnow()
            factors = self.db_session.query(EmissionFactorCultivation).filter(
                EmissionFactorCultivation.category_code.in_(category_codes),
                EmissionFactorCultivation.valid_from <= now,
                (EmissionFactorCultivation.valid_to.is_(None) | (EmissionFactorCultivation.valid_to >= now))
            ).all()
            
            # Convertir en EmissionFactorCultivationInput
            return [
                EmissionFactorCultivationInput(
                    category_code=factor.category_code,
                    seeding_category=factor.seeding_category,
                    value=factor.factor_value,
                    unit=factor.unit or "kgCO2eq/tFM"
                )
                for factor in factors
            ]
        except Exception:
            # Si erreur (DB non disponible, table n'existe pas, etc.), retourner liste vide
            return []
    
    def _load_energy_factors(
        self,
        methodology: str,
        country_code: Optional[str]
    ) -> List[EmissionFactorEnergyInput]:
        """
        Charge les facteurs d'émission énergétiques depuis la DB
        
        Args:
            methodology: Méthodologie de calcul
            country_code: Code pays ISO 3166-1 alpha-2
            
        Returns:
            Liste des facteurs d'émission énergétiques
        """
        if not self.db_session:
            return []
        
        try:
            from app.models.database import EmissionFactorEnergy
            
            # Déterminer la méthode (RED ou ISO) depuis la méthodologie
            # Par défaut, utiliser RED si methodology contient "RED", sinon ISO
            method = "RED" if "RED" in methodology.upper() else "ISO"
            
            # Charger les facteurs depuis la DB
            now = datetime.utcnow()
            query = self.db_session.query(EmissionFactorEnergy).filter(
                EmissionFactorEnergy.method == method,
                EmissionFactorEnergy.valid_from <= now,
                (EmissionFactorEnergy.valid_to.is_(None) | (EmissionFactorEnergy.valid_to >= now))
            )
            
            # Filtrer par country_code si fourni
            if country_code:
                query = query.filter(EmissionFactorEnergy.country_code == country_code.upper())
            
            factors = query.all()
            
            # Convertir en EmissionFactorEnergyInput
            return [
                EmissionFactorEnergyInput(
                    country_code=factor.country_code,
                    method_code=factor.method,
                    value=factor.value_gco2eq_per_kwh,  # Utiliser la valeur en gCO2eq/kWh
                    unit="gCO2eq/kWh"
                )
                for factor in factors
            ]
        except Exception:
            # Si erreur (DB non disponible, table n'existe pas, etc.), retourner liste vide
            return []
    
    def _load_transport_factors(
        self,
        methodology: str
    ) -> List[EmissionFactorTransportInput]:
        """
        Charge les facteurs d'émission transport depuis la DB
        
        Args:
            methodology: Méthodologie de calcul
            
        Returns:
            Liste des facteurs d'émission transport
        """
        if not self.db_session:
            return []
        
        try:
            from app.models.database import EmissionFactorTransport
            
            # Charger les facteurs depuis la DB
            now = datetime.utcnow()
            factors = self.db_session.query(EmissionFactorTransport).filter(
                EmissionFactorTransport.valid_from <= now,
                (EmissionFactorTransport.valid_to.is_(None) | (EmissionFactorTransport.valid_to >= now))
            ).all()
            
            # Convertir en EmissionFactorTransportInput
            return [
                EmissionFactorTransportInput(
                    transport_type_code=factor.transport_type or factor.factor_name,
                    value=factor.value,
                    unit=factor.unit or "kgCO2eq/t.km"
                )
                for factor in factors
            ]
        except Exception:
            # Si erreur (DB non disponible, table n'existe pas, etc.), retourner liste vide
            return []
    
    def _load_site_factors(
        self,
        methodology: str
    ) -> List[EmissionFactorSiteInput]:
        """
        Charge les facteurs d'émission site depuis la DB
        
        Args:
            methodology: Méthodologie de calcul
            
        Returns:
            Liste des facteurs d'émission site
        """
        if not self.db_session:
            return []
        
        try:
            from app.models.database import EmissionFactorSite
            
            # Charger les facteurs depuis la DB
            now = datetime.utcnow()
            factors = self.db_session.query(EmissionFactorSite).filter(
                EmissionFactorSite.valid_from <= now,
                (EmissionFactorSite.valid_to.is_(None) | (EmissionFactorSite.valid_to >= now))
            ).all()
            
            # Convertir en EmissionFactorSiteInput
            return [
                EmissionFactorSiteInput(
                    factor_type_code=factor.factor_type,
                    value=factor.value,
                    unit=factor.unit or "kgCO2eq/unit"
                )
                for factor in factors
            ]
        except Exception:
            # Si erreur (DB non disponible, table n'existe pas, etc.), retourner liste vide
            return []

