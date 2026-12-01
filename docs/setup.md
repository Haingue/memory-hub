# Guide de déploiement - Memory Hub

## 📋 Prérequis

Avant de commencer, assurez-vous d'avoir :

### 1. Environnement
- **Python 3.11 ou supérieur**
- **uv** (gestionnaire de dépendances)
- **Docker** (pour Qdrant)
- **Accès à votre cluster K3S** (pour le déploiement en production)

### 2. Accès aux APIs
- **Docmost** : URL + token d'API
- **TriliumNext** : URL + token d'API
- **Qdrant** : URL + port (par défaut: `localhost:6333`)

### 3. Outils recommandés
- **Git** (pour le versionnage)
- **VS Code** ou **PyCharm** (pour le développement)
- **Docker Compose** (pour le développement local)

---

## 🚀 Installation locale (développement)

### 1. Cloner le dépôt

```bash
git clone <url-du-repo>
cd memory-hub
```

### 2. Installer uv (si pas déjà fait)

```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
irm https://astral.sh/uv/install.ps1 | iex
```

### 3. Installer les dépendances

```bash
uv sync
```

Cette commande installe :
- `qdrant-client` : Client Python pour Qdrant
- `requests` : Pour les requêtes HTTP
- `pydantic` : Pour la validation des données
- `pyyaml` : Pour le parsing YAML
- `httpx` : Client HTTP async

### 4. Configurer l'environnement

Copier le fichier `.env.example` en `.env` et compléter les variables :

```bash
cp .env.example .env
# Éditer .env avec vos valeurs
```

Exemple de `.env` :
```ini
# Docmost
DOCMOST_API_URL=http://docmost.k3s.home.haingue.fr
DOCMOST_API_TOKEN=votre_token_docmost

# TriliumNext
TRILIUM_API_URL=http://trilium.k3s.home.haingue.fr
TRILIUM_API_TOKEN=votre_token_trilium

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=memory_hub

# Logging
LOG_LEVEL=DEBUG
```

### 5. Lancer Qdrant en local

```bash
# Avec Docker
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant

# Ou avec Docker Compose (si vous avez un docker-compose.yml)
docker-compose up -d qdrant
```

Vérifiez que Qdrant est accessible :
```bash
curl http://localhost:6333
# Doit retourner {"title":"Qdrant",...}
```

### 6. Tester l'installation

Lancez un exemple de recherche :

```bash
uv run python examples/usage.py
```

---

## 🏭 Déploiement sur K3S

### 1. Préparer l'image Docker

Créer un `Dockerfile` :

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copier les fichiers
COPY pyproject.toml .
COPY src/ ./src/
COPY docs/ ./docs/
COPY .env.example .

# Installer les dépendances
RUN pip install uv && \
    uv sync --frozen

# Copier le reste
COPY . .

# Commande par défaut
CMD ["python", "-m", "memory_hub.cli"]
```

Construire l'image :

```bash
docker build -t memory-hub:latest .
```

### 2. Déployer avec Kubernetes

#### a. Déployer Qdrant

Créer un fichier `k8s/qdrant.yaml` :

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: qdrant
  namespace: memory-hub
spec:
  replicas: 1
  selector:
    matchLabels:
      app: qdrant
  template:
    metadata:
      labels:
        app: qdrant
    spec:
      containers:
      - name: qdrant
        image: qdrant/qdrant:v1.7.0
        ports:
        - containerPort: 6333
        - containerPort: 6334
        volumeMounts:
        - name: qdrant-data
          mountPath: /qdrant/storage
      volumes:
      - name: qdrant-data
        persistentVolumeClaim:
          claimName: qdrant-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: qdrant
  namespace: memory-hub
spec:
  selector:
    app: qdrant
  ports:
  - name: http
    port: 6333
    targetPort: 6333
  - name: grpc
    port: 6334
    targetPort: 6334
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: qdrant-pvc
  namespace: memory-hub
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
```

Appliquer :

```bash
kubectl apply -f k8s/qdrant.yaml
```

#### b. Déployer Memory Hub

Créer un fichier `k8s/memory-hub.yaml` :

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: memory-hub
  namespace: memory-hub
spec:
  replicas: 1
  selector:
    matchLabels:
      app: memory-hub
  template:
    metadata:
      labels:
        app: memory-hub
    spec:
      containers:
      - name: memory-hub
        image: memory-hub:latest
        ports:
        - containerPort: 8000
        envFrom:
        - secretRef:
            name: memory-hub-secrets
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: memory-hub
  namespace: memory-hub
spec:
  selector:
    app: memory-hub
  ports:
  - port: 8000
    targetPort: 8000
---
apiVersion: v1
kind: Secret
metadata:
  name: memory-hub-secrets
  namespace: memory-hub
type: Opaque
stringData:
  DOCMOST_API_URL: "http://docmost.k3s.home.haingue.fr"
  DOCMOST_API_TOKEN: "votre_token_docmost"
  TRILIUM_API_URL: "http://trilium.k3s.home.haingue.fr"
  TRILIUM_API_TOKEN: "votre_token_trilium"
  QDRANT_HOST: "qdrant.memory-hub.svc.cluster.local"
  QDRANT_PORT: "6333"
  LOG_LEVEL: "INFO"
```

Appliquer :

```bash
kubectl apply -f k8s/memory-hub.yaml
```

### 3. Vérifier le déploiement

```bash
# Vérifier les pods
kubectl get pods -n memory-hub

# Vérifier les logs
kubectl logs -f deployment/memory-hub -n memory-hub

# Accéder au service (port-forward)
kubectl port-forward svc/memory-hub 8000:8000 -n memory-hub
```

---

## 🔧 Configuration avancée

### 1. Qdrant Dashboard

Pour accéder au dashboard de Qdrant :

```bash
# Port-forward
kubectl port-forward svc/qdrant 6333:6333 -n memory-hub

# Ouvrir dans le navigateur
open http://localhost:6333/dashboard
```

### 2. Ingress (Traefik)

Si vous utilisez Traefik, créer un `Ingress` :

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: memory-hub-ingress
  namespace: memory-hub
  annotations:
    traefik.ingress.kubernetes.io/router.entrypoints: websecure
    traefik.ingress.kubernetes.io/router.tls: "true"
spec:
  rules:
  - host: memory-hub.k3s.home.haingue.fr
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: memory-hub
            port:
              number: 8000
  tls:
  - hosts:
    - memory-hub.k3s.home.haingue.fr
    secretName: memory-hub-tls
```

### 3. Persistence des données

Pour sauvegarder les données de Qdrant :

```bash
# Créer une sauvegarde
kubectl exec deployment/qdrant -n memory-hub -- \
  qdrant --storage-path /qdrant/storage snapshot save -p /qdrant/storage/backups

# Restaurer une sauvegarde
kubectl exec deployment/qdrant -n memory-hub -- \
  qdrant --storage-path /qdrant/storage snapshot restore -p /qdrant/storage/backups -s backup-2026-12-01
```

---

## 🧪 Tests

### 1. Lancer les tests unitaires

```bash
uv run pytest
```

### 2. Lancer les tests avec couverture

```bash
uv run pytest --cov=memory_hub --cov-report=html
# Ouvrir le rapport
open htmlcov/index.html
```

### 3. Linter (Ruff)

```bash
uv run ruff check src/ tests/
```

### 4. Typage (mypy)

```bash
uv run mypy src/
```

---

## 📊 Monitoring

### 1. Logs

Les logs sont configurés pour sortir en JSON (facile à parser) :

```json
{
  "timestamp": "2026-12-01T15:00:00.000Z",
  "level": "INFO",
  "logger": "memory_hub.connectors.docmost",
  "message": "Recherche effectuée",
  "query": "Kubernetes",
  "results": 5
}
```

### 2. Métriques (Prometheus)

Pour exposer des métriques Prometheus :

```python
from prometheus_client import start_http_server, Counter

# Dans votre code
REQUEST_COUNT = Counter(
    'memory_hub_requests_total',
    'Nombre total de requêtes',
    ['source', 'status']
)

@REQUEST_COUNT.labels(source="docmost", status="success").count()
def search_docmost(query: str) -> List[Document]:
    ...
```

---

## 🔄 Mises à jour

### 1. Mettre à jour les dépendances

```bash
uv lock --upgrade
uv sync
```

### 2. Mettre à jour l'image Docker

```bash
docker build -t memory-hub:v0.2.0 .
kubectl set image deployment/memory-hub memory-hub=memory-hub:v0.2.0 -n memory-hub
```

---

## 🛠️ Dépannage

### Problèmes courants

| Problème | Solution |
|----------|----------|
| **Qdrant ne démarre pas** | Vérifier les ports (`6333`, `6334`) et les volumes |
| **Erreur de connexion à Docmost** | Vérifier l'URL et le token dans `.env` |
| **Dépendances manquantes** | Lancer `uv sync` |
| **Erreur de typage** | Lancer `mypy` pour voir les erreurs |
| **Tests en échec** | Lancer `pytest -v` pour plus de détails |

### Vérifier la connectivité

```bash
# Tester la connexion à Qdrant
curl http://localhost:6333

# Tester la connexion à Docmost
curl -H "Authorization: Bearer $DOCMOST_API_TOKEN" \
  http://docmost.k3s.home.haingue.fr/api/search?q=test

# Tester la connexion à TriliumNext
curl -H "Authorization: Bearer $TRILIUM_API_TOKEN" \
  http://trilium.k3s.home.haingue.fr/api/notes
```

---

## 📚 Ressources utiles

- [Qdrant Documentation](https://qdrant.github.io/qdrant/)
- [Kubernetes Documentation](https://kubernetes.io/docs/home/)
- [uv Documentation](https://docs.astral.sh/uv/)
- [Python Logging](https://docs.python.org/3/library/logging.html)
