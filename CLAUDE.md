# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a mathematics education graph visualization project that models the Victorian junior secondary mathematics curriculum (Years 7-10) as a directed graph with topic dependencies.

## Key Commands

### Running the Visualization
```bash
python visualise.py
```
This generates an interactive HTML visualization (`math_dependency_graph.html`) using Plotly.

### Python Environment
- Uses a virtual environment located at `venv/`
- Required packages: networkx, numpy, plotly

## Architecture

### Data Structure
The project centers around `vic_math_graph.json` which contains:
- **Nodes**: Mathematical topics with properties:
  - `id`: Unique identifier
  - `name`: Human-readable topic name
  - `strand`: Mathematical category (Number, Algebra, Geometry, Measurement, Statistics, Probability)
  - `year_introduced`: Year level (7-10)
  - `category`: Topic classification (foundations, number_theory, etc.)

- **Edges**: Relationships between topics with types:
  - `prerequisite`: Hard dependency (must be learned first)
  - `corequisite`: Topics typically learned together
  - `reinforcement`: Topics that strengthen each other

### Visualization Components

1. **visualise.py**: Python script using NetworkX and Plotly to create interactive graph visualization
   - Loads graph data from JSON
   - Creates directed graph with color-coded strands and edge types
   - Includes analysis functions for finding paths, prerequisites, and dependencies

2. **visualise.html**: D3.js-based interactive visualization with:
   - Force-directed graph layout
   - Filtering by strand and year level
   - Search functionality
   - Zoom and pan controls
   - Tooltips showing prerequisites and dependencies

## Topic Granularity

Topics are broken down to capture meaningful differences in student performance. For example, fractions are subdivided into:
- Common denominator operations
- Different denominator operations
- Operations with coprime denominators
This granularity maps to actual student learning progression and assessment needs.