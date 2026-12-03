# Connecteurs - Memory Hub

> **Documentation technique pour l'intégration de Docmost et TriliumNext**

Ce document décrit comment les connecteurs de Memory Hub interagissent avec **Docmost** et **TriliumNext** via leurs APIs REST respectives. Chaque connecteur implémente l'interface [`IKnowledgeSource`](api-contracts.md#1-connecteurs) pour garantir une intégration modulaire et interchangeable.

---

## 📌 Table des matières

1. [Aperçu général](#-aperçu-général)
2. [Connecteur Docmost](#-connecteur-docmost)
   - [Prérequis](#prérequis)
   - [Authentification](#authentification)
   - [Endpoints clés](#endpoints-clés)
   - [Exemples de code](#exemples-de-code)
   - [Gestion des erreurs](#gestion-des-erreurs)
   - [Limites](#limites)
3. [Connecteur TriliumNext](#-connecteur-triliumnext)
   - [Prérequis](#prérequis-1)
   - [Authentification](#authentification-1)
   - [Endpoints clés](#endpoints-clés-1)
   - [Exemples de code](#exemples-de-code-1)
   - [Gestion des erreurs](#gestion-des-erreurs-1)
   - [Limites](#limites-1)
4. [Comparaison Docmost vs TriliumNext](#-comparaison-docmost-vs-triliumnext)
5. [Bonnes pratiques](#-bonnes-pratiques)
6. [Intégration avec Memory Hub](#-intégration-avec-memory-hub)

---

## 🎯 Aperçu général

Les connecteurs de Memory Hub permettent de :
- **Rechercher** des documents dans Docmost et TriliumNext
- **Récupérer** le contenu complet d'un document
- **Lister** tous les documents (avec pagination)
- **Indexer** les documents dans Qdrant pour une recherche vectorielle

Chaque connecteur est conçu pour être **modulaire** : tu peux remplacer l'implémentation de Docmost ou TriliumNext sans modifier le reste du code, tant que l'interface `IKnowledgeSource` est respectée.

---

## 📄 Connecteur Docmost

### Prérequis

| Élément | Valeur | Obligatoire |
|---------|--------|-------------|
| **Version de Docmost** | Enterprise (licence requise) | ✅ |
| **URL de l'API** | `http://docmost.k3s.home.haingue.fr` (ton instance) | ✅ |
| **API Key** | Générée via `Settings > API Keys` | ✅ |
| **Python** | `requests>=2.31.0` | ✅ |

---

### Authentification

Docmost utilise des **API Keys** pour l'authentification. Chaque clé est associée à un utilisateur et hérite de ses permissions.

#### Génération d'une API Key
1. Aller dans **Settings > API Keys** (sous `Account`)
2. Cliquer sur **Create API Key**
3. Donner un **nom descriptif** (ex: `memory-hub-connector`)
4. Choisir une **durée d'expiration** (30j/60j/90j/365j/custom)
5. Cliquer sur **Create**
6. **Copier la clé** (elle ne sera plus affichable ensuite)

#### Utilisation de la clé
La clé doit être envoyée dans le header `Authorization` :
```http
GET /api/pages?query=Kubernetes
Authorization: <TAPI_KEY>
```

---

### Endpoints clés

| Méthode | Endpoint | Description | Paramètres |
|---------|----------|-------------|------------|
| `GET` | `/api/pages` | Lister les pages | `query`, `limit`, `offset`, `spaceId` |
| `GET` | `/api/pages/{pageId}` | Récupérer une page | - |
| `GET` | `/api/spaces` | Lister les espaces | - |
| `GET` | `/api/spaces/{spaceId}` | Récupérer un espace | - |
| `POST` | `/api/pages` | Créer une page | `title`, `content`, `spaceId` |
| `PUT` | `/api/pages/{pageId}` | Mettre à jour une page | `title`, `content` |
| `DELETE` | `/api/pages/{pageId}` | Supprimer une page | - |

#### Paramètres de recherche (`/api/pages`)
| Paramètre | Type | Description | Exemple |
|-----------|------|-------------|---------|
| `query` | `string` | Terme de recherche (full-text) | `query=Kubernetes` |
| `limit` | `integer` | Nombre de résultats | `limit=10` |
| `offset` | `integer` | Décalage pour la pagination | `offset=0` |
| `spaceId` | `string` | Filtrer par espace | `spaceId=sp_123` |

---

### Exemples de code

#### 1. Initialisation du connecteur
```python
from memory_hub.connectors.docmost import DocmostConnector

# Configuration
connector = DocmostConnector(
    api_url="http://docmost.k3s.home.haingue.fr",
    api_token="ta_api_key_docmost",
    timeout=10.0  # Timeout en secondes (défaut: 10)
)

# Vérifier la connexion
if connector.health_check():
    print("✅ Connexion à Docmost OK")
else:
    print("❌ Échec de la connexion")
```

#### 2. Rechercher des pages
```python
from memory_hub.connectors.base import SearchResult

result: SearchResult = connector.search(
    query="Kubernetes deployment",
    limit=5,
    offset=0
)

print(f"Trouvé {result.total} résultats en {result.execution_time_ms:.2f}ms")
for doc in result.documents:
    print(f"- {doc.title} (ID: {doc.id})")
```

#### 3. Récupérer une page par ID
```python
from memory_hub.connectors.base import Document

doc: Document | None = connector.get_by_id("pg_12345")
if doc:
    print(f"Titre: {doc.title}")
    print(f"Contenu: {doc.content[:100]}...")  # Premier 100 caractères
```

#### 4. Lister toutes les pages (avec pagination)
```python
all_pages: SearchResult = connector.list_all(limit=100)
print(f"Total pages: {all_pages.total}")
```

---

### Gestion des erreurs

| Erreur | Cause | Solution |
|--------|-------|----------|
| `401 Unauthorized` | API Key invalide/expirée | Régénérer la clé |
| `403 Forbidden` | Permissions insuffisantes | Vérifier les droits de l'utilisateur |
| `404 Not Found` | Ressource inexistante | Vérifier l'ID |
| `429 Too Many Requests` | Trop de requêtes | Attendre et réessayer |
| `500 Internal Server Error` | Erreur serveur | Contacter l'administrateur |

---

### Limites

1. **Licence Enterprise requise** : L'API de Docmost n'est disponible que pour les instances avec une licence Enterprise.
2. **Pas de client officiel Python** : Il faut utiliser `requests` ou `httpx` manuellement.
3. **Rate limiting** : Non documenté (à tester avec ton instance).
4. **Export de données** : Non documenté dans l'API publique (à vérifier).

---

## 📄 Connecteur TriliumNext

### Prérequis

| Élément | Valeur | Obligatoire |
|---------|--------|-------------|
| **Version de TriliumNext** | v0.50+ (tu as v0.56+) | ✅ |
| **URL de l'API** | `http://trilium.k3s.home.haingue.fr` (ton instance) | ✅ |
| **Token ETAPI** | Généré via `Options → ETAPI` | ✅ |
| **Python** | `requests>=2.31.0` ou `httpx>=0.25.0` | ✅ |
| **Client Python** | `trilium-py` (optionnel) | ❌ |

---

### Authentification

TriliumNext utilise des **tokens ETAPI** pour l'authentification. Trois formats sont supportés :

#### 1. Token brut (recommandé)
```http
GET /etapi/notes?search=Kubernetes
Authorization: ETAPITOKEN ta_token_etapi
```

#### 2. Bearer Token (compatible avec les outils standard)
```http
GET /etapi/notes?search=Kubernetes
Authorization: Bearer ta_token_etapi
```

#### 3. Basic Auth (pour les outils qui ne supportent que Basic Auth)
```http
GET /etapi/notes?search=Kubernetes
Authorization: Basic BASE64("etapi:ta_token_etapi")
```

#### Génération d'un token ETAPI
1. Aller dans **Options → ETAPI**
2. Cliquer sur **Generate Token**
3. Donner un **nom** (ex: `memory-hub`)
4. **Copier le token** (il ne sera plus affichable ensuite)

> ⚠️ **Note** : Le token reste valide jusqu'à ce qu'il soit supprimé manuellement via `Options → ETAPI` ou `/auth/logout`.

---

### Endpoints clés

| Méthode | Endpoint | Description | Paramètres |
|---------|----------|-------------|------------|
| `GET` | `/etapi/notes` | Rechercher des notes | `search`, `limit`, `fastSearch`, `ancestorNoteId` |
| `GET` | `/etapi/notes/{noteId}` | Récupérer une note | - |
| `GET` | `/etapi/notes/{noteId}/content` | Récupérer le contenu | - |
| `PUT` | `/etapi/notes/{noteId}/content` | Mettre à jour le contenu | `Content-Type: text/plain` ou `application/octet-stream` |
| `GET` | `/etapi/notes/{noteId}/export` | Exporter en ZIP | `format=html` ou `markdown` |
| `POST` | `/etapi/notes/{noteId}/import` | Importer un ZIP | `Content-Type: application/zip` |
| `GET` | `/etapi/notes/{noteId}/attachments` | Lister les pièces jointes | - |
| `POST` | `/etapi/attachments` | Créer une pièce jointe | `ownerId`, `role`, `mime`, `title` |
| `PUT` | `/etapi/attachments/{attachmentId}/content` | Upload de fichier | `Content-Type: application/octet-stream` |
| `POST` | `/auth/login` | Obtenir un token par login/mot de passe | `username`, `password` |
| `POST` | `/auth/logout` | Révoquer un token | - |
| `GET` | `/etapi/app-info` | Infos sur l'instance | - |

#### Paramètres de recherche (`/etapi/notes`)
| Paramètre | Type | Description | Exemple |
|-----------|------|-------------|---------|
| `search` | `string` | Requête de recherche (syntaxe [Trilium](https://triliumnext.github.io/Docs/Wiki/search.html)) | `search=Kubernetes #devops` |
| `fastSearch` | `boolean` | Ignore le contenu (recherche dans les métadonnées seulement) | `fastSearch=false` |
| `limit` | `integer` | Nombre de résultats | `limit=10` |
| `ancestorNoteId` | `string` | Rechercher dans un sous-arbre | `ancestorNoteId=root` |
| `ancestorDepth` | `string` | Profondeur dans l'arbre (`eq1`, `lt4`, `gt2`) | `ancestorDepth=eq1` |
| `orderBy` | `string` | Champ pour trier | `orderBy=dateModified` |
| `orderDirection` | `string` | Sens du tri (`asc`/`desc`) | `orderDirection=desc` |
| `includeArchivedNotes` | `boolean` | Inclure les notes archivées | `includeArchivedNotes=false` |

> 💡 **Astuce** : Pour rechercher dans tout Trilium, utilise `ancestorNoteId=root`.

---

### Exemples de code

#### 1. Initialisation du connecteur
```python
from memory_hub.connectors.trilium import TriliumConnector

# Configuration
connector = TriliumConnector(
    api_url="http://trilium.k3s.home.haingue.fr",
    api_token="ta_token_etapi",
    timeout=10.0
)

# Vérifier la connexion
if connector.health_check():
    print("✅ Connexion à TriliumNext OK")
else:
    print("❌ Échec de la connexion")
```

#### 2. Rechercher des notes
```python
from memory_hub.connectors.base import SearchResult

# Recherche simple
result: SearchResult = connector.search(
    query="Kubernetes",
    limit=5
)

print(f"Trouvé {result.total} résultats en {result.execution_time_ms:.2f}ms")
for doc in result.documents:
    print(f"- {doc.title} (ID: {doc.id})")

# Recherche avancée (avec filtres)
result: SearchResult = connector.search(
    query="#devops -#archive",  # Notes avec label 'devops' et sans 'archive'
    limit=10,
    ancestor_note_id="root",  # Rechercher dans tout Trilium
    fast_search=False         # Inclure le contenu dans la recherche
)
```

#### 3. Récupérer une note par ID
```python
from memory_hub.connectors.base import Document

# Récupérer les métadonnées de la note
doc: Document | None = connector.get_by_id("i6ra4ZshJhgN")
if doc:
    print(f"Titre: {doc.title}")
    print(f"Type: {doc.metadata.extra.get('type', 'unknown')}")
    print(f"Date de création: {doc.metadata.created_at}")

# Récupérer le contenu complet (HTML ou Markdown)
content = connector.get_note_content("i6ra4ZshJhgN")
print(content[:200])  # Premier 200 caractères
```

#### 4. Lister toutes les notes (avec pagination)
```python
all_notes: SearchResult = connector.list_all(limit=100)
print(f"Total notes: {all_notes.total}")
```

#### 5. Exporter une note en ZIP
```python
import requests

note_id = "i6ra4ZshJhgN"
url = f"{connector.api_url}/etapi/notes/{note_id}/export?format=markdown"
headers = {"Authorization": f"Bearer {connector.api_token}"}

response = requests.get(url, headers=headers)
with open(f"{note_id}.zip", "wb") as f:
    f.write(response.content)
print(f"✅ Export terminé: {note_id}.zip")
```

#### 6. Utiliser le client `trilium-py` (optionnel)
```python
from trilium import TriliumClient

client = TriliumClient(
    base_url="http://trilium.k3s.home.haingue.fr",
    token="ta_token_etapi"
)

# Rechercher des notes
notes = client.search_notes("Kubernetes", limit=5)
for note in notes:
    print(note["title"])

# Récupérer le contenu
content = client.get_note_content("i6ra4ZshJhgN")
```

---

### Gestion des erreurs

| Erreur | Cause | Solution |
|--------|-------|----------|
| `401 Unauthorized` | Token invalide/expiré | Régénérer le token |
| `403 Forbidden` | Permissions insuffisantes | Vérifier les droits de l'utilisateur |
| `404 Not Found` | Note/ressource inexistante | Vérifier l'ID |
| `429 Too Many Requests` | Trop de requêtes | Attendre et réessayer |
| `500 Internal Server Error` | Erreur serveur | Vérifier les logs de Trilium |
| `NOTE_IS_PROTECTED` | Note protégée | Ouvrir la session protégée |

---

### Limites

1. **Token manuel** : Le token ETAPI doit être généré manuellement (pas d'API pour en créer un nouveau).
2. **Pas de rate limiting documenté** : À tester avec ton instance.
3. **Notes protégées** : Les notes protégées ne peuvent pas être lues via ETAPI, même avec une session ouverte.
4. **Export des notes protégées** : Les notes protégées sont exportées comme `[protected]` (sans contenu).

---

## 🔄 Comparaison Docmost vs TriliumNext

| Critère | **Docmost** | **TriliumNext** | **Verdict** |
|---------|-------------|----------------|-------------|
| **Licence** | Enterprise (payante) | Open Source (gratuit) | ✅ Trilium |
| **Authentification** | API Key | Token ETAPI | ⚖️ Équivalent |
| **Format des données** | Pages + Spaces | Notes + Branches | ⚖️ Différent |
| **Recherche full-text** | ✅ Oui | ✅ Oui (avec syntaxe avancée) | ✅ Trilium |
| **Export ZIP** | ❌ Non documenté | ✅ Oui (`/etapi/notes/{id}/export`) | ✅ Trilium |
| **Client Python** | ❌ Non | ✅ [trilium-py](https://github.com/Nriver/trilium-py) | ✅ Trilium |
| **Gestion des pièces jointes** | ❌ Non documenté | ✅ Oui | ✅ Trilium |
| **Recherche avancée** | Basique | ✅ Filtres, ancêtres, tri | ✅ Trilium |
| **Version minimale** | Enterprise | v0.50+ | ✅ Trilium |
| **Documentation** | ✅ Officielle | ✅ Officielle + OpenAPI | ✅ Trilium |
| **Rate Limiting** | ❌ Non documenté | ❌ Non documenté | ⚠️ À tester |
| **Notes protégées** | ❌ Non applicable | ❌ Non accessibles via API | ⚠️ Limite Trilium |

---

## 🛡️ Bonnes pratiques

### 1. Gestion des tokens
- **Ne jamais commiter les tokens** dans le code (utiliser `.env` ou des secrets).
- **Rotater les tokens régulièrement** (ex: tous les 3 mois).
- **Utiliser des tokens dédiés** pour chaque application (ex: un token pour Memory Hub, un autre pour les backups).

### 2. Timeouts et retries
- **Timeout** : 10 secondes par défaut (ajustable selon la taille de ton instance).
- **Retries** : 3 tentatives avec backoff exponentiel (1s, 2s, 4s).

```python
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configuration des retries
session = requests.Session()
retries = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504]
)
session.mount("http://", HTTPAdapter(max_retries=retries))
session.mount("https://", HTTPAdapter(max_retries=retries))

# Exemple d'utilisation
response = session.get(
    "http://trilium.k3s.home.haingue.fr/etapi/notes",
    headers={"Authorization": "Bearer ta_token"},
    timeout=10.0
)
```

### 3. Pagination
- **Docmost** : Utiliser `limit` et `offset` pour paginer.
- **TriliumNext** : Utiliser `limit` et `ancestorNoteId` pour paginer dans un sous-arbre.

```python
# Exemple de pagination avec TriliumNext
def get_all_notes(connector, limit=100):
    all_notes = []
    offset = 0
    while True:
        result = connector.search(
            query="",  # Recherche vide = toutes les notes
            limit=limit,
            offset=offset
        )
        all_notes.extend(result.documents)
        if len(result.documents) < limit:
            break
        offset += limit
    return all_notes
```

### 4. Logging
- **Logger toutes les requêtes** (pour le débogage).
- **Ne pas logger les tokens** ou les contenus sensibles.

```python
import logging

logger = logging.getLogger(__name__)

# Exemple de log (sans le token)
logger.debug(f"Requête vers {url} avec params: {params}")
```

### 5. Cache
- **Mettre en cache les résultats** pour éviter les requêtes répétées (TTL: 5-10 min).
- **Utiliser un cache local** (ex: `functools.lru_cache` ou Redis).

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_note_by_id_cached(note_id: str) -> Document | None:
    return connector.get_by_id(note_id)
```

---

## 🔌 Intégration avec Memory Hub

### 1. Architecture

```mermaid
flowchart TD
    A[Memory Hub Orchestrateur] -->|search()| B[DocmostConnector]
    A -->|search()| C[TriliumConnector]
    B -->|HTTP| D[Docmost API]
    C -->|HTTP| E[TriliumNext API]
    D -->|JSON| B
    E -->|JSON| C
    B -->|Document| A
    C -->|Document| A
```

### 2. Implémentation des connecteurs

Les connecteurs doivent implémenter l'interface [`IKnowledgeSource`](api-contracts.md#1-connecteurs) :

```python
from memory_hub.connectors.base import IKnowledgeSource, Document, SearchResult

class DocmostConnector(IKnowledgeSource):
    def __init__(self, api_url: str, api_token: str, timeout: float = 10.0):
        self.api_url = api_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout
        self.session = self._create_session()
    
    def search(self, query: str, limit: int = 10, offset: int = 0) -> SearchResult:
        # Implémentation spécifique à Docmost
        ...
    
    def get_by_id(self, doc_id: str) -> Document | None:
        # Implémentation spécifique à Docmost
        ...
    
    def list_all(self, limit: int | None = None, offset: int = 0) -> SearchResult:
        # Implémentation spécifique à Docmost
        ...
    
    def get_metadata(self) -> dict:
        return {"source": "docmost", "api_url": self.api_url}
    
    def health_check(self) -> bool:
        try:
            response = self.session.get(
                f"{self.api_url}/api/pages",
                headers={"Authorization": self.api_token},
                timeout=5.0
            )
            return response.status_code == 200
        except Exception:
            return False
```

### 3. Configuration dans Memory Hub

```python
from memory_hub.connectors.docmost import DocmostConnector
from memory_hub.connectors.trilium import TriliumConnector
from memory_hub.core.orchestrator import Orchestrator

# Initialiser les connecteurs
sources = {
    "docmost": DocmostConnector(
        api_url="http://docmost.k3s.home.haingue.fr",
        api_token=os.getenv("DOCMOST_API_TOKEN")
    ),
    "trilium": TriliumConnector(
        api_url="http://trilium.k3s.home.haingue.fr",
        api_token=os.getenv("TRILIUM_API_TOKEN")
    )
}

# Initialiser l'orchestrateur
orchestrator = Orchestrator(
    sources=sources,
    indexer=qdrant_indexer,
    ontology=ontology
)
```

### 4. Variables d'environnement

```ini
# .env
DOCMOST_API_URL=http://docmost.k3s.home.haingue.fr
DOCMOST_API_TOKEN=ta_api_key_docmost

TRILIUM_API_URL=http://trilium.k3s.home.haingue.fr
TRILIUM_API_TOKEN=ta_token_etapi
```

---

## 📚 Ressources utiles

### Docmost
- [Documentation officielle](https://docmost.com/docs/user-guide/api)
- [GitHub - Docmost](https://github.com/docmost/docs)

### TriliumNext
- [Documentation ETAPI](https://docs.triliumnotes.org/user-guide/advanced-usage/etapi)
- [Spécification OpenAPI](https://raw.githubusercontent.com/TriliumNext/Trilium/main/apps/server/src/assets/etapi.openapi.yaml)
- [Client Python - trilium-py](https://github.com/Nriver/trilium-py)
- [Documentation TriliumNext](https://triliumnext.github.io/Docs/)

---

## 🏷️ Tags
`connecteurs`, `docmost`, `triliumnext`, `api`, `rest`, `authentification`, `intégration`
