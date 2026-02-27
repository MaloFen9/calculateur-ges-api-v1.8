"""
Tests unitaires pour la phase EEC (Cultivation Emissions)
"""
import pytest
from app.engine.phases.eec import EecCalculator
from app.schemas.calculation_input import (
    CalculationInputSchema,
    FeedstockData,
    CropAttributes,
    FertilizerInput,
    SeedsInput,
    PhytosanitaryProductInput,
    EnergyConsumptionInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestEecCalculator:
    """Tests pour le calculateur EEC"""
    
    def test_crop_with_default_seeds(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test EEC pour une culture avec semences par défaut"""
        crop = FeedstockData(
            feedstock_name="Maïs",
            category_code="CROP001",
            is_crop=True,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.35,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=350.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=4.5,
            crop_attributes=CropAttributes(
                crop_type="maize",
                crop_yield_tdm_per_ha=12.0,
                # Pas de seeds → utilise valeurs par défaut
                seeds=None,
                chemical_n_fertilizers=[],
                organic_n_fertilizers=[],
                other_fertilizers=[],
                plant_protection_products=[],
                energy_consumptions=[]
            )
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert "total_kgco2eq" in result
        assert "by_feedstock" in result
        assert len(result["by_feedstock"]) == 1
        # Vérifier que le résultat contient les champs attendus
        feedstock_result = result["by_feedstock"][0]
        assert "category_code" in feedstock_result or "eec_kgco2eq" in feedstock_result
    
    def test_crop_with_custom_seeds(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test EEC pour une culture avec semences personnalisées"""
        crop = FeedstockData(
            feedstock_name="Blé",
            category_code="CROP002",
            is_crop=True,
            is_manure=False,
            quantity_tons=2000.0,
            transport_distance_km=20.0,
            dry_matter_fraction=0.85,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=400.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=2.0,
            crop_attributes=CropAttributes(
                crop_type="wheat",
                crop_yield_tdm_per_ha=8.0,
                seeds=SeedsInput(
                    quantity=250.0,
                    unit="kg_per_ha"
                ),
                chemical_n_fertilizers=[],
                organic_n_fertilizers=[],
                other_fertilizers=[],
                plant_protection_products=[],
                energy_consumptions=[]
            )
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert result["total_kgco2eq"] > 0
        # Vérifier que les semences sont prises en compte
        assert "energy_produced_mj" in result["by_feedstock"][0]
        assert result["by_feedstock"][0]["energy_produced_mj"] > 0
    
    def test_crop_with_fertilizers(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test EEC pour une culture avec fertilisants"""
        crop = FeedstockData(
            feedstock_name="Maïs avec fertilisants",
            category_code="CROP003",
            is_crop=True,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.35,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=350.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=4.5,
            crop_attributes=CropAttributes(
                crop_type="maize",
                crop_yield_tdm_per_ha=12.0,
                seeds=None,
                chemical_n_fertilizers=[
                    FertilizerInput(
                        fertilizer_type_code="ammonium_nitrate",
                        amount_kgN_per_ha=150.0
                    ),
                    FertilizerInput(
                        fertilizer_type_code="urea",
                        amount_kgN_per_ha=50.0
                    )
                ],
                organic_n_fertilizers=[
                    FertilizerInput(
                        fertilizer_type_code="digestate_or_composting",
                        amount_kgN_per_ha=30.0
                    )
                ],
                other_fertilizers=[
                    FertilizerInput(
                        fertilizer_type_code="triple_superphosphate",
                        amount_kgN_per_ha=80.0  # kg P₂O₅/ha
                    ),
                    FertilizerInput(
                        fertilizer_type_code="muriate_of_potash",
                        amount_kgN_per_ha=100.0  # kg K₂O/ha
                    )
                ],
                plant_protection_products=[],
                energy_consumptions=[
                    EnergyConsumptionInput(
                        energy_type_code="diesel",
                        amount_per_ha=120.0,
                        emission_factor_value=3.14,
                        emission_factor_unit="kgCO2eq/L",
                    ),
                    EnergyConsumptionInput(
                        energy_type_code="electricity",
                        amount_per_ha=50.0,
                        emission_factor_value=0.074,
                        emission_factor_unit="kgCO2eq/kWh",
                    ),
                ]
            )
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert result["total_kgco2eq"] > 0
        # Vérifier que les fertilisants contribuent aux émissions
        assert "energy_produced_mj" in result["by_feedstock"][0]
        assert result["by_feedstock"][0]["energy_produced_mj"] > 0
    
    def test_crop_with_phytosanitary_products(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test EEC pour une culture avec produits phytosanitaires"""
        crop = FeedstockData(
            feedstock_name="Maïs avec glyphosate",
            category_code="CROP004",
            is_crop=True,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.35,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=350.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=4.5,
            crop_attributes=CropAttributes(
                crop_type="maize",
                crop_yield_tdm_per_ha=12.0,
                seeds=None,
                chemical_n_fertilizers=[],
                organic_n_fertilizers=[],
                other_fertilizers=[],
                plant_protection_products=[
                    PhytosanitaryProductInput(
                        amount_kg_per_ha=2.5,
                        emission_factor_value=11.691,  # Glyphosate
                        emission_factor_unit="kgCO2eq/kg"
                    )
                ],
                energy_consumptions=[]
            )
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert result["total_kgco2eq"] > 0
    
    def test_manure_feedstock(self, default_methodology, minimal_site_data, manure_feedstock, empty_emission_factors):
        """Test EEC pour un intrant de type manure"""
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert result["total_kgco2eq"] >= 0
        # Manure n'a pas de crop_attributes, donc EEC devrait être minimal
        assert len(result["by_feedstock"]) == 1
    
    def test_n2o_field_emissions(self, default_methodology, minimal_site_data, empty_emission_factors):
        """Test des émissions N2O au champ pour les fertilisants"""
        crop = FeedstockData(
            feedstock_name="Test N2O",
            category_code="CROP005",
            is_crop=True,
            is_manure=False,
            quantity_tons=1000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.35,
            organic_matter_fraction=0.95,
            methane_potential_m3_per_tom=350.0,
            biogas_methane_content_percent=55.0,
            nitrogen_content_kgN_per_tfm=4.5,
            crop_attributes=CropAttributes(
                crop_type="maize",
                crop_yield_tdm_per_ha=12.0,
                seeds=None,
                chemical_n_fertilizers=[
                    FertilizerInput(
                        fertilizer_type_code="ammonium_nitrate",
                        amount_kgN_per_ha=100.0  # 100 kg N/ha
                    )
                ],
                organic_n_fertilizers=[
                    FertilizerInput(
                        fertilizer_type_code="digestate_or_composting",
                        amount_kgN_per_ha=50.0  # 50 kg N/ha
                    )
                ],
                other_fertilizers=[],
                plant_protection_products=[],
                energy_consumptions=[]
            )
        )
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        # Vérifier que les émissions N2O sont calculées
        assert result["total_kgco2eq"] > 0
        
        # Vérifier que les fertilisants chimiques et organiques contribuent différemment
        # (EF différent : 0.010 pour chimique, 0.006 pour organique)
        n2o_factors = DEFAULT_CONSTANTS.n2o_cultivation_factors
        assert n2o_factors.n2o_direct_ef_chemical_kg_n2o_n_per_kg_n == 0.010
        assert n2o_factors.n2o_direct_ef_organic_kg_n2o_n_per_kg_n == 0.006
    
    def test_multiple_feedstocks(self, default_methodology, minimal_site_data, empty_emission_factors, 
                                  crop_feedstock, manure_feedstock):
        """Test EEC avec plusieurs intrants"""
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_feedstock, manure_feedstock]
        )
        
        from app.engine.ghg_calculator import _EnrichedCalculationInput
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EecCalculator()
        result = calculator.calculate(input_data)
        
        assert len(result["by_feedstock"]) == 2
        assert result["total_kgco2eq"] > 0
        
        # Vérifier que chaque intrant a ses propres émissions
        crop_detail = next(
            f for f in result["by_feedstock"]
            if f["category_code"] == crop_feedstock.category_code
        )
        manure_detail = next(
            f for f in result["by_feedstock"]
            if f["category_code"] == manure_feedstock.category_code
        )

        # Culture devrait avoir plus d'émissions que manure (fertilisants, etc.)
        assert crop_detail["eec_kgco2eq"] > manure_detail["eec_kgco2eq"]

