# ADR 004: Utilisation de Python, uv et des librairies standard

## 📅 Statut
✅ **Accepté** - 2026-12-01

## 🎯 Contexte

Lineyo a demandé que le projet soit développé en **Python** avec :
- **uv** pour la gestion des dépendances
- **Librairies standard** pour les logs, traces, etc.

Les options envisagées étaient :
- **Python + uv** : Solution moderne et légère
- **Python + poetry** : Alternative populaire
- **Python + pip** : Standard mais moins pratique
- **Autres langages** : Rust, Go, TypeScript (rejetés car Lineyo a demandé Python)

## ⚖️ Décision

**Nous utilisons Python avec uv et les librairies standard** pour les raisons suivantes :

### ✅ Avantages de Python
1. **Écosystème riche** : Bibliothèques pour tout (HTTP, YAML, logging, etc.)
2. **Facile à maintenir** : Langage connu et documenté
3. **Intégration facile** : Compatible avec Qdrant, Docmost, TriliumNext
4. **Typage optionnel** : Support de `mypy` pour la vérification statique
5. **Communauté active** : Beaucoup de ressources et de support

### ✅ Avantages de uv
1. **Rapide** : 10-100x plus rapide que pip
2. **Léger** : Pas de dépendances lourdes
3. **Moderne** : Développé par Astral (créateurs de Ruff)
4. **Compatible** : Fonctionne avec `pyproject.toml` standard
5. **Multi-plateforme** : Windows, Linux, macOS
6. **Gestion des environnements** : `uv sync` pour installer les dépendances

### ✅ Avantages des librairies standard
1. **Pas de dépendances supplémentaires** : Réduit la taille du projet
2. **Stable** : Testé et maintenu par la communauté Python
3. **Documenté** : Documentation officielle complète
4. **Performant** : Optimisé pour chaque usage

## 📦 Configuration

### 1. `pyproject.toml`

```toml
[project]
name = "memory-hub"
version = "0.1.0"
requires-python = ">=3.11"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.uv]
dev-dependencies = [
    "qdrant-client>=1.7.0",
    "requests>=2.31.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "pyyaml>=6.0.1",
    "httpx>=0.25.0"
]
```

### 2. Installation des dépendances

```bash
# Installer uv (si pas déjà fait)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Installer les dépendances
uv sync
```

### 3. Exécution

```bash
# Exécuter un script
uv run python examples/usage.py

# Lancer les tests
uv run pytest
```

## 🔧 Librairies standard utilisées

| Usage | Librairie | Justification |
|-------|-----------|---------------|
| **Logging** | `logging` | Standard, configurable, performant |
| **Configuration** | `os.environ` + `pydantic-settings` | Validation des variables d'environnement |
| **HTTP** | `httpx` | Async, moderne, mieux que `requests` |
| **YAML** | `pyyaml` | Standard pour le parsing YAML |
| **JSON** | `json` | Standard pour le parsing JSON |
| **Typage** | `typing` | Support des types avancés |
| **Paths** | `pathlib` | Meilleure alternative à `os.path` |
| **Async** | `asyncio` | Pour les opérations non bloquantes |
| **Tests** | `unittest` + `pytest` | Standard + extensions utiles |

## 📊 Comparaison avec les alternatives

| Outil | uv | poetry | pip |
|-------|----|--------|-----|
| **Vitesse** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ |
| **Légèreté** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| **Modernité** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **Compatibilité** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Gestion des envs** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ |

## 🔄 Évolution

### Court terme
- [ ] **Configurer Ruff** pour le linting
- [ ] **Configurer mypy** pour le typage statique
- [ ] **Ajouter des scripts** dans `pyproject.toml`

### Moyen terme
- [ ] **Migration vers Python 3.12** (quand stable)
- [ ] **Utiliser `typing.Protocol`** pour les interfaces
- [ ] **Ajouter des types stricts** avec `typing_extensions`

### Long terme
- [ ] **Évaluer Pyright** comme alternative à mypy
- [ ] **Utiliser `msgspec`** pour un parsing plus rapide (alternative à Pydantic)

## 📝 Bonnes pratiques

### 1. Logging

**Toujours utiliser `logging` au lieu de `print`** :

```python
import logging

logger = logging.getLogger(__name__)

# Configuration dans __main__.py ou cli.py
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Utilisation
logger.debug("Débogage détaillé")
logger.info("Information importante")
logger.warning("Avertissement")
logger.error("Erreur")
logger.exception("Erreur avec traceback")  # Dans un bloc except
```

### 2. Gestion des erreurs

**Toujours capturer les exceptions spécifiques** :

```python
import httpx
from typing import Optional

async def fetch_url(url: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.text
    except httpx.TimeoutException:
        logger.warning(f"Timeout pour {url}")
        return None
    except httpx.HTTPStatusError as e:
        logger.error(f"Erreur HTTP pour {url}: {e.response.status_code}")
        return None
    except Exception as e:
        logger.exception(f"Erreur inattendue pour {url}")
        return None
```

### 3. Typage

**Toujours typer les fonctions et variables** :

```python
from typing import List, Optional, Dict, Any

def process_documents(
    documents: List[Dict[str, Any]],
    limit: Optional[int] = None
) -> List[str]:
    """Traiter une liste de documents."""
    if limit is None:
        limit = len(documents)
    return [doc["id"] for doc in documents[:limit]]
```

### 4. Configuration

**Utiliser `pydantic-settings` pour la configuration** :

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    docmost_api_url: str = "http://docmost.k3s.home.haingue.fr"
    docmost_api_token: str
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()
```

## 📚 Ressources

- [uv - GitHub](https://github.com/astral-sh/uv)
- [uv - Documentation](https://docs.astral.sh/uv/)
- [Python logging](https://docs.python.org/3/library/logging.html)
- [Pydantic Settings](https://docs.pydantic.dev/latest/usage/settings/)
- [Ruff](https://github.com/astral-sh/ruff)
- [mypy](http://mypy-lang.org/)

## 🏷️ Tags
`python`, `uv`, `logging`, `typage`, `bonnes-pratiques`, `outils`
