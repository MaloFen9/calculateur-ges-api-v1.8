"""Bilan détaillé des calculs EEC avec émissions brutes (Annexe IX)"""

print("=" * 80)
print("BILAN DÉTAILLÉ - CALCULS AVEC ÉMISSIONS BRUTES (Annexe IX)")
print("=" * 80)
print()

# Données de base
yield_tdm_per_ha = 12.0
dry_matter_fraction = 0.35
yield_tfm_per_ha = yield_tdm_per_ha / dry_matter_fraction
annual_mass = 500.0
gwp_ch4 = 27.0
gwp_n2o = 273.0

print(f"Rendement: {yield_tdm_per_ha} tMS/ha = {yield_tfm_per_ha:.10f} tFM/ha")
print(f"Masse annuelle: {annual_mass} tonnes")
print(f"GWP CH4 (AR5_100): {gwp_ch4}")
print(f"GWP N2O (AR5_100): {gwp_n2o}")
print()
print("=" * 80)
print()

# 1. Fertilisants azotés chimiques (Ammonium nitrate)
print("1. FERTILISANTS AZOTÉS CHIMIQUES (Ammonium nitrate)")
print("-" * 80)
amount_n = 50.25
co2_g_per_kg_n = 2671.0
ch4_g_per_kg_n = 6.9
n2o_g_per_kg_n = 2.1

co2_kg_per_ha = amount_n * (co2_g_per_kg_n / 1000.0)
ch4_kg_per_ha = amount_n * (ch4_g_per_kg_n / 1000.0)
n2o_kg_per_ha = amount_n * (n2o_g_per_kg_n / 1000.0)

print(f"Quantité: {amount_n} kg N/ha")
print(f"Facteurs d'émission (Annexe IX):")
print(f"  - CO2: {co2_g_per_kg_n} g CO2/kg N")
print(f"  - CH4: {ch4_g_per_kg_n} g CH4/kg N")
print(f"  - N2O: {n2o_g_per_kg_n} g N2O/kg N")
print()
print(f"Émissions brutes par hectare:")
print(f"  - CO2: {amount_n} × ({co2_g_per_kg_n}/1000) = {co2_kg_per_ha:.10f} kg CO2/ha")
print(f"  - CH4: {amount_n} × ({ch4_g_per_kg_n}/1000) = {ch4_kg_per_ha:.10f} kg CH4/ha")
print(f"  - N2O: {amount_n} × ({n2o_g_per_kg_n}/1000) = {n2o_kg_per_ha:.10f} kg N2O/ha")
print()

co2eq_co2 = co2_kg_per_ha * 1.0
co2eq_ch4 = ch4_kg_per_ha * gwp_ch4
co2eq_n2o = n2o_kg_per_ha * gwp_n2o
co2eq_per_ha = co2eq_co2 + co2eq_ch4 + co2eq_n2o

print(f"Application GWP AR5_100:")
print(f"  - CO2: {co2_kg_per_ha:.10f} × 1.0 = {co2eq_co2:.10f} kgCO2eq/ha")
print(f"  - CH4: {ch4_kg_per_ha:.10f} × {gwp_ch4} = {co2eq_ch4:.10f} kgCO2eq/ha")
print(f"  - N2O: {n2o_kg_per_ha:.10f} × {gwp_n2o} = {co2eq_n2o:.10f} kgCO2eq/ha")
print(f"  - Total production: {co2eq_per_ha:.10f} kgCO2eq/ha")
print()

co2eq_per_tfm = co2eq_per_ha / yield_tfm_per_ha
co2eq_total_prod = co2eq_per_tfm * annual_mass
print(f"Normalisation par rendement et masse annuelle:")
print(f"  - Par tFM: {co2eq_per_ha:.10f} / {yield_tfm_per_ha:.10f} = {co2eq_per_tfm:.10f} kgCO2eq/tFM")
print(f"  - Total production: {co2eq_per_tfm:.10f} × {annual_mass} = {co2eq_total_prod:.10f} kgCO2eq")
print()

# N2O au champ (calcul séparé)
print("Émissions N2O au champ (méthode IPCC):")
print(f"  - N appliqué: {amount_n} kg N/ha")
print(f"  - Calcul selon IPCC 2019 (voir décomposition précédente)")
print(f"  - Total N2O au champ: 4319.53 kgCO2eq")
print()

total_chemical = co2eq_total_prod + 4319.53
print(f"TOTAL fertilisants azotés chimiques: {total_chemical:.2f} kgCO2eq")
print(f"  - Production: {co2eq_total_prod:.2f} kgCO2eq")
print(f"  - N2O au champ: 4319.53 kgCO2eq")
print()
print("=" * 80)
print()

# 2. Fertilisants azotés organiques (Digestat)
print("2. FERTILISANTS AZOTÉS ORGANIQUES (Digestat)")
print("-" * 80)
amount_n_org = 50.0
co2_g_per_kg_n_org = 0.0
ch4_g_per_kg_n_org = 0.0
n2o_g_per_kg_n_org = 0.0

co2_kg_per_ha = amount_n_org * (co2_g_per_kg_n_org / 1000.0)
ch4_kg_per_ha = amount_n_org * (ch4_g_per_kg_n_org / 1000.0)
n2o_kg_per_ha = amount_n_org * (n2o_g_per_kg_n_org / 1000.0)

print(f"Quantité: {amount_n_org} kg N/ha")
print(f"Facteurs d'émission (Annexe IX):")
print(f"  - CO2: {co2_g_per_kg_n_org} g CO2/kg N")
print(f"  - CH4: {ch4_g_per_kg_n_org} g CH4/kg N")
print(f"  - N2O: {n2o_g_per_kg_n_org} g N2O/kg N")
print()
print(f"Émissions brutes par hectare:")
print(f"  - CO2: {amount_n_org} × ({co2_g_per_kg_n_org}/1000) = {co2_kg_per_ha:.10f} kg CO2/ha")
print(f"  - CH4: {amount_n_org} × ({ch4_g_per_kg_n_org}/1000) = {ch4_kg_per_ha:.10f} kg CH4/ha")
print(f"  - N2O: {amount_n_org} × ({n2o_g_per_kg_n_org}/1000) = {n2o_kg_per_ha:.10f} kg N2O/ha")
print()

co2eq_per_ha = co2_kg_per_ha * 1.0 + ch4_kg_per_ha * gwp_ch4 + n2o_kg_per_ha * gwp_n2o
co2eq_per_tfm = co2eq_per_ha / yield_tfm_per_ha
co2eq_total_prod = co2eq_per_tfm * annual_mass

print(f"Application GWP AR5_100:")
print(f"  - Total production: {co2eq_per_ha:.10f} kgCO2eq/ha")
print(f"  - Par tFM: {co2eq_per_tfm:.10f} kgCO2eq/tFM")
print(f"  - Total production: {co2eq_total_prod:.10f} kgCO2eq")
print()

print("Émissions N2O au champ (méthode IPCC):")
print(f"  - N appliqué: {amount_n_org} kg N/ha")
print(f"  - Total N2O au champ: 3359.61 kgCO2eq")
print()

total_organic = co2eq_total_prod + 3359.61
print(f"TOTAL fertilisants azotés organiques: {total_organic:.2f} kgCO2eq")
print(f"  - Production: {co2eq_total_prod:.2f} kgCO2eq")
print(f"  - N2O au champ: 3359.61 kgCO2eq")
print()
print("=" * 80)
print()

# 3. TSP
print("3. TRIPLE SUPERPHOSPHATE (TSP)")
print("-" * 80)
amount_p2o5 = 46.0
co2_g_per_kg_p2o5 = 517.0
ch4_g_per_kg_p2o5 = 0.9
n2o_g_per_kg_p2o5 = 0.0

co2_kg_per_ha = amount_p2o5 * (co2_g_per_kg_p2o5 / 1000.0)
ch4_kg_per_ha = amount_p2o5 * (ch4_g_per_kg_p2o5 / 1000.0)
n2o_kg_per_ha = amount_p2o5 * (n2o_g_per_kg_p2o5 / 1000.0)

print(f"Quantité: {amount_p2o5} kg P₂O₅/ha")
print(f"Facteurs d'émission (Annexe IX):")
print(f"  - CO2: {co2_g_per_kg_p2o5} g CO2/kg P₂O₅")
print(f"  - CH4: {ch4_g_per_kg_p2o5} g CH4/kg P₂O₅")
print(f"  - N2O: {n2o_g_per_kg_p2o5} g N2O/kg P₂O₅")
print()
print(f"Émissions brutes par hectare:")
print(f"  - CO2: {amount_p2o5} × ({co2_g_per_kg_p2o5}/1000) = {co2_kg_per_ha:.10f} kg CO2/ha")
print(f"  - CH4: {amount_p2o5} × ({ch4_g_per_kg_p2o5}/1000) = {ch4_kg_per_ha:.10f} kg CH4/ha")
print(f"  - N2O: {amount_p2o5} × ({n2o_g_per_kg_p2o5}/1000) = {n2o_kg_per_ha:.10f} kg N2O/ha")
print()

co2eq_co2 = co2_kg_per_ha * 1.0
co2eq_ch4 = ch4_kg_per_ha * gwp_ch4
co2eq_n2o = n2o_kg_per_ha * gwp_n2o
co2eq_per_ha = co2eq_co2 + co2eq_ch4 + co2eq_n2o

print(f"Application GWP AR5_100:")
print(f"  - CO2: {co2_kg_per_ha:.10f} × 1.0 = {co2eq_co2:.10f} kgCO2eq/ha")
print(f"  - CH4: {ch4_kg_per_ha:.10f} × {gwp_ch4} = {co2eq_ch4:.10f} kgCO2eq/ha")
print(f"  - N2O: {n2o_kg_per_ha:.10f} × {gwp_n2o} = {co2eq_n2o:.10f} kgCO2eq/ha")
print(f"  - Total: {co2eq_per_ha:.10f} kgCO2eq/ha")
print()

co2eq_per_tfm = co2eq_per_ha / yield_tfm_per_ha
co2eq_total = co2eq_per_tfm * annual_mass
print(f"Normalisation par rendement et masse annuelle:")
print(f"  - Par tFM: {co2eq_per_ha:.10f} / {yield_tfm_per_ha:.10f} = {co2eq_per_tfm:.10f} kgCO2eq/tFM")
print(f"  - Total: {co2eq_per_tfm:.10f} × {annual_mass} = {co2eq_total:.10f} kgCO2eq")
print()
print("=" * 80)
print()

# 4. MOP
print("4. MURIATE OF POTASH (MOP)")
print("-" * 80)
amount_k2o = 48.0
co2_g_per_kg_k2o = 409.0
ch4_g_per_kg_k2o = 0.17  # Corrigé selon Annex IX
n2o_g_per_kg_k2o = 0.0

co2_kg_per_ha = amount_k2o * (co2_g_per_kg_k2o / 1000.0)
ch4_kg_per_ha = amount_k2o * (ch4_g_per_kg_k2o / 1000.0)
n2o_kg_per_ha = amount_k2o * (n2o_g_per_kg_k2o / 1000.0)

print(f"Quantité: {amount_k2o} kg K₂O/ha")
print(f"Facteurs d'émission (Annexe IX):")
print(f"  - CO2: {co2_g_per_kg_k2o} g CO2/kg K₂O")
print(f"  - CH4: {ch4_g_per_kg_k2o} g CH4/kg K₂O")
print(f"  - N2O: {n2o_g_per_kg_k2o} g N2O/kg K₂O")
print()
print(f"Émissions brutes par hectare:")
print(f"  - CO2: {amount_k2o} × ({co2_g_per_kg_k2o}/1000) = {co2_kg_per_ha:.10f} kg CO2/ha")
print(f"  - CH4: {amount_k2o} × ({ch4_g_per_kg_k2o}/1000) = {ch4_kg_per_ha:.10f} kg CH4/ha")
print(f"  - N2O: {amount_k2o} × ({n2o_g_per_kg_k2o}/1000) = {n2o_kg_per_ha:.10f} kg N2O/ha")
print()

co2eq_co2 = co2_kg_per_ha * 1.0
co2eq_ch4 = ch4_kg_per_ha * gwp_ch4
co2eq_n2o = n2o_kg_per_ha * gwp_n2o
co2eq_per_ha = co2eq_co2 + co2eq_ch4 + co2eq_n2o

print(f"Application GWP AR5_100:")
print(f"  - CO2: {co2_kg_per_ha:.10f} × 1.0 = {co2eq_co2:.10f} kgCO2eq/ha")
print(f"  - CH4: {ch4_kg_per_ha:.10f} × {gwp_ch4} = {co2eq_ch4:.10f} kgCO2eq/ha")
print(f"  - N2O: {n2o_kg_per_ha:.10f} × {gwp_n2o} = {co2eq_n2o:.10f} kgCO2eq/ha")
print(f"  - Total: {co2eq_per_ha:.10f} kgCO2eq/ha")
print()

co2eq_per_tfm = co2eq_per_ha / yield_tfm_per_ha
co2eq_total = co2eq_per_tfm * annual_mass
print(f"Normalisation par rendement et masse annuelle:")
print(f"  - Par tFM: {co2eq_per_ha:.10f} / {yield_tfm_per_ha:.10f} = {co2eq_per_tfm:.10f} kgCO2eq/tFM")
print(f"  - Total: {co2eq_per_tfm:.10f} × {annual_mass} = {co2eq_total:.10f} kgCO2eq")
print()
print("=" * 80)
print()

# RÉSUMÉ
print("RÉSUMÉ DES AUTRES FERTILISANTS")
print("-" * 80)
tsp_total = 363.1220833333
mop_total = 289.5130000000  # Corrigé avec CH4 = 0.17
other_total = tsp_total + mop_total
print(f"TSP: {tsp_total:.10f} kgCO2eq")
print(f"MOP: {mop_total:.10f} kgCO2eq")
print(f"TOTAL autres fertilisants: {other_total:.10f} kgCO2eq")
print()
print("=" * 80)
print()
print("SOURCE DES FACTEURS D'ÉMISSION:")
print("Annex IX to Implementing Regulation (EU) 2022/996-1005 (RED)")
print("Émissions brutes (CO2, CH4, N2O) séparées, GWP AR5_100 appliqué dans le calcul")

