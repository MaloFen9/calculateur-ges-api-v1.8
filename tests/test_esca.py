"""
Tests unitaires pour la phase ESCA (Soil Carbon Accumulation)
"""
import pytest
from app.engine.phases.esca import EscaCalculator
from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.schemas.calculation_input import (
    CalculationInputSchema,
    FeedstockData,
    EmissionFactorsInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestEscaCalculator:
    """Tests pour le calculateur ESCA"""
    
    def test_manure_carbon_credit(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test du crédit carbone pour un manure"""
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_feedstock]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = EscaCalculator()
        result = calculator.calculate(input_data)
        
        assert "total_kgco2eq" in result
        # ESCA est un crédit (négatif), donc total_kgco2eq devrait être < 0
        assert result["total_kgco2eq"] < 0
        
        # Vérifier que le crédit est proportionnel à la matière organique
        # MO (tonnes) = quantité (tFM) × %MS × %MO
        om_tons = manure_feedstock.quantity_tons * manure_feedstock.dry_matter_fraction * manure_feedstock.organic_matter_fraction
        ef_credit = DEFAULT_CONSTANTS.calculation_coefficients.effluent_carbon_credit_kgco2eq_per_ton_om
        expected_credit = -om_tons * ef_credit
        assert abs(result["total_kgco2eq"] - expected_credit) < 10.0  # Tolérance 10 kg
    
    def test_crop_no_esca(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test qu'une culture sans stockage carbone n'a pas d'ESCA"""
        # Crop sans soil_carbon_delta
        crop = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "soil_carbon_delta_kgco2eq_per_tfm": None
            })
        })
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        calculator = EscaCalculator()
        result = calculator.calculate(input_data)
        
        # Sans stockage carbone, ESCA devrait être 0
        assert result["total_kgco2eq"] == 0.0
    
    def test_crop_with_carbon_storage(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test ESCA pour une culture avec stockage carbone"""
        # Crop avec stockage carbone (valeur négative = stockage)
        crop = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "soil_carbon_delta_kgco2eq_per_tfm": -50.0  # -50 kgCO₂eq/tFM (stockage)
            })
        })
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        calculator = EscaCalculator()
        result = calculator.calculate(input_data)
        
        # Stockage carbone → crédit (négatif)
        assert result["total_kgco2eq"] < 0
        
        # Vérifier que le crédit est proportionnel
        expected_credit = crop.quantity_tons * (-50.0)
        assert abs(result["total_kgco2eq"] - expected_credit) < 10.0
    
    def test_manure_proportionality(self, default_methodology, minimal_site_data):
        """Test de proportionnalité du crédit carbone avec la quantité de manure"""
        manure_1t = FeedstockData(
            feedstock_name="Manure 1t",
            category_code="MANURE001",
            is_crop=False,
            is_manure=True,
            quantity_tons=1.0,
            transport_distance_km=5.0,
            dry_matter_fraction=0.25,
            organic_matter_fraction=0.80,
            methane_potential_m3_per_tom=280.0,
            biogas_methane_content_percent=60.0,
            nitrogen_content_kgN_per_tfm=6.0
        )
        
        manure_10t = FeedstockData(
            feedstock_name="Manure 10t",
            category_code="MANURE002",
            is_crop=False,
            is_manure=True,
            quantity_tons=10.0,
            transport_distance_km=5.0,
            dry_matter_fraction=0.25,
            organic_matter_fraction=0.80,
            methane_potential_m3_per_tom=280.0,
            biogas_methane_content_percent=60.0,
            nitrogen_content_kgN_per_tfm=6.0
        )
        
        input_1t = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_1t]
        )
        
        input_10t = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_10t]
        )
        
        calculator = EscaCalculator()
        result_1t = calculator.calculate(input_1t)
        result_10t = calculator.calculate(input_10t)
        
        # Le crédit devrait être multiplié par 10
        ratio = result_10t["total_kgco2eq"] / result_1t["total_kgco2eq"] if result_1t["total_kgco2eq"] != 0 else 0
        assert 9.5 <= abs(ratio) <= 10.5  # Tolérance 5%
    
    def test_multiple_manures(self, default_methodology, minimal_site_data):
        """Test ESCA avec plusieurs manures"""
        manure1 = FeedstockData(
            feedstock_name="Manure 1",
            category_code="MANURE001",
            is_crop=False,
            is_manure=True,
            quantity_tons=1000.0,
            transport_distance_km=5.0,
            dry_matter_fraction=0.25,
            organic_matter_fraction=0.80,
            methane_potential_m3_per_tom=280.0,
            biogas_methane_content_percent=60.0,
            nitrogen_content_kgN_per_tfm=6.0
        )
        
        manure2 = FeedstockData(
            feedstock_name="Manure 2",
            category_code="MANURE002",
            is_crop=False,
            is_manure=True,
            quantity_tons=2000.0,
            transport_distance_km=10.0,
            dry_matter_fraction=0.30,
            organic_matter_fraction=0.85,
            methane_potential_m3_per_tom=300.0,
            biogas_methane_content_percent=60.0,
            nitrogen_content_kgN_per_tfm=5.0
        )
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure1, manure2]
        )
        
        calculator = EscaCalculator()
        result = calculator.calculate(input_data)
        
        assert len(result["by_feedstock"]) == 2
        assert result["total_kgco2eq"] < 0  # Crédit total
        
        # Vérifier que chaque manure contribue
        credit1 = next(
            f["esca_kgco2eq"]
            for f in result["by_feedstock"]
            if f["category_code"] == "MANURE001"
        )
        credit2 = next(
            f["esca_kgco2eq"]
            for f in result["by_feedstock"]
            if f["category_code"] == "MANURE002"
        )

        assert credit1 < 0
        assert credit2 < 0
        assert abs(result["total_kgco2eq"] - (credit1 + credit2)) < 1.0

