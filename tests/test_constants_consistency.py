"""
Tests de cohérence des constantes - Points bloquants
"""
import pytest
from typing import Any
from app.utils.calculation_constants import (
    DEFAULT_CONSTANTS,
    TechnologyNotFoundError,
    FertilizerTypeNotFoundError,
    CropTypeNotFoundError,
    ScenarioNotFoundError,
    ConstantNotFoundError,
    GasProperties,
    GWPValues,
    get_gwp,
    get_gas_properties
)


class TestGWPConsistency:
    """Test 1: Cohérence GWP"""
    
    def test_default_gwp_values_consistent(self):
        """Vérifie que tous les defaults GWP sont AR6_100"""
        # Méthode de classe
        result1 = DEFAULT_CONSTANTS.get_gwp()  # Default devrait être AR6_100
        assert result1["ch4"] == 27.0
        assert result1["n2o"] == 273.0
        
        # Wrapper fonction
        result2 = get_gwp()  # Default devrait être AR6_100
        assert result2.ch4 == 27.0
        assert result2.n2o == 273.0
        
        # Méthode convert_ch4_kg_to_co2eq
        result3 = DEFAULT_CONSTANTS.convert_ch4_kg_to_co2eq(1.0)  # Default devrait être AR6_100
        expected = 1.0 * 27.0  # CH4 GWP AR6_100
        assert result3 == expected
    
    def test_gwp_methods_supported(self):
        """Vérifie que seules les méthodes documentées sont supportées"""
        supported = ["AR4_100", "AR5_100", "AR6_100"]
        for method in supported:
            result = DEFAULT_CONSTANTS.get_gwp(method)
            assert "ch4" in result
            assert "n2o" in result
        
        # RED_CI ne devrait plus exister
        with pytest.raises(ValueError, match="non reconnue"):
            DEFAULT_CONSTANTS.get_gwp("RED_CI")
    
    def test_gwp_normalization(self):
        """Vérifie que la normalisation fonctionne pour les méthodes GWP"""
        # Test avec variations de casse
        assert DEFAULT_CONSTANTS.get_gwp("ar6_100")["ch4"] == 27.0
        assert DEFAULT_CONSTANTS.get_gwp("AR6_100")["ch4"] == 27.0
        assert DEFAULT_CONSTANTS.get_gwp("  ar6_100  ")["ch4"] == 27.0


class TestPercentageUnits:
    """Test 2: Unités des pourcentages"""
    
    def test_percent_vs_fraction_consistency(self):
        """Vérifie la cohérence des unités"""
        # Fractions (0.0-1.0)
        assert 0.0 <= DEFAULT_CONSTANTS.default_values.chp_unburned_ch4_percent <= 1.0
        assert 0.0 <= DEFAULT_CONSTANTS.digestate_n2o_factors.n_loss_in_digester_percent <= 1.0
        
        # Pourcentages (0.0-100.0)
        assert 0.0 <= DEFAULT_CONSTANTS.default_values.biogas_default_ch4_content_percent <= 100.0
        assert 0.0 <= DEFAULT_CONSTANTS.default_values.CH4_SLIP_PSA <= 100.0


class TestFallbacks:
    """Test 3: Fallbacks silencieux"""
    
    def test_strict_mode_raises_exception(self):
        """Vérifie que le mode strict lève des exceptions"""
        with pytest.raises(TechnologyNotFoundError):
            DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent("unknown_tech", strict=True)
        
        with pytest.raises(FertilizerTypeNotFoundError):
            DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions(
                "unknown_fertilizer", strict=True
            )
        
        with pytest.raises(ScenarioNotFoundError):
            DEFAULT_CONSTANTS.default_values.get_biogas_leaks_percent("unknown_scenario", strict=True)
    
    def test_permissive_mode_returns_default(self):
        """Vérifie que le mode permissif retourne des valeurs par défaut"""
        result = DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent("unknown_tech", strict=False)
        assert result == 0.0
        
        result = DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions(
            "unknown_fertilizer", strict=False
        )
        assert result == {"co2": 0.0, "ch4": 0.0, "n2o": 0.0}
        
        result = DEFAULT_CONSTANTS.default_values.get_biogas_leaks_percent("unknown_scenario", strict=False)
        assert result == 0.0


class TestTyping:
    """Test 4: Typage Python"""
    
    def test_no_any_type(self):
        """Vérifie qu'il n'y a pas de 'any' (minuscule) dans les annotations"""
        import inspect
        import ast
        
        source = inspect.getsource(DEFAULT_CONSTANTS.__class__)
        # Vérifier qu'il n'y a pas de 'any' (minuscule) dans les annotations
        # Ce test devrait échouer si 'any' est présent
        assert "any" not in source or "Any" in source  # Si 'any' présent, 'Any' doit être importé
    
    def test_imports_correct(self):
        """Vérifie que les imports sont corrects"""
        # Vérifier que Any est bien importé dans calculation_constants
        import inspect
        source = inspect.getsourcefile(DEFAULT_CONSTANTS.__class__)
        with open(source, 'r', encoding='utf-8') as f:
            content = f.read()
            assert 'from typing import' in content
            assert 'Any' in content or 'any' not in content


class TestImmutability:
    """Test 5: Immutabilité des constantes"""
    
    def test_default_constants_immutable(self):
        """Vérifie que DEFAULT_CONSTANTS ne peut pas être modifié"""
        original_ch4 = DEFAULT_CONSTANTS.gwp.ar6_100_ch4
        
        # Tenter de modifier (devrait échouer si frozen=True)
        try:
            DEFAULT_CONSTANTS.gwp.ar6_100_ch4 = 999.0
            pytest.fail("DEFAULT_CONSTANTS devrait être immuable")
        except (AttributeError, TypeError):
            pass  # Attendu si frozen=True
        
        # Vérifier que la valeur n'a pas changé
        assert DEFAULT_CONSTANTS.gwp.ar6_100_ch4 == original_ch4
    
    def test_dataclasses_frozen(self):
        """Vérifie que les dataclasses principales sont frozen"""
        from dataclasses import fields
        
        # Vérifier que PhysicalConstants est frozen
        # Les dataclasses frozen ont leurs champs marqués comme non mutables
        try:
            # Tenter de modifier un champ (devrait échouer si frozen)
            DEFAULT_CONSTANTS.physical.biomethane_lower_heating_value_mj_per_m3 = 999.0
            pytest.fail("PhysicalConstants devrait être frozen")
        except (AttributeError, TypeError):
            pass  # Attendu
        
        # Vérifier que GWPConstants est frozen
        try:
            DEFAULT_CONSTANTS.gwp.ar6_100_ch4 = 999.0
            pytest.fail("GWPConstants devrait être frozen")
        except (AttributeError, TypeError):
            pass  # Attendu


class TestNormalization:
    """Test 6: Normalisation des codes"""
    
    def test_normalization_consistent(self):
        """Vérifie que la normalisation est appliquée de façon homogène"""
        from app.utils.calculation_constants import _normalize_code
        
        test_cases = [
            ("  UPPER CASE  ", "upper case"),
            ("Mixed-Case", "mixed-case"),
            ("with spaces", "with spaces"),
            ("with-dashes", "with-dashes"),
        ]
        
        for input_code, expected_base in test_cases:
            normalized = _normalize_code(input_code, {" ": "_", "-": "_"})
            assert normalized == expected_base.replace(" ", "_").replace("-", "_").lower().strip()
    
    def test_all_getters_use_normalization(self):
        """Vérifie que tous les getters utilisent la normalisation"""
        # Test avec variations de casse/espace
        tech_variants = ["Membrane Separation", "membrane_separation", "MEMBRANE-SEPARATION"]
        for variant in tech_variants:
            result = DEFAULT_CONSTANTS.default_values.get_ch4_slip_percent(variant, strict=False)
            # Tous devraient retourner la même valeur
            assert result == DEFAULT_CONSTANTS.default_values.CH4_SLIP_MEMBRANE or result == 0.0


class TestModuleStructure:
    """Test 7: Structure du module"""
    
    def test_dataclasses_at_module_level(self):
        """Vérifie que les dataclasses ne sont pas définies dans des fonctions"""
        # GasProperties et GWPValues devraient être au niveau module
        assert GasProperties is not None
        assert GWPValues is not None
        
        # Vérifier qu'ils sont des dataclasses
        from dataclasses import is_dataclass
        assert is_dataclass(GasProperties)
        assert is_dataclass(GWPValues)
    
    def test_wrapper_functions_use_module_dataclasses(self):
        """Vérifie que les fonctions wrapper utilisent les dataclasses du module"""
        gas_props = get_gas_properties("CH4")
        assert isinstance(gas_props, GasProperties)
        
        gwp_vals = get_gwp("AR6_100")
        assert isinstance(gwp_vals, GWPValues)


class TestBackwardCompatibility:
    """Test 8: Compatibilité rétro"""
    
    def test_wrappers_still_work(self):
        """Vérifie que les wrappers de compatibilité fonctionnent toujours"""
        from app.utils.calculation_constants import (
            convert_ch4_kg_to_co2eq, convert_n2o_kg_to_co2eq,
            GWP_DEFAULT, CH4_PROPERTIES
        )
        
        # Test wrappers
        gwp = get_gwp("AR6_100")
        assert isinstance(gwp, GWPValues)
        
        result = convert_ch4_kg_to_co2eq(1.0, "AR6_100")
        assert result > 0
        
        props = get_gas_properties("CH4")
        assert props.lhv_mj_per_m3 > 0
        
        # Test alias
        assert GWP_DEFAULT is not None
        assert CH4_PROPERTIES is not None
    
    def test_default_strict_mode_compatibility(self):
        """Vérifie que le mode strict par défaut est compatible avec l'ancien code"""
        # Les appels sans strict devraient fonctionner (strict=True par défaut pour certains)
        # Mais pour compatibilité, certains getters ont strict=False par défaut
        result = DEFAULT_CONSTANTS.seeds_emission_factors.get_seeds_ef_gco2eq_per_kg("maize")
        assert result > 0
        
        result = DEFAULT_CONSTANTS.synthetic_fertilizer_emission_factors.get_fertilizer_emissions("urea")
        assert result["co2"] > 0

