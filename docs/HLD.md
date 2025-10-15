# High-Level Design: AI-Powered Image Editing System with Iterative Refinement

## 1. System Overview

An intelligent image editing system that translates naive user prompts into high-quality image edits through iterative prompt refinement, visual validation, and feedback-based optimization.

**Core Capabilities:**

- Natural language image editing
- Automated prompt engineering using DSPy
- Visual quality assurance with alignment scoring
- Self-correcting iterative refinement loop
- Hybrid human-AI scoring mechanism

---

## 2. Architecture Components

### 2.1 Core Modules

```bash
┌─────────────────────────────────────────────────────────────┐
│                        USER INTERFACE                       │
└───────────────────────────────┬─────────────────────────────┘
                                │
                    ┌───────────▼──────────┐
                    │  Orchestration Layer │
                    └───────────┬──────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
┌───────▼────────┐   ┌─────────▼────────┐   ┌─────────▼────────┐
│  Image Analysis│   │ Prompt Generation│   │  Image Editing   │
│    Module      │   │     Module       │   │     Module       │
│  (Gemma3 VLM)  │   │     (DSPy)       │   │    (ComfyUI)     │
└───────┬────────┘   └─────────┬────────┘   └─────────┬────────┘
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                │
                    ┌───────────▼──────────┐
                    │  Validation & Scoring│
                    │       Module         │
                    └───────────┬──────────┘
                                │
                    ┌───────────▼──────────┐
                    │   Metadata Storage   │
                    │      (Database)      │
                    └──────────────────────┘
```

---

## 3. Component Details

### 3.1 Image Analysis Module

**Technology:** Gemma3 VLM  
**Purpose:** Visual understanding and entity extraction

**Inputs:**

- Original image
- Edited image (for validation)

**Outputs:**

```json
{
  "entities": [
    {
      "index": 0,
      "position": {"x": 120, "y": 340},
      "entity_type": "Person",
      "shape": "Rectangle",
      "color_hex": "#A3B2C1",
      "description": "Man wearing blue shirt"
    }
  ],
  "scene_description": "Overall scene context"
}
```

---

### 3.2 Prompt Generation Module

**Technology:** DSPy (Chain-of-Thought + Refinement)

#### 3.2.1 Initial Generation (ChainOfThought)

**Inputs:**

- Naive user prompt
- Image description from VLM

**Process:**

```python
DSPy.ChainOfThought(
  input: {user_prompt, image_description}
) → {positive_prompt_v0, negative_prompt_v0}
```

#### 3.2.2 Iterative Refinement Loop

**Process:**

```python
FOR n = 1 to N_iterations:
  DSPy.Refine(
    input: {
      naive_prompt,
      image_description,
      positive_prompt_(n-1),
      negative_prompt_(n-1)
    }
  ) → {positive_prompt_n, negative_prompt_n}
```

**Outputs:**

- Refined positive prompt
- Refined negative prompt

---

### 3.3 Image Editing Module

**Technology:** ComfyUI Pipeline

**Inputs:**

- Original image
- Final positive prompt
- Final negative prompt

**Process:**

- Executes ComfyUI workflow
- Applies diffusion-based editing

**Output:**

- Edited image (k-th iteration)

---

### 3.4 Validation & Scoring Module

#### 3.4.1 Delta Analysis

**Process:**

1. Compare original vs edited image descriptions
2. Calculate entity preservation metrics
3. Assess mutation alignment with prompts

**Metrics:**

```python
Alignment Score = (
  entities_preserved_score +
  intended_mutations_score +
  prompt_adherence_score
) / 3
```

#### 3.4.2 Iterative Correction Loop

```python
WHILE alignment_score < 60% AND k < 10:
  k = k + 1
  Re-edit image with:
    - Original image reference
    - k-th iteration context
    - Enhanced prompts based on delta
  
  IF alignment_score >= 90%:
    BREAK
```

#### 3.4.3 Final Scoring

**Hybrid Scoring Model:**

```python
Final Score = (Intrinsic Score × 0.45) + (Human Rating × 0.55)
```

- **Intrinsic Score:** Automated alignment metrics
- **Human Rating:** User feedback (1-5 scale)

---

## 4. Data Flow Diagram

```bash
┌──────────┐
│  User    │
│  Input   │
└────┬─────┘
     │ (Naive Prompt + Image)
     ▼
┌─────────────────┐
│ Image Descriptor│◄──────┐
│   (Gemma3 VLM)  │       │
└────┬────────────┘       │
     │ (Structured        │
     │  Description)      │
     ▼                    │
┌─────────────────┐       │
│ DSPy CoT        │       │
│ Initial Gen     │       │
└────┬────────────┘       │
     │ (P0, N0)           │
     ▼                    │
┌─────────────────┐       │
│ DSPy Refine     │       │
│ Loop (n times)  │       │
└────┬────────────┘       │
     │ (Pn, Nn)           │
     ▼                    │
┌─────────────────┐       │
│ ComfyUI         │       │
│ Image Editing   │       │
└────┬────────────┘       │
     │ (Edited Image)     │
     ├────────────────────┘
     │ (Re-describe)
     ▼
┌─────────────────┐
│ Delta Analysis  │
│ & Alignment     │
└────┬────────────┘
     │
     ├─── Score < 60%? ──► Loop (k < 10)
     │
     ├─── Score ≥ 90%? ──► Continue
     │
     ▼
┌─────────────────┐
│ User Review     │
│ & Rating        │
└────┬────────────┘
     │ (Human Score)
     ▼
┌─────────────────┐
│ Final Scoring   │
│ & Metadata DB   │
└─────────────────┘
```

---

## 5. Key Algorithms & Processes

### 5.1 Alignment Scoring Algorithm

```python
alignment_score = calculate_alignment(
  original_entities,
  edited_entities,
  positive_prompt,
  negative_prompt
)

metrics = {
  'preserved_entities': % of entities unchanged,
  'intended_changes': % mutations matching positive prompt,
  'avoided_changes': % entities NOT in negative prompt,
  'unintended_mutations': % unexpected changes
}

alignment_score = weighted_average(metrics)
```

### 5.2 Iterative Refinement Strategy

- **Threshold Gates:** 60% (retry), 90% (success)
- **Max Iterations:** 10 (k=0 to k=10)
- **Context Accumulation:** Each iteration uses full history
- **Early Stopping:** Exit on 90%+ alignment

---

## 6. Technology Stack

| Layer | Technology |
|-------|-----------|
| **VLM** | Gemma3 Vision Language Model |
| **Prompt Engineering** | DSPy (ChainOfThought, Refinement) |
| **Image Generation** | ComfyUI Pipeline |
| **Orchestration** | Python-based workflow |
| **Storage** | Relational/NoSQL DB (metadata only) |
| **API Layer** | REST/GraphQL |

---

## 7. Database Schema (Metadata)

### 7.1 Execution Metadata Table

```sql
execution_runs (
  execution_id UUID PRIMARY KEY,
  user_id UUID,
  naive_prompt TEXT,
  timestamp TIMESTAMP,
  
  -- Image descriptions (no images stored)
  original_description JSONB,
  final_description JSONB,
  
  -- Prompts
  initial_positive_prompt TEXT,
  initial_negative_prompt TEXT,
  final_positive_prompt TEXT,
  final_negative_prompt TEXT,
  refinement_iterations INT,
  
  -- Scores
  alignment_score FLOAT,
  intrinsic_score FLOAT,
  human_rating FLOAT,
  final_score FLOAT,
  
  -- Validation
  correction_loops INT,
  entities_preserved INT,
  entities_mutated INT,
  mutation_alignment FLOAT
)
```

---

## 8. System Workflow

### Phase 1: Initial Processing

[]. Accept user input (naive prompt + image)
[]. VLM analysis → structured entity description
[]. DSPy CoT → P0, N0 generation

### Phase 2: Refinement

[]. DSPy Refine loop (n iterations) → Pn, Nn

### Phase 3: Execution

[]. ComfyUI pipeline execution → Edited image

### Phase 4: Validation

[]. VLM re-analysis of edited image
[]. Delta calculation & alignment scoring
[]. **If < 60%:** Re-enter editing loop (max 10x)
[]. **If ≥ 90%:** Proceed to user review

### Phase 5: Finalization

[]. User rates output (human score)
[]. Calculate final score (45% intrinsic + 55% human)
[]. Store metadata in database
[]. Discard all images

---

## 9. Key Design Decisions

### 9.1 Quality Assurance

- **Dual VLM passes:** Before and after editing for objective validation
- **Iterative correction:** Up to 10 loops ensures quality convergence
- **Hybrid scoring:** Balances automated metrics with human judgment

### 9.2 Privacy & Storage

- **Image disposal:** All images deleted post-execution
- **Metadata retention:** Only textual metadata persists for learning

### 9.3 Scalability Considerations

- Stateless execution enables horizontal scaling
- Async processing for long-running ComfyUI jobs
- Database partitioning by user_id/timestamp

---

## 10. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| **Alignment Accuracy** | ≥ 90% before user delivery |
| **Max Iterations** | 10 correction loops |
| **Scoring Weight** | 45% intrinsic / 55% human |
| **Data Retention** | Metadata only (no images) |
| **Execution Timeout** | Configurable per pipeline |

---

## 11. Future Enhancements

- **A/B Testing:** Compare DSPy refinement strategies
- **User Preference Learning:** Personalized scoring weights
- **Distributed Pipeline:** Multi-GPU ComfyUI execution
- **Real-time Streaming:** Progressive result updates

---

**Document Version:** 1.0  
**Last Updated:** October 14, 2025  
**Status:** Approved for Implementation
