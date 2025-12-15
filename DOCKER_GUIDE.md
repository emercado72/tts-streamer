# Docker Deployment Guide

Run TTS Streamer in a Docker container on any machine in your local network.

## Quick Start

### Prerequisites
- Docker installed on target machine
- Docker Compose (optional, but recommended)

### Option 1: Using Docker Compose (Recommended)

```bash
# Build and start the container
docker compose up -d --build

# View logs
docker compose logs -f

# Stop the container
docker compose down
```

### Option 2: Using Docker directly

```bash
# Build the image
docker build -t tts-streamer .

# Run the container
docker run -d \
  --name tts-streamer \
  -p 8080:8080 \
  -v $(pwd)/voices:/app/voices \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/audio:/app/audio \
  --restart unless-stopped \
  tts-streamer

# View logs
docker logs -f tts-streamer

# Stop the container
docker stop tts-streamer
docker rm tts-streamer
```

## Access from Other Devices

Once running, access the TTS interface from any device on your network:

```
http://<MACHINE-IP>:8080
```

To find your machine's IP:
- **macOS**: `ipconfig getifaddr en0`
- **Linux**: `hostname -I`
- **Windows**: `ipconfig` (look for IPv4 Address)

Example: `http://192.168.1.100:8080`

## Management Commands

### View logs
```bash
docker-compose logs -f
# or
docker logs -f tts-streamer
```

### Restart the service
```bash
docker-compose restart
# or
docker restart tts-streamer
```

### Stop the service
```bash
docker-compose down
# or
docker stop tts-streamer
```

### Update the application
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up -d --build
```

### Remove everything
```bash
docker-compose down -v
docker rmi tts-streamer
```

## Volume Mounts

The container mounts three directories to persist data:

- **voices/**: Downloaded voice models (persisted across restarts)
- **models/**: TTS models cache (persisted across restarts)
- **audio/**: Generated audio files (accessible from host)

## Resource Requirements

- **RAM**: 2GB minimum, 4GB recommended
- **CPU**: 2 cores recommended for good performance
- **Disk**: 1-2GB for models and voices

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs

# Check if port 8080 is already in use
lsof -i :8080  # macOS/Linux
netstat -ano | findstr :8080  # Windows
```

### Model download issues
```bash
# Enter the container
docker exec -it tts-streamer bash

# Check models directory
ls -la /app/models

# Manual model download if needed
python -c "from models import build_model; build_model('a')"
```

### Can't access from other devices
- Check firewall rules on host machine
- Verify the container is running: `docker ps`
- Ensure devices are on the same network
- Try accessing from host first: `curl http://localhost:8080`

### Performance issues
- Increase container resources (Docker Desktop → Settings → Resources)
- Use a machine with better CPU
- Consider running on dedicated hardware

## Building for Different Architectures

### For ARM devices (Raspberry Pi, Mac M1/M2)
```bash
docker build --platform linux/arm64 -t tts-streamer .
```

### For x86_64 (Intel/AMD)
```bash
docker build --platform linux/amd64 -t tts-streamer .
```

## Security Notes

- The container runs on port 8080 (HTTP, not HTTPS)
- Suitable for local network use only
- For internet exposure, use reverse proxy with SSL (nginx, Caddy, Traefik)
- No authentication built-in - anyone on network can access

## Next Steps

1. Start the container: `docker-compose up -d`
2. Find your machine's IP: `ipconfig getifaddr en0`
3. Access from phone/tablet: `http://<IP>:8080`
4. Enjoy TTS streaming on any device!
