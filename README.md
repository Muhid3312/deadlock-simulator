# Deadlock Detection & Avoidance Tool

A Python-based application for operating system deadlock analysis and resource management.


## Project Screenshot

![Deadlock Detection & Avoidance Tool](deadlock-simulator.png)

## Features

### Core Algorithms
- **Banker's Safety Algorithm** with intelligent process selection priority:
  1. Smallest total Need
  2. Largest total Allocation (tie-breaker)
  3. Lowest process index
- **Resource-Request Algorithm** — simulates granting a request and checks whether the resulting state remains safe
- **Deadlock Detection Algorithm** (multiple-instance resources)
- Automatic calculation of **Need = Max − Allocation** and **Available = Total − Σ Allocation**
- **Wait-for Graph** construction + cycle detection
- **Recovery Suggestion** — greedy termination of deadlocked processes (most resources held first)

### Visualization
- **Resource Allocation Graph (RAG)**
  - Circles = processes
  - Rectangles = resource types (filled dots = allocated instances, hollow dots = free instances)
  - Red solid arrows = assignment edges (R → P)
  - Yellow dashed arrows = request edges (P → R)
  - Numbers on arrows show unit counts
- **Wait-for Graph**
- Deadlocked processes highlighted with red circles

### Interactive GUI
- Clean modern Tkinter interface with light theme
- Live-updating matrices (Total, Allocation, Max claim, Pending Request)
- Auto-calculated Available and Need grids (read-only)
- Adjustable number of processes (1–10) and resource types (1–10)
- Built-in example scenarios:
  - Safe state (Banker's)
  - Unsafe state (Banker's)
  - Deadlock detection
- Step-by-step textual explanation of every algorithm run
- Color-coded result badges (`SAFE` / `UNSAFE` / `DEADLOCK` / `REQUEST GRANTED` / etc.)
- Save / Load scenarios as JSON

### Other Practical Features
- Input validation (negative values, Max ≥ Allocation, no over-allocation, etc.)
- Clear error messages via dialog boxes
- Scrollable input panels and resizable window## Features

### Core Algorithms
- **Banker's Safety Algorithm** with intelligent process selection priority:
  1. Smallest total Need
  2. Largest total Allocation (tie-breaker)
  3. Lowest process index
- **Resource-Request Algorithm** — simulates granting a request and checks whether the resulting state remains safe
- **Deadlock Detection Algorithm** (multiple-instance resources)
- Automatic calculation of **Need = Max − Allocation** and **Available = Total − Σ Allocation**
- **Wait-for Graph** construction + cycle detection
- **Recovery Suggestion** — greedy termination of deadlocked processes (most resources held first)

### Visualization
- **Resource Allocation Graph (RAG)**
  - Circles = processes
  - Rectangles = resource types (filled dots = allocated instances, hollow dots = free instances)
  - Red solid arrows = assignment edges (R → P)
  - Yellow dashed arrows = request edges (P → R)
  - Numbers on arrows show unit counts
- **Wait-for Graph**
- Deadlocked processes highlighted with red circles

### Interactive GUI
- Clean modern Tkinter interface with light theme
- Live-updating matrices (Total, Allocation, Max claim, Pending Request)
- Auto-calculated Available and Need grids (read-only)
- Adjustable number of processes (1–10) and resource types (1–10)
- Built-in example scenarios:
  - Safe state (Banker's)
  - Unsafe state (Banker's)
  - Deadlock detection
- Step-by-step textual explanation of every algorithm run
- Color-coded result badges (`SAFE` / `UNSAFE` / `DEADLOCK` / `REQUEST GRANTED` / etc.)
- Save / Load scenarios as JSON

### Other Practical Features
- Input validation (negative values, Max ≥ Allocation, no over-allocation, etc.)
- Clear error messages via dialog boxes
- Scrollable input panels and resizable window

## How to Run

```bash
python app.py
```

## Download

Get the `.exe` file from the Releases section of this repository.
