"""
Golden Test avec constantes injectées via le schéma
Vérifie que passer explicitement un CalculationConstants dans le champ `constants`
du CalculationInputSchema produit exactement les mêmes résultats que le fallback
sur DEFAULT_CONSTANTS.
"""
import math

import pytest

from app.schemas.calculation_input import CalculationInputSchema
from app.engine.ghg_calculator import GHGECalculator
from app.utils.calculation_constants import (
    CalculationConstants,
    PhysicalConstants,
    GWPConstants,
    DefaultValuesConstants,
    CalculationCoefficientsConstants,
    DigestateN2OFactorsConstants,
    SeedsEmissionFactorsConstants,
    SyntheticFertilizerEmissionFactorsConstants,
    PhytosanitaryProductEmissionFactorsConstants,
    N2OCultivationFactorsConstants,
)

# Sibling module, imported by plain name: calculateur/tests/ has no __init__.py,
# so pytest puts that directory on sys.path (rootdir-relative "tests." would
# resolve to backend/tests/, a different package).
from test_golden import create_golden_test_input


def build_constants_from_values() -> CalculationConstants:
    """
    Construit un CalculationConstants avec toutes les valeurs explicites.
    Simule ce que ferait le web app en chargeant les constantes depuis la DB.

    Chaque sous-dataclass est instanciée avec les valeurs par défaut du code,
    ce qui est exactement ce que la DB contiendrait apres le seed initial.
    """
    return CalculationConstants(
        physical=PhysicalConstants(),
        gwp=GWPConstants(),
        default_values=DefaultValuesConstants(),
        calculation_coefficients=CalculationCoefficientsConstants(),
        digestate_n2o_factors=DigestateN2OFactorsConstants(),
        seeds_emission_factors=SeedsEmissionFactorsConstants(),
        synthetic_fertilizer_emission_factors=SyntheticFertilizerEmissionFactorsConstants(),
        phytosanitary_product_emission_factors=PhytosanitaryProductEmissionFactorsConstants(),
        n2o_cultivation_factors=N2OCultivationFactorsConstants(),
    )


def collect_differences(result_fallback, result_injected) -> list:
    """
    List every field where two calculation results differ.

    Args:
        result_fallback: Result computed with the DEFAULT_CONSTANTS fallback
        result_injected: Result computed with constants injected via the schema

    Returns:
        List of human-readable difference descriptions, empty when identical
    """
    differences = []

    def compare_float(name, v1, v2, tol=1e-10):
        if not math.isclose(v1, v2, rel_tol=tol, abs_tol=1e-15):
            differences.append(
                f"{name}: fallback={v1}, injected={v2}, delta={abs(v1 - v2)}"
            )

    # Coefficients RED globaux
    r1 = result_fallback.red_coefficients
    r2 = result_injected.red_coefficients
    for attr in ['e_ec', 'e_sca', 'e_l', 'e_td_feedstock', 'e_p', 'e_td_prod', 'e_u', 'e_ccr', 'e_ccs']:
        compare_float(f"red_coefficients.{attr}", getattr(r1, attr), getattr(r2, attr))

    compare_float("total_gco2eq_per_mj", r1.total_gco2eq_per_mj, r2.total_gco2eq_per_mj)
    compare_float("result_gco2eq_per_mj", result_fallback.result_gco2eq_per_mj, result_injected.result_gco2eq_per_mj)
    compare_float("total_emissions_kgco2eq", result_fallback.total_emissions_kgco2eq, result_injected.total_emissions_kgco2eq)
    compare_float("ghg_reduction_heating_percent", result_fallback.ghg_reduction_heating_percent, result_injected.ghg_reduction_heating_percent)

    # Feedstock coefficients
    for i, (f1, f2) in enumerate(zip(r1.feedstock_coefficients, r2.feedstock_coefficients)):
        for attr in ['sn', 'e_ec_n', 'e_td_feedstock_n', 'e_l_n', 'e_sca_n']:
            compare_float(f"feedstock[{i}].{attr}", getattr(f1, attr), getattr(f2, attr))

    # Process details
    pd1 = result_fallback.postes.process_detail
    pd2 = result_injected.postes.process_detail
    for attr in ['electricity_consumption_from_grid', 'heat_consumption_from_external_sources',
                 'biogas_processing', 'biogas_selfconsumption', 'digestate_storage_methane',
                 'digestate_storage_n2o', 'biogas_upgrading', 'total']:
        compare_float(f"process_detail.{attr}", getattr(pd1, attr), getattr(pd2, attr))

    # Capacity indicators
    ci1 = result_fallback.capacity_indicators
    ci2 = result_injected.capacity_indicators
    compare_float("capacity.total_biomethane_capacity_m3", ci1.total_biomethane_capacity_m3, ci2.total_biomethane_capacity_m3)
    compare_float("capacity.total_energy_capacity_mj", ci1.total_energy_capacity_mj, ci2.total_energy_capacity_mj)

    return differences


def compare_results(result_fallback, result_injected) -> bool:
    """
    Print the differences between two results and tell whether they match.

    Kept for the __main__ reporting path below; the assertions live in the
    test_* functions.

    Args:
        result_fallback: Result computed with the DEFAULT_CONSTANTS fallback
        result_injected: Result computed with constants injected via the schema

    Returns:
        True when the two results are identical
    """
    differences = collect_differences(result_fallback, result_injected)
    for difference in differences:
        print(f"  DIFF {difference}")
    return not differences


# ===========================================================================
# TESTS
# ===========================================================================


@pytest.fixture(scope="module")
def calculator():
    """
    Build a calculator without DB session, shared by the module's tests.

    Returns:
        GHGECalculator instance
    """
    return GHGECalculator(db_session=None)


@pytest.fixture(scope="module")
def fallback_result(calculator):
    """
    Golden scenario computed with the DEFAULT_CONSTANTS fallback.

    Returns:
        CalculationOutputSchema of the reference run
    """
    return calculator.calculate(create_golden_test_input())


@pytest.fixture(scope="module")
def injected_result(calculator):
    """
    Golden scenario computed with explicit constants injected via the schema.

    Returns:
        CalculationOutputSchema of the run with `constants=...` set
    """
    base_input = create_golden_test_input()
    input_with_constants = CalculationInputSchema(
        methodology=base_input.methodology,
        site_data=base_input.site_data,
        feedstock_data=base_input.feedstock_data,
        constants=build_constants_from_values(),
    )
    return calculator.calculate(input_with_constants)


def test_constants_are_carried_by_the_schema():
    """The `constants` field keeps the exact object it was given."""
    explicit_constants = build_constants_from_values()
    base_input = create_golden_test_input()
    input_with_constants = CalculationInputSchema(
        methodology=base_input.methodology,
        site_data=base_input.site_data,
        feedstock_data=base_input.feedstock_data,
        constants=explicit_constants,
    )
    assert input_with_constants.constants is explicit_constants


def test_injected_constants_match_the_fallback(fallback_result, injected_result):
    """
    Injecting the default constants explicitly changes nothing.

    This is the guarantee the web app relies on: constants loaded from the DB
    after the initial seed must reproduce the engine's hardcoded defaults.
    """
    differences = collect_differences(fallback_result, injected_result)
    assert differences == []


def test_modified_gwp_changes_the_result(calculator, fallback_result):
    """Overriding the AR6 CH4 GWP (27 -> 28) moves the total, proving injection."""
    explicit_constants = build_constants_from_values()
    modified_constants = CalculationConstants(
        physical=explicit_constants.physical,
        gwp=GWPConstants(
            ar4_100_ch4=25.0,
            ar4_100_n2o=298.0,
            ar5_100_ch4=28.0,
            ar5_100_n2o=265.0,
            ar6_100_ch4=28.0,  # overridden: 28 instead of 27
            ar6_100_n2o=273.0,
        ),
        default_values=explicit_constants.default_values,
        calculation_coefficients=explicit_constants.calculation_coefficients,
        digestate_n2o_factors=explicit_constants.digestate_n2o_factors,
        seeds_emission_factors=explicit_constants.seeds_emission_factors,
        synthetic_fertilizer_emission_factors=explicit_constants.synthetic_fertilizer_emission_factors,
        phytosanitary_product_emission_factors=explicit_constants.phytosanitary_product_emission_factors,
        n2o_cultivation_factors=explicit_constants.n2o_cultivation_factors,
    )

    base_input = create_golden_test_input()
    result_modified = calculator.calculate(
        CalculationInputSchema(
            methodology=base_input.methodology,
            site_data=base_input.site_data,
            feedstock_data=base_input.feedstock_data,
            constants=modified_constants,
        )
    )

    assert (
        result_modified.red_coefficients.total_gco2eq_per_mj
        != fallback_result.red_coefficients.total_gco2eq_per_mj
    )


def run_golden_test_with_schema_constants():
    """
    Exécute le golden test deux fois :
    1. Sans constantes (fallback sur DEFAULT_CONSTANTS)
    2. Avec constantes injectées via le schéma
    Puis compare les résultats bit à bit.
    """
    print("=" * 80)
    print("GOLDEN TEST WITH SCHEMA CONSTANTS")
    print("=" * 80)

    # ===== RUN 1 : FALLBACK (sans constantes) =====
    print("\n1. Calcul avec fallback DEFAULT_CONSTANTS...")
    input_fallback = create_golden_test_input()
    calculator = GHGECalculator(db_session=None)
    result_fallback = calculator.calculate(input_fallback)
    print(f"   -> TOTAL: {result_fallback.red_coefficients.total_gco2eq_per_mj:.4f} gCO2eq/MJ")

    # ===== RUN 2 : CONSTANTES INJECTÉES =====
    print("\n2. Construction des constantes explicites...")
    explicit_constants = build_constants_from_values()

    print("   Injection dans le schéma via constants=...")
    input_injected = create_golden_test_input()
    # Recréer le schéma avec les constantes injectées
    input_with_constants = CalculationInputSchema(
        methodology=input_injected.methodology,
        site_data=input_injected.site_data,
        feedstock_data=input_injected.feedstock_data,
        constants=explicit_constants,
    )

    # Vérifier que les constantes sont bien présentes
    assert input_with_constants.constants is not None, "constants doit etre present dans le schema"
    assert input_with_constants.constants is explicit_constants, "constants doit etre l'objet injecte"

    result_injected = calculator.calculate(input_with_constants)
    print(f"   -> TOTAL: {result_injected.red_coefficients.total_gco2eq_per_mj:.4f} gCO2eq/MJ")

    # ===== COMPARAISON =====
    print("\n" + "=" * 80)
    print("3. COMPARAISON DES RESULTATS")
    print("=" * 80)

    identical = compare_results(result_fallback, result_injected)

    if identical:
        print("\n  TOUS LES RESULTATS SONT IDENTIQUES")
        print("\n" + "=" * 80)
        print("TEST REUSSI - Les constantes injectees produisent le meme resultat")
        print("que le fallback DEFAULT_CONSTANTS.")
        print("=" * 80)
    else:
        print("\n  DES DIFFERENCES ONT ETE DETECTEES (voir ci-dessus)")
        print("\n" + "=" * 80)
        print("TEST ECHOUE")
        print("=" * 80)

    # ===== BONUS : test avec une constante modifiee =====
    print("\n" + "=" * 80)
    print("4. TEST BONUS : modification d'une constante (GWP CH4 = 28 au lieu de 27)")
    print("=" * 80)

    modified_constants = CalculationConstants(
        physical=explicit_constants.physical,
        gwp=GWPConstants(
            ar4_100_ch4=25.0,
            ar4_100_n2o=298.0,
            ar5_100_ch4=28.0,
            ar5_100_n2o=265.0,
            ar6_100_ch4=28.0,  # MODIFIE : 28 au lieu de 27
            ar6_100_n2o=273.0,
        ),
        default_values=explicit_constants.default_values,
        calculation_coefficients=explicit_constants.calculation_coefficients,
        digestate_n2o_factors=explicit_constants.digestate_n2o_factors,
        seeds_emission_factors=explicit_constants.seeds_emission_factors,
        synthetic_fertilizer_emission_factors=explicit_constants.synthetic_fertilizer_emission_factors,
        phytosanitary_product_emission_factors=explicit_constants.phytosanitary_product_emission_factors,
        n2o_cultivation_factors=explicit_constants.n2o_cultivation_factors,
    )

    input_modified = CalculationInputSchema(
        methodology=input_injected.methodology,
        site_data=input_injected.site_data,
        feedstock_data=input_injected.feedstock_data,
        constants=modified_constants,
    )

    result_modified = calculator.calculate(input_modified)
    total_original = result_fallback.red_coefficients.total_gco2eq_per_mj
    total_modified = result_modified.red_coefficients.total_gco2eq_per_mj

    print(f"   Original (GWP CH4=27): {total_original:.4f} gCO2eq/MJ")
    print(f"   Modifie  (GWP CH4=28): {total_modified:.4f} gCO2eq/MJ")
    print(f"   Delta:                 {total_modified - total_original:+.4f} gCO2eq/MJ")

    if total_modified != total_original:
        print("\n  La modification du GWP impacte bien le resultat.")
        print("  -> L'injection de constantes fonctionne correctement.")
    else:
        print("\n  PROBLEME : la modification du GWP n'a pas change le resultat !")

    return identical


if __name__ == "__main__":
    success = run_golden_test_with_schema_constants()
    exit(0 if success else 1)
