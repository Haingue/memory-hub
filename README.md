# Memory Hub

> **Un système de mémoire externe modulaire pour agents OpenClaw/Hermes**

Memory Hub permet à un agent IA d'interagir avec des bases de connaissances externes (Docmost, TriliumNext) via une architecture modulaire, avec indexation vectorielle (Qdrant) et classification ontologique (Dewey-like).

---

## 🎯 Fonctionnalités

- **Recherche unifiée** : Interrogez Docmost et TriliumNext via une API commune
- **Indexation vectorielle** : Utilisation de Qdrant pour une recherche sémantique
- **Ontologie Dewey-like** : Classification hiérarchique des connaissances (000, 100, 200, 300, 004...)
- **Modularité** : Chaque composant est interchangeable via des interfaces claires
- **Intégration OpenClaw** : Skill dédié pour une utilisation native

---

## 🏗️ Architecture

```mermaid
flowchart TD
    A[OpenClaw Agent] -->|1. Requête| B[Memory Hub]
    B -->|2. Recherche| C[Connecteurs]
    C -->|2.1| D[Docmost API]
    C -->|2.2| E[TriliumNext API]
    D -->|3. Données| F[Indexeur Qdrant]
    E -->|3. Données| F
    F -->|4. Vecteurs| G[(Qdrant)]
    G -->|5. Résultats| B
    B -->|6. Réponse| A
    
    H[Ontologie] -->|Classification| F
    I[Fichiers Markdown] -->|Mémoire Agent| B
```

Voir [docs/architecture.md](docs/architecture.md) pour les détails.

---

## 📦 Prérequis

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (gestionnaire de dépendances)
- Qdrant (local ou distant)
- Accès API à Docmost/TriliumNext (avec tokens)

---

## 🚀 Installation

### 1. Cloner le dépôt
```bash
git clone <url-du-repo>
cd memory-hub
```

### 2. Installer les dépendances
```bash
uv sync
```

### 3. Configurer l'environnement
Copier `.env.example` en `.env` et compléter les variables :
```bash
cp .env.example .env
# Éditer .env avec vos tokens API
```

### 4. Lancer Qdrant (option local)
```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

---

## 🔧 Configuration

### Variables d'environnement
| Variable | Description | Exemple |
|----------|-------------|---------|
| `DOCMOST_API_URL` | URL de l'API Docmost | `http://docmost.k3s.home.haingue.fr` |
| `DOCMOST_API_TOKEN` | Token d'accès Docmost | `votre_token` |
| `TRILIUM_API_URL` | URL de l'API TriliumNext | `http://trilium.k3s.home.haingue.fr` |
| `TRILIUM_API_TOKEN` | Token d'accès TriliumNext | `votre_token` |
| `QDRANT_HOST` | Hôte Qdrant | `localhost` |
| `QDRANT_PORT` | Port Qdrant | `6333` |
| `LOG_LEVEL` | Niveau de logs | `INFO` |

---

## 📂 Structure du projet

```
memory-hub/
├── docs/                    # Documentation
│   ├── ADR/                # Architecture Decision Records
│   ├── architecture.md     # Schéma détaillé
│   ├── setup.md            # Guide de déploiement
│   └── api-contracts.md    # Contrats des interfaces
├── src/
│   └── memory_hub/
│       ├── connectors/     # Connecteurs Docmost/TriliumNext
│       ├── indexers/       # Indexation Qdrant
│       ├── ontology/       # Ontologie Dewey-like
│       └── openclaw/       # Intégration OpenClaw
├── examples/
│   └── usage.py            # Exemple d'utilisation
└── pyproject.toml          # Dépendances
```

---

## 🔍 Utilisation

### Exemple de recherche
```python
from memory_hub.connectors import DocmostConnector
from memory_hub.indexers import QdrantIndexer

# Initialiser les connecteurs
 docmost = DocmostConnector(api_url="...", api_token="...")
indexer = QdrantIndexer(host="localhost", port=6333)

# Rechercher dans Docmost
results = docmost.search("Kubernetes deployment")
print(results)

# Indexer dans Qdrant
indexer.index_documents(results)
```

Voir [examples/usage.py](examples/usage.py) pour un exemple complet.

---

## 🤖 Intégration OpenClaw

Un skill dédié est disponible dans `src/memory_hub/openclaw/skill.py`.

Pour l'utiliser avec OpenClaw :
1. Copier le fichier dans le dossier des skills de votre agent
2. Configurer les variables d'environnement
3. Le skill sera automatiquement chargé

---

## 📚 Ontologie

L'ontologie est définie dans [src/memory_hub/ontology/dewey.yaml](src/memory_hub/ontology/dewey.yaml) :

```yaml
000:
  name: "Domaines de la vie"
  description: "Informations personnelles, santé, organisation"
  children:
    001:
      name: "Rendez-vous"
    002:
      name: "Médical"
    003:
      name: "Info perso"

100:
  name: "Programmation"
  description: "Tout ce qui concerne le développement logiciel"
  children:
    101:
      name: "Langages"
    102:
      name: "Frameworks"

200:
  name: "Domotique & Self-Hosting"
  description: "Infrastructure personnelle et automatisation"

300:
  name: "AI & Robotique"
  description: "Intelligence artificielle et robotique"

004:
  name: "Culture"
  description: "Livres, films, musique"
```

---

## 🛡️ Bonnes pratiques

1. **Modularité** : Chaque composant implémente une interface (ex: `IKnowledgeSource`)
2. **Logs** : Utiliser le module `logging` standard de Python
3. **Tests** : Ajouter des tests unitaires pour chaque nouveau composant
4. **Documentation** : Mettre à jour les ADRs pour chaque décision majeure

---

## 📄 Licence

MIT

---

## 👤 Contributeurs

- Lineyo (conception, spécifications)
- Coddy (développement initial)
