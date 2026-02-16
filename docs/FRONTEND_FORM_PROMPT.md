# PROMPT POUR DÉVELOPPEUR FRONT-END : Maquette Formulaire de Calcul GES

## Contexte

Tu dois créer une **maquette fonctionnelle** d'un formulaire web pour saisir les données nécessaires au calcul d'émissions de gaz à effet de serre (GES) d'une installation de méthanisation. Cette maquette doit être **prête pour intégration avec l'API** : elle doit permettre de construire un payload JSON conforme au schéma d'entrée, mais l'accent est mis sur **l'expérience utilisateur et la structure visuelle**.

---

## Architecture visuelle du formulaire

### Structure en sections principales

Le formulaire est organisé en **4 sections principales**, présentées dans l'ordre suivant :

1. **📋 Méthodologie de calcul** (section fixe en haut)
2. **🏭 Données du site de méthanisation** (section principale, la plus complexe)
3. **🌾 Intrants (feedstocks)** (section avec liste dynamique)
4. **✅ Validation et envoi** (bouton d'action principal)

**Recommandation UX** : Utiliser des **sections repliables/dépliables** (accordéon) pour permettre à l'utilisateur de naviguer facilement entre les sections. La section active peut être automatiquement dépliée.

---

## SECTION 1 : MÉTHODOLOGIE DE CALCUL

### Présentation visuelle

**Titre** : "Méthodologie de calcul"

**Layout suggéré** : Grille 2 colonnes (responsive : 1 colonne sur mobile)

### Champs à afficher

| Champ | Type UI | Label | Options / Valeurs | Valeur par défaut |
|-------|---------|-------|-------------------|-------------------|
| Méthode GWP | Select | "Méthode GWP" | `AR4_100`, `AR5_100`, `AR6_100` | `AR6_100` |
| Version facteurs | Select | "Version des facteurs d'émission" | `neometh_1.8`, `RED_II_2021`, `ISCC_2024` | `neometh_1.8` |
| Cadre réglementaire | Select | "Cadre réglementaire" | `RED_III`, `RED_II`, `ISCC`, `custom` | `RED_III` |
| Code pays | Select | "Code pays (ISO)" | Liste pays (FR, DE, ES, IT, etc.) | `FR` |

**Libellés des options GWP** :
- `AR4_100` → "AR4 (100 ans)"
- `AR5_100` → "AR5 (100 ans)"
- `AR6_100` → "AR6 (100 ans)" ⭐ Recommandé

**Libellés des options cadre réglementaire** :
- `RED_III` → "RED III" ⭐ Recommandé
- `RED_II` → "RED II"
- `ISCC` → "ISCC"
- `custom` → "Personnalisé"

**Note visuelle** : Afficher une petite info-bulle ou texte d'aide expliquant l'impact de chaque choix.

---

## SECTION 2 : DONNÉES DU SITE

### Organisation en sous-sections

Cette section principale doit être divisée en **sous-sections visuelles** :

#### 2.1. 📊 Période et production

**Titre** : "Période de référence et production"

**Champs** :
- **Période de production** (Number input)
  - Label : "Période de production (heures)"
  - Placeholder : "Ex: 8760 pour 1 an"
  - Aide : "Nombre d'heures de production sur la période de référence"
  - Validation : Doit être > 0

- **Volume biométhane injecté** (Number input)
  - Label : "Volume de biométhane injecté (m³ CH₄)"
  - Placeholder : "Ex: 542900"
  - Aide : "Volume total de biométhane injecté sur la période"
  - Validation : Doit être > 0

**Suggestion UX** : Afficher un convertisseur rapide "1 an = 8760 heures" pour aider l'utilisateur.

#### 2.2. ⚡ Consommations d'énergie du site

**Titre** : "Consommations d'énergie"

**Champs obligatoires** :
- **Consommation d'électricité** (Number input)
  - Label : "Électricité consommée (kWh)"
  - Validation : ≥ 0

**Champs conditionnels** (avec cases à cocher pour afficher/masquer) :

- **Case à cocher** : "Le site consomme du gaz naturel"
  - Si coché → Afficher : **Consommation gaz naturel** (Number input, MJ)
  - Si décoché → Masquer le champ (ou le mettre à 0)

- **Case à cocher** : "Le site consomme du bois plaquettes"
  - Si coché → Afficher : **Consommation bois plaquettes** (Number input, MJ)
  - Si décoché → Masquer le champ (ou le mettre à 0)

**Suggestion UX** : Utiliser des **toggle switches** modernes plutôt que des checkboxes simples pour ces options.

#### 2.3. 🔥 Autoconsommation biogaz

**Titre** : "Autoconsommation de biogaz"

**Présentation** : 3 champs côte à côte (responsive : empilés sur mobile)

- **Autoconsommation chaudière** (Number input)
  - Label : "Chaudière (m³ biogaz)"
  - Validation : ≥ 0

- **Autoconsommation cogénération** (Number input)
  - Label : "Cogénération (m³ biogaz)"
  - Validation : ≥ 0

- **Volume biogaz torché** (Number input)
  - Label : "Biogaz torché (m³)"
  - Validation : ≥ 0

**Suggestion UX** : Afficher un total calculé automatiquement : "Total autoconsommation : X m³"

#### 2.4. 💨 Traitement du biogaz (fuites)

**Titre** : "Fuites de biogaz"

**Présentation** : Radio buttons ou Select pour choisir la méthode

**Option 1** : "Valeur mesurée" (`measured`)
- Si sélectionné → Afficher un champ :
  - **Pourcentage de fuites mesuré** (Number input avec suffixe "%")
  - Validation : 0 ≤ valeur ≤ 100

**Option 2** : "Scénario par défaut" (`default`) ⭐ Recommandé
- Si sélectionné → Afficher un Select :
  - **Scénario de fuites** :
    - `best_practice_ademe_fr` → "Bonnes pratiques ADEME (France) - 0.3%"
    - `best_practice_jrc` → "Bonnes pratiques JRC - 0.5%"
    - `standard_iscc` → "Standard ISCC - 1.0%"

**Suggestion UX** : Afficher une info-bulle expliquant chaque scénario et son impact.

#### 2.5. 🗄️ Stockage du digestat

**Titre** : "Stockage du digestat"

**Présentation** : Section complexe avec plusieurs sous-groupes visuels.

**Groupe 1 : Configuration générale**
- **Temps de séjour hydraulique** (Number input, optionnel)
  - Label : "Temps de séjour hydraulique (jours)"
  - Placeholder : "Ex: 30"

- **Case à cocher** : "Présence d'un post-digesteur"
  - Si coché → `post_digester_present = true`

**Groupe 2 : Méthode de calcul CH4**
- **Radio buttons** ou Select :
  - `"default"` → "Calcul par défaut" ⭐ Recommandé
  - `"measured"` → "Valeur mesurée"

**Groupe 3 : Quantité de digestat**
- **Radio buttons** :
  - `"estimated"` → "Quantité estimée (85% de la masse des intrants)" ⭐ Recommandé
  - `"provided"` → "Quantité renseignée"
    - Si sélectionné → Afficher : **Production digestat brut** (Number input, tonnes)

**Groupe 4 : Séparation de phase**
- **Toggle switch** : "Digestat séparé en phases liquide/solide"
  - Si activé (`true`) → Afficher la section "Stockage solide" (voir ci-dessous)
  - Si désactivé (`false`) → Masquer la section "Stockage solide"

**Groupe 5 : Stockage liquide** (toujours affiché)
- **Type de stockage liquide** (Select, obligatoire) :
  - Options avec libellés français :
    - `open_without_crust` → "Ouvert sans croûte"
    - `open_with_crust` → "Ouvert avec croûte"
    - `open_with_straw` → "Ouvert avec paille"
    - `open_with_pellets` → "Ouvert avec pellets"
    - `covered_floating_plastic` → "Couvert - Bâche flottante"
    - `covered_tent_no_crust` → "Couvert - Tente sans croûte"
    - `covered_tent_with_crust` → "Couvert - Tente avec croûte"
    - `covered_concrete_no_crust` → "Couvert - Béton sans croûte"
    - `covered_concrete_with_crust` → "Couvert - Béton avec croûte"
    - `closed_gas_tight` → "Fermé étanche"

- **Case à cocher** : "Stockage à température < 20°C"

- **Si méthode CH4 = "measured"** → Afficher :
  - **Méthane résiduel liquide** (Number input)
    - Label : "Méthane résiduel dans le digestat liquide (Nm³/tFM)"
    - Validation : ≥ 0

**Groupe 6 : Stockage solide** (affiché uniquement si `digestate_separated = true`)

- **Type de stockage solide** (Select, obligatoire) :
  - `solid_open_standard` → "Solide ouvert standard"
  - `solid_open_with_additives` → "Solide ouvert avec additifs"
  - `closed_gas_tight` → "Fermé étanche"

- **Case à cocher** : "Stockage à température < 20°C"

- **Si méthode CH4 = "measured"** → Afficher :
  - **Méthane résiduel solide** (Number input)
    - Label : "Méthane résiduel dans le digestat solide (Nm³/tFM)"
    - Validation : ≥ 0

**Suggestion UX** : Utiliser des **cards** ou **panels** visuellement distincts pour chaque groupe. Ajouter des icônes pour faciliter la navigation visuelle.

#### 2.6. 🔧 Épuration du biogaz

**Titre** : "Épuration du biogaz"

**Champs** :
- **Technologie d'épuration** (Select, obligatoire) :
  - Options avec libellés français :
    - `pressure_swing_adsorption` → "Adsorption par variation de pression (PSA)"
    - `water_scrubbing` → "Lavage à l'eau"
    - `absorption_with_organic_solvents` → "Absorption solvants organiques"
    - `amine_scrubbing` → "Lavage aux amines"
    - `membrane_separation` → "Séparation membranaire" ⭐ Recommandé

- **Toggle switch** : "Abattement des offgas (oxydation, chaudière gaz pauvre)"
  - Si activé (`true`) → Masquer tous les champs CH4 slip ci-dessous
  - Si désactivé (`false`) → Afficher les champs CH4 slip (si capture CO2 désactivée)

**Groupe conditionnel : CH4 slip** (affiché si `off_gas_abatement = false` ET `co2_capture_enabled = false`)

- **Méthode de calcul CH4 slip** (Radio buttons) :
  - `"default"` → "Valeur par défaut selon technologie" ⭐ Recommandé
  - `"measured"` → "Valeur mesurée"
    - Si sélectionné → Afficher :
      - **CH4 slip mesuré** (Number input avec suffixe "%")
      - Validation : 0 ≤ valeur ≤ 100

**Suggestion UX** : Afficher une info-bulle avec les valeurs par défaut selon la technologie sélectionnée (ex: "PSA : 3%, Membrane : 0.75%").

#### 2.7. 💨 Capture de CO2

**Titre** : "Capture de CO2"

**Présentation** : Toggle switch principal

- **Toggle switch** : "Présence d'un bloc de capture de CO2"
  - Si activé (`true`) → Afficher la section complète "Données de capture CO2"
  - Si désactivé (`false`) → Masquer toute la section

**Section "Données de capture CO2"** (affichée si toggle activé)

**Groupe 1 : Volume de CO2 capturé**
- **Radio buttons** :
  - `"measured"` → "Volume mesuré"
    - Si sélectionné → Afficher :
      - **Volume annuel CO2 capturé** (Number input)
        - Label : "Volume annuel de CO2 capturé (tCO₂/an)"
        - Validation : ≥ 0
  - `"calculated"` → "Volume calculé"
    - Si sélectionné → Afficher :
      - **Taux de capture** (Number input avec suffixe "%")
        - Label : "Taux de capture de CO2 (%)"
        - Validation : 0 ≤ valeur ≤ 100

**Groupe 2 : Répartition du CO2 capturé**
- **Part remplaçant CO2 fossile** (Number input avec suffixe "%")
  - Label : "Part remplaçant du CO2 fossile (%)"
  - Validation : 0 ≤ valeur ≤ 100
  - Aide : "Pourcentage du CO2 capturé qui remplace du CO2 fossile"

- **Part stockée durablement** (Number input avec suffixe "%")
  - Label : "Part stockée durablement (%)"
  - Validation : 0 ≤ valeur ≤ 100
  - Aide : "Pourcentage du CO2 capturé qui est stocké durablement"

**Suggestion UX** : Afficher un indicateur visuel si la somme des deux pourcentages dépasse 100% (avertissement).

---

## SECTION 3 : INTRANTS (FEEDSTOCKS)

### Présentation générale

**Titre** : "Intrants (matières premières)"

**Fonctionnalité principale** : **Liste dynamique** avec possibilité d'ajouter/supprimer des intrants.

**Bouton d'action** : "➕ Ajouter un intrant" (bouton primaire, bien visible)

**Contrainte** : Minimum 1 intrant obligatoire.

### Carte d'intrant (composant réutilisable)

Chaque intrant est présenté dans une **carte (card)** avec :
- **En-tête** : Numéro de l'intrant + bouton "🗑️ Supprimer" (si plus d'un intrant)
- **Contenu** : Tous les champs de l'intrant (voir ci-dessous)
- **Style visuel** : Bordure, ombre légère, espacement interne

### Champs de l'intrant

#### 3.1. Informations générales

**Groupe** : "Informations générales"

- **Nom de l'intrant** (Text input, optionnel)
  - Label : "Nom de l'intrant"
  - Placeholder : "Ex: Maïs ensilage, Fumier bovin, Bio-déchets"

- **Code catégorie** (Text input, obligatoire)
  - Label : "Code de catégorie"
  - Placeholder : "Ex: URWP014, URWO009"
  - Aide : "Code de référence de l'intrant dans votre base de données"

- **Type d'intrant** (Radio buttons ou Select, obligatoire)
  - Options :
    - `is_crop = true, is_manure = false` → "Culture (principale ou CIVE)"
    - `is_crop = false, is_manure = true` → "Effluent d'élevage (manure)"
    - `is_crop = false, is_manure = false` → "Autre (déchet, résidu)"

**Note UX** : Le choix du type d'intrant détermine quels champs supplémentaires seront affichés (voir ci-dessous).

#### 3.2. Quantité et transport

**Groupe** : "Quantité et transport"

- **Quantité annuelle** (Number input, obligatoire)
  - Label : "Quantité annuelle (tFM/an)"
  - Placeholder : "Ex: 5000"
  - Validation : > 0

- **Distance de transport** (Number input, obligatoire)
  - Label : "Distance de transport (km)"
  - Placeholder : "Ex: 15"
  - Validation : ≥ 0

#### 3.3. Propriétés physico-chimiques

**Groupe** : "Propriétés physico-chimiques"

**Présentation** : Grille 2 colonnes (responsive : 1 colonne)

- **Fraction matière sèche** (Number input, obligatoire)
  - Label : "Fraction matière sèche"
  - Placeholder : "Ex: 0.35 pour 35%"
  - Validation : 0 ≤ valeur ≤ 1
  - Aide : "Fraction massique de matière sèche (entre 0 et 1)"

- **Fraction matière organique** (Number input, obligatoire)
  - Label : "Fraction matière organique"
  - Placeholder : "Ex: 0.95 pour 95%"
  - Validation : 0 ≤ valeur ≤ 1

- **Potentiel méthane** (Number input, obligatoire)
  - Label : "Potentiel méthane (m³ CH₄/tOM)"
  - Placeholder : "Ex: 350"
  - Validation : > 0

- **Teneur CH₄ dans biogaz** (Number input avec suffixe "%", obligatoire)
  - Label : "Teneur en CH₄ dans le biogaz (%)"
  - Placeholder : "Ex: 55"
  - Validation : 0 < valeur ≤ 100

- **Teneur en azote** (Number input, obligatoire)
  - Label : "Teneur en azote (kg N/tFM)"
  - Placeholder : "Ex: 4.5"
  - Validation : ≥ 0

**Suggestion UX** : Afficher des exemples de valeurs typiques selon le type d'intrant dans des tooltips.

#### 3.4. Émissions amont (conditionnel)

**Affiché uniquement si** : `is_crop = false`

**Groupe** : "Émissions amont"

- **Intensité d'émissions amont** (Number input, optionnel)
  - Label : "Émissions amont de production (kgCO₂eq/tFM)"
  - Placeholder : "Ex: 0 pour un déchet"
  - Validation : ≥ 0
  - Aide : "Émissions liées à la production de la matière (pour les non-cultures)"

#### 3.5. Attributs de culture (conditionnel)

**Affiché uniquement si** : `is_crop = true`

**Groupe** : "Attributs de culture"

Cette section est **complexe** et doit être organisée en sous-groupes visuels.

##### 3.5.1. Type et rendement

- **Type de culture** (Select, obligatoire) :
  - Options :
    - `maize` → "Maïs"
    - `wheat` → "Blé"
    - `sugarbeet` → "Betterave sucrière"
    - `rapeseed` → "Colza"
    - `barley` → "Orge"
    - `rye` → "Seigle"
    - `sunflower` → "Tournesol"
    - `triticale` → "Triticale"

- **Rendement** (Number input, obligatoire)
  - Label : "Rendement (tMS/ha)"
  - Placeholder : "Ex: 12"
  - Validation : > 0

##### 3.5.2. Semences (optionnel)

**Toggle switch** : "Renseigner les semences" (sinon valeurs par défaut utilisées)

**Si activé** → Afficher :
- **Quantité de semences** (Number input)
- **Unité** (Select) :
  - `kg_per_ha` → "kg/ha"
  - `seeds_per_1000_per_ha` → "Graines pour 1000/ha"
- **Si unité = "seeds_per_1000_per_ha"** → Afficher :
  - **Poids de 1000 graines** (Number input avec suffixe "g")

##### 3.5.3. Fertilisants (optionnel)

**Présentation** : 3 sections distinctes avec listes dynamiques

**Section A : Fertilisants azotés chimiques**
- **Titre** : "Fertilisants azotés chimiques"
- **Bouton** : "➕ Ajouter un fertilisant azoté chimique"
- **Pour chaque fertilisant ajouté** :
  - **Type de fertilisant** (Select) :
    - `ammonium_nitrate` → "Nitrate d'ammonium"
    - `ammonium_nitrate_variant` → "Nitrate d'ammonium (variante)"
    - `ammonium_sulfate` → "Sulfate d'ammonium"
    - `anhydrous_ammonia` → "Ammoniac anhydre"
    - `calcium_ammonium_nitrate` → "Nitrate de calcium et d'ammonium"
    - `calcium_nitrate` → "Nitrate de calcium"
    - `urea` → "Urée"
    - `urea_ammonium_nitrate` → "Urée-nitrate d'ammonium"
  - **Quantité** (Number input)
    - Label : "Quantité appliquée (kg N/ha)"
  - **Bouton** : "🗑️ Supprimer" (pour retirer ce fertilisant de la liste)

**Section B : Fertilisants azotés organiques**
- **Titre** : "Fertilisants azotés organiques"
- **Bouton** : "➕ Ajouter un fertilisant azoté organique"
- **Pour chaque fertilisant ajouté** :
  - **Type** (Select) :
    - `digestate_or_composting` → "Digestat ou compostage"
  - **Quantité** (Number input, kg N/ha)
  - **Bouton** : "🗑️ Supprimer"

**Section C : Autres fertilisants**
- **Titre** : "Autres fertilisants (P, K, NPK, etc.)"
- **Bouton** : "➕ Ajouter un autre fertilisant"
- **Pour chaque fertilisant ajouté** :
  - **Type** (Select) :
    - `triple_superphosphate` → "Triple superphosphate" (kg P₂O₅/ha)
    - `rock_phosphate` → "Phosphate naturel" (kg P₂O₅/ha)
    - `mono_ammonium_phosphate` → "Phosphate mono-ammonium" (kg P₂O₅/ha)
    - `di_ammonium_phosphate` → "Phosphate di-ammonium" (kg P₂O₅/ha)
    - `muriate_of_potash` → "Chlorure de potassium" (kg K₂O/ha)
    - `npk_15_15_15` → "NPK 15-15-15" (kg NPK/ha)
    - `mgo` → "Oxyde de magnésium" (kg MGO/ha)
    - `sodium_fertiliser` → "Fertilisant sodique" (kg/ha)
  - **Quantité** (Number input, unité selon type)
  - **Bouton** : "🗑️ Supprimer"

**Suggestion UX** : Utiliser des **mini-cards** pour chaque fertilisant ajouté, avec un style visuel distinct pour chaque section (couleurs de bordure différentes).

##### 3.5.4. Produits phytosanitaires (optionnel)

**Titre** : "Produits phytosanitaires"

**Bouton** : "➕ Ajouter un produit phytosanitaire"

**Pour chaque produit ajouté** :
- **Quantité appliquée** (Number input)
  - Label : "Quantité appliquée (kg/ha)"
- **Facteur d'émission** (Number input)
  - Label : "Valeur du facteur d'émission"
- **Unité du facteur** (Text input)
  - Label : "Unité"
  - Placeholder : "Ex: gCO2eq/kg, kgCO2eq/kg"
- **Bouton** : "🗑️ Supprimer"

##### 3.5.5. Consommations énergétiques ITK (optionnel)

**Titre** : "Consommations énergétiques (ITK)"

**Présentation** : 2 champs côte à côte

- **Consommation diesel** (Number input)
  - Label : "Diesel agricole (l/ha)"
- **Consommation électricité** (Number input)
  - Label : "Électricité agricole (kWh/ha)"

##### 3.5.6. Stockage carbone sols (optionnel)

**Titre** : "Stockage de carbone dans les sols (Esca)"

- **Variation stock carbone** (Number input)
  - Label : "Variation de stock de C dans le sol (kgCO₂eq/tFM)"
  - Placeholder : "Valeur négative = stockage"
  - Aide : "Valeur négative = crédit carbone (stockage)"

##### 3.5.7. Changement d'affectation des sols (optionnel)

**Titre** : "Changement d'affectation des sols (El)"

- **Surface prairies retournées** (Number input)
  - Label : "Surface de prairies permanentes retournées (ha)"
  - Validation : ≥ 0
  - Aide : "Surface convertie depuis des prairies permanentes"

---

## SECTION 4 : VALIDATION ET ENVOI

### Présentation

**Bouton principal** : "🚀 Calculer les émissions GES" (bouton primaire, grande taille, bien visible)

**État de chargement** : Afficher un spinner et désactiver le bouton pendant l'appel API

**Gestion des erreurs** : Afficher les erreurs de validation de manière claire :
- Liste d'erreurs en haut du formulaire
- Messages d'erreur sous chaque champ concerné (rouge)
- Indiquer les champs manquants ou invalides

**Succès** : Rediriger vers une page de résultats ou afficher les résultats dans une modale/section dédiée

---

## RÈGLES D'AFFICHAGE CONDITIONNEL

### Récapitulatif des dépendances

| Condition | Action |
|-----------|--------|
| `biogas_leaks_method = "measured"` | Afficher `biogas_leaks_percent` |
| `biogas_leaks_method = "default"` | Afficher `biogas_leaks_scenario_code` |
| `digestate_quantity_method = "provided"` | Afficher `raw_digestate_production_tons` |
| `digestate_separated = true` | Afficher section "Stockage solide" |
| `ch4_emission_method = "measured"` | Afficher `liquid_remaining_methane_potential_nm3_per_ton` |
| `ch4_emission_method = "measured"` ET `digestate_separated = true` | Afficher `solid_remaining_methane_potential_nm3_per_ton` |
| `off_gas_abatement = false` ET `co2_capture_enabled = false` | Afficher section "CH4 slip" |
| `ch4_slip_method = "measured"` | Afficher `ch4_slip_measured_percent` |
| `co2_capture_enabled = true` | Afficher section complète "Données de capture CO2" |
| `is_crop = true` | Afficher section complète "Attributs de culture" |
| `is_crop = false` | Masquer "Attributs de culture", afficher "Émissions amont" |
| `unit = "seeds_per_1000_per_ha"` | Afficher `thousand_grain_weight_g` |
| `volume_method = "measured"` | Afficher `volume_captured_tonnes_per_year` |
| `volume_method = "calculated"` | Afficher `capture_rate_percent` |

**Recommandation UX** : Utiliser des **transitions fluides** (fade in/out) lors de l'affichage/masquage des champs conditionnels pour une meilleure expérience utilisateur.

---

## COMPOSANTS UI RECOMMANDÉS

### Éléments de base

1. **Inputs numériques** : Avec validation en temps réel, formatage automatique (séparateurs de milliers), suffixes d'unités visuels
2. **Selects** : Avec recherche/filtre si beaucoup d'options, libellés français clairs
3. **Toggle switches** : Style moderne (iOS/Material Design)
4. **Radio buttons** : Groupés visuellement, avec labels clairs
5. **Checkboxes** : Pour les options binaires simples
6. **Boutons d'action** : Styles distincts (primaire, secondaire, danger pour supprimer)

### Composants complexes

1. **Sections repliables** : Accordéon pour navigation entre sections
2. **Cards** : Pour chaque intrant, avec bordure et ombre
3. **Listes dynamiques** : Pour intrants, fertilisants, produits phytosanitaires
4. **Grilles responsives** : 2 colonnes desktop, 1 colonne mobile
5. **Tooltips/Info-bulles** : Pour expliquer les champs complexes
6. **Indicateurs de progression** : Barre de progression pour indiquer l'avancement du formulaire

### Feedback utilisateur

1. **Validation en temps réel** : Après blur (quand l'utilisateur quitte le champ)
2. **Messages d'erreur** : Sous chaque champ, en rouge, avec icône d'erreur
3. **Messages d'aide** : Textes d'aide sous les champs complexes
4. **Indicateurs visuels** : Champs obligatoires marqués avec un astérisque (*)
5. **Confirmation avant suppression** : Modal de confirmation avant de supprimer un intrant

---

## RESPONSIVE DESIGN

### Breakpoints suggérés

- **Mobile** : < 768px
  - Sections empilées verticalement
  - Champs en pleine largeur
  - Boutons en pleine largeur
  - Navigation simplifiée

- **Tablette** : 768px - 1024px
  - Grilles 2 colonnes pour certains groupes
  - Sections toujours empilées

- **Desktop** : > 1024px
  - Grilles 2-3 colonnes selon le contexte
  - Sidebar possible pour navigation rapide entre sections
  - Espacement généreux

---

## ACCESSIBILITÉ

1. **Labels** : Tous les champs doivent avoir des labels associés
2. **ARIA** : Utiliser les attributs ARIA appropriés pour les champs conditionnels
3. **Navigation clavier** : Tous les éléments doivent être accessibles au clavier
4. **Contraste** : Respecter les ratios de contraste WCAG
5. **Focus visible** : Indicateur de focus clair sur tous les éléments interactifs

---

## EXEMPLES VISUELS DE STRUCTURE

### Layout général suggéré

```
┌─────────────────────────────────────────┐
│  📋 MÉTHODOLOGIE                        │
│  [Section repliable]                    │
│  ┌───────────────────────────────────┐ │
│  │ Méthode GWP: [Select]             │ │
│  │ Version facteurs: [Select]         │ │
│  │ Cadre réglementaire: [Select]      │ │
│  │ Code pays: [Select]                 │ │
│  └───────────────────────────────────┘ │
├─────────────────────────────────────────┤
│  🏭 DONNÉES DU SITE                     │
│  [Section repliable]                    │
│  ┌───────────────────────────────────┐ │
│  │ 📊 Période et production          │ │
│  │ ⚡ Consommations d'énergie        │ │
│  │ 🔥 Autoconsommation biogaz        │ │
│  │ 💨 Traitement biogaz              │ │
│  │ 🗄️ Stockage digestat              │ │
│  │ 🔧 Épuration biogaz                │ │
│  │ 💨 Capture CO2                    │ │
│  └───────────────────────────────────┘ │
├─────────────────────────────────────────┤
│  🌾 INTRANTS                            │
│  [Section repliable]                    │
│  ┌───────────────────────────────────┐ │
│  │ [Card Intrant 1]                  │ │
│  │ [Card Intrant 2]                  │ │
│  │ [+ Ajouter un intrant]            │ │
│  └───────────────────────────────────┘ │
├─────────────────────────────────────────┤
│  ✅ VALIDATION                          │
│  [🚀 Calculer les émissions GES]       │
└─────────────────────────────────────────┘
```

---

## NOTES FINALES

1. **Performance** : Optimiser le re-rendering des listes dynamiques (utiliser des keys uniques, memoization)
2. **État du formulaire** : Gérer l'état localement (React state, Vue data, etc.) avant l'envoi
3. **Sauvegarde brouillon** : Optionnel mais recommandé : permettre de sauvegarder un brouillon localement (localStorage)
4. **Prévisualisation** : Optionnel : bouton "Prévisualiser le JSON" pour debug
5. **Exemples** : Fournir des boutons "Charger un exemple" pour aider l'utilisateur à comprendre la structure

**Bon courage pour la maquette ! 🎨**
