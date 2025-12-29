# Complete Guide: Deploying a Web Application on Purdue Anvil Composable

**A beginner-friendly tutorial for hosting a web application with FastAPI, MongoDB, and Kubernetes**

---

## Table of Contents

1. [Introduction](#introduction)
2. [What You'll Build](#what-youll-build)
3. [Prerequisites](#prerequisites)
4. [Core Concepts](#core-concepts)
5. [Part 1: Building Your Application](#part-1-building-your-application)
6. [Part 2: Containerization with Docker](#part-2-containerization-with-docker)
7. [Part 3: Local Testing](#part-3-local-testing)
8. [Part 4: Deploying to Kubernetes](#part-4-deploying-to-kubernetes)
9. [Part 5: Making Updates](#part-5-making-updates)
10. [Troubleshooting](#troubleshooting)
11. [Next Steps](#next-steps)

---

## Introduction

This tutorial will teach you how to deploy a complete web application on Purdue's Anvil Composable Kubernetes cluster. You'll learn about containers, orchestration, and cloud-native application deployment.

**Who is this for?**
- Researchers who want to host web applications for their projects
- Students learning about cloud deployment and containerization
- Anyone wanting to make their code accessible via a public URL

**What you'll learn:**
- How to build a web API with FastAPI (Python)
- How to use Docker to containerize applications
- How to use MongoDB for data storage
- How to deploy on Kubernetes
- How to manage and update your deployments

---

## What You'll Build

By the end of this tutorial, you'll have:

1. **A FastAPI web application** with multiple endpoints:
   - `/` - Home page
   - `/dane` - Interactive form that saves data to a database
   - `/help` - API documentation

2. **A MongoDB database** for persistent data storage

3. **A public URL** (e.g., `https://your-name.anvilcloud.rcac.purdue.edu/`) where anyone can access your application

4. **High availability** with multiple application replicas for redundancy

---

## Prerequisites

### Required Access
- Purdue University credentials
- Access to Anvil Composable (request at https://www.rcac.purdue.edu/anvil)
- A namespace allocated for your project

### Software to Install
- **Docker Desktop** - For building and testing containers locally
  - Download: https://www.docker.com/products/docker-desktop
  - Verify: `docker --version`

- **kubectl** - Kubernetes command-line tool
  - Install guide: https://kubernetes.io/docs/tasks/tools/
  - Verify: `kubectl version --client`

- **Python 3.11+** (for local development)
  - Download: https://www.python.org/downloads/
  - Verify: `python --version`

- **Docker Hub Account** - For storing container images
  - Sign up: https://hub.docker.com/

### Knowledge Prerequisites
- Basic Python programming
- Familiarity with command line/terminal
- Basic understanding of web concepts (URLs, HTTP)

---

## Core Concepts

Before diving in, let's understand the key technologies:

### What is an API?

An **API (Application Programming Interface)** is a way for programs to communicate. A web API allows clients (like browsers) to send requests and receive responses over the internet.

**Example:**
- You visit `https://myapp.com/dane`
- Your browser sends an HTTP GET request
- The server returns HTML or JSON data
- Your browser displays the result

### What is FastAPI?

**FastAPI** is a modern Python framework for building web APIs quickly and easily.

**Why FastAPI?**
- Fast to write and fast to run
- Automatic API documentation
- Type checking and validation
- Easy to learn

**Example FastAPI code:**
```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Hello, World!"}
```

### What is a Database?

A **database** stores data persistently (it survives when your application restarts).

**MongoDB** is a NoSQL database that stores data as documents (similar to JSON objects).

**Example document:**
```json
{
  "value": "Hello from user",
  "timestamp": "2025-12-23 10:30:00 UTC"
}
```

### What is a Container?

A **container** packages your application and all its dependencies together. Think of it as a lightweight virtual machine.

**Why containers?**
- **Consistency** - Works the same on your laptop and in the cloud
- **Isolation** - Each container is independent
- **Portability** - Runs anywhere that supports containers

**Docker** is the tool we use to build and run containers.

### What is Kubernetes?

**Kubernetes (K8s)** is a container orchestration platform. It manages running containers at scale.

**What Kubernetes does:**
- Runs your containers across multiple machines
- Restarts containers if they crash
- Distributes network traffic (load balancing)
- Manages secrets and configuration
- Handles rolling updates with zero downtime

**Key Kubernetes Concepts:**

1. **Pod** - The smallest unit in Kubernetes. Usually contains one container.

2. **Deployment** - Defines how many copies (replicas) of your application to run.
   ```yaml
   replicas: 2  # Run 2 copies for high availability
   ```

3. **Service** - Provides a stable network endpoint to access pods.
   - **ClusterIP** - Internal only (for databases)
   - **NodePort** - Accessible from outside the cluster

4. **Ingress** - Routes external HTTP/HTTPS traffic to your services.
   - Maps URLs to services
   - Handles SSL/TLS certificates

**Architecture Overview:**

```
Internet
   ↓
Ingress (dane.anvilcloud.rcac.purdue.edu)
   ↓
Service (fastapi-svc:8080)
   ↓
Pods (fastapi replicas) → Service (mongodb:27017) → Pod (mongodb)
```

### Why This Stack?

- **FastAPI** - Modern, fast, easy to use
- **MongoDB** - Flexible schema, easy to get started
- **Docker** - Industry standard containerization
- **Kubernetes** - Scalable, reliable, cloud-native

---

## Part 1: Building Your Application

### Step 1: Create Project Directory

```bash
mkdir my-web-app
cd my-web-app
```

### Step 2: Create Application Code

Create `main.py`:

```python
'''
Web application with database integration
'''

from datetime import datetime
import os

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
from pymongo import MongoClient

app = FastAPI()

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:password123@mongodb:27017/")
client = MongoClient(MONGO_URI)
db = client["myapp"]
collection = db["entries"]

@app.get("/")
async def home():
    return {"message": "Hi"}

@app.get("/home")
async def home_alias():
    return {"message": "Hi"}

@app.get("/dane", response_class=HTMLResponse)
async def dane():
    # Get all entries from database
    entries = list(collection.find({}, {"_id": 0, "value": 1, "timestamp": 1}).sort("timestamp", -1))

    # Build entries HTML
    entries_html = ""
    for entry in entries:
        timestamp = entry.get("timestamp", "Unknown")
        value = entry.get("value", "")
        entries_html += f"<li>{value} <small>({timestamp})</small></li>"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>My App</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 50px auto;
                padding: 20px;
            }}
            h1 {{
                color: #333;
            }}
            form {{
                margin: 20px 0;
            }}
            input[type="text"] {{
                padding: 10px;
                font-size: 16px;
                width: 300px;
                border: 2px solid #ddd;
                border-radius: 4px;
            }}
            button {{
                padding: 10px 20px;
                font-size: 16px;
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }}
            button:hover {{
                background-color: #0056b3;
            }}
            ul {{
                list-style-type: none;
                padding: 0;
            }}
            li {{
                padding: 8px;
                border-bottom: 1px solid #eee;
            }}
            small {{
                color: #666;
            }}
        </style>
    </head>
    <body>
        <h1>Welcome!</h1>
        <form method="POST" action="/dane">
            <input type="text" name="value" placeholder="Enter a value..." required>
            <button type="submit">Submit</button>
        </form>
        <h2>Saved Entries:</h2>
        <ul>
            {entries_html if entries_html else "<li>No entries yet</li>"}
        </ul>
    </body>
    </html>
    """
    return html_content

@app.post("/dane", response_class=HTMLResponse)
async def dane_post(value: str = Form(...)):
    # Save to database
    entry = {
        "value": value,
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }
    collection.insert_one(entry)

    # Redirect to GET endpoint to show updated list
    return """
    <html>
    <head>
        <meta http-equiv="refresh" content="0;url=/dane">
    </head>
    </html>
    """

@app.get("/help")
async def help():
    return {
        "message": "Available endpoints",
        "endpoints": {
            "/": "Home page",
            "/home": "Home page (alias)",
            "/dane": "Interactive form with database",
            "/help": "This help page"
        }
    }
```

**What this code does:**
- Creates 4 endpoints (/, /home, /dane, /help)
- Connects to MongoDB using environment variables
- `/dane` displays an HTML form and lists saved entries
- When you submit the form, it saves to MongoDB and redirects back

### Step 3: Create Dependencies File

Create `requirements.txt`:

```
fastapi==0.127.0
uvicorn==0.40.0
pymongo==4.10.1
python-multipart==0.0.20
```

**What these are:**
- `fastapi` - The web framework
- `uvicorn` - ASGI server that runs FastAPI
- `pymongo` - MongoDB driver for Python
- `python-multipart` - Required for form data handling

---

## Part 2: Containerization with Docker

### What is a Dockerfile?

A **Dockerfile** is a recipe for building a container image. It tells Docker:
1. What base image to start from
2. What files to copy
3. What commands to run
4. How to start the application

### Step 1: Create Dockerfile

Create `Dockerfile`:

```dockerfile
# Start from official Python image
FROM python:3.11-slim

# Set working directory inside container
WORKDIR /app

# Copy dependencies file
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .

# Expose port 80
EXPOSE 80

# Command to run when container starts
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "80"]
```

**Line-by-line explanation:**

- `FROM python:3.11-slim` - Start with a lightweight Python image
- `WORKDIR /app` - All commands run in `/app` directory
- `COPY requirements.txt .` - Copy dependencies from your computer to container
- `RUN pip install ...` - Install Python packages inside the container
- `COPY main.py .` - Copy your application code
- `EXPOSE 80` - Document that the app listens on port 80
- `CMD [...]` - Run uvicorn server when container starts

### Step 2: Build Docker Image

**Set up Docker buildx (for multi-platform builds):**

```bash
docker buildx create --use
```

**Build and tag the image:**

```bash
docker buildx build --platform linux/amd64 -t your-dockerhub-username/my-web-app:v0.0.1 .
```

**Important flags:**
- `--platform linux/amd64` - Build for Linux (required for Kubernetes)
- `-t` - Tag the image with a name and version
- `.` - Use current directory as build context

**Why version tags?**
- Helps track changes (v0.0.1, v0.0.2, etc.)
- Allows rollbacks to previous versions
- Makes deployments reproducible

### Step 3: Push to Docker Hub

```bash
# Login to Docker Hub
docker login

# Push the image
docker push your-dockerhub-username/my-web-app:v0.0.1
```

**What happens:**
1. Docker compresses your image into layers
2. Uploads to Docker Hub's registry
3. Image becomes publicly accessible (or private if you configured it)

**Verify the push:**
Visit `https://hub.docker.com/r/your-dockerhub-username/my-web-app/tags`

---

## Part 3: Local Testing

Before deploying to Kubernetes, test everything locally!

### Step 1: Create Docker Compose File

Create `docker-compose.yaml`:

```yaml
services:
  mongodb:
    image: mongo:7.0
    container_name: myapp-mongodb
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password123
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db

  fastapi:
    build: .
    container_name: myapp-fastapi
    environment:
      MONGO_URI: mongodb://admin:password123@mongodb:27017/
    ports:
      - "8000:80"
    depends_on:
      - mongodb

volumes:
  mongodb_data:
```

**What Docker Compose does:**
- Defines multiple services (mongodb and fastapi)
- Sets up networking so they can talk to each other
- Manages volumes for data persistence
- Makes local development easy

**Key concepts:**

- `depends_on: mongodb` - Start MongoDB before FastAPI
- `mongodb://admin:password123@mongodb:27017/` - Connection string
  - `mongodb://` - Protocol
  - `admin:password123` - Credentials
  - `@mongodb` - Hostname (Docker creates this)
  - `:27017` - Port
- `volumes` - Persist MongoDB data between restarts

### Step 2: Start Services

```bash
docker-compose up --build
```

**What happens:**
1. Builds your FastAPI image
2. Pulls MongoDB image from Docker Hub
3. Creates a network for the containers
4. Starts both containers
5. Shows logs from both services

### Step 3: Test the Application

**Open your browser and visit:**

- `http://localhost:8000/` - Should show `{"message": "Hi"}`
- `http://localhost:8000/dane` - Should show the interactive form
- `http://localhost:8000/help` - Should show available endpoints

**Test the form:**
1. Enter a value in the form
2. Click Submit
3. You should see your entry appear in the list
4. Refresh the page - entry should still be there (persisted in MongoDB!)

**View logs:**

```bash
# In a new terminal
docker-compose logs -f
```

**Stop services:**

```bash
docker-compose down
```

**Clean up (including data):**

```bash
docker-compose down -v
```

---

## Part 4: Deploying to Kubernetes

Now that everything works locally, let's deploy to Purdue Anvil!

### Understanding the Architecture

We'll create:
1. **MongoDB Deployment** - Runs 1 MongoDB pod
2. **MongoDB Service** - Provides internal access to MongoDB
3. **FastAPI Deployment** - Runs 2 FastAPI pods for high availability
4. **FastAPI Service** - Provides access to FastAPI pods
5. **Ingress** - Routes external traffic to FastAPI

### Step 1: Configure kubectl

Get your kubeconfig file from Anvil:

```bash
# Set up kubectl to use your config
export KUBECONFIG=/path/to/your/kubeconfig

# Verify connection
kubectl get nodes

# Create alias for convenience
alias kb=kubectl
```

**Check your namespace:**

```bash
kb get namespaces
```

You should see your allocated namespace (e.g., `danetutorial`).

### Step 2: Create MongoDB Deployment

Create `k8s-mongodb-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongodb
  namespace: your-namespace  # Replace with your namespace
spec:
  replicas: 1
  selector:
    matchLabels:
      app: mongodb
  template:
    metadata:
      labels:
        app: mongodb
    spec:
      containers:
        - name: mongodb
          image: mongo:7.0
          ports:
            - containerPort: 27017
          env:
            - name: MONGO_INITDB_ROOT_USERNAME
              value: "admin"
            - name: MONGO_INITDB_ROOT_PASSWORD
              value: "password123"
          resources:
            requests:
              cpu: "100m"
              memory: "256Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
          volumeMounts:
            - name: mongodb-storage
              mountPath: /data/db
      volumes:
        - name: mongodb-storage
          emptyDir: {}
```

**Key concepts explained:**

- `apiVersion: apps/v1` - Kubernetes API version for Deployments
- `kind: Deployment` - Type of resource
- `metadata.name` - Name of this deployment
- `metadata.namespace` - Which namespace to deploy to
- `spec.replicas: 1` - Run 1 copy (MongoDB is stateful)
- `selector.matchLabels` - How to find pods belonging to this deployment
- `template.metadata.labels` - Labels applied to pods
- `spec.containers` - List of containers in each pod
- `env` - Environment variables
- `resources` - CPU and memory limits
  - `requests` - Minimum guaranteed resources
  - `limits` - Maximum allowed resources
  - `100m` = 0.1 CPU cores
  - `256Mi` = 256 megabytes of RAM
- `volumes: emptyDir` - Temporary storage (data lost if pod deleted)

**Why 1 replica for MongoDB?**
- MongoDB is stateful (stores data)
- Multiple replicas require complex configuration (replica sets)
- For simple apps, 1 replica is sufficient

### Step 3: Create MongoDB Service

Create `k8s-mongodb-service.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: mongodb
  namespace: your-namespace  # Replace with your namespace
  labels:
    app: mongodb
spec:
  type: ClusterIP
  ports:
    - port: 27017
      targetPort: 27017
      protocol: TCP
  selector:
    app: mongodb
```

**Key concepts:**

- `kind: Service` - Creates a stable network endpoint
- `type: ClusterIP` - Internal only (not accessible from outside)
- `ports.port` - Port the service listens on
- `ports.targetPort` - Port on the pod
- `selector` - Which pods to send traffic to (matches deployment labels)

**What this does:**
- Creates a DNS name `mongodb` inside the cluster
- Routes traffic to MongoDB pods
- Provides load balancing (if multiple replicas existed)

### Step 4: Deploy MongoDB

```bash
kb apply -f k8s-mongodb-deployment.yaml
kb apply -f k8s-mongodb-service.yaml
```

**Verify it's running:**

```bash
kb get pods -n your-namespace
kb get svc -n your-namespace
```

You should see:
- 1 MongoDB pod with status `Running`
- 1 service named `mongodb`

**Check logs:**

```bash
kb logs <mongodb-pod-name> -n your-namespace
```

### Step 5: Create FastAPI Deployment

Create `k8s-fastapi-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fastapi
  namespace: your-namespace  # Replace with your namespace
spec:
  replicas: 2
  selector:
    matchLabels:
      app: fastapi
  template:
    metadata:
      labels:
        app: fastapi
    spec:
      containers:
        - name: fastapi
          image: your-dockerhub-username/my-web-app:v0.0.1  # Your image
          ports:
            - containerPort: 80
          env:
            - name: MONGO_URI
              value: "mongodb://admin:password123@mongodb:27017/"
          resources:
            requests:
              cpu: "50m"
              memory: "128Mi"
            limits:
              cpu: "250m"
              memory: "256Mi"
```

**Why 2 replicas for FastAPI?**
- Stateless application (doesn't store data locally)
- 2 replicas provide high availability
- If one pod crashes, the other keeps serving traffic
- Kubernetes load balances between them

**Note the MONGO_URI:**
- Uses `mongodb` as hostname (the service name we created)
- Kubernetes DNS resolves this to the MongoDB service

### Step 6: Create FastAPI Service

Create `k8s-fastapi-service.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: fastapi-svc
  namespace: your-namespace  # Replace with your namespace
  labels:
    app: fastapi
spec:
  type: NodePort
  ports:
    - port: 8080
      targetPort: 80
      nodePort: 30002
      protocol: TCP
  selector:
    app: fastapi
```

**Key differences from MongoDB service:**

- `type: NodePort` - Accessible from outside the cluster
- `port: 8080` - Port other services use to access this
- `targetPort: 80` - Port on the FastAPI container
- `nodePort: 30002` - Port exposed on cluster nodes

### Step 7: Deploy FastAPI

```bash
kb apply -f k8s-fastapi-deployment.yaml
kb apply -f k8s-fastapi-service.yaml
```

**Watch the rollout:**

```bash
kb get pods -n your-namespace -w
```

Wait for all pods to show `Running` and `1/1` ready.

### Step 8: Create Ingress

Create `k8s-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: fastapi-ingress
  namespace: your-namespace  # Replace with your namespace
spec:
  ingressClassName: nginx
  rules:
    - host: your-name.anvilcloud.rcac.purdue.edu  # Your URL
      http:
        paths:
          - backend:
              service:
                name: fastapi-svc
                port:
                  number: 8080
            path: /
            pathType: Prefix
```

**What Ingress does:**

- Routes HTTP/HTTPS traffic from the internet to your service
- `host` - The public URL for your app
- `backend.service.name` - Which service to route to
- `path: /` - Route all paths
- `pathType: Prefix` - Match any path starting with /

**Architecture:**

```
User → https://your-name.anvilcloud.rcac.purdue.edu
         ↓
      Ingress
         ↓
    fastapi-svc:8080
         ↓
    FastAPI Pods (2 replicas)
         ↓
    mongodb:27017
         ↓
    MongoDB Pod
```

### Step 9: Deploy Ingress

```bash
kb apply -f k8s-ingress.yaml
```

**Verify:**

```bash
kb get ingress -n your-namespace
kb describe ingress fastapi-ingress -n your-namespace
```

### Step 10: Test Your Deployment

**Check all resources:**

```bash
kb get all -n your-namespace
```

You should see:
- 2 FastAPI pods
- 1 MongoDB pod
- 2 services
- 2 deployments
- 1 ingress

**Visit your URL:**

`https://your-name.anvilcloud.rcac.purdue.edu/dane`

You should see your form!

**Test it:**
1. Enter a value
2. Submit
3. Value should appear in the list
4. Refresh - data persists!

---

## Part 5: Making Updates

When you update your code:

### Step 1: Update Your Code

Edit `main.py` with your changes.

### Step 2: Test Locally

```bash
docker-compose up --build
```

Verify changes work at `http://localhost:8000/dane`.

### Step 3: Build New Image

Increment the version tag:

```bash
docker buildx build --platform linux/amd64 -t your-dockerhub-username/my-web-app:v0.0.2 --push .
```

### Step 4: Update Kubernetes

**Option A: Direct update**

```bash
kb set image deployment/fastapi fastapi=your-dockerhub-username/my-web-app:v0.0.2 -n your-namespace
```

**Option B: Edit YAML file**

Edit `k8s-fastapi-deployment.yaml` to change image tag to `v0.0.2`, then:

```bash
kb apply -f k8s-fastapi-deployment.yaml
```

### Step 5: Monitor the Update

```bash
kb rollout status deployment/fastapi -n your-namespace
kb get pods -n your-namespace -w
```

**What happens (rolling update):**
1. Kubernetes starts a new pod with v0.0.2
2. Waits for it to be ready
3. Terminates one old pod
4. Starts another new pod
5. Terminates the last old pod

**Result:** Zero downtime! Your app stays available during updates.

### Step 6: Verify

Visit your URL to see the changes.

**Rollback if needed:**

```bash
kb rollout undo deployment/fastapi -n your-namespace
```

---

## Troubleshooting

### ImagePullBackOff

**Symptom:** Pod status shows `ImagePullBackOff` or `ErrImagePull`

**Causes:**
- Image doesn't exist on Docker Hub
- Image name/tag typo
- Image built for wrong platform

**Debug:**

```bash
# Check pod events
kb describe pod <pod-name> -n your-namespace

# Verify image exists
docker pull your-dockerhub-username/my-web-app:v0.0.1

# Check platform
docker inspect your-dockerhub-username/my-web-app:v0.0.1 | grep Architecture
```

**Fix:**

```bash
# Rebuild for correct platform
docker buildx build --platform linux/amd64 -t your-dockerhub-username/my-web-app:v0.0.1 --push .

# Restart deployment
kb rollout restart deployment/fastapi -n your-namespace
```

### CrashLoopBackOff

**Symptom:** Pod keeps restarting

**Debug:**

```bash
# Check logs
kb logs <pod-name> -n your-namespace

# Check previous logs if it already restarted
kb logs <pod-name> -n your-namespace --previous
```

**Common causes:**
- Missing dependencies (check requirements.txt)
- Code errors (check logs for Python tracebacks)
- Can't connect to MongoDB (check MONGO_URI)

### MongoDB Connection Issues

**Symptom:** FastAPI can't connect to MongoDB

**Debug:**

```bash
# Verify MongoDB is running
kb get pods -n your-namespace | grep mongodb

# Check MongoDB logs
kb logs <mongodb-pod-name> -n your-namespace

# Test connection from FastAPI pod
kb exec -it <fastapi-pod-name> -n your-namespace -- python -c "from pymongo import MongoClient; client = MongoClient('mongodb://admin:password123@mongodb:27017/'); print(client.server_info())"
```

**Fix:**
- Verify service exists: `kb get svc mongodb -n your-namespace`
- Check MONGO_URI in deployment YAML
- Ensure MongoDB pod is ready

### Website Shows Old Version

**Symptom:** Deployed new version but website unchanged

**Debug:**

```bash
# Check which image pods are running
kb describe pod <fastapi-pod-name> -n your-namespace | grep Image

# Check deployment
kb describe deployment fastapi -n your-namespace
```

**Fix:**

```bash
# Force restart
kb rollout restart deployment/fastapi -n your-namespace

# Clear browser cache
# Or try incognito/private mode
```

### Form Not Saving Data

**Debug:**

```bash
# Check FastAPI logs for errors
kb logs <fastapi-pod-name> -n your-namespace

# Verify MongoDB is running
kb get pods -n your-namespace

# Check MongoDB has data
kb exec -it <mongodb-pod-name> -n your-namespace -- mongosh -u admin -p password123 --eval "use myapp; db.entries.find()"
```

---

## Next Steps

Congratulations! You've deployed a complete web application on Kubernetes!

### Improvements to Consider

**1. Persistent Storage for MongoDB**

Replace `emptyDir` with a PersistentVolume:

```yaml
volumes:
  - name: mongodb-storage
    persistentVolumeClaim:
      claimName: mongodb-pvc
```

This preserves data even if the pod is deleted.

**2. Use Secrets for Passwords**

Instead of hardcoding passwords:

```bash
kb create secret generic mongodb-secret \
  --from-literal=username=admin \
  --from-literal=password=password123 \
  -n your-namespace
```

Reference in deployment:

```yaml
env:
  - name: MONGO_PASSWORD
    valueFrom:
      secretKeyRef:
        name: mongodb-secret
        key: password
```

**3. Add Health Checks**

Add to FastAPI deployment:

```yaml
livenessProbe:
  httpGet:
    path: /
    port: 80
  initialDelaySeconds: 30
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /
    port: 80
  initialDelaySeconds: 5
  periodSeconds: 5
```

**4. Resource Limits**

Tune CPU/memory based on actual usage:

```bash
# Check resource usage
kb top pods -n your-namespace
```

**5. Logging and Monitoring**

- Set up log aggregation (e.g., ELK stack)
- Add Prometheus metrics
- Create dashboards in Grafana

**6. Add HTTPS**

Configure TLS certificates in the Ingress:

```yaml
spec:
  tls:
    - hosts:
        - your-name.anvilcloud.rcac.purdue.edu
      secretName: tls-secret
```

**7. Horizontal Pod Autoscaling**

Automatically scale based on load:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: fastapi-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: fastapi
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 80
```

### Learning Resources

**Docker:**
- Official docs: https://docs.docker.com/
- Docker tutorial: https://www.docker.com/101-tutorial/

**Kubernetes:**
- Official tutorials: https://kubernetes.io/docs/tutorials/
- Kubernetes by Example: https://kubernetesbyexample.com/

**FastAPI:**
- Official docs: https://fastapi.tiangolo.com/
- Tutorial: https://fastapi.tiangolo.com/tutorial/

**MongoDB:**
- Official docs: https://www.mongodb.com/docs/
- University: https://university.mongodb.com/

### Getting Help

**Purdue Resources:**
- Anvil documentation: https://www.rcac.purdue.edu/anvil
- RCAC support: support@rcac.purdue.edu

**Community:**
- Docker forums: https://forums.docker.com/
- Kubernetes Slack: https://kubernetes.slack.com/
- Stack Overflow: Tag questions with [docker], [kubernetes], [fastapi]

---

## Summary

You've learned:

- How to build a web API with FastAPI
- How to containerize applications with Docker
- How to use Docker Compose for local development
- How to deploy to Kubernetes
- How to manage deployments and troubleshoot issues

**Key takeaways:**

1. **Containers** make applications portable and consistent
2. **Kubernetes** manages containers at scale with high availability
3. **Testing locally** before deploying saves time
4. **Version tags** make deployments reproducible
5. **Declarative YAML** describes desired state, Kubernetes makes it happen

**Your deployment:**
- ✅ FastAPI application with 2 replicas
- ✅ MongoDB database for persistence
- ✅ Public URL accessible to anyone
- ✅ Zero-downtime deployments
- ✅ High availability and auto-restart

Now you can build and deploy your own applications on Purdue Anvil!

---

**Questions or feedback?** Contact RCAC support or your project administrator.

**Happy deploying!**
