"""
Schémas Pydantic pour la validation des données d'entrée du calcul GES
"""
from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Literal

from app.utils.calculation_constants import CalculationConstants


class SeedsInput(BaseModel):
    """Données de semences pour une culture"""
    
    quantity: float = Field(
        ...,
        gt=0,
        description="Quantité de semences appliquée"
    )
    unit: Literal["kg_per_ha", "seeds_per_1000_per_ha"] = Field(
        ...,
        description="Unité de la quantité : 'kg_per_ha' (masse en kg/ha) ou 'seeds_per_1000_per_ha' (nombre de graines pour 1000 par hectare)"
    )
    thousand_grain_weight_g: Optional[float] = Field(
        None,
        gt=0,
        description="Poids de 1000 graines en grammes (requis si unit='seeds_per_1000_per_ha')"
    )
    
    @model_validator(mode="after")
    def validate_seeds(self):
        if self.unit == "seeds_per_1000_per_ha" and self.thousand_grain_weight_g is None:
            raise ValueError("thousand_grain_weight_g est requis si unit='seeds_per_1000_per_ha'")
        return self
    
    def get_quantity_kg_per_ha(self) -> float:
        """
        Convertit la quantité en kg/ha
        
        Returns:
            Quantité en kg/ha
        """
        if self.unit == "kg_per_ha":
            return self.quantity
        elif self.unit == "seeds_per_1000_per_ha":
            if self.thousand_grain_weight_g is None:
                raise ValueError("thousand_grain_weight_g requis pour conversion")
            # Conversion : (1000 seeds/ha) × (TGW g/1000seeds) / 1000 = kg/ha
            return (self.quantity * self.thousand_grain_weight_g) / 1000.0
        else:
            raise ValueError(f"Unité non reconnue: {self.unit}")


class FertilizerInput(BaseModel):
    """Données d'un fertilisant (valeurs uniquement pour le calcul)"""
    fertilizer_type_code: str = Field(
        ...,
        description="Code du type de fertilisant (ex: 'ammonium_nitrate', 'triple_superphosphate', 'muriate_of_potash')"
    )
    amount_kgN_per_ha: float = Field(
        ..., 
        gt=0, 
        description="Quantité appliquée par hectare (kg N/ha pour azotés, kg P₂O₅/ha pour phosphorés, kg K₂O/ha pour potassiques, etc.)"
    )
    # Les facteurs d'émission sont chargés depuis la base de constantes selon fertilizer_type_code


class PhytosanitaryProductInput(BaseModel):
    """Données d'un produit phytosanitaire (valeurs uniquement pour le calcul)"""
    amount_kg_per_ha: float = Field(..., gt=0, description="Quantité appliquée (kg/ha)")
    emission_factor_value: float = Field(..., ge=0, description="Valeur du facteur d'émission du produit")
    emission_factor_unit: str = Field(..., description="Unité du facteur, ex: 'gCO2eq/kg', 'kgCO2eq/kg'")


class EnergyConsumptionInput(BaseModel):
    """Energy consumption item for crop ITK (generic replacement for fixed diesel/electricity fields)."""
    energy_type_code: str = Field(
        ...,
        description="Energy type code (e.g. 'diesel', 'electricity', 'biofuel', 'lpg', 'natural_gas')"
    )
    amount_per_ha: float = Field(
        ...,
        ge=0,
        description="Amount consumed per hectare in the native unit of the energy type"
    )
    emission_factor_value: float = Field(
        ...,
        ge=0,
        description="Emission factor value (kgCO2eq per native unit)"
    )
    emission_factor_unit: str = Field(
        ...,
        description="Emission factor unit, e.g. 'kgCO2eq/L', 'kgCO2eq/kWh', 'kgCO2eq/MJ'"
    )


class CropAttributes(BaseModel):
    """Attributs spécifiques aux cultures (crop attributes)"""
    
    # Type de culture
    crop_type: str = Field(..., description="Type de culture (ex: 'maize', 'wheat', 'sunflower')")

    # Unit basis of every ITK intensity carried by this object.
    itk_basis: Literal["per_hectare", "per_tonne_dm"] = Field(
        "per_hectare",
        description=(
            "Unit basis of every ITK intensity in this object. 'per_hectare' "
            "(default, developer path): amounts are per hectare and are "
            "normalised internally by the observed yield. 'per_tonne_dm' "
            "(monthly operator path): amounts are already per tonne of dry "
            "matter because the yield was consumed upstream, at cultivation "
            "couple level, so crop_yield_tdm_per_ha MUST NOT be supplied."
        ),
    )

    # Rendement
    crop_yield_tdm_per_ha: Optional[float] = Field(
        None,
        gt=0,
        description=(
            "Rendement (tMS/ha, tDM/ha). Requis lorsque itk_basis='per_hectare', "
            "interdit lorsque itk_basis='per_tonne_dm'."
        ),
    )

    # Semences
    seeds: Optional[SeedsInput] = Field(
        None,
        description="Données de semences (quantité et unité). Si non renseigné, utilise les valeurs par défaut selon le type de culture."
    )
    
    # Fertilisation - séparée par type
    chemical_n_fertilizers: Optional[List[FertilizerInput]] = Field(
        None,
        description="Liste des fertilisants azotés chimiques appliqués"
    )
    organic_n_fertilizers: Optional[List[FertilizerInput]] = Field(
        None,
        description="Liste des fertilisants azotés organiques appliqués"
    )
    other_fertilizers: Optional[List[FertilizerInput]] = Field(
        None,
        description="Liste des autres fertilisants appliqués (P, K, NPK, etc.)"
    )
    
    # Produits phytosanitaires
    plant_protection_products: Optional[List[PhytosanitaryProductInput]] = Field(
        None,
        description="Liste des produits phytosanitaires appliqués"
    )
    
    # Energy consumptions (generic list replacing legacy diesel/electricity fields)
    energy_consumptions: Optional[List[EnergyConsumptionInput]] = Field(
        None,
        description="List of energy consumption items with their emission factors."
    )

    # Stockage de carbone dans les sols (Esca)
    soil_carbon_delta_kgco2eq_per_tfm: Optional[float] = Field(
        None,
        description="Variation de stock de C dans le sol (kgCO2eq/tFM, valeur négative = stockage)"
    )

    # Déstockage de carbone dû à un retournement de prairies permanentes
    converted_grassland_area_ha: Optional[float] = Field(
        None,
        ge=0,
        description="Surface de prairies permanentes retournées (ha)"
    )

    @model_validator(mode="after")
    def validate_itk_basis(self):
        """
        Enforce the coupling between the ITK unit basis and the yield.

        'per_hectare' amounts are meaningless without the yield that
        normalises them; 'per_tonne_dm' amounts have already consumed it, and
        supplying a yield alongside them would be applied twice.

        Returns:
            The validated CropAttributes

        Raises:
            ValueError: If crop_yield_tdm_per_ha is missing under
                'per_hectare', or supplied under 'per_tonne_dm'
        """
        if self.itk_basis == "per_hectare" and self.crop_yield_tdm_per_ha is None:
            raise ValueError(
                "crop_yield_tdm_per_ha est requis lorsque itk_basis='per_hectare' "
                "(les intensités ITK sont exprimées par hectare)"
            )
        if self.itk_basis == "per_tonne_dm" and self.crop_yield_tdm_per_ha is not None:
            raise ValueError(
                "crop_yield_tdm_per_ha ne doit pas être renseigné lorsque "
                "itk_basis='per_tonne_dm' : le rendement a déjà été consommé en "
                "amont, l'appliquer une seconde fois fausserait l'Eec"
            )
        return self


class BiogasProcessingData(BaseModel):
    """Données de traitement du biogaz (fuites)"""
    biogas_leaks_method: str = Field(
        ...,
        description="Méthode de calcul des fuites : 'measured' (valeur réelle) ou 'default' (scénario)"
    )
    biogas_leaks_percent: Optional[float] = Field(
        None,
        ge=0,
        le=100,
        description="Pourcentage de fuites de biogaz mesuré (%) - requis si method='measured'"
    )
    biogas_leaks_scenario_code: Optional[str] = Field(
        None,
        description="Code du scénario de fuites - requis si method='default'. "
                    "Options: 'best_practice_ademe_fr', 'best_practice_jrc', 'standard_iscc'"
    )

    @model_validator(mode="after")
    def validate_biogas_leaks(self):
        if self.biogas_leaks_method == "measured" and self.biogas_leaks_percent is None:
            raise ValueError("biogas_leaks_percent est requis si biogas_leaks_method='measured'")
        if self.biogas_leaks_method == "default" and self.biogas_leaks_scenario_code is None:
            raise ValueError("biogas_leaks_scenario_code est requis si biogas_leaks_method='default'")
        return self


class DigestateStorageData(BaseModel):
    """Données de stockage du digestat"""
    
    hydraulic_retention_time_days: Optional[float] = Field(
        None, ge=0, description="Temps de séjour hydraulique (jours)"
    )
    post_digester_present: Optional[bool] = Field(
        None, description="Présence d'un post-digesteur (True/False)"
    )
    
    ch4_emission_method: str = Field(
        ...,
        description="Méthode de calcul des émissions CH4 digestat : 'measured' ou 'default'"
    )
    
    digestate_quantity_method: str = Field(
        ..., description="Méthode de détermination de la quantité : 'provided' ou 'estimated'"
    )
    raw_digestate_production_tons: Optional[float] = Field(
        None,
        gt=0,
        description="Production de digestat brut sur la période de référence (t) - requise si digestate_quantity_method='provided'"
    )
    digestate_separated: bool = Field(
        ...,
        description="Digestat séparé en phases liquide/solide (True/False). Ignoré si "
                    "ch4_emission_method='default' : tout le digestat est en stockage liquide"
    )
    
    liquid_storage_type_code: str = Field(
        ...,
        description="Type de stockage digestat liquide (ex: 'covered_tent_no_crust', 'open_standard', 'covered_crust')"
    )
    liquid_storage_below_20c: Optional[bool] = Field(
        None,
        description="Stockage liquide à température < 20°C sur toute la période "
                    "(sans effet si liquid_rmp_method='20c_60d')"
    )
    liquid_rmp_method: Literal["mesophilic", "20c_60d"] = Field(
        "mesophilic",
        description="Mesure du PMR liquide : 'mesophilic' (PMR mésophile, corrigé par la "
                    "température de stockage) ou '20c_60d' (PMR à 20 °C sur 60 jours, émis "
                    "en totalité)"
    )
    liquid_remaining_methane_potential_nm3_per_ton: Optional[float] = Field(
        None,
        ge=0,
        description="Méthane résiduel dans le digestat liquide (Nm³/tFM) - requis si ch4_emission_method='measured'"
    )
    
    solid_storage_type_code: Optional[str] = Field(
        None,
        description="Type de stockage digestat solide (ex: 'open_standard', 'covered')"
    )
    solid_storage_below_20c: Optional[bool] = Field(
        None,
        description="Sans effet sur le calcul depuis NEO-DEM-100, conservé pour compatibilité"
    )
    solid_remaining_methane_potential_nm3_per_ton: Optional[float] = Field(
        None,
        ge=0,
        description="Méthane résiduel dans le digestat solide (Nm³/tFM) - requis si ch4_emission_method='measured' et digestate_separated=True"
    )


class BiogasUpgradingData(BaseModel):
    """Données d'épuration du biogaz"""
    upgrading_technology_code: str = Field(
        ...,
        description="Technologie d'épuration (ex: 'membrane_separation', 'pressure_swing_adsorption', 'water_scrubbing')"
    )
    off_gas_abatement: bool = Field(
        ...,
        description="Abattement des offgas (oxydation, chaudière gaz pauvre, autre) (True/False)"
    )
    ch4_slip_method: Optional[str] = Field(
        None,
        description="Méthode de calcul du CH4 slip : 'measured' ou 'default' - requis si off_gas_abatement=False"
    )
    ch4_slip_measured_percent: Optional[float] = Field(
        None,
        ge=0,
        le=100,
        description="CH4 slip mesuré (%) - requis si ch4_slip_method='measured'"
    )


class CO2CaptureData(BaseModel):
    """
    Données du bloc CO2 (NEO-DEM-107)

    Seul le CO2 exporté et saisi d'après les pesées donne un crédit. Les deux
    parts sont indépendantes ; le reste du CO2 exporté va vers un autre usage et
    ne donne aucun crédit.
    """
    exported_tonnes: Optional[float] = Field(
        None,
        ge=0,
        description="CO2 exporté sur la période de référence, d'après les pesées (tCO₂) - vide = aucun crédit"
    )
    replacement_rate_percent: float = Field(
        100.0,
        ge=0,
        le=100,
        description="Part du CO2 exporté qui remplace du CO2 fossile (%)"
    )
    storage_rate_percent: float = Field(
        0.0,
        ge=0,
        le=100,
        description="Part du CO2 exporté en séquestration géologique (%)"
    )
    offgas_ch4_recovery_percent: float = Field(
        0.0,
        ge=0,
        le=100,
        description="Part du CH4 des offgas récupérée par le bloc CO2 (%) - le reste est émis (slip)"
    )

    @model_validator(mode="after")
    def validate_destination_shares(self):
        # Tolérance : 33,3 + 66,7 ne doit pas être refusé pour un arrondi binaire
        if self.replacement_rate_percent + self.storage_rate_percent > 100.0 + 1e-9:
            raise ValueError("replacement_rate_percent + storage_rate_percent ne peut pas dépasser 100 %")
        return self


class SiteData(BaseModel):
    """Données du site de méthanisation"""
    
    # Période de référence
    
    production_period_hours: float = Field(
        ...,
        gt=0,
        description="Période de production considérée (heures), ex: 8760 pour 1 an"
    )
    
    # Production biométhane
    biomethane_injected_volume_m3: float = Field(
        ...,
        gt=0,
        description="Volume de biométhane injecté sur la période de référence (m³ CH₄)"
    )
    # biomethane_lower_heating_value_mj_per_m3 retiré - vient de la base de constantes
    
    # Consommations d'énergie du site
    electricity_consumption_kwh: float = Field(
        ...,
        ge=0,
        description="Consommation d'électricité du site sur la période de référence (kWh)"
    )
    natural_gas_consumption_mj: Optional[float] = Field(
        None,
        ge=0,
        description="Consommation de gaz naturel sur la période de référence (MJ)"
    )
    wood_chips_consumption_mj: Optional[float] = Field(
        None,
        ge=0,
        description="Consommation de bois plaquettes sur la période de référence (MJ)"
    )
    
    # Autoconsommation biogaz
    biogas_self_consumption_boiler_m3: float = Field(
        ...,
        ge=0,
        description="Autoconsommation biogaz en chaudière sur la période de référence (m³ biogaz)"
    )
    biogas_self_consumption_chp_m3: float = Field(
        ...,
        ge=0,
        description="Autoconsommation biogaz en cogénération sur la période de référence (m³ biogaz)"
    )
    biogas_flared_volume_m3: float = Field(
        ...,
        ge=0,
        description="Volume de biogaz torché sur la période de référence (m³)"
    )
    
    biogas_processing: BiogasProcessingData
    digestate_storage: DigestateStorageData
    biogas_upgrading: BiogasUpgradingData
    
    co2_capture_enabled: bool = Field(
        False,
        description="Présence d'un bloc de capture de CO2 (True/False)"
    )
    co2_capture_data: Optional[CO2CaptureData] = Field(
        None,
        description="Données de capture de CO2 - requis si co2_capture_enabled=True"
    )

    @model_validator(mode="after")
    def validate_co2_capture(self):
        if self.co2_capture_enabled and self.co2_capture_data is None:
            raise ValueError("co2_capture_data est requis si co2_capture_enabled=True")
        if not self.co2_capture_enabled and self.co2_capture_data is not None:
            raise ValueError("co2_capture_data ne doit pas être fourni si co2_capture_enabled=False")
        # Valider aussi que ch4_slip est correctement configuré
        # Le bloc CO2 ne dispense plus du slip : il n'en récupère qu'une part
        if not self.biogas_upgrading.off_gas_abatement:
            if self.biogas_upgrading.ch4_slip_method is None:
                raise ValueError("ch4_slip_method est requis si off_gas_abatement=False")
            if self.biogas_upgrading.ch4_slip_method == "measured" and self.biogas_upgrading.ch4_slip_measured_percent is None:
                raise ValueError("ch4_slip_measured_percent est requis si ch4_slip_method='measured' et off_gas_abatement=False")
        return self


class FeedstockData(BaseModel):
    """Données d'une matière première (feedstock)"""
    
    feedstock_name: Optional[str] = Field(
        None,
        description="Nom de la matière première (libellé libre) - facultatif"
    )
    category_code: str = Field(
        ...,
        description="Code de catégorie de l'intrant (référence base utilisateur, ex: URWP014, URWO009)"
    )
    
    is_crop: bool = Field(
        ...,
        description="True si l'intrant est une culture (principale ou CIVE), False sinon"
    )
    is_manure: bool = Field(
        ...,
        description="True si l'intrant est un effluent d'élevage (manure), False sinon"
    )
    
    quantity_tons: float = Field(
        ...,
        gt=0,
        description="Masse annuelle d'intrant frais (tFM/an)"
    )
    transport_distance_km: float = Field(
        ...,
        ge=0,
        description="Distance moyenne de transport de la matière (km)"
    )
    
    dry_matter_fraction: float = Field(
        ...,
        ge=0,
        le=1,
        description="Fraction massique de matière sèche (0–1)"
    )
    organic_matter_fraction: float = Field(
        ...,
        ge=0,
        le=1,
        description="Fraction massique de matière organique (0–1)"
    )
    
    methane_potential_m3_per_tom: float = Field(
        ...,
        gt=0,
        description="Potentiel méthane (m³ CH₄/tOM)"
    )
    biogas_methane_content_percent: float = Field(
        ...,
        gt=0,
        le=100,
        description="Teneur en CH₄ dans le biogaz (%)"
    )
    nitrogen_content_kgN_per_tfm: float = Field(
        ...,
        ge=0,
        description="Teneur en azote (kg N/tFM)"
    )
    
    upstream_emission_intensity_kgco2eq_per_tfm: Optional[float] = Field(
        None,
        ge=0,
        description="Émissions amont de production de la matière (kgCO₂eq/tFM), pour les non-cultures"
    )

    # -- Directly supplied intensities -------------------------------------
    # Each of these replaces the phase's derived computation when it is
    # supplied, and changes nothing when it is None. They exist because a
    # trader can contractually supply an Etd / El / Esca per tonne, and
    # because the operator path aggregates those intensities over a rolling
    # stock window before the calculator ever sees them.
    transport_intensity_kgco2eq_per_tfm: Optional[float] = Field(
        None,
        ge=0,
        description=(
            "Directly supplied upstream transport intensity (kgCO2eq/tFM), used "
            "instead of the distance-based truck model. Mutually exclusive with "
            "a non-zero transport_distance_km."
        ),
    )
    land_use_change_intensity_kgco2eq_per_tfm: Optional[float] = Field(
        None,
        ge=0,
        description=(
            "Directly supplied land use change intensity (kgCO2eq/tFM), already "
            "amortised upstream over the RED III period. Mutually exclusive with "
            "crop_attributes.converted_grassland_area_ha, which is an absolute "
            "non-amortised area and cannot be charged to a single month."
        ),
    )
    soil_carbon_intensity_kgco2eq_per_tfm: Optional[float] = Field(
        None,
        description=(
            "Directly supplied Esca intensity (kgCO2eq/tFM). Sign convention "
            "(client decision D-2, RED III Annex V part C): NEGATIVE = carbon "
            "credit (sequestration), POSITIVE = net emission (soil carbon loss). "
            "The sign is transmitted as given, never coerced. Applies to crops "
            "and non-crops alike. Mutually exclusive with "
            "crop_attributes.soil_carbon_delta_kgco2eq_per_tfm."
        ),
    )

    crop_attributes: Optional[CropAttributes] = Field(
        None,
        description="Attributs spécifiques aux cultures (ITK, fertilisation, stockage carbone, etc.)"
    )

    @model_validator(mode="after")
    def validate_feedstock(self):
        """
        Enforce the feedstock invariants the engine phases rely on.

        Returns:
            The validated FeedstockData

        Raises:
            ValueError: If is_crop and crop_attributes disagree with no default
                Eec fallback, or if a directly supplied intensity collides with
                the derived input it replaces
        """
        # Cohérence is_crop / crop_attributes.
        # A crop with no validated cultivation couple has no ITK to send; it
        # must then carry a RED III default Eec restated per tonne, which is
        # exactly what upstream_emission_intensity_kgco2eq_per_tfm is, and
        # which eec.py already consumes when crop_attributes is None.
        # is_crop stays True: it drives the PoS labels and low_iluc_risk.
        if self.is_crop and self.crop_attributes is None:
            if self.upstream_emission_intensity_kgco2eq_per_tfm is None:
                raise ValueError(
                    "crop_attributes est requis lorsque is_crop=True (intrant de "
                    "type culture), sauf si upstream_emission_intensity_kgco2eq_per_tfm "
                    "est fourni comme valeur Eec par défaut RED III (aucun couple "
                    "de culture validé)"
                )
        if not self.is_crop and self.crop_attributes is not None:
            raise ValueError("crop_attributes ne doit pas être renseigné lorsque is_crop=False (intrant non culture)")

        # Directly supplied Etd replaces the truck model; supplying both a
        # distance and an intensity leaves the choice ambiguous.
        if (
            self.transport_intensity_kgco2eq_per_tfm is not None
            and self.transport_distance_km > 0
        ):
            raise ValueError(
                "transport_intensity_kgco2eq_per_tfm et transport_distance_km > 0 "
                "sont mutuellement exclusifs : l'Etd est soit fourni directement, "
                "soit dérivé de la distance, jamais les deux"
            )

        if self.crop_attributes is not None:
            if (
                self.land_use_change_intensity_kgco2eq_per_tfm is not None
                and self.crop_attributes.converted_grassland_area_ha
            ):
                raise ValueError(
                    "land_use_change_intensity_kgco2eq_per_tfm et "
                    "crop_attributes.converted_grassland_area_ha sont mutuellement "
                    "exclusifs : l'El est soit fourni comme intensité amortie, soit "
                    "dérivé d'une surface retournée"
                )
            if (
                self.soil_carbon_intensity_kgco2eq_per_tfm is not None
                and self.crop_attributes.soil_carbon_delta_kgco2eq_per_tfm is not None
            ):
                raise ValueError(
                    "soil_carbon_intensity_kgco2eq_per_tfm et "
                    "crop_attributes.soil_carbon_delta_kgco2eq_per_tfm sont "
                    "mutuellement exclusifs : une seule source d'Esca par intrant"
                )
        return self


class EmissionFactorCultivationInput(BaseModel):
    """Facteur d'émission pour la culture (Eec)"""
    category_code: str = Field(..., description="Code de catégorie de l'intrant (ex: URWP014)")
    seeding_category: Optional[str] = Field(None, description="Catégorie de semis (ex: 'cive')")
    value: float = Field(..., gt=0, description="Valeur du facteur d'émission")
    unit: str = Field(..., description="Unité du facteur, ex: 'kgCO2eq/tFM'")


class EmissionFactorEnergyInput(BaseModel):
    """Facteur d'émission énergétique"""
    country_code: str = Field(..., min_length=2, max_length=2, description="Code pays ISO 3166-1 alpha-2")
    method_code: str = Field(..., description="Code de méthode ('RED' ou 'ISO')")
    value: float = Field(..., gt=0, description="Valeur du facteur d'émission")
    unit: str = Field(..., description="Unité, ex: 'gCO2eq/kWh', 'gCO2eq/MJ'")


class EmissionFactorTransportInput(BaseModel):
    """Facteur d'émission pour le transport (Etd)"""
    transport_type_code: str = Field(..., description="Type de transport (ex: 'truck')")
    value: float = Field(..., gt=0, description="Valeur du facteur d'émission")
    unit: str = Field(..., description="Unité, ex: 'kgCO2eq/t.km'")


class EmissionFactorSiteInput(BaseModel):
    """Facteur d'émission spécifique au site (Ep)"""
    factor_type_code: str = Field(..., description="Type de facteur (ex: 'digestate_storage', 'biogas_processing')")
    value: float = Field(..., gt=0, description="Valeur du facteur d'émission")
    unit: str = Field(..., description="Unité, ex: 'kgCH4/tN', 'gCO2eq/kWh'")


class EmissionFactorsInput(BaseModel):
    """Tous les facteurs d'émission nécessaires au calcul"""
    cultivation: List[EmissionFactorCultivationInput]
    energy: List[EmissionFactorEnergyInput]
    transport: List[EmissionFactorTransportInput]
    site: List[EmissionFactorSiteInput]


class CalculationMethodologyReference(BaseModel):
    """Référence à la méthodologie de calcul"""
    gwp_method: str = Field(
        ...,
        description="Méthode GWP : 'AR4_100', 'AR5_100', 'AR6_100'"
    )
    emission_factors_version: str = Field(
        default="neometh_1.8",
        description="Version des facteurs d'émission : 'neometh_1.8', 'RED_II_2021', 'ISCC_2024', etc."
    )
    regulatory_framework: str = Field(
        default="RED_III",
        description="Cadre réglementaire : 'RED_III', 'RED_II', 'ISCC', 'custom'"
    )
    country_code: Optional[str] = Field(
        None,
        min_length=2,
        max_length=2,
        description="Code pays ISO 3166-1 alpha-2 pour facteurs énergétiques"
    )


class CalculationInputSchema(BaseModel):
    """Formulaire complet d'entrée pour le calcul GES"""

    # Référence méthodologique (pour charger facteurs et constantes)
    methodology: CalculationMethodologyReference = Field(
        ...,
        description="Référence méthodologique (obligatoire)"
    )

    # Données d'activité
    site_data: SiteData
    feedstock_data: List[FeedstockData]

    # Injected constants from the web app database (Level 0)
    # When provided, all calculators use these instead of DEFAULT_CONSTANTS.
    # When None, calculators fall back to DEFAULT_CONSTANTS for backward compatibility.
    constants: Optional[CalculationConstants] = Field(
        None,
        description="Injected CalculationConstants from the database. "
                    "When provided, overrides DEFAULT_CONSTANTS entirely."
    )

    model_config = {"arbitrary_types_allowed": True}

    # Note: Les facteurs d'émission sont maintenant chargés automatiquement
    # par l'API selon la méthodologie spécifiée


# Resolve forward references for Pydantic validation
CalculationInputSchema.model_rebuild()
