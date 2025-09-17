# README — Physical Training Coach

> Conversational RAG-Application für Trainingsauswahl, -alternativen und -anleitungen – mit Monitoring & Evaluation.

## Inhaltsverzeichnis
- [Überblick](#überblick)
- [Features](#features)
- [Architektur](#architektur)
- [Datensatz](#datensatz)
- [Technologien](#technologien)
- [Voraussetzungen](#voraussetzungen)
- [Setup](#setup)
  - [Umgebungsvariablen](#umgebungsvariablen)
  - [Dependencies (Pipenv)](#dependencies-pipenv)
  - [Datenbank initialisieren](#datenbank-initialisieren)
- [Anwendung starten](#anwendung-starten)
  - [Mit Docker Compose (empfohlen)](#mit-docker-compose-empfohlen)
  - [Lokal (Host) + Docker für Services](#lokal-host--docker-für-services)
  - [Nur Docker (ohne Compose)](#nur-docker-ohne-compose)
- [API & Nutzung](#api--nutzung)
  - [CLI](#cli)
  - [Requests / Testskript](#requests--testskript)
  - [cURL](#curl)
- [Monitoring (Grafana)](#monitoring-grafana)
- [Experimente & Evaluation](#experimente--evaluation)
- [Troubleshooting](#troubleshooting)
- [Projektstruktur](#projektstruktur)

---

## Überblick
**Physical Training Coach** ist eine RAG-Anwendung (Retrieval-Augmented Generation), die Nutzer:innen bei der Trainingsgestaltung unterstützt. Sie empfiehlt Übungen, schlägt Alternativen vor und liefert klare Schritt-für-Schritt-Anleitungen – ohne in PDFs, Foren oder Blogs wühlen zu müssen.

## Features
- **Exercise Selection:** Empfehlungen nach Aktivitätstyp, Zielmuskeln oder verfügbarem Equipment.  
- **Exercise Replacement:** Geeignete Alternativen zu einer Übung.  
- **Exercise Instructions:** Präzise Ausführungshinweise.  
- **Conversational API:** Fragen stellen, Antworten erhalten – simpel und schnell.  
- **Monitoring:** Metriken & Feedback in Grafana.  
- **Reproducible Stack:** Docker/Compose, Pipenv, klar definierte Env-Vorgaben.

## Architektur
- **API:** Flask (HTTP-Endpoints `/question`, `/feedback`)  
- **Retrieval:** In-Memory-Volltextsuche via *Minsearch* (Ingestion beim App-Start)  
- **LLM:** OpenAI (konfigurierbarer Model-Name)  
- **Persistenz/Logs:** PostgreSQL (Conversations, Feedback, Metriken)  
- **Monitoring:** Grafana Dashboard (Initialisierung per Script)

~~~
Client ──HTTP──> Flask API ──> RAG (Minsearch + LLM)
                          └─> Postgres (Logs/Feedback)
Grafana <── PostgreSQL (Panels/Dashboards)
~~~

## Datensatz
Der Datensatz umfasst **Übungen samt Metadaten**:
- **Exercise Name** (z. B. Push-Ups, Squats)  
- **Type of Activity** (Strength, Mobility, Cardio)  
- **Type of Equipment** (Bodyweight, Dumbbells, Kettlebell, …)  
- **Body Part** (Upper Body, Core, Lower Body)  
- **Type** (Push, Pull, Hold, Stretch, …)  
- **Muscle Groups Activated** (Pectorals, Triceps, Quadriceps, …)  
- **Instructions** (Schritt-für-Schritt-Anleitung)

> Erzeugt mit ChatGPT, **157 Records**. Datei: [`data/data.csv`](data/data.csv). Diese Daten bilden die Grundlage für Empfehlungen & Anleitungen.

## Technologien
- **Python 3.12**  
- **Docker & Docker Compose** für Containerisierung  
- **Minsearch** (In-Memory-Search)  
- **Flask** (API)  
- **PostgreSQL** (Storage für Logs/Feedback)  
- **Grafana** (Monitoring)  
- **OpenAI** (LLM)

## Voraussetzungen
- Docker & Docker Compose v2 (`docker compose …`)  
- Python 3.12 + Pipenv  
- OpenAI API-Key

## Setup

### Umgebungsvariablen
Wir nutzen `direnv` oder alternativ eine `.env`/`.envrc`.

1. `direnv` installieren (Ubuntu):  
   ~~~bash
   sudo apt install direnv
   echo 'eval "$(direnv hook bash)"' >> ~/.bashrc
   ~~~
2. `.envrc_template` → `.envrc` kopieren und Schlüssel eintragen.  
3. Für OpenAI am besten ein **eigenes Projekt + separater Key** nutzen.  
4. Env laden:  
   ~~~bash
   direnv allow
   ~~~

Wichtige Variablen:
- `OPENAI_API_KEY`
- `POSTGRES_HOST` (z. B. `localhost` oder Compose-Service-Name)
- `TZ` (z. B. `Europe/Berlin`)
- Optional: `DATA_PATH` (Standard: `data/data.csv`)

### Dependencies (Pipenv)
~~~bash
pip install pipenv
pipenv install --dev
~~~

### Datenbank initialisieren
Postgres starten und Schema anlegen.

**Postgres via Compose:**
~~~bash
docker compose up -d postgres
~~~

**DB-Prep-Script ausführen:**
~~~bash
pipenv shell
cd fitness_assistant

export POSTGRES_HOST=localhost
python db_prep.py
~~~

**Inhalt prüfen (optional):**
~~~bash
pipenv run pgcli -h localhost -U your_username -d course_assistant -W
# Im Prompt:
\d conversations;
select * from conversations;
~~~

## Anwendung starten

### Mit Docker Compose (empfohlen)
~~~bash
docker compose up
~~~
Damit starten App, Postgres und Grafana (je nach Compose-Datei). Die App lauscht standardmäßig auf `http://localhost:5000`.

### Lokal (Host) + Docker für Services
Nur Services starten:
~~~bash
docker compose up -d postgres grafana
~~~

Falls zuvor alles lief:
~~~bash
docker compose stop app
~~~

App lokal starten:
~~~bash
pipenv shell
cd fitness_assistant

export POSTGRES_HOST=localhost
python app.py
~~~

### Nur Docker (ohne Compose)
Image bauen & laufen lassen:
~~~bash
docker build -t fitness-assistant .
docker run -it --rm \
  --network="fitness-assistant_default" \
  --env-file=".env" \
  -e OPENAI_API_KEY=${OPENAI_API_KEY} \
  -e DATA_PATH="data/data.csv" \
  -p 8000:8000 \
  fitness-assistant
~~~

## API & Nutzung

### CLI
Interaktive CLI auf Basis von `questionary`:
~~~bash
pipenv run python cli.py
~~~

Zufallsfrage aus Ground-Truth:
~~~bash
pipenv run python cli.py --random
~~~

### Requests / Testskript
~~~bash
pipenv run python test.py
~~~

### cURL
~~~bash
URL=http://localhost:8000
QUESTION="Is the Lat Pulldown considered a strength training activity, and if so, why?"
DATA='{"question":"'"${QUESTION}"'"}'

curl -X POST -H "Content-Type: application/json" -d "${DATA}" ${URL}/question
~~~

Antwortbeispiel:
~~~json
{
  "answer": "Yes, the Lat Pulldown is considered a strength training activity. ...",
  "conversation_id": "4e1cef04-bfd9-4a2c-9cdd-2771d8f70e4d",
  "question": "Is the Lat Pulldown considered a strength training activity, and if so, why?"
}
~~~

Feedback senden:
~~~bash
ID="4e1cef04-bfd9-4a2c-9cdd-2771d8f70e4d"
FEEDBACK_DATA='{"conversation_id":"'"${ID}"'","feedback":1}'

curl -X POST -H "Content-Type: application/json" -d "${FEEDBACK_DATA}" ${URL}/feedback
~~~

## Monitoring (Grafana)
Grafana unter [http://localhost:3000](http://localhost:3000)  
Login: `admin` / Passwort: `admin` (beim ersten Login Passwort setzen)

**Dashboards** (Beispiele):
1. **Last 5 Conversations (Table)**  
2. **+1/-1 (Pie Chart)**  
3. **Relevancy (Gauge)**  
4. **OpenAI Cost (Time Series)**  
5. **Tokens (Time Series)**  
6. **Model Used (Bar Chart)**  
7. **Response Time (Time Series)**

**Initialisierung:**
~~~bash
pipenv shell
cd grafana

# sicherstellen, dass POSTGRES_HOST korrekt ist
env | grep POSTGRES_HOST

python init.py
~~~

## Experimente & Evaluation
Notebooks im Ordner [`notebooks`](notebooks/):

- `rag-test.ipynb`: RAG-Flow & Retrieval-Evaluation  
- `evaluation-data-generation.ipynb`: Ground-Truth-Datengenerierung

**Retrieval (Minsearch, Baseline):**
- Hit Rate: **94 %**
- MRR: **82 %**

**Tuned Boosting:**
- Hit Rate: **94 %**
- MRR: **90 %**

Beste Boosts:
~~~python
boost = {
  'exercise_name': 2.11,
  'type_of_activity': 1.46,
  'type_of_equipment': 0.65,
  'body_part': 2.65,
  'type': 1.31,
  'muscle_groups_activated': 2.54,
  'instructions': 0.74
}
~~~

**RAG-Antwortqualität (LLM-as-a-Judge, n=100):**
- *gpt-4o-mini*: 83 % RELEVANT / 15 % PARTLY / 1.5 % NON  
- *gpt-4o*: 84 % RELEVANT / 15 % PARTLY / 1 % NON  
→ Entscheidung für **gpt-4o-mini** (ähnliche Qualität, geringere Kosten).

## Troubleshooting
- **Zeit/Zeitzone stimmt nicht (WSL/Docker):**
  ~~~bash
  docker run ubuntu date
  ~~~
  Abweichung? In WSL:
  ~~~bash
  sudo apt install -y ntpdate
  sudo ntpdate time.windows.com
  ~~~
  `TZ` in `.env` setzen (z. B. `Europe/Berlin`). Logs zeigen UTC & lokale Zeit.

- **Port belegt / App startet nicht:**  
  Prüfe `:8000` (App), `:3000` (Grafana), `:5432`/`55432` (Postgres Port-Mapping).  
  ~~~bash
  lsof -i :5000
  ~~~

- **Grafana “connection refused” zur DB:**  
  In Compose **Service-Name + Container-Port** nutzen (z. B. `postgres:5432`), **nicht** `127.0.0.1:55432`.

- **OpenAI Key fehlt:**  
  `OPENAI_API_KEY` in `.envrc`/`.env` setzen, `direnv allow`, App neu starten.

## Projektstruktur
~~~
.
├─ data/
│  └─ data.csv
├─ pt_coach/
│  ├─ app.py          # Flask API
│  ├─ rag.py          # RAG-Logik, Ingestion-Trigger
│  ├─ ingest.py       # Daten in Minsearch laden
│  ├─ minsearch.py    # In-Memory-Suche
│  ├─ db.py           # Postgres-Logging
│  └─ db_prep.py      # DB-Setup/Schema
├─ grafana/
│  ├─ init.py         # Datasource+Dashboard anlegen
│  └─ dashboard.json  # Dashboard (LLM Zoomcamp)
├─ notebooks/
│  ├─ rag-test.ipynb
│  └─ evaluation-data-generation.ipynb
├─ cli.py
├─ test.py
├─ docker-compose.yml
└─ README.md
~~~