# Journal de bord

_Mis à jour par le chef de projet au début de chaque semaine école et après chaque point à distance. 15 lignes maximum._

- **Semaine / jalon** : S52 · J4 Livraison · soutenance le 04/01/2027 · tag attendu : `v1.0`
- **Tags** : `v0.1` et `v0.2` posés le 16/11 en retard (D-14) ; `v0.3` posé le 05/12 sur `48390a7`, sans le tableau de bord bêta (D-25)
- **Prochaine échéance** : `v1.0` : tableau de bord, README final, recommandations, soutenance (L4) et post-mortem (L5)
- **Périmètre retenu** : Île-de-France, 2021-2023, gazole (D-06, D-07)
- **Questions analytiques** : v1 validée par le commanditaire le 28/10 (Q-05) ; H-1 à H-4 testées dans `03_analyse` (#44)

**Rôles cette semaine**

| Membre             | GitHub          | Rôle (S52)                              | Issues              |
| ------------------ | --------------- | --------------------------------------- | ------------------- |
| Thikana Mageswaran | @Thikana17      | Cheffe de projet par intérim (D-31)     |  #57, #59 à #61
| Samuel Sanvee      | @Samolo007      | Responsable données et tableau de bord  | #67, #59 à #61      |
| Hafsa Aboulfaid    | @aboulfaidhafsa | Responsable dépôt                       | #47, #59 à #61      |
| Noé Chauvin        | @NoeChv-n       | A quitté l'équipe le 20/12              |                     |

**Fait** : jointure (#35) ; H-1 à H-3 testées (#41, #42, #43) ; `03_analyse` exécutable de bout en bout (#44) ; `v0.3` posé (#46) ; tableau de bord bêta fusionné le 06/12 (#45, PR #63 et #66)
**En cours** : recommandations (#57) ; soutenance (#59)
**Bloquants** : tableau de bord absent de `v0.3` (fusionné après le tag, D-25) ; votes restants sur D-25 à D-31 (#47)

---

## Entrées

_Les plus récentes en haut. Format produit par le LLM avec le mot « clôture ». On garde les ~15 dernières ; les plus anciennes sont déplacées dans `journal-archive.md` à chaque jalon._

> **À quoi sert ce fichier** : c'est la mémoire commune de l'équipe et de nos LLM. Chacun le lit en début de session et y ajoute une entrée en fin de session.
> **Ce qu'il ne remplace pas** : les décisions vont dans `decisions.md`, les anomalies dans `anomalies.md`, les questions au commanditaire dans `questions.md`. Ici on **renvoie** vers ces fichiers, on ne recopie pas.
> **Règles** : l'entrée de journal est commitée dans la même PR que le travail qu'elle décrit. En cas de conflit sur ce fichier, on garde les deux blocs.

### 2026-12-27 · Hafsa · Responsable dépôt · Issue #47
- **Fait** : décisions D-05, D-08 à D-11 et D-19 à D-24 passées à « Validée » dans `docs/decisions.md` (19 communes reportées dans D-08) ; ligne H-3 réparée dans `docs/questions.md` ; ANO-06 précisée dans `docs/anomalies.md` et `app/dashboard.py` (TB-05) ; `main` (PR #70, #71 et #72, dont D-27 à D-31) fusionnée dans la branche.
- **Décisions** : D-05, D-08 à D-11 et D-19 à D-24 validées → reportées dans `docs/decisions.md` (D-25 et D-26 laissées en « Proposée » en attendant le vote).
- **Anomalies** : ANO-06 complétée (échelle 2021 non confirmée par le producteur).
- **Bloquant / question** : vote de l'équipe attendu sur #47 pour D-25 à D-31 (et confirmation de Thikana sur la liste initiale).
- **Prochaine étape** : faire approuver la PR #73 (`Refs #47`), puis tester sur un clone vide et poser `v1.0` sur le `main` final.

### 2026-12-26 · Thikana · Cheffe de projet par intérim · Mise à jour des rôles
- **Fait** : tableaux des rôles mis à jour (README et journal) ; issues de Noé réattribuées ; date de soutenance corrigée.
- **Décisions** : D-31 (mise à jour des rôles), proposée → dans `docs/decisions.md`
- **Anomalies** : aucune
- **Bloquant / question** : réponse du commanditaire à Q-07 attendue avant de fusionner la PR #70
- **Prochaine étape** : faire relire cette PR par Samuel

### 2026-12-25 · Samuel · Tableau de bord et démonstration · Issue #67
- **Fait** : 4 chiffres clés en tête de page (TB-01) ; « À retenir » en bas ; axe « Surcoût autoroute (cts/L) » ; textes raccourcis, nuances dans « Détails » ; formulation de H-3 corrigée (« sens attendu » : le prix baisse quand la remise augmente).
- **Décisions** : D-30 (retour des chiffres clés, remplace D-28), proposée → déjà dans decisions.md
- **Anomalies** : aucune
- **Bloquant / question** : réponse à Q-07 attendue avant de fusionner la PR #70 ; nouveau relecteur à trouver (départ de Noé) ; TB-06 à mesurer sur l'ordinateur du jour J (8 s chez Samuel, 30 à 45 s chez Thikana le 06/12)
- **Prochaine étape** : pousser la branche et demander la relecture de Hafsa ou Thikana

### 2026-12-14 · Samuel · Responsable données · Issue #67
- **Fait** : relecture de Noé sur la PR #70 traitée : années d'un seul mois ignorées dans « Quand » (bug du filtre 2022) ; titres et légendes alignés sur 03_analyse ; « À retenir » réécrit comme réponse au commanditaire ; cartes en hexagones remplacées par une carte des prix médians par département (dégradé viridis, code et prix dans chaque contour) et une carte des 5 communes les moins chères (marqueurs a à e), sur un fichier de contours IGN ; ligne Choc de « À retenir » alignée sur 03_analyse ; départ de la courbe à 1,31 €/L (première semaine entière) comme dans le notebook.
- **Décisions** : D-29 (cartes sur contours : prix par département + 5 communes les moins chères, suppression du tableau des hypothèses) → reportée dans decisions.md
- **Anomalies** : aucune
- **Bloquant / question** : accord du commanditaire sur les contours à obtenir (Q-07, à envoyer par Noé), PR #70 non fusionnée avant ; licence du dépôt `france-geojson` à vérifier ; TB-01 confirmé par Noé (page sans bandeau, D-28) ; reformulation de H-3 (EF-05) à confirmer ; temps de chargement (TB-06) mesuré à environ 8 s (< 10 s)
- **Prochaine étape** : faire envoyer Q-07 par Noé et vérifier la licence ; ne pas fusionner la PR #70 avant la réponse

### 2026-12-13 · Samuel · Responsable données · Issue #67
- **Fait** : tableau de bord relu avec Noé (PR #70) : thème clair, page ordonnée Quand, Où, Autoroute, Choc ; « Quand » aligné sur 03_analyse ; section Où : deux cartes en hexagones (prix médian par zone, 5 classes) avec les 5 communes les plus chères et les 5 moins chères numérotées, sans nouvelle source ; frise des chocs 2022 ; verdicts H-1 à H-4 dans les légendes (tableau des hypothèses supprimé). ruff OK, pytest 7 réussis.
- **Décisions** : D-27 et D-28 déjà dans decisions.md ; suppression du tableau des hypothèses et carte en hexagones à la place des nuages de points → à reporter dans decisions.md
- **Anomalies** : aucune
- **Bloquant / question** : à confirmer par Noé : carte en hexagones à la place du nuage de points demandé, chiffres clés en tête de page (TB-01), reformulation de H-3 (EF-05) ; temps de chargement (TB-06) à remesurer
- **Prochaine étape** : mesurer le temps de chargement puis traiter la relecture de Noé sur la PR #70

### 2026-12-10 · Hafsa · Responsable dépôt · Issue #68
- **Fait** : sources et libellés de `evenements_chocs_2022()` alignés sur les communiqués officiels TotalEnergies (résultats T3 2022 pour le 15/11, le 16/11 et le 31/12), tableau « Autres événements 2022 » réparé (`docs/questions.md`), reformatage retiré de `decisions.md` et `journal.md`, `ruff` et `pytest` vérifiés.
- **Décisions** : D-26 (borne indicative du 2022-10-20 pour la fin des grèves des raffineries, proposée) → déjà dans `docs/decisions.md`, à valider en équipe.
- **Anomalies** : aucune.
- **Bloquant / question** : aucun.
- **Prochaine étape** : pousser les commits sur `fix/68-sources-chocs-2022` et redemander la relecture de la PR #69 à Samuel.

### 2026-12-06 · Thikana · Responsable données · Issue #58
- **Fait** : test sur clone vide (installation, download.py, 4 notebooks, dashboard) ; README complété (activation du .venv par terminal, note sur 01_exploration_stations) ; fusion de la branche avec les commits de Noé.
- **Décisions** : aucune
- **Anomalies** : aucune dans les données ; écarts : 01_exploration_stations lit un XML 2021 extrait à la main ; dashboard ≈ 30 à 45 s sur Lenovo 16 Go (TB-06 non atteint), signalé à Noé (issue #45)
- **Bloquant / question** : optimisation du dashboard et correction 01_exploration_stations ?
- **Prochaine étape** : terminer la fusion, pousser, ouvrir la PR avec Closes #58

### 2026-12-06 · Thikana · Responsable données · Issue #58
- **Fait** : sections Données (date producteur), Installation, Reproduire l'analyse et Équipe rédigées dans le README
- **Décisions** : aucune
- **Anomalies** : aucune
- **Bloquant / question** : rôles S49 à confirmer ; test sur clone vide à faire après la fusion de #45
- **Prochaine étape** : pousser la branche docs/58-readme-reproductibilite et ouvrir la PR avec Closes #58
### 2026-12-06 · Noé · Chef de projet · Issue #46
- **Fait** : tag `v0.3` posé et poussé sur `48390a7` (merge de la PR #55) ; `test.ipynb` supprimé (hors D-12, accord de Samuel) ; niveau de titre d'ANO-17 corrigé ; état actuel du journal passé en S50 / J4
- **Décisions** : D-25 (pose tardive de `v0.3`, proposée) → déjà dans decisions.md, à valider en équipe
- **Anomalies** : ANO-17 modifiée (niveau de titre uniquement)
- **Bloquant / question** : J3 partiellement tenu : le tableau de bord bêta (#45) n'est pas dans `v0.3`
- **Prochaine étape** : faire approuver la PR #62 par Samuel, puis faire valider D-19 à D-25 en équipe (#47)

### 2026-12-06 · Samuel · Responsable dépôt · Issue #45
- **Fait** : corrections de la revue du 05/12 : retrait de 3 notebooks ajoutés par erreur (git revert), seuil de 5 stations d'autoroute pour le surcoût (D-19), libellé de l'écart de la commune
- **Décisions** : seuil D-19 appliqué à la sélection entière et non par département → à reporter dans decisions.md si l'équipe valide
- **Anomalies** : aucune
- **Bloquant / question** : date de mise à jour du producteur (18/04/2024) à confirmer avec Noé
- **Prochaine étape** : nouvelle relecture de la PR, puis fusion

### 2026-12-02 · Noé · Chef de projet · Issue #44
- **Fait** : deuxième relecture de la PR #55 appliquée dans `03_analyse` : justification de la médiane corrigée (EF-03 : poids égal des stations rattaché à la grille, moyenne utilisée à deux endroits) ; nuances ajoutées sur QA-2 (synthèse), QA-3.2 (baisse dès le T1 2022), H-2 (écart du 92) et H-3 (variation du 16/11 comparée aux variations ordinaires sur deux semaines) ; seuil de 26 semaines renvoyé à D-24 ; ruff vérifié sans erreur (pas d'E402)
- **Décisions** : D-24 (test de sensibilité de la dispersion, 26 semaines, proposée) → déjà dans decisions.md, à valider en équipe
- **Anomalies** : aucune nouvelle
- **Bloquant / question** : verdict de H-3 toujours à revoir par Samuel ; D-20, D-23 et D-24 à valider en équipe (#47)
- **Prochaine étape** : mettre à jour la description de la PR #55 et redemander la relecture

### 2026-12-01 · Noé · Chef de projet · Issue #44
- **Fait** : retours de relecture de la PR #55 appliqués dans `03_analyse` : effectifs par année et par département recalculés depuis les relevés (QA-1.1, QA-1.3, figure H-2) ; 5 + 5 communes et nombre de communes exclues (D-08) ; P10/P90 comparés à la médiane et contrôle d'artefact sur la dispersion du 75 en 2022 (QA-1.3) ; stations d'autoroute par trimestre (QA-3.2) ; formulations de QA-2.1, QA-2.2, QA-4.1 à QA-4.3 et titres de H-3 et H-4 corrigés ; justification de la médiane (EF-03) et synthèse statistique rédigée (L2) ; date de mise à jour des données sous les 4 figures ; imports regroupés, tables non modifiées en place, boucle de recherche de la racine bornée (aussi dans `02_jointure`)
- **Décisions** : aucune
- **Anomalies** : ANO-17 complétée (bilan des stations dans les deux sens : 840 + 41 − 2 = 879 ; effet sur la dispersion du 75 en 2022)
- **Bloquant / question** : verdict de H-3 à revoir par Samuel au regard du critère écrit dans `questions.md` ; date de mise à jour du producteur (18/04/2024, en-tête HTTP des fichiers annuels) à reporter dans le README
- **Prochaine étape** : mettre à jour la description de la PR #55 et redemander la relecture

### 2026-11-30 · Noé · Chef de projet · Issue #44
- **Fait** : notebook `03_analyse` créé avec la synthèse EF-02/EF-04, les 12 réponses rédigées de QA-1 à QA-4 et un graphique par hypothèse (H-1 à H-4) dans `figures/` ; H-1, H-2 et H-3 reproduites à l'identique ; QA-2.3 jugée non concluante (écarts entre jours de ±0,3 ct/L) et reportée dans `questions.md`
- **Décisions** : D-23 (figures versionnées dans `figures/`, proposée) → déjà dans decisions.md, à valider en équipe avec D-20
- **Anomalies** : ANO-17 créée puis complétée (semaines à cheval sur deux années : effectifs par année, T4 2023, minimum de 2022) ; écart de traçabilité de H-4 signalé dans `questions.md`
- **Bloquant / question** : correction d'ANO-17 et harmonisation des effectifs 2022 (`nunique` / `count`) demandées à Thikana et Hafsa en commentaire sur #44
- **Prochaine étape** : pousser `feat/44-notebook-analyse` et ouvrir la PR `Closes #44` avec un relecteur nommé

### 2026-11-21 · Samuel · Responsable dépôt · Issue #43
- **Fait** : trois fonctions dans `src/indicators.py` (`evenements_remise_2022`, `variation_autour_evenements`, `variations_hebdo_extremes`) ; tableau des événements sourcés de la remise 2022 et statut de H-3 (Nuancée) dans `questions.md` ; fiches ANO-08 et ANO-09
- **Décisions** : D-21 (seuil « peu de stations ») et D-22 (règle de coïncidence) → déjà dans decisions.md
- **Anomalies** : ANO-08 (rupture de série due à la remise 2022) et ANO-09 (semaines de bord à effectif réduit) créées
- **Bloquant / question** : PR en attente de relecture et d'approbation (D-03)
- **Prochaine étape** : faire relire la PR par le responsable dépôt, puis fusionner une fois approuvée et la CI verte

### 2026-11-19 · Thikana · Responsable données · Issue #41
- **Fait** : `ecart_autoroute_hebdo()`, `ecart_autoroute_par_periode()` et `ecart_autoroute_par_departement()` écrites dans `src/indicators.py` (avec `exclure_stations_n()`) ; H-1 confirmée : écart A moins R positif sur 153 semaines sur 157 (97,5 %), médiane +8,8 cts/L ; statut de H-1 mis à jour dans `questions.md`
- **Décisions** : D-19 seuil de 5 stations A par département pour interpréter l'écart → déjà dans decisions.md, à valider en équipe
- **Anomalies** : ANO-15 créée (station 95320005 : implantation N, puis A, puis R selon l'année ; complète ANO-14)
- **Bloquant / question** : écart plus faible aux T3 et T4 2022, à relier aux remises dans H-3 (dates à sourcer) ; coquille « dansles » dans l'énoncé de H-1, à voir avec Noé ; D-09, D-13, D-18 et D-19 à valider (#47)
- **Prochaine étape** : ouvrir la PR `Closes #41`, relue par le responsable dépôt

### 2026-11-19 · Noé · Chef de projet · Issue #47
- **Fait** : tableau des rôles S47 mis à jour (#41 à #47) ; D-03, D-12 (`03_analyse` attribué à Noé) et D-18 passées « Validée » ; ANO-06 : « Cause probable » sourcée (ancienne FAQ ×1 000, rupture 2022 constatée par un dépôt tiers, ordre de grandeur SDES) ; ruff OK sur `main`
- **Décisions** : D-03, D-12, D-18 validées en équipe le 19/11 → déjà reportées dans decisions.md
- **Anomalies** : ANO-06 complétée (fiche de Samuel, à valider par lui en relecture)
- **Bloquant / question** : D-13 à D-17 restent à valider en équipe ; aucune doc officielle actuelle ne confirme l'échelle 2021
- **Prochaine étape** : ouvrir la PR `Refs #47` relue par Samuel, puis faire voter D-13 à D-17 en commentaire sur #47

### 2026-11-17 · Noé · Chef de projet · Issue #35
- **Fait** : `joindre_historique_stations()` écrite dans `src/cleaning.py` (jointure gauche, `validate="many_to_one"`, contrôle du nombre de relevés : 587 082 → 587 082) ; notebook `02_jointure` avec contrôles EF-06 et enregistrement de `historique_joint_idf.parquet`
- **Décisions** : D-18 département du flux retenu, code postal pour les stations absentes du flux (proposée) → déjà dans decisions.md, à valider en équipe
- **Anomalies** : ANO-12 complétée (4 stations, 802 relevés) ; ANO-13 recomptée (121 / 908 stations, 7,8 % des relevés), écart avec les 52 % expliqué
- **Bloquant / question** : aucun ; H-2 et `03_analyse` peuvent maintenant lire la table jointe
- **Prochaine étape** : ouvrir la PR `Closes #35` relue par Thikana, puis créer les issues H-1, H-2, H-3 et tableau de bord bêta

### 2026-11-17 · Samuel · Responsable dépôt · Issue #26
- **Fait** : fonction de nettoyage de l'historique 2021-2023 écrite dans src/cleaning.py, notebook 02_nettoyage_historique et Parquet de 587 082 lignes produits
- **Décisions** : D-16 (doublons, dernière ligne gardée) et D-17 (prix aberrants année par année) → déjà dans decisions.md
- **Anomalies** : ANO-02 à ANO-07 créées ou complétées, ANO-14 corrigée (1 station, 47 relevés en 2021)
- **Bloquant / question** : questions pour Hafsa à poster dans la PR ; échelle 2021 (ANO-06) non confirmée par la documentation du producteur ; D-16 et D-17 à valider
- **Prochaine étape** : ouvrir la PR avec Closes #26 et la faire relire par Thikana

### 2026-11-16 · Noé · Chef de projet · Issue #36
- **Fait** : tags `v0.1` (PR #18) et `v0.2` (PR #33) posés en retard ; « État actuel » du journal passé en S47 / J3 ; issue #35 (jointure EF-06) créée avec Thikana
- **Décisions** : D-14 pose tardive des tags (proposée) → déjà dans decisions.md, à valider en équipe
- **Anomalies** : aucune
- **Bloquant / question** : rôles S47 de Thikana, Samuel et Hafsa à confirmer ; #26 conditionne la jointure #35
- **Prochaine étape** : écrire `joindre_historique_stations()` dans `src/cleaning.py` (#35)

### 2026-11-16 · Noé · Chef de projet · Issue #27
- **Fait** : `nettoyer_stations()` écrite dans `src/cleaning.py` (colonnes D-11, coordonnées converties en degrés, contrôles doublons / pop / code postal) ; notebook `02_nettoyage_stations` avec bilan 833 → 833 lignes et Parquet `stations_idf` ; fiches ANO-10 à ANO-14, récapitulatif et contrôles 1 à 3 complétés
- **Décisions** : aucune (contrat D-11 appliqué tel quel)
- **Anomalies** : ANO-10, 11, 12 traitées ; ANO-13 et 14 renvoyées à la jointure et à `nettoyer_historique()` (#14)
- **Bloquant / question** : vérifier que `charger_historique()` présente dans la branche vient de `main` ; ruff signale I001, SIM117 et E501 hors de ma fonction (à transmettre à Hafsa et Thikana) ; station 94160001 hors du regroupement Paris de D-08
- **Prochaine étape** : ouvrir la PR `Closes #27` et créer l'issue de jointure citant ANO-12 et ANO-13

### 2026-11-16 · Noé · Chef de projet · Suivi PR #31

- **Fait** : tableau récapitulatif de anomalies.md aligné sur les fiches ANO-02/03 ; ampleur d'ANO-03 corrigée (631 = 3 + 628) ; entrée de journal du 16/11 replacée en haut ; README pointé vers 01_exploration_historique.ipynb ; cleaning.py formaté avec ruff
- **Décisions** : aucune nouvelle
- **Anomalies** : à créer dans #14 : prix 2021 en millièmes d'euro (1790 au lieu de 1.79)
- **Bloquant / question** : numérotation ANO-02 à 09 à trancher entre Hafsa et Samuel
- **Prochaine étape** : PR relue par Hafsa

### 2026-11-16 · Hafsa · Responsable données · Issue #21

- **Fait** : résolution des conflits Git sur `indicators.py`, nettoyage du code (`cleaning.py`) et du notebook, et correction de la documentation des anomalies suite à la review.
- **Décisions** : définition de seuils métier pour le nettoyage des prix (ANO-02 : < 1 € remplacés par NaN ; ANO-03 : > 3 € remplacés par NaN, maintien des pics réels à 2,19-2,62 €).
- **Anomalies** : mise à jour des fiches ANO-02 et ANO-03 avec les nouvelles règles métier.
- **Bloquant / question** : aucun
- **Prochaine étape** : pousser les corrections sur GitHub pour le merge final.

### 2026-11-15 · Noé · Chef de projet · Issue #25
- **Fait** : hypothèses H-1 à H-3 complétées dans questions.md (indicateur, méthode de comparaison descriptive, statut « Formulée ») ; énoncés inchangés depuis le 28/10, donc antérieurs aux premiers calculs de Samuel (#11)
- **Décisions** : aucune nouvelle ; pas de seuil chiffré ajouté à H-2, pour ne pas le fixer après avoir vu les médianes par département
- **Anomalies** : aucune
- **Bloquant / question** : dates et montants officiels de la remise 2022 à sourcer avant de tester H-3 (QA-4.3)
- **Prochaine étape** : faire valider H-1 à H-3 par l'équipe en commentaire de #25, puis démarrer #27 (nettoyage du flux des stations)

### 2026-11-10 · Samuel · Responsable restitution · Issue #11

- **Fait** : test de prix_hebdo_par_station, prix_median_hebdo et prix_median_par_departement sur les données brutes 2023 (IDF, gazole : 175 351 relevés, 831 stations)
- **Décisions** : traitement de la 1re semaine partielle (01/01/2023) et des semaines vides à proposer au chef → à reporter dans decisions.md
- **Anomalies** : aucune créée ; 25 prix hors 1 à 3 €/L, 831 stations sur 1 640, semaines vides à signaler à Hafsa sur l'issue #9
- **Bloquant / question** : sens d'une semaine sans relevé (donnée manquante ou prix inchangé) à vérifier dans la documentation du producteur ; notebooks/01_exploration.ipynb vide fait échouer ruff
- **Prochaine étape** : choix de l’outil de tableau de bord

### 2026-10-28 · Noé · Chef de projet · Issue #7

- **Fait** : issue reprise de Hafsa ; `src/download.py` écrit et testé (historiques 2021-2023 et flux v2 CSV dans `data/raw/`, lancement `python src/download.py`, ruff OK) ; section Données du README mise à jour (URL, date de téléchargement)
- **Décisions** : aucune nouvelle (flux v2 en CSV déjà tracé en D-10)
- **Anomalies** : ANO-01 créée (flux v2 servi tantôt compressé gzip, tantôt en clair)
- **Bloquant / question** : lecture du flux v2 à fournir avant son exploration (ANO-01) ; XML 2021 de 307 Mo décompressé, risque mémoire sur 8 Go à tester tôt (ET-05)
- **Prochaine étape** : faire relire la PR #7 par Thikana, puis créer l'issue de lecture et de nettoyage du flux v2

### 2026-10-28 · Noé · Chef de projet · Issue #17

- **Fait** : retours du commanditaire archivés (Q-05 validation du cadrage v1, Q-06 format du flux v2) ; questions mises à jour (statuts, seuil QA-1.2, effectifs QA-3, sources QA-4.3) et hypothèses H-1 à H-3 formulées avant calcul ; merge de `main` avec résolution des conflits sur decisions.md et journal.md
- **Décisions** : D-08 seuil de 5 stations par commune, D-09 écarts en € pour 100 L, D-10 flux v2 en CSV (toutes proposées) → déjà dans decisions.md, à valider en équipe
- **Anomalies** : aucune créée — contrôle n° 5 complété (remise 2022, H-3)
- **Bloquant / question** : D-07 contient des résidus `[cite: …]` et un statut à mettre à jour (Q-06), à signaler à Hafsa
- **Prochaine étape** : pousser la branche et ouvrir la PR `Closes #17`, relue par Thikana

### 2026-10-27 · Samuel · Responsable restitution · Issue #4

- **Fait** : README complété selon l'annexe B (8 sections dans l'ordre) ; contexte, données et équipe rédigés, autres sections en « à compléter »
- **Décisions** : aucune
- **Anomalies** : aucune
- **Bloquant / question** : format du flux v2, date de téléchargement, dernière mise à jour des données et périmètre à confirmer avec Hafsa (#6) ; questions analytiques en attente (#5)
- **Prochaine étape** : faire relire la PR par Thikana

### 2026-10-27 · Noé · Chef de projet · Issue #5

- **Fait** : questions analytiques v1 rédigées (question principale + QA-1 à QA-4, 3 sous-questions chacune, reliées aux colonnes XML) ; exploration rapide du flux v2 et de l'historique 2025 (structure, volumes, stations autoroute par région) ; brouillons postés sur #5 et #6
- **Décisions** : D-05 rural/urbain écarté (proposée) ; D-06 gazole (validée commanditaire) → déjà dans decisions.md
- **Anomalies** : aucune créée — à documenter en exploration : `pop="N"` (1 station en 2025), relevés irréguliers par station
- **Bloquant / question** : Q-04 (chocs à analyser) en attente du commanditaire ; région et années à trancher dans #6
- **Prochaine étape** : intégrer les avis de l'équipe après la date limite, puis passer la PR #5 en « Ready for review »

### 2026-10-27 · Thikana · Responsable dépôt · Issue #1

- **Fait** : arborescence de l'annexe B créée, `.gitignore` écrit (données, .venv, pycache, checkpoints)
- **Décisions** : ajout de `docs/journal.md`, absent de l'annexe B → à reporter dans decisions.md
- **Anomalies** : aucune
- **Bloquant / question** : `.gitkeep` de `data/raw` et `data/processed` pas encore confirmés versionnés (`git ls-files data` vide)
- **Prochaine étape** : commiter les `.gitkeep`, pousser la branche et ouvrir la PR avec `Closes #1`

### 2026-10-27 · Noé · Chef de projet · Issue #3

- **Fait** : dépôt public créé, collaborateurs invités, `main` protégée ; issues #1 à #7 créées et assignées avec milestones ; documents de pilotage rédigés dans `docs/` et PR ouverte
- **Décisions** : D-02 (premier commit direct), D-03 (règle de relecture, à valider), D-04 (usage encadré du LLM) → déjà dans decisions.md
- **Anomalies** : aucune
- **Prochaine étape** : faire relire la PR #3 par Thikana, puis lancer la discussion de l'issue #5

### 2026-10-27 · Noé · Chef de projet · Issue #3

- **Fait** : mise en place des instructions LLM communes et du journal de bord
- **Décisions** : le dépôt GitHub est la source de vérité unique pour l'équipe et les LLM → reporté dans decisions.md (D-01)
- **Anomalies** : aucune
- **Bloquant / question** : aucun
- **Prochaine étape** : chaque membre configure son projet Claude / Gem et fait une première session test

### 2026-10-28 · Thikana · Responsable dépôt · Issue #2

- **Fait** : Configuration de l'environnement virtuel et création du `requirements.txt` avec les 8 dépendances directes figées pour assurer la compatibilité multi-OS (ET-01).
- **Décisions** : aucune
- **Anomalies** : aucune
- **Bloquant / question** : aucun
- **Prochaine étape** : Attendre l'approbation de la relecture pour fusionner la PR dans `main`.

### 2026-10-28 · Hafsa · Responsable données · Issue #6

- **Fait** : intégration des justifications détaillées du périmètre (IDF, 2021-2023, gazole).
- **Décisions** : détails complets ajoutés dans decisions.md (D-07).
- **Anomalies** : aucune
- **Bloquant / question** : aucun
- **Prochaine étape** : pousser la branche sur GitHub puis calculer les effectifs de l'IDF avec Pandas.
- **Prochaine étape** : chaque membre configure son projet Claude / Gem et fait une première session test

### 2026-11-09 · Thikana · Responsable dépôt · Issue #22

- **Fait** : charger_stations() et lire_flux_v2() (flux en clair ou gzip) dans src/cleaning.py ; notebook 01_exploration_stations.ipynb (profil EF-02, contrôles, 831 stations en IDF dont 38 d'autoroute) ; historique 2021 relu : 838 stations IDF sur 1 607 absentes du flux (≈ 52 %)
- **Décisions** : lecture du flux v2 en clair ou gzip dans une fonction dédiée ; ajout du dossier parent au chemin d'import pour appeler src depuis notebooks/ (hors cours) → à reporter dans decisions.md
- **Anomalies** : ANO-10 à ANO-14 créées (région manquante, coordonnées en degrés × 100 000, code postal incohérent, stations absentes du flux, pop = N dans l'historique)
- **Bloquant / question** : historique_2021.zip était incomplet et le flux v2 servi en gzip (ANO-01), 52 % d'absents en IDF à discuter pour la jointure EF-06
- **Prochaine étape** : pousser la branche et ouvrir la PR (Closes #22) avec un relecteur nommé


