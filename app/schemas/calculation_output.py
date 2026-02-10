"""
Schémas de sortie pour les résultats du calculateur GES
"""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class FeedstockCoefficients(BaseModel):
    """Coefficients par feedstock"""
    feedstock_index: int = Field(..., description="Index du feedstock dans la liste")
    category_code: str = Field(..., description="Code de catégorie du feedstock")
    sn: float = Field(..., description="Fraction énergétique du feedstock")
    e_ec_n: float = Field(..., description="Coefficient Eec pour ce feedstock (gCO₂eq/MJ)")
    e_td_feedstock_n: float = Field(..., description="Coefficient Etd pour ce feedstock (gCO₂eq/MJ)")
    e_l_n: float = Field(..., description="Coefficient El pour ce feedstock (gCO₂eq/MJ)")
    e_sca_n: float = Field(..., description="Coefficient Esca pour ce feedstock (gCO₂eq/MJ)")
    
    # Propriétés calculées pour compatibilité
    @property
    def eec_gco2eq_per_mj(self) -> float:
        """Coefficient Eec (gCO₂eq/MJ)"""
        return self.e_ec_n / self.sn if self.sn > 0 else 0.0
    
    @property
    def etd_gco2eq_per_mj(self) -> float:
        """Coefficient Etd (gCO₂eq/MJ)"""
        return self.e_td_feedstock_n / self.sn if self.sn > 0 else 0.0
    
    @property
    def el_gco2eq_per_mj(self) -> float:
        """Coefficient El (gCO₂eq/MJ)"""
        return self.e_l_n / self.sn if self.sn > 0 else 0.0
    
    @property
    def esca_gco2eq_per_mj(self) -> float:
        """Coefficient Esca (gCO₂eq/MJ)"""
        return self.e_sca_n / self.sn if self.sn > 0 else 0.0


class REDCoefficients(BaseModel):
    """Coefficients RED selon la méthodologie"""
    e_ec: float = Field(..., description="Coefficient Eec (gCO₂eq/MJ)")
    e_sca: float = Field(..., description="Coefficient Esca (gCO₂eq/MJ)")
    e_l: float = Field(..., description="Coefficient El (gCO₂eq/MJ)")
    e_td_feedstock: float = Field(..., description="Coefficient Etd feedstock (gCO₂eq/MJ)")
    e_p: float = Field(..., description="Coefficient Ep (gCO₂eq/MJ)")
    e_td_prod: float = Field(..., description="Coefficient Etd produit (gCO₂eq/MJ)")
    e_u: float = Field(..., description="Coefficient Eu (gCO₂eq/MJ)")
    e_ccr: float = Field(..., description="Coefficient ECCR (gCO₂eq/MJ)")
    e_ccs: float = Field(..., description="Coefficient ECCS (gCO₂eq/MJ)")
    feedstock_coefficients: List[FeedstockCoefficients] = Field(
        default_factory=list,
        description="Coefficients par feedstock"
    )
    
    # Propriétés calculées pour compatibilité
    @property
    def eec_gco2eq_per_mj(self) -> float:
        return self.e_ec
    
    @property
    def etd_gco2eq_per_mj(self) -> float:
        return self.e_td_feedstock
    
    @property
    def ep_gco2eq_per_mj(self) -> float:
        return self.e_p
    
    @property
    def el_gco2eq_per_mj(self) -> float:
        return self.e_l
    
    @property
    def esca_gco2eq_per_mj(self) -> float:
        return self.e_sca
    
    @property
    def etd_downstream_gco2eq_per_mj(self) -> float:
        return self.e_td_prod
    
    @property
    def eu_gco2eq_per_mj(self) -> float:
        return self.e_u
    
    @property
    def eccr_gco2eq_per_mj(self) -> float:
        return self.e_ccr
    
    @property
    def eccs_gco2eq_per_mj(self) -> float:
        return self.e_ccs
    
    @property
    def total_gco2eq_per_mj(self) -> float:
        """Total des coefficients (gCO₂eq/MJ)"""
        return (
            self.e_ec + self.e_sca + self.e_l + self.e_td_feedstock +
            self.e_p + self.e_td_prod + self.e_u + self.e_ccr + self.e_ccs
        )


class ProcessDetail(BaseModel):
    """Détails des émissions du processus"""
    electricity_consumption_from_grid: float = Field(..., description="Émissions électricité réseau (kgCO₂eq)")
    heat_consumption_from_external_sources: float = Field(..., description="Émissions chaleur externe (kgCO₂eq)")
    biogas_processing: float = Field(..., description="Émissions traitement biogaz (kgCO₂eq)")
    biogas_selfconsumption: float = Field(..., description="Émissions autoconsommation biogaz (CH4 et N2O imbrûlés) (kgCO₂eq)")
    digestate_storage_methane: float = Field(..., description="Émissions CH4 stockage digestat (kgCO₂eq)")
    digestate_storage_n2o: float = Field(..., description="Émissions N2O stockage digestat (kgCO₂eq)")
    biogas_upgrading: float = Field(..., description="Émissions épuration biogaz (kgCO₂eq)")
    total: float = Field(..., description="Total processus (kgCO₂eq)")


class CFPREDCIPostes(BaseModel):
    """Postes de calcul selon RED-CI"""
    substrates: float = Field(..., description="Substrats (gCO₂eq/MJ)")
    improved_agricultural_practices: float = Field(..., description="Pratiques agricoles améliorées (gCO₂eq/MJ)")
    land_use_change: float = Field(..., description="Changement d'affectation des sols (gCO₂eq/MJ)")
    transport_and_distribution_upstream: float = Field(..., description="Transport et distribution amont (gCO₂eq/MJ)")
    process_detail: ProcessDetail = Field(..., description="Détails du processus")
    transport_and_distribution_downstream: float = Field(..., description="Transport et distribution aval (gCO₂eq/MJ)")
    fuel_in_use_non_co2: float = Field(..., description="Carburant en usage non-CO2 (gCO₂eq/MJ)")
    co2_capture_and_replacement: float = Field(..., description="Capture CO2 et remplacement (gCO₂eq/MJ)")
    co2_capture_and_storage: float = Field(..., description="Capture CO2 et stockage (gCO₂eq/MJ)")


class CapacityIndicators(BaseModel):
    """Indicateurs de capacité"""
    total_biomethane_capacity_m3: float = Field(..., description="Capacité totale biométhane (m³)")
    total_energy_capacity_mj: float = Field(..., description="Capacité totale énergie (MJ)")
    feedstock_contributions: Dict[str, float] = Field(
        default_factory=dict,
        description="Contributions par feedstock"
    )


class CalculationOutputSchema(BaseModel):
    """Schéma de sortie complet du calculateur GES"""
    result_gco2eq_per_mj: float = Field(..., description="Résultat total (gCO₂eq/MJ)")
    ghg_reduction_heating_percent: float = Field(..., description="Réduction GES par rapport au gaz naturel (%)")
    red_coefficients: REDCoefficients = Field(..., description="Coefficients RED")
    postes: CFPREDCIPostes = Field(..., description="Postes de calcul")
    capacity_indicators: CapacityIndicators = Field(..., description="Indicateurs de capacité")
    phases: Dict[str, float] = Field(
        default_factory=dict,
        description="Coefficients par phase (gCO₂eq/MJ)"
    )
    emission_factor_versions_used: Dict[str, str] = Field(
        default_factory=dict,
        description="Versions des facteurs d'émission utilisés"
    )
    metadata: Dict[str, str] = Field(
        default_factory=dict,
        description="Métadonnées du calcul"
    )
    
    total_emissions_kgco2eq: float = Field(
        default=0.0,
        description="Émissions totales en kgCO₂eq"
    )

