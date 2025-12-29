# Kubernetes Deployment Guide

## Local Testing (Before Production Deploy)

Test your changes locally before pushing to Kubernetes.

### Using Docker Compose

1. **Start both FastAPI and MongoDB:**
   ```bash
   docker-compose up --build
   ```

2. **Test the application:**
   - Visit `http://localhost:8000/` - Should show "Hi"
   - Visit `http://localhost:8000/dane` - Should show the form
   - Add some entries to test MongoDB connectivity

3. **View logs:**
   ```bash
   docker-compose logs -f
   ```

4. **Stop everything:**
   ```bash
   docker-compose down
   ```

5. **Clean up (including database):**
   ```bash
   docker-compose down -v
   ```

### Quick Test Commands

```bash
# Test all endpoints
curl http://localhost:8000/
curl http://localhost:8000/dane
curl http://localhost:8000/help

# Test MongoDB connection
docker-compose exec mongodb mongosh -u admin -p password123 --eval "use biotools; db.dane_entries.find().pretty()"
```

Once local testing passes, proceed with production deployment below.

---

## Kubernetes Production Deployment

### Prerequisites
- Access to Purdue Anvil Composable Kubernetes cluster
- `kubectl` configured with your namespace
- Docker Hub account

### Initial Setup (First Time Only)

#### 1. Build and Push Docker Image

Build for linux/amd64 platform (required for Kubernetes):
```bash
docker buildx build --platform linux/amd64 -t wintermutant/twopart-example:v0.0.1 --push .
```

If buildx isn't configured:
```bash
docker buildx create --use
```

Verify image was pushed:
```bash
docker pull wintermutant/twopart-example:v0.0.1
docker run -p 8080:80 wintermutant/twopart-example:v0.0.1
```

Visit `http://localhost:8080/dane` to verify the form works.

#### 2. Deploy MongoDB

Deploy MongoDB to Kubernetes:
```bash
kb apply -f k8s-mongodb-deployment.yaml
kb apply -f k8s-mongodb-service.yaml
```

Verify MongoDB is running:
```bash
kb get pods -n danetutorial
kb logs <mongodb-pod-name> -n danetutorial
```

**MongoDB Configuration:**
- Username: `admin`
- Password: `password123`
- Database: `biotools`
- Collection: `dane_entries`
- Internal service: `mongodb:27017`
- Replicas: 1 (stateful service)
- Storage: `emptyDir` (ephemeral - data lost on pod deletion)

#### 3. Deploy FastAPI Application

Deploy FastAPI with 2 replicas:
```bash
kb apply -f k8s-fastapi-deployment.yaml
kb apply -f k8s-fastapi-service.yaml
```

Verify FastAPI is running:
```bash
kb get pods -n danetutorial -w
kb logs <fastapi-pod-name> -n danetutorial
```

You should see:
```
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:80
```

#### 4. Configure Ingress

Apply the ingress to route external traffic:
```bash
kb apply -f k8s-ingress.yaml
```

Verify ingress is configured:
```bash
kb get ingress -n danetutorial
kb describe ingress fastapi-ingress -n danetutorial
```

The ingress should show:
- Host: `dane.anvilcloud.rcac.purdue.edu`
- Backend: `fastapi-svc:8080`

#### 5. Verify Deployment

Check all resources:
```bash
kb get all -n danetutorial
```

You should see:
- 2 FastAPI pods running
- 1 MongoDB pod running
- 2 services: `fastapi-svc` (NodePort) and `mongodb` (ClusterIP)
- 1 ingress: `fastapi-ingress`

Test the application:
- `https://dane.anvilcloud.rcac.purdue.edu/` - Should show "Hi"
- `https://dane.anvilcloud.rcac.purdue.edu/dane` - Should show form with MongoDB integration
- `https://dane.anvilcloud.rcac.purdue.edu/help` - Should show available endpoints

---

## Updating the Application

When you make changes to your code:

### 1. Test Locally First
```bash
docker-compose up --build
```

Visit `http://localhost:8000/dane` to verify changes work.

### 2. Build and Push New Image

Update version tag:
```bash
docker buildx build --platform linux/amd64 -t wintermutant/twopart-example:v0.0.2 --push .
```

### 3. Update Kubernetes Deployment

**Option A: Update image directly**
```bash
kb set image deployment/fastapi fastapi=wintermutant/twopart-example:v0.0.2 -n danetutorial
```

**Option B: Edit deployment file and apply**
Edit `k8s-fastapi-deployment.yaml` to update the image tag, then:
```bash
kb apply -f k8s-fastapi-deployment.yaml
```

### 4. Monitor Rollout
```bash
kb rollout status deployment/fastapi -n danetutorial
kb get pods -n danetutorial -w
```

### 5. Verify Update
```bash
kb logs <new-fastapi-pod-name> -n danetutorial
```

Visit `https://dane.anvilcloud.rcac.purdue.edu/dane` to verify changes are live.

## Quick Reference Commands

**Check deployment status:**
```bash
kb get deployments -n danetutorial
kb describe deployment fastapi -n danetutorial
kb describe deployment mongodb -n danetutorial
```

**Check pod status:**
```bash
kb get pods -n danetutorial
kb describe pod <pod-name> -n danetutorial
```

**Check services:**
```bash
kb get svc -n danetutorial
kb describe svc fastapi-svc -n danetutorial
```

**Check ingress:**
```bash
kb get ingress -n danetutorial
kb describe ingress fastapi-ingress -n danetutorial
```

**View logs:**
```bash
kb logs <pod-name> -n danetutorial
kb logs <pod-name> -n danetutorial -f  # Follow logs in real-time
```

**Rollback if needed:**
```bash
kb rollout undo deployment/fastapi -n danetutorial
kb rollout history deployment/fastapi -n danetutorial
```

**Restart deployment:**
```bash
kb rollout restart deployment/fastapi -n danetutorial
kb rollout restart deployment/mongodb -n danetutorial
```

**Force delete a stuck pod:**
```bash
kb delete pod <pod-name> -n danetutorial --force --grace-period=0
```

**MongoDB commands:**
```bash
# Check MongoDB pod
kb get pods -n danetutorial | grep mongodb

# View MongoDB logs
kb logs <mongodb-pod-name> -n danetutorial

# Access MongoDB shell
kb exec -it <mongodb-pod-name> -n danetutorial -- mongosh -u admin -p password123

# View saved entries in database
kb exec -it <mongodb-pod-name> -n danetutorial -- mongosh -u admin -p password123 --eval "use biotools; db.dane_entries.find().pretty()"

# Delete all entries (for testing)
kb exec -it <mongodb-pod-name> -n danetutorial -- mongosh -u admin -p password123 --eval "use biotools; db.dane_entries.deleteMany({})"
```

## Troubleshooting

**ImagePullBackOff error:**
- Verify image exists on Docker Hub: `docker pull wintermutant/twopart-example:v0.0.1`
- Check image was built for linux/amd64 platform
- Verify deployment YAML has correct image name and tag
- Check pod events: `kb describe pod <pod-name> -n danetutorial`

**Pod not starting:**
- Check logs: `kb logs <pod-name> -n danetutorial`
- Check events: `kb describe pod <pod-name> -n danetutorial`
- Check if image exists and is correct

**Old version still showing on website:**
- Verify new image was pushed: `docker pull <your-image>`
- Check pods are running new image: `kb describe pod <pod-name> -n danetutorial | grep Image`
- Force restart: `kb rollout restart deployment/fastapi -n danetutorial`
- Clear browser cache or try incognito mode
- Check ingress is routing correctly: `kb describe ingress fastapi-ingress -n danetutorial`

**MongoDB connection issues:**
- Verify MongoDB is running: `kb get pods -n danetutorial | grep mongodb`
- Check MongoDB logs: `kb logs <mongodb-pod-name> -n danetutorial`
- Verify the service is available: `kb get svc mongodb -n danetutorial`
- Check FastAPI logs for connection errors: `kb logs <fastapi-pod-name> -n danetutorial`
- Verify pods can resolve MongoDB service: `kb exec -it <fastapi-pod-name> -n danetutorial -- ping mongodb`

**Form not saving data:**
- Check that MongoDB pod is running: `kb get pods -n danetutorial`
- Look at FastAPI pod logs for database errors: `kb logs <fastapi-pod-name> -n danetutorial`
- Verify the MONGO_URI environment variable: `kb describe pod <fastapi-pod-name> -n danetutorial | grep MONGO_URI`
- Test MongoDB connection from within the FastAPI pod:
  ```bash
  kb exec -it <fastapi-pod-name> -n danetutorial -- python -c "from pymongo import MongoClient; client = MongoClient('mongodb://admin:password123@mongodb:27017/'); print(client.server_info())"
  ```

**Ingress not routing traffic:**
- Check ingress exists: `kb get ingress -n danetutorial`
- Verify backend service: `kb describe ingress fastapi-ingress -n danetutorial`
- Check service endpoints: `kb get endpoints fastapi-svc -n danetutorial`
- Verify pods are ready: `kb get pods -n danetutorial`
