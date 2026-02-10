# 🎯 TLDR - Qu'est-ce que ce Projet ?

## 📊 En Une Phrase

**API FastAPI qui calcule l'empreinte carbone (GES) du biométhane** à partir d'un formulaire complet (données du site + matières premières).

---

## 🔍 Qu'est-ce que ça Fait ?

### Entrée
Un formulaire JSON avec :
- **Données du site** : production de biométhane, consommation électrique, pays, etc.
- **Données des matières premières** : type, quantité, distance de transport, propriétés, etc.

### Traitement
1. ✅ **Valide** que le formulaire est complet
2. ✅ **Récupère** les facteurs d'émission versionnés depuis la base de données
3. ✅ **Calcule** les émissions GES en 3 phases :
   - **Eec** : Émissions de cultivation (culture des matières premières)
   - **Etd** : Émissions de transport (transport des matières premières)
   - **Ep** : Émissions de processing (traitement sur le site)
4. ✅ **Additionne** : `E = Eec + Etd + Ep`

### Sortie
Un résultat JSON avec :
- **Résultat final** : `result_gco2eq_per_mj` (grammes CO₂ équivalent par MJ)
- **Détails par phase** : valeurs de Eec, Etd, Ep
- **Traçabilité** : versions des facteurs d'émission utilisés

---

## 🎯 Objectif Métier

Calculer l'**empreinte carbone du biométhane** selon la méthode **RED-CI** (Renewable Energy Directive - Carbon Intensity).

**Pourquoi ?**
- Conformité réglementaire (directive européenne RED)
- Certification du biométhane
- Comparaison de différents sites/procédés
- Optimisation des processus pour réduire l'empreinte carbone

---

## 🏗️ Architecture

```
API Applicative (enrichit le formulaire)
         ↓
POST /api/calculate (formulaire COMPLET)
         ↓
Validation (vérifie exhaustivité)
         ↓
Récupération facteurs d'émission (versionnés depuis DB)
         ↓
Calcul GES (Eec + Etd + Ep)
         ↓
Retour résultat (gCO₂eq/MJ)
```

---

## ⚠️ Principe Fondamental

**Cette API est un cœur de calcul pur** :
- ✅ Accepte **uniquement** des formulaires **complets**
- ❌ Ne gère **PAS** l'enrichissement (valeurs par défaut)
- ✅ L'enrichissement est géré par les **API applicatives** en amont

**Séparation des responsabilités** :
- API applicative = Gestion formulaires, enrichissement, contexte utilisateur
- Cette API = Calcul GES pur avec formulaire complet

---

## 💾 Composants Principaux

### 1. Base de Données
- **Facteurs d'émission versionnés** (cultivation, transport, énergie, site)
- **Tables de référence** (pays, catégories de matières premières)
- **Historique des calculs** (optionnel, pour rejouabilité)

### 2. Moteur de Calcul
- Migration des formules Excel vers Python
- Calcul par phases (Eec, Etd, Ep)
- Conversion en gCO₂eq/MJ

### 3. API REST
- Endpoint principal : `POST /api/calculate`
- Validation stricte des données
- Documentation automatique (Swagger)

---

## 📈 Exemple Concret

### Scénario
Un site de méthanisation en France produit du biométhane à partir de pulpes de betterave.

### Données d'Entrée
- Site : 3,6 millions de m³ de biométhane injecté/an
- Matière première : 7 192 tonnes de pulpes/an, transportées sur 82 km
- Consommation électrique : 2,5 GWh/an

### Calcul
L'API calcule :
- Eec (cultivation) : 10,5 gCO₂eq/MJ
- Etd (transport) : 5,2 gCO₂eq/MJ
- Ep (processing) : 7,75 gCO₂eq/MJ

### Résultat
**Total : 23,45 gCO₂eq/MJ**

---

## 🔄 Migration depuis Excel

**Avant** : Calcul dans un fichier Excel complexe avec 500+ formules

**Après** : API FastAPI avec :
- ✅ Base de données versionnée
- ✅ Calculs automatisés
- ✅ API REST réutilisable
- ✅ Traçabilité complète
- ✅ Intégration facile dans d'autres systèmes

---

## 🎯 Cas d'Usage

1. **Certification** : Calculer l'empreinte carbone pour certification RED
2. **Comparaison** : Comparer différents sites/procédés
3. **Optimisation** : Identifier les sources d'émissions pour optimiser
4. **Reporting** : Générer des rapports d'empreinte carbone
5. **Intégration** : Utiliser dans d'autres applications/systèmes

---

## ✅ En Résumé

**Ce projet** :
- 📊 Calcule l'empreinte carbone du biométhane
- 🔢 Utilise des facteurs d'émission versionnés
- 🧮 Effectue des calculs complexes (3 phases)
- 📤 Retourne un résultat en gCO₂eq/MJ
- 🔒 Valide strictement les données d'entrée
- 📝 Trace tous les calculs (rejouabilité)

**Ce projet n'est PAS** :
- ❌ Une interface utilisateur
- ❌ Un système de gestion de formulaires
- ❌ Un outil d'enrichissement de données
- ❌ Un système de reporting visuel

**C'est** : Un **cœur de calcul pur** réutilisable par d'autres applications.

---

## 🚀 Technologie

- **Framework** : FastAPI (Python)
- **Base de données** : SQLite (dev) / PostgreSQL (prod)
- **ORM** : SQLAlchemy
- **Migrations** : Alembic
- **Validation** : Pydantic

---

## 📝 Analogie Simple

Imaginez une **calculatrice scientifique spécialisée** :
- Vous entrez tous les paramètres (formulaire complet)
- La calculatrice utilise des constantes versionnées (facteurs d'émission)
- Elle applique des formules complexes (calculs GES)
- Elle retourne le résultat (gCO₂eq/MJ)

**Cette API = La calculatrice**
**Les API applicatives = L'interface qui prépare les données à calculer**

