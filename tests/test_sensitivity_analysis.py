"""
Analyse de sensibilité - 4 paramètres x 2 niveaux = 16 scénarios

Paramètres variés :
1. Biométhane injecté : -5% (sous-production) vs +5% (surproduction)
2. Consommation électrique site : +20% vs -20%
3. Fuites biogaz : scénario bas (0.3% ADEME) vs scénario haut (0.5% JRC)
4. Méthane résiduel digestat : cas bas (1%) vs cas haut (2%)

Produit un bar chart empilé avec les 16 barres et la décomposition par poste.
"""
import itertools
from dataclasses import dataclass
from typing import List, Tuple

import pytest

from app.schemas.calculation_input import CalculationInputSchema
from app.engine.ghg_calculator import GHGECalculator

# Sibling module, imported by plain name: calculateur/tests/ has no __init__.py,
# so pytest puts that directory on sys.path (rootdir-relative "tests." would
# resolve to backend/tests/, a different package).
from test_golden import create_golden_test_input

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

BASE_BIOMETHANE_M3 = 542900.0
BASE_ELECTRICITY_KWH = 50000.0
RMP_LOW_NM3_PER_TON = 1.0   # Cas bas (~1% résiduel)
RMP_HIGH_NM3_PER_TON = 2.0  # Cas haut (~2% résiduel)


@dataclass
class ScenarioConfig:
    label: str
    biomethane_factor: float
    electricity_factor: float
    leaks_scenario: str
    rmp_nm3_per_ton: float
    index: int


def build_scenario_configs() -> List[ScenarioConfig]:
    configs = []
    for idx, (bm, el, lk, rmp) in enumerate(itertools.product(
        [(0.95, "-5%"), (1.05, "+5%")],
        [(0.80, "-20%"), (1.20, "+20%")],
        [("best_practice_ademe_fr", "0.3% ADEME"), ("best_practice_jrc", "0.5% JRC")],
        [(RMP_LOW_NM3_PER_TON, "1%"), (RMP_HIGH_NM3_PER_TON, "2%")],
    )):
        bm_val, bm_label = bm
        el_val, el_label = el
        lk_val, lk_label = lk
        rmp_val, rmp_label = rmp
        configs.append(ScenarioConfig(
            label=f"B{bm_label} E{el_label} L{lk_label} R{rmp_label}",
            biomethane_factor=bm_val, electricity_factor=el_val,
            leaks_scenario=lk_val, rmp_nm3_per_ton=rmp_val, index=idx
        ))
    return configs


def create_base_input() -> CalculationInputSchema:
    """
    Build the unperturbed golden scenario the 16 variants are derived from.

    Returns:
        CalculationInputSchema of the golden scenario
    """
    return create_golden_test_input()


def apply_scenario(input_schema: CalculationInputSchema, config: ScenarioConfig) -> CalculationInputSchema:
    data = input_schema.model_dump(mode="json")
    site = data["site_data"]
    site["biomethane_injected_volume_m3"] = BASE_BIOMETHANE_M3 * config.biomethane_factor
    site["electricity_consumption_kwh"] = BASE_ELECTRICITY_KWH * config.electricity_factor
    site["biogas_processing"] = {"biogas_leaks_method": "default", "biogas_leaks_scenario_code": config.leaks_scenario}
    dig = site["digestate_storage"]
    dig["ch4_emission_method"] = "measured"
    dig["liquid_remaining_methane_potential_nm3_per_ton"] = config.rmp_nm3_per_ton
    dig["solid_remaining_methane_potential_nm3_per_ton"] = config.rmp_nm3_per_ton
    return CalculationInputSchema.model_validate(data)


def extract_decomposition(result) -> dict:
    rc = result.red_coefficients
    return {
        "e_ec": rc.e_ec, "e_sca": rc.esca_gco2eq_per_mj, "e_l": rc.el_gco2eq_per_mj,
        "e_td": rc.etd_gco2eq_per_mj, "e_p": rc.ep_gco2eq_per_mj,
        "e_td_down": rc.etd_downstream_gco2eq_per_mj, "e_u": rc.eu_gco2eq_per_mj,
        "e_ccr": rc.eccr_gco2eq_per_mj, "e_ccs": rc.eccs_gco2eq_per_mj,
        "total": result.result_gco2eq_per_mj,
    }


def run_sensitivity_analysis() -> Tuple[List[str], List[dict], List]:
    base_input = create_base_input()
    configs = build_scenario_configs()
    calculator = GHGECalculator(db_session=None)
    labels, decompositions, results = [], [], []
    for config in configs:
        input_data = apply_scenario(base_input, config)
        result = calculator.calculate(input_data)
        labels.append(config.label)
        decompositions.append(extract_decomposition(result))
        results.append(result)
    return labels, decompositions, results


def verify_chart_values(labels: List[str], decompositions: List[dict]):
    """Vérifie que toutes les valeurs du graphique correspondent exactement au tableau"""
    poste_keys = ["e_ec", "e_td", "e_l", "e_p", "e_td_down", "e_u", "e_sca", "e_ccr", "e_ccs"]
    poste_names = {
        "e_ec": "Eec", "e_td": "Etd", "e_l": "El", "e_p": "Ep",
        "e_td_down": "Etd aval", "e_u": "Eu", "e_sca": "Esca",
        "e_ccr": "ECCR", "e_ccs": "ECCS"
    }
    
    print("\n" + "=" * 100)
    print("VERIFICATION: Comparaison tableau vs graphique")
    print("=" * 100)
    
    errors = []
    for i, (label, deco) in enumerate(zip(labels, decompositions)):
        # Calculer le total à partir de tous les postes
        calc_total = sum([deco[k] for k in poste_keys])
        expected_total = deco["total"]
        diff = abs(calc_total - expected_total)
        
        if diff > 0.01:  # Tolérance de 0.01 pour les arrondis
            errors.append((i+1, label, calc_total, expected_total, diff))
            print(f"❌ Scénario {i+1:2d} ({label[:30]}):")
            print(f"   Total calculé: {calc_total:.4f}, Total attendu: {expected_total:.4f}, Différence: {diff:.4f}")
        
        # Vérifier chaque poste individuellement
        for key in poste_keys:
            val = deco[key]
            if abs(val) > 0.01:  # Ignorer les valeurs nulles
                # Vérifier que la valeur est bien dans le dictionnaire
                if key not in deco:
                    errors.append((i+1, label, f"Poste {key} manquant", None, None))
                    print(f"   ⚠️  Poste {poste_names[key]} manquant dans les données")
    
    if not errors:
        print("✅ Tous les scénarios sont cohérents !")
        print(f"   Total vérifié: {len(labels)} scénarios")
        print(f"   Tous les totaux correspondent (différence < 0.01)")
    else:
        print(f"\n❌ {len(errors)} erreur(s) détectée(s)")
    
    print("=" * 100)
    return len(errors) == 0


def plot_sensitivity_chart(labels: List[str], decompositions: List[dict], output_path: str = "sensitivity_chart.png"):
    if not HAS_MATPLOTLIB:
        print("matplotlib non installé - pip install matplotlib")
        return
    
    # Vérifier d'abord que les valeurs sont cohérentes
    verify_chart_values(labels, decompositions)
    
    # Trier par total croissant
    sorted_data = sorted(zip(labels, decompositions), key=lambda x: x[1]["total"])
    sorted_labels, sorted_decompositions = zip(*sorted_data)
    sorted_labels = list(sorted_labels)
    sorted_decompositions = list(sorted_decompositions)
    
    # Ordre d'empilement : d'abord les valeurs positives (de la plus petite à la plus grande),
    # puis les valeurs négatives (crédits) en dessous de 0
    # Cela permet de voir clairement chaque composante
    poste_keys = ["e_ec", "e_td", "e_l", "e_p", "e_td_down", "e_u", "e_sca", "e_ccr", "e_ccs"]
    poste_labels = {"e_ec": "Eec (cultures)", "e_td": "Etd (transport)", "e_l": "El (changement sol)",
        "e_sca": "Esca (stockage C)", "e_p": "Ep (processus)", "e_td_down": "Etd aval",
        "e_u": "Eu (usage)", "e_ccr": "ECCR (remplacement)", "e_ccs": "ECCS (stockage)"}
    # Eec en bleu franc pour le distinguer d'Esca (vert)
    colors = {"e_ec": "#2980b9", "e_td": "#3498db", "e_l": "#95a5a6", "e_sca": "#27ae60",
        "e_p": "#e74c3c", "e_td_down": "#9b59b6", "e_u": "#f39c12", "e_ccr": "#1abc9c", "e_ccs": "#34495e"}
    n, x = len(sorted_labels), range(len(sorted_labels))
    fig, ax = plt.subplots(figsize=(16, 8))
    
    # Calculer les valeurs min/max pour ajuster l'axe Y
    totals = [d["total"] for d in sorted_decompositions]
    # Calculer la somme des positifs pour chaque scénario
    positive_sums = [sum([d[k] for k in ["e_ec", "e_td", "e_l", "e_p", "e_td_down", "e_u"] if d[k] > 0]) for d in sorted_decompositions]
    # Trouver la valeur minimale négative (Esca, ECCR, ECCS)
    negative_values = []
    for d in sorted_decompositions:
        for k in ["e_sca", "e_ccr", "e_ccs"]:
            if d[k] < 0:
                negative_values.append(d[k])
    min_negative = min(negative_values) if negative_values else 0
    # Ajuster les limites : assez d'espace pour voir les crédits négatifs
    min_val = min_negative - 3  # Marge en bas pour bien voir Esca
    max_val = max(positive_sums) + 5  # Marge en haut
    
    # Empiler les barres : d'abord les valeurs positives (au-dessus de 0)
    # Puis les valeurs négatives (en dessous de 0)
    bottom = [0.0] * n
    
    # Séparer les postes positifs et négatifs
    positive_keys = [k for k in poste_keys if any(d[k] > 0.001 for d in sorted_decompositions)]
    negative_keys = [k for k in poste_keys if any(d[k] < -0.001 for d in sorted_decompositions)]
    
    # Dessiner d'abord les valeurs positives (empilées au-dessus de 0)
    for key in positive_keys:
        vals = [d[key] for d in sorted_decompositions]
        ax.bar(x, vals, 0.7, bottom=bottom, label=poste_labels[key], color=colors[key], alpha=0.9)
        bottom = [b + v for b, v in zip(bottom, vals)]
    
    # Ensuite les valeurs négatives (empilées en dessous de 0)
    # Réinitialiser bottom à 0 pour les négatifs
    bottom_neg = [0.0] * n
    for key in negative_keys:
        vals = [d[key] for d in sorted_decompositions]
        ax.bar(x, vals, 0.7, bottom=bottom_neg, label=poste_labels[key], color=colors[key], alpha=0.9)
        bottom_neg = [b + v for b, v in zip(bottom_neg, vals)]
    
    # Points pour la valeur nette (total) - utiliser exactement les valeurs du tableau
    ax.scatter(x, totals, color="black", s=50, zorder=5, label="Total net", marker="o", edgecolors="white", linewidths=1)
    ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")
    
    # Ajuster les limites de l'axe Y
    ax.set_ylim(min_val, max_val)
    
    ax.set_xticks(x)
    ax.set_xticklabels(sorted_labels, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("gCO2eq/MJ", fontsize=10)
    ax.set_title("Analyse de sensibilité - 16 scénarios triés par total croissant (décomposition par poste)", fontsize=11)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"\nGraphique enregistré : {output_path}")


def print_results_table(labels: List[str], decompositions: List[dict]):
    """Affiche un tableau markdown avec tous les postes et le total par scénario"""
    poste_names = {
        "e_ec": "Eec (cultures)",
        "e_td": "Etd (transport)",
        "e_l": "El (changement sol)",
        "e_p": "Ep (processus)",
        "e_td_down": "Etd aval",
        "e_u": "Eu (usage)",
        "e_sca": "Esca (stockage C)",
        "e_ccr": "ECCR (remplacement)",
        "e_ccs": "ECCS (stockage)",
    }
    poste_order = ["e_ec", "e_td", "e_l", "e_p", "e_td_down", "e_u", "e_sca", "e_ccr", "e_ccs"]
    
    # En-tête
    header = "| Poste | " + " | ".join([f"S{i+1}" for i in range(len(labels))]) + " |"
    separator = "|" + "|".join(["---"] * (len(labels) + 2)) + "|"
    
    print("\n" + "=" * 120)
    print("TABLEAU DES RESULTATS - ANALYSE DE SENSIBILITE (gCO2eq/MJ)")
    print("=" * 120)
    print("\n" + header)
    print(separator)
    
    # Lignes pour chaque poste
    for key in poste_order:
        row = f"| {poste_names[key]:<25} |"
        for deco in decompositions:
            val = deco[key]
            row += f" {val:>8.2f} |"
        print(row)
    
    # Ligne total
    print(separator)
    total_row = "| **TOTAL** |"
    for deco in decompositions:
        total_row += f" **{deco['total']:>8.2f}** |"
    print(total_row)
    
    # Légende des scénarios
    print("\n" + "=" * 120)
    print("LEGENDE DES SCENARIOS:")
    print("=" * 120)
    for i, lab in enumerate(labels, 1):
        print(f"  S{i:2d}: {lab}")
    print()


def run_and_report():
    print("=" * 80)
    print("ANALYSE DE SENSIBILITÉ - 16 SCÉNARIOS")
    print("=" * 80)
    labels, decompositions, results = run_sensitivity_analysis()
    
    # Afficher le tableau détaillé
    print_results_table(labels, decompositions)
    
    # Résumé compact
    print("\n" + "=" * 80)
    print("RÉSUMÉ COMPACT (gCO2eq/MJ) :")
    print("=" * 80)
    for i, (lab, deco) in enumerate(zip(labels, decompositions)):
        print(f"  {i+1:2d}. {lab}: total={deco['total']:.2f}  Eec={deco['e_ec']:.2f} Ep={deco['e_p']:.2f} Esca={deco['e_sca']:.2f}")
    
    if HAS_MATPLOTLIB:
        plot_sensitivity_chart(labels, decompositions)
    
    return labels, decompositions, results


# ===========================================================================
# GOLDEN REFERENCE VALUES
#
# Recorded from the engine itself when this module was turned into a real test
# suite. It had never executed before: it imports create_golden_test_input()
# from test_golden.py, which carried a SyntaxError, so the whole 16-scenario
# analysis was dead code that only produced a chart when run by hand.
#
# These totals are a snapshot of current engine behaviour, not a hand-computed
# reference. Never "repair" a failing assertion by editing an expected value:
# a change here means the GES score of an unchanged input has moved.
# ===========================================================================

# Loose relative tolerance: these are second-order results (16 chained runs),
# 1e-9 is still far below any physically meaningful difference.
REL_TOL = 1e-9

# Sum of the 9 postes vs the reported total: the engine rounds the published
# total, so the residual is compared with the tolerance the analysis itself uses.
DECOMPOSITION_ABS_TOL = 0.01

# NEO-DEM-100: the scenarios measure a separated digestate, so each total lost the
# gap between the liquid factor wrongly applied to the solid RMP and its 4 % MCF.
GOLDEN_SCENARIO_TOTALS = {
    "B-5% E-20% L0.3% ADEME R1%": 15.705531714943383,
    "B-5% E-20% L0.3% ADEME R2%": 21.44280580745049,
    "B-5% E-20% L0.5% JRC R1%": 16.787492608798125,
    "B-5% E-20% L0.5% JRC R2%": 22.524766701305246,
    "B-5% E+20% L0.3% ADEME R1%": 15.785687568251454,
    "B-5% E+20% L0.3% ADEME R2%": 21.52296166075857,
    "B-5% E+20% L0.5% JRC R1%": 16.867648462106203,
    "B-5% E+20% L0.5% JRC R2%": 22.604922554613317,
    "B+5% E-20% L0.3% ADEME R1%": 14.750747236638052,
    "B+5% E-20% L0.3% ADEME R2%": 19.941614272715913,
    "B+5% E-20% L0.5% JRC R1%": 15.832708130492808,
    "B+5% E-20% L0.5% JRC R2%": 21.02357516657067,
    "B+5% E+20% L0.3% ADEME R1%": 14.823269199154883,
    "B+5% E+20% L0.3% ADEME R2%": 20.014136235232744,
    "B+5% E+20% L0.5% JRC R1%": 15.905230093009632,
    "B+5% E+20% L0.5% JRC R2%": 21.0960971290875,
}

POSTE_KEYS = ("e_ec", "e_td", "e_l", "e_p", "e_td_down", "e_u", "e_sca", "e_ccr", "e_ccs")


@pytest.fixture(scope="module")
def sensitivity_run():
    """
    Run the 16-scenario analysis once for the whole module.

    Returns:
        Tuple (labels, decompositions) mapped one-to-one by index
    """
    labels, decompositions, _ = run_sensitivity_analysis()
    return labels, decompositions


def test_sixteen_distinct_scenarios_are_generated(sensitivity_run):
    """The 4 parameters x 2 levels design yields 16 distinct scenarios."""
    labels, decompositions = sensitivity_run
    assert len(labels) == 16
    assert len(set(labels)) == 16
    assert len(decompositions) == 16


def test_scenario_totals_are_unchanged(sensitivity_run):
    """Each of the 16 scenario totals matches its golden reference value."""
    labels, decompositions = sensitivity_run
    assert set(labels) == set(GOLDEN_SCENARIO_TOTALS)
    for label, decomposition in zip(labels, decompositions):
        expected = GOLDEN_SCENARIO_TOTALS[label]
        assert decomposition["total"] == pytest.approx(expected, rel=REL_TOL), (
            f"{label}: expected {expected!r}, got {decomposition['total']!r}"
        )


def test_decomposition_sums_to_total(sensitivity_run):
    """For every scenario the 9 postes add up to the reported total."""
    labels, decompositions = sensitivity_run
    for label, decomposition in zip(labels, decompositions):
        poste_sum = sum(decomposition[key] for key in POSTE_KEYS)
        assert poste_sum == pytest.approx(
            decomposition["total"], abs=DECOMPOSITION_ABS_TOL
        ), f"{label}: postes sum to {poste_sum!r}, total is {decomposition['total']!r}"


def test_every_poste_is_reported(sensitivity_run):
    """Every scenario reports all 9 RED postes plus the total."""
    _, decompositions = sensitivity_run
    for decomposition in decompositions:
        assert set(decomposition) == set(POSTE_KEYS) | {"total"}


def test_higher_biomethane_output_lowers_the_score():
    """Injecting 5% more biomethane always lowers gCO2eq/MJ, all else equal."""
    for suffix, total in GOLDEN_SCENARIO_TOTALS.items():
        if not suffix.startswith("B-5%"):
            continue
        counterpart = suffix.replace("B-5%", "B+5%", 1)
        assert GOLDEN_SCENARIO_TOTALS[counterpart] < total, (
            f"{counterpart} should score below {suffix}"
        )


def test_higher_biogas_leaks_raise_the_score():
    """The 0.5% JRC leak scenario always scores above the 0.3% ADEME one."""
    for suffix, total in GOLDEN_SCENARIO_TOTALS.items():
        if "L0.3% ADEME" not in suffix:
            continue
        counterpart = suffix.replace("L0.3% ADEME", "L0.5% JRC", 1)
        assert GOLDEN_SCENARIO_TOTALS[counterpart] > total, (
            f"{counterpart} should score above {suffix}"
        )


def test_higher_residual_methane_raises_the_score():
    """Doubling the digestate residual methane potential always raises the score."""
    for suffix, total in GOLDEN_SCENARIO_TOTALS.items():
        if not suffix.endswith("R1%"):
            continue
        counterpart = suffix[: -len("R1%")] + "R2%"
        assert GOLDEN_SCENARIO_TOTALS[counterpart] > total, (
            f"{counterpart} should score above {suffix}"
        )


if __name__ == "__main__":
    run_and_report()
