<div align="center">

<img src="static/assets/images/atlas.svg" width="100" alt="Atlas Chess Logo">

# Atlas Chess

### A Chess Engine Built from Scratch in Python

Explore the intersection of artificial intelligence, game theory,
and algorithm optimization through a custom chess engine.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-black?logo=flask)
![PyPy](https://img.shields.io/badge/PyPy-Compatible-193440)
![Tests](https://img.shields.io/badge/Tests-43%20Passing-success)
![Engine](https://img.shields.io/badge/Engine-Atlas02-D4AF37)

</div>

---
![Atlas Chess Interface](docs/images/preview.png)
## Overview

Atlas Chess is a chess application powered by a custom chess engine
developed entirely in Python.

The project explores classical artificial intelligence techniques,
adversarial search, efficient board representation, and computational
performance optimization.

The engine implements its own chess rules, move generation, position
evaluation, and search algorithms without relying on an external
chess engine for move selection.

## Features

### Chess Engine

- Iterative Deepening
- Alpha-Beta Pruning
- Quiescence Search
- Transposition Table
- Incremental Zobrist Hashing
- Incremental Position Evaluation
- MVV-LVA Capture Ordering
- Killer Move Heuristic
- History Heuristic
- Time Management
- Optimized Legal Move Generation

### Chess Rules

- Legal move validation
- Check and checkmate detection
- Stalemate detection
- Castling
- En passant
- Pawn promotion
- Repetition detection
- Move execution and undo

### User Interface

- Interactive chessboard
- Drag-and-drop piece movement
- Legal move indicators
- Move history and navigation
- Position evaluation bar
- PGN export
- Sound effects
- Responsive dark interface
- Four difficulty levels

## Engine Architecture

```mermaid
flowchart TD
    A[Web Interface] --> B[Flask API]
    B --> C[Game State]
    B --> D[Atlas02 Engine]
    D --> E[Iterative Deepening]
    E --> F[Alpha-Beta Search]
    F --> G[Move Ordering]
    F --> H[Transposition Table]
    F --> I[Quiescence Search]
    H --> J[Zobrist Hashing]
    I --> K[Incremental Evaluation]
    F --> C
    C --> L[Legal Move Generation]
```

## Search and Optimization

| Technique | Purpose |
|---|---|
| Alpha-Beta Pruning | Eliminate unnecessary branches |
| Iterative Deepening | Improve move ordering and manage search time |
| Quiescence Search | Reduce tactical horizon effects |
| Transposition Table | Reuse previously searched positions |
| Zobrist Hashing | Efficiently identify board positions |
| Incremental Evaluation | Avoid full position evaluation after every move |
| MVV-LVA | Prioritize promising captures |
| Killer Moves | Reuse successful quiet cutoff moves |
| History Heuristic | Prioritize historically effective moves |

## Difficulty Levels

| Level | Maximum Depth | Time Budget per Move |
|---|---:|---:|
| Easy | 3 | 0.5 s |
| Medium | 5 | 2 s |
| Hard | 7 | 5 s |
| Expert | 9 | 10 s |

The engine uses iterative deepening and retains the last fully
completed search result when the time budget expires.

The actual search depth depends on position complexity and hardware.

## Performance Benchmarks

### Testing Environment

- **CPU** — Intel Core i5-8365U
- **RAM** — 16 GB
- **OS** — Windows 11
- **CPython** — 3.13.3
- **PyPy** — 7.3.21 (Python 3.11.15)

### Search Optimization Results

Fixed-depth search at depth 5 using CPython.
Results represent median execution times across three runs.

| Position | Before | After | Time Reduction |
|---|---:|---:|---:|
| King's Pawn Opening | 1.4055 s | 0.9585 s | 31.8% |
| Queen's Gambit | 1.9712 s | 1.8313 s | 7.1% |
| Ruy Lopez | 5.1640 s | 2.9851 s | 42.2% |
| **Total** | **8.5408 s** | **5.7749 s** | **32.4%** |

The optimized search preserved the selected moves and evaluation
scores across these three benchmark positions.

### PyPy Performance

Fixed-depth search at depth 6 with the transposition table enabled.

| Position | Nodes | Time | Nodes/s |
|---|---:|---:|---:|
| King's Pawn Opening | 107,646 | 3.77 s | 28,552 |
| Queen's Gambit | 188,454 | 5.64 s | 33,404 |
| Ruy Lopez | 321,608 | 9.91 s | 32,441 |

PyPy benefits from JIT warm-up during repeated searches.

Benchmark results are hardware-dependent and do not represent
an official chess strength rating.

## Project Structure

| Directory | Responsibility |
|---|---|
| `app.py` | Flask application and API endpoints |
| `backend/core/` | Game state, chess rules, geometry and hashing |
| `backend/engine/` | Search algorithms and time management |
| `backend/evaluation/` | Position evaluation and piece-square tables |
| `backend/atlas_view.py` | Game state presentation and notation |
| `static/css/` | Interface styling |
| `static/js/` | Client-side game interactions |
| `static/assets/` | Chess pieces, images and sounds |
| `templates/` | HTML templates |
| `tests/` | Automated tests and performance benchmarks |

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Amineaitsaleh/mychess.git
cd mychess
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000)
in your browser.

## Testing

Atlas02 includes 43 automated tests covering chess rules,
search behavior, hashing consistency, time management,
and API integration.

Run the complete test suite.

```bash
python -m unittest discover -s tests -t . -v
```

### Performance Benchmarks

```bash
python -m tests.test_speed --bench --depth 5 --runs 5
```

### Search Optimization Comparison

```bash
python -m tests.test_search --bench --depth 5
```

### Time Management

```bash
python -m tests.test_time --bench
```

## Technology Stack

| Component | Technology |
|---|---|
| Chess Engine | Python |
| Backend | Flask |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Runtime | CPython / PyPy |
| Testing | unittest |
| Version Control | Git and GitHub |

## Development Roadmap

### Atlas02 — Classical Chess Engine

- [x] Custom chess rules and move generation
- [x] Alpha-Beta search
- [x] Iterative deepening
- [x] Quiescence search
- [x] Transposition table
- [x] Incremental Zobrist hashing
- [x] Incremental evaluation
- [x] Advanced move ordering
- [x] Time management
- [x] Interactive web interface
- [x] Automated testing and benchmarks

### Atlas03 — Neural Evaluation

- [ ] NNUE-inspired evaluation architecture
- [ ] Chess position dataset preparation
- [ ] Neural network training
- [ ] Incremental neural inference
- [ ] Classical vs neural evaluation comparison
- [ ] Engine strength testing

### Future Improvements

- [ ] Universal Chess Interface (UCI)
- [ ] Opening book integration
- [ ] Automated engine tournaments
- [ ] Continuous integration
- [ ] Advanced search pruning techniques

## Author

**Amine Ait Saleh**

Master's Student in Artificial Intelligence
Faculty of Sciences Semlalia — Marrakech, Morocco

[GitHub Profile](https://github.com/Amineaitsaleh)

---

<div align="center">

**Atlas Chess — Built from scratch, one move at a time.**

</div>