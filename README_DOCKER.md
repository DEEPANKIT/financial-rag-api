# Docker Deployment Instructions

## Prerequisites

- Install [Docker](https://www.docker.com/get-started) and [Docker Compose](https://docs.docker.com/compose/install/)

## How to Build and Run

1. **Clone or unzip the project folder**
2. **(Optional) Set environment variables**
   - If you use secrets (e.g., API keys), create a `.env` file in the project root.
3. **Build and start all services:**
   ```sh
   docker-compose build
   docker-compose up -d
   ```
4. **Access the app:**
   - Backend (FastAPI): http://localhost:8000/docs
   - Frontend (Streamlit): http://localhost:8501
5. **Stop all services:**
   ```sh
   docker-compose down
   ```

## How to Share

- Zip the entire project folder (excluding venv/ and other large files)
- Send the zip file to your mentor
- Ask them to follow the above steps
