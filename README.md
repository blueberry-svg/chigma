# TASKR — Professional To-Do App

A sleek, dark-themed task management web app built with Flask + vanilla HTML/CSS/JS.
Data persists in a Docker volume across container restarts.

## Quick Start

### Docker (recommended)
docker compose up --build -d
App available at: http://localhost:5000

### Local dev
pip install -r requirements.txt
mkdir -p /data
python app.py

## Folder Structure
todo-app/
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
└── static/
    └── index.html