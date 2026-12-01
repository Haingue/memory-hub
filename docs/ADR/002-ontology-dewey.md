# ADR 002: Ontologie Dewey-like pour la classification

## 📅 Statut
✅ **Accepté** - 2026-12-01

## 🎯 Contexte

Nous avons besoin d'un système de **classification hiérarchique** pour :
1. **Organiser** les documents par domaine
2. **Filtrer** les recherches par catégorie
3. **Améliorer** la pertinence des résultats
4. **Structurer** la mémoire de l'agent

Les options envisagées étaient :
- **Ontologie Dewey** : Système hiérarchique numérique (ex: 000, 100, 200...)
- **Ontologie custom** : Structure personnalisée en JSON/YAML
- **Tags simples** : Liste de mots-clés sans hiérarchie
- **Graphes (Neo4j)** : Relations complexes entre concepts
- **Taxonomie SKOS** : Standard W3C pour les vocabulaires contrôlés

## ⚖️ Décision

**Nous choisissons une ontologie Dewey-like** pour les raisons suivantes :

### ✅ Avantages
1. **Hiérarchique** : Permet une classification fine (ex: 100.101.1011 pour "Python")
2. **Extensible** : Facile à étendre avec de nouvelles catégories
3. **Standardisé** : Inspiré du système Dewey (familier et documenté)
4. **Simple** : Implémentation facile en YAML/JSON
5. **Adapté aux besoins** : Correspond aux domaines de Lineyo (000, 100, 200, 300, 004...)
6. **Recherche efficace** : Filtres rapides avec Qdrant (métadonnées)

### ❌ Inconvénients
1. **Rigidité** : Moins flexible qu'un graphe pour les relations complexes
2. **Maintenance** : Nécessite une mise à jour manuelle pour de nouvelles catégories

## 📋 Structure initiale

```yaml
# Format :
# <ID>:
#   name: "Nom de la catégorie"
#   description: "Description optionnelle"
#   children: { sous-catégories }

000:
  name: "Domaines de la vie"
  description: "Informations personnelles, santé, organisation"
  children:
    001:
      name: "Rendez-vous"
      description: "Calendrier et événements"
    002:
      name: "Médical"
      description: "Dossiers médicaux, ordonnances"
    003:
      name: "Info perso"
      description: "Documents administratifs"

100:
  name: "Programmation"
  description: "Tout ce qui concerne le développement logiciel"
  children:
    101:
      name: "Langages"
      children:
        1011:
          name: "Python"
        1012:
          name: "Java"
        1013:
          name: "Rust"
        1014:
          name: "JavaScript/TypeScript"
        1015:
          name: "SQL"
    102:
      name: "Frameworks"
      children:
        1021:
          name: "Spring Boot"
        1022:
          name: "React.js"
        1023:
          name: "Vue.js"
        1024:
          name: "Tailwind CSS"
    103:
      name: "Outils"
      children:
        1031:
          name: "Git"
        1032:
          name: "Docker"
        1033:
          name: "CI/CD"

200:
  name: "Domotique & Self-Hosting"
  description: "Infrastructure personnelle et automatisation"
  children:
    201:
      name: "Kubernetes"
      children:
        2011:
          name: "K3S"
        2012:
          name: "Helm"
        2013:
          name: "ArgoCD"
    202:
      name: "Reverse Proxy"
      children:
        2021:
          name: "Traefik"
        2022:
          name: "Nginx"
    203:
      name: "Monitoring"
      children:
        2031:
          name: "Prometheus"
        2032:
          name: "Grafana"
        2033:
          name: "Loki"
    204:
      name: "Automatisation"
      children:
        2041:
          name: "Ansible"
        2042:
          name: "Terraform"

300:
  name: "AI & Robotique"
  description: "Intelligence artificielle et robotique"
  children:
    301:
      name: "Machine Learning"
      children:
        3011:
          name: "Supervisé"
        3012:
          name: "Non supervisé"
        3013:
          name: "Reinforcement Learning"
    302:
      name: "LLMs"
      children:
        3021:
          name: "Fine-tuning"
        3022:
          name: "Prompt Engineering"
        3023:
          name: "RAG"
    303:
      name: "Robotique"
      children:
        3031:
          name: "ROS"
        3032:
          name: "Matériel"

004:
  name: "Culture"
  description: "Livres, films, musique"
  children:
    0041:
      name: "Livres"
      children:
        00411:
          name: "Fiction"
        00412:
          name: "Non-fiction"
        00413:
          name: "Technique"
    0042:
      name: "Films"
      children:
        00421:
          name: "Séries"
        00422:
          name: "Documentaires"
    0043:
      name: "Musique"
      children:
        00431:
          name: "Playlists"
        00432:
          name: "Artistes"
```

## 🔧 Implémentation

### 1. Format de stockage
- **Fichier YAML** : `src/memory_hub/ontology/dewey.yaml`
- **Chargeur** : `OntologyLoader` dans `src/memory_hub/ontology/loader.py`

### 2. Intégration avec Qdrant
Chaque document indexé dans Qdrant aura un champ `ontology_class` :
```json
{
  "id": "doc_123",
  "vector": [0.1, 0.2, ...],
  "payload": {
    "title": "Guide Kubernetes",
    "content": "...",
    "source": "docmost",
    "ontology_class": "200.201.2011"  // Domotique > Kubernetes > K3S
  }
}
```

### 3. Recherche avec filtre ontologique
```python
# Rechercher uniquement dans la catégorie "Programmation > Python"
results = indexer.search(
    query="machine learning",
    filter={"ontology_class": "100.101.1011"}
)
```

## 🔄 Évolution

### Court terme
- [ ] **Classification automatique** : Utiliser un modèle NLP pour suggérer une catégorie
- [ ] **Validation** : Vérifier que chaque document a une catégorie valide

### Moyen terme
- [ ] **Éditeur d'ontologie** : Interface web pour modifier la structure
- [ ] **Import/Export** : Permettre d'importer des ontologies existantes

### Long terme
- [ ] **Migration vers Neo4j** : Si besoin de relations complexes entre concepts
- [ ] **Ontologie dynamique** : Apprentissage automatique des catégories

## 📝 Notes

- **Inspiration** : [Système de classification Dewey](https://fr.wikipedia.org/wiki/Classification_d%C3%A9cimale_de_Dewey)
- **Outils** : [PyYAML](https://pyyaml.org/) pour le parsing
- **Validation** : Utiliser Pydantic pour valider la structure

## 🏷️ Tags
`ontologie`, `classification`, `dewey`, `hiérarchie`, `métadonnées`
