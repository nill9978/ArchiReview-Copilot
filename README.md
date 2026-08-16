# ArchiReview Copilot v9

**Evidence-Informed Architectural Layout Generation, Evaluation, and Optimization**

ArchiReview Copilot is an independent research prototype for exploring how transparent computational methods can support architectural layout decision-making.

The system encodes project requirements such as room areas, required and unwanted adjacencies, zoning, daylight needs, privacy relationships, and circulation priorities. It can generate schematic layout alternatives, evaluate their performance, and rank courtyard-based candidates using designer-defined weights.

## Current Prototype

### 1. Schematic Layout Generation
The prototype generates three spatial organization strategies:

- **Spine**
- **Courtyard**
- **Cluster**

These diagrams are schematic research outputs rather than construction-ready floor plans.

### 2. Evidence-Informed Garden Logic
For the elderly-community demonstration case, the Productive Garden is no longer treated as an isolated residual space.

The current spatial hypothesis:

- integrates the **Productive Garden** with the **Shared Garden**;
- places productive horticultural activity close to the **Community Workshop** where the typology permits;
- keeps outdoor access connected to the primary resident circulation system;
- distinguishes active horticultural use from passive and social garden use.

These relationships are **evidence-informed design hypotheses**, not universal regulatory or clinical standards.

### 3. Transparent Layout Evaluation
Alternatives are evaluated using explicit criteria including:

- required adjacency satisfaction;
- avoid-adjacency and privacy conflicts;
- zoning logic;
- circulation efficiency;
- approximate resident walking distance;
- approximate staff/nurse walking distance;
- daylight-related requirements.

### 4. Multi-Criteria Optimization
The **Optimizer** generates multiple courtyard room-order candidates using a reproducible randomized search.

Each candidate is scored according to designer-controlled priorities such as:

- Adjacency
- Privacy
- Zoning
- Social / Garden-Workshop relationship
- Walking / Circulation
- Daylight proxy

The system then ranks the alternatives and presents the top candidates.

A higher score means that a layout performs better **under the currently encoded criteria and weights**. It does not represent a universally optimal architectural solution.

## Method

**Requirements → Constraint Encoding → Candidate Generation → Multi-Criteria Evaluation → Ranking → Designer Review**

The prototype follows a **human-in-the-loop** approach. The designer defines priorities, adjusts criterion weights, compares trade-offs, and selects among alternatives rather than accepting a single automated design decision.

## Run Locally

```bash
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

## Main Interface

- **⚖️ Compare A/B/C**
- **📐 Generated Plans**
- **🧠 Optimizer**
- **📚 Evidence Logic**

## Research Scope

This prototype currently uses transparent rule-based evaluation and reproducible randomized search.

It is **not**:

- a building-code compliance checker;
- a construction-ready BIM authoring tool;
- a machine-learning model;
- a claim of global mathematical optimality.

Potential future work includes constraint programming, evolutionary optimization, Pareto-based multi-objective search, BIM integration, and empirical evaluation with architects.

## Demonstration Data

The elderly-community program, room areas, constraints, and weighting values included in the repository are **illustrative demonstration data** and should not be interpreted as universal design standards.

## Author

**Niloufar Masoumzadeh**  
Architecture · Computational Design · BIM · Human-Centred Design

## Status

Research prototype · 2026
