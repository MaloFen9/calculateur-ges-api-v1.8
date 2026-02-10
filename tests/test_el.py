"""
Tests unitaires pour la phase EL (Land Use Change Emissions)
"""
import pytest
from app.engine.phases.el import ElCalculator
from app.engine.ghg_calculator import _EnrichedCalculationInput
from app.schemas.calculation_input import (
    CalculationInputSchema,
    FeedstockData,
    CropAttributes,
    EmissionFactorsInput,
)
from app.utils.calculation_constants import DEFAULT_CONSTANTS


class TestElCalculator:
    """Tests pour le calculateur EL"""
    
    def test_no_grassland_conversion(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test EL sans conversion de prairie"""
        # Crop sans converted_grassland_area_ha
        crop = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "converted_grassland_area_ha": None
            })
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = ElCalculator()
        result = calculator.calculate(input_data)
        
        assert "total_kgco2eq" in result
        assert "total" in result
        # Sans conversion de prairie, EL devrait être 0
        assert result["total_kgco2eq"] == 0.0
    
    def test_grassland_conversion(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test EL avec conversion de prairie"""
        # Crop avec conversion de prairie
        crop = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "converted_grassland_area_ha": 10.0  # 10 ha de prairie convertie
            })
        })
        
        input_schema = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop]
        )
        
        empty_emission_factors = EmissionFactorsInput(cultivation=[], energy=[], transport=[], site=[])
        input_data = _EnrichedCalculationInput(input_schema, empty_emission_factors)
        
        calculator = ElCalculator()
        result = calculator.calculate(input_data)
        
        assert result["total_kgco2eq"] > 0
        
        # Vérifier que les émissions sont proportionnelles à la surface
        ef_grassland = DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha
        expected_emissions = 10.0 * ef_grassland
        assert abs(result["total_kgco2eq"] - expected_emissions) < 1.0  # Tolérance 1 kg
    
    def test_grassland_conversion_proportionality(self, default_methodology, minimal_site_data, crop_feedstock):
        """Test de proportionnalité des émissions avec la surface convertie"""
        crop_5ha = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "converted_grassland_area_ha": 5.0
            })
        })
        
        crop_10ha = crop_feedstock.model_copy(update={
            "crop_attributes": crop_feedstock.crop_attributes.model_copy(update={
                "converted_grassland_area_ha": 10.0
            })
        })
        
        input_5ha = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_5ha]
        )
        
        input_10ha = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop_10ha]
        )
        
        calculator = ElCalculator()
        result_5ha = calculator.calculate(input_5ha)
        result_10ha = calculator.calculate(input_10ha)
        
        # Les émissions devraient être doublées
        ratio = result_10ha["total_kgco2eq"] / result_5ha["total_kgco2eq"] if result_5ha["total_kgco2eq"] > 0 else 0
        assert 1.9 <= ratio <= 2.1  # Tolérance 10%
    
    def test_manure_no_el(self, default_methodology, minimal_site_data, manure_feedstock):
        """Test que les manures n'ont pas d'émissions EL"""
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[manure_feedstock]
        )
        
        calculator = ElCalculator()
        result = calculator.calculate(input_data)
        
        # Manure n'a pas de crop_attributes, donc EL = 0
        assert result["total_kgco2eq"] == 0.0
    
    def test_multiple_crops_with_conversion(self, default_methodology, minimal_site_data):
        """Test EL avec plusieurs cultures ayant des conversions"""
        crop1 = FeedstockData(
            feedstock_name="Maïs 1",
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
                converted_grassland_area_ha=5.0
            )
        )
        
        crop2 = FeedstockData(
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
                converted_grassland_area_ha=10.0
            )
        )
        
        input_data = CalculationInputSchema(
            methodology=default_methodology,
            site_data=minimal_site_data,
            feedstock_data=[crop1, crop2]
        )
        
        calculator = ElCalculator()
        result = calculator.calculate(input_data)
        
        assert len(result["by_feedstock"]) == 2
        assert result["total_kgco2eq"] > 0
        
        # Total devrait être la somme des deux
        total_expected = 5.0 * DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha + \
                         10.0 * DEFAULT_CONSTANTS.calculation_coefficients.grassland_destruction_ef_kgco2eq_per_ha
        assert abs(result["total_kgco2eq"] - total_expected) < 1.0

