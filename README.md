# Détection automatique de fraude bancaire

Pipeline de données qui détecte les paiements frauduleux en quasi temps réel, prévient par e-mail dès qu'une fraude est repérée et envoie chaque matin le rapport de la veille.

![Architecture](docs/schema_architecture.png)

## Vidéo de démonstration

[Voir la vidéo (environ 1 min 30)](https://share.vidyard.com/watch/4uYmtueVudmnG5agDHNnUJ?&vyetoken=e1572078-77ca-41e6-9536-22a375d7e549) : architecture, DAG Airflow, suivi MLflow, données stockées, alerte e-mail et rapport quotidien.

## Fonctionnement

| Élément | Rôle |
|---|---|
| `train.py` | Entraîne le modèle sur `fraudTest.csv` (HistGradientBoosting, classes déséquilibrées), choisit le seuil sur un jeu de validation, enregistre le run dans MLflow |
| DAG `fraud_realtime` (chaque minute) | Extrait la transaction de l'API, calcule la probabilité de fraude, stocke dans PostgreSQL (sans doublon), envoie une alerte e-mail par fraude |
| DAG `daily_report` (7 h) | Résume les paiements et fraudes de la veille et l'envoie par e-mail |
| PostgreSQL | Table `transactions` : données, probabilité, décision, statut de notification |
| MLflow | Suivi des entraînements (paramètres, métriques, modèle) |

Choix principaux : le pipeline prime sur le modèle ; l'insertion est idempotente (`trans_num` unique) donc rejouer une tâche ne crée ni doublon ni second e-mail ; le modèle et son seuil sont enregistrés ensemble.

## Lancer le projet

Prérequis : Docker Desktop.

1. Télécharger `fraudTest.csv` (lien du sujet) et le placer dans `data/`.
2. Créer le fichier d'environnement :
   ```
   copy .env.example .env
   ```
   puis renseigner `SMTP_PASSWORD` (mot de passe d'application Google). Ce fichier n'est jamais versionné.
3. Construire et démarrer :
   ```
   docker compose build
   docker compose up -d
   ```
4. Entraîner le modèle (dans le conteneur, pour garantir les mêmes versions de bibliothèques) :
   ```
   docker compose exec airflow-scheduler python /opt/airflow/train.py --csv /opt/airflow/data/fraudTest.csv --out /opt/airflow/model/model.joblib
   ```
5. Ouvrir Airflow sur http://localhost:8080 (identifiant `admin`, mot de passe `admin`, démonstration locale uniquement). Les DAG `fraud_realtime` et `daily_report` sont actifs. MLflow est sur http://localhost:5000.
6. Vérifier les données stockées :
   ```
   docker compose exec postgres psql -U airflow -d fraud -c "SELECT count(*), count(*) FILTER (WHERE is_fraud_pred) AS fraudes FROM transactions;"
   ```
7. Démonstration de l'alerte : les fraudes sont rares dans le flux réel (environ 1 sur 250). Pour montrer l'alerte sans attendre, rejouer une vraie fraude du jeu de données :
   ```
   docker compose exec airflow-scheduler python /opt/airflow/src/demo_fraud.py
   ```
   Elle passe par le même circuit (modèle, stockage, alerte e-mail à la minute suivante). Le modèle ayant vu une partie de ces fraudes à l'entraînement, cette démonstration illustre l'alerte, pas la performance, mesurée sur un jeu de test distinct.
8. Déclencher le rapport sans attendre 7 h : dans Airflow, bouton lecture du DAG `daily_report`.

Arrêt : `docker compose down` (ajouter `-v` pour repartir de zéro).

## Structure

```
dags/        DAG Airflow (temps réel, rapport quotidien)
src/fraud/   code métier (API, variables, scoring, e-mail, rapport)
sql/         création de la base et de la table
tests/       test de bout en bout et générateur de données de test
train.py     entraînement
```

## Limites et pistes

- Un seul appel par minute : l'API ne renvoie qu'une transaction à la fois.
- Modèle entraîné sur un échantillon historique ; à réentraîner régulièrement (dérive des données).
- Évolutions : file de messages (Kafka) pour un fort volume, API de prédiction dédiée, supervision de la dérive.
