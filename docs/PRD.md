# Product Requirements Document (PRD)
## AI-Powered Image Editing System with Iterative Refinement - POC

---

## 1. Executive Summary

### 1.1 Problem Statement

Current LLM-based systems (coding, writing, image generation/editing, video production) suffer from critical usability barriers:

1. **Prompt Engineering Burden**: Users must craft precise, technical prompts requiring domain expertise
2. **Iteration Complexity**: Live refinement in production environments is error-prone and time-consuming
3. **Black Box Opacity**: Success/failure remains inexplicable, hindering reproducibility and learning

**Impact**: These barriers limit adoption to power users and create friction in creative workflows.

### 1.2 Solution Overview

An intelligent middleware system that transforms naive, conversational user prompts into production-quality image edits through:

- **Automated Prompt Engineering**: DSPy-powered refinement eliminates manual optimization
- **Visual Validation Loop**: VLM-based quality assurance ensures output fidelity
- **Self-Correcting Architecture**: Iterative refinement converges to 90%+ alignment scores
- **Transparent Metrics**: Hybrid scoring provides explainability and continuous improvement

### 1.3 POC Scope

**In-Scope**: Image editing with ComfyUI backend  
**Out-of-Scope**: Video generation, code synthesis, text generation (future phases)  
**Success Criteria**: 90%+ alignment score on 80% of test cases within 10 iterations

---

## 2. Goals & Objectives

### 2.1 Primary Goals

| Goal | Metric | Target |
|------|--------|--------|
| **Democratize Image Editing** | Users without prompt engineering skills achieve quality results | 80% success rate |
| **Reduce Iteration Time** | Time from naive prompt to acceptable output | < 5 minutes |
| **Ensure Quality** | Alignment between intent and output | ≥ 90% score |
| **Build Learning Dataset** | Metadata collection for model improvement | 100% execution coverage |

### 2.2 Success Metrics

**POC Phase (3 months)**:
- 50 successful editing sessions with diverse prompts
- Average alignment score ≥ 85%
- User satisfaction rating ≥ 4.0/5.0
- < 7 average correction loops per session

---

## 3. User Personas & Use Cases

### 3.1 Primary Persona: "Creative Professional"

**Profile**:
- Graphic designer, content creator, marketing professional
- Familiar with image editing concepts but not prompt engineering
- Needs rapid iteration for client deliverables

**Pain Points**:
- Wastes 40% of time refining prompts instead of creative work
- Inconsistent results from AI tools damage client trust
- Cannot explain to stakeholders why edits succeed/fail

**Goals**:
- Describe edits in natural language: *"Make the sky more dramatic"*
- Receive production-ready outputs in single attempt
- Understand quality metrics for decision-making

### 3.2 Use Cases

#### UC-1: Background Replacement
```
Input: "Replace the background with a mountain landscape"
Image: Portrait photo with plain white background
Expected: Person preserved, background seamlessly replaced
Validation: ≥95% entity preservation for person, new background matches description
```

#### UC-2: Style Transfer
```
Input: "Make this look like a watercolor painting"
Image: Photograph of a street scene
Expected: Artistic style applied while maintaining scene structure
Validation: Core entities (buildings, people) positions preserved, style adhered
```

#### UC-3: Object Removal
```
Input: "Remove the lamppost from the image"
Image: Outdoor scene with lamppost
Expected: Lamppost cleanly removed, background inpainted naturally
Validation: Target entity absent, surrounding entities undisturbed
```

#### UC-4: Attribute Modification
```
Input: "Change the car color to red"
Image: Blue car in driveway
Expected: Car recolored, other elements unchanged
Validation: Car color matches hex close to red, no unintended mutations
```

---

## 4. Functional Requirements

### 4.1 User Interface Layer

**FR-1.1**: Accept Naive Prompts
- **Description**: Text input field for conversational editing instructions
- **Acceptance Criteria**: 
  - No character limit (practical: 500 chars)
  - Supports natural language (no syntax requirements)
  - Examples: "add sunglasses", "make background blurry", "change mood to dark"

**FR-1.2**: Image Upload
- **Description**: Single image upload interface
- **Acceptance Criteria**:
  - Formats: JPG, PNG, WebP
  - Max size: 10MB
  - Resolution: 512x512 to 2048x2048
  - Preview with entity overlay (post-analysis)

**FR-1.3**: Real-Time Status Updates
- **Description**: Progress tracker for async operations
- **Acceptance Criteria**:
  - Displays: VLM analysis → Prompt generation → Image editing → Validation
  - Shows current iteration number (k/10)
  - Displays alignment score updates

**FR-1.4**: Result Presentation
- **Description**: Side-by-side comparison view
- **Acceptance Criteria**:
  - Original vs Edited image
  - Entity preservation heatmap
  - Alignment score breakdown
  - Final prompts used (expandable)

**FR-1.5**: User Feedback Collection
- **Description**: 5-star rating system with optional comments
- **Acceptance Criteria**:
  - Star rating (1-5) mandatory
  - Text feedback optional (max 200 chars)
  - One-click "Request Re-edit" option

---

### 4.2 Image Analysis Module

**FR-2.1**: VLM-Based Entity Detection
- **Description**: Gemma3 VLM analyzes image structure
- **Input**: Image (bytes), optional context
- **Output**:
```json
{
  "entities": [
    {
      "index": 0,
      "position": {"x": 120, "y": 340, "w": 80, "h": 200},
      "entity_type": "Person",
      "shape": "Rectangle",
      "color_hex": "#A3B2C1",
      "description": "Man wearing blue shirt",
      "confidence": 0.94
    }
  ],
  "scene_description": "Outdoor park setting with trees and bench",
  "overall_mood": "Bright and cheerful",
  "lighting": "Natural daylight"
}
```
- **Acceptance Criteria**:
  - Detects ≥ 90% of salient entities (human validation)
  - Position accuracy ± 5% of image dimensions
  - Color hex within ΔE 10 of ground truth

**FR-2.2**: Delta Analysis
- **Description**: Compare original vs edited image descriptions
- **Input**: Two entity lists (original, edited)
- **Output**:
```json
{
  "preserved_entities": [0, 2, 5],
  "mutated_entities": [
    {
      "index": 1,
      "mutation_type": "color_change",
      "from": "#A3B2C1",
      "to": "#FF5733",
      "alignment_with_prompt": 0.92
    }
  ],
  "unintended_mutations": [3],
  "alignment_score": 0.87
}
```
- **Acceptance Criteria**:
  - Correctly classifies mutations (color, position, presence)
  - Alignment score formula documented and consistent

---

### 4.3 Prompt Generation Module

**FR-3.1**: Initial Prompt Generation (DSPy ChainOfThought)
- **Description**: Convert naive prompt + image description to structured prompts
- **Input**:
  - `naive_prompt`: "make the sky more dramatic"
  - `image_description`: JSON from VLM
- **Output**:
```json
{
  "positive_prompt_v0": "dramatic stormy sky, dark clouds, high contrast, volumetric lighting, professional photography",
  "negative_prompt_v0": "bright, clear sky, oversaturated, cartoon, low quality"
}
```bash
- **Acceptance Criteria**:
  - Positive prompt includes: style, quality, technical terms
  - Negative prompt excludes: unwanted artifacts, opposite styles
  - Generated in < 5 seconds

**FR-3.2**: Iterative Refinement (DSPy Refine Loop)

- **Description**: N-iteration refinement loop (default N=3)
- **Input** (nth iteration):
  - `naive_prompt`: Original user input
  - `image_description`: VLM output
  - `positive_prompt_(n-1)`: Previous iteration
  - `negative_prompt_(n-1)`: Previous iteration
- **Process**:
```python
for n in range(1, N+1):
    refined = dspy.Refine(
        naive_prompt=naive_prompt,
        image_desc=image_description,
        prev_positive=positive_prompt[n-1],
        prev_negative=negative_prompt[n-1]
    )
    positive_prompt[n] = refined.positive
    negative_prompt[n] = refined.negative
```
- **Acceptance Criteria**:
  - Each iteration improves specificity (measured by token diversity)
  - Final prompt length: 50-150 tokens (positive), 20-50 (negative)
  - Refinement converges (< 10% change after 3 iterations)

**FR-3.3**: Prompt Logging
- **Description**: Store all intermediate prompts
- **Acceptance Criteria**:
  - Database stores: P0, N0, P1, N1, ..., Pn, Nn
  - Versioned with timestamp and iteration count

---

### 4.4 Image Editing Module

**FR-4.1**: ComfyUI Pipeline Integration
- **Description**: Execute diffusion-based editing workflow
- **Input**:
  - Original image
  - `positive_prompt_final`
  - `negative_prompt_final`
  - Configuration: `{strength: 0.7, steps: 30, cfg_scale: 7.5}`
- **Output**: Edited image (PNG, same resolution as input)
- **Acceptance Criteria**:
  - Pipeline completes in < 60 seconds (average)
  - Handles timeout gracefully (120s max)
  - Returns error codes for failures

**FR-4.2**: Configuration Management
- **Description**: ComfyUI workflow parameters
- **Acceptance Criteria**:
  - Default values optimized for quality
  - User cannot modify (POC phase)
  - Logged in metadata for reproducibility

---

### 4.5 Validation & Scoring Module

**FR-5.1**: Alignment Scoring Algorithm
- **Description**: Calculate quality metric from delta analysis
- **Formula**:
```python
alignment_score = (
    (preserved_entities / total_entities) * 0.4 +
    (intended_mutations_aligned / intended_mutations) * 0.4 +
    (1 - unintended_mutations / total_entities) * 0.2
)
```
- **Acceptance Criteria**:
  - Score range: [0.0, 1.0]
  - Deterministic (same inputs → same score)
  - Execution time < 2 seconds

**FR-5.2**: Iterative Correction Loop
- **Description**: Re-edit until score ≥ 90% or k=10
- **Process**:
```python
k = 0
while alignment_score < 0.90 and k < 10:
    k += 1
    edited_image = comfyui_edit(
        original_image=original,
        context=f"Iteration {k}, previous score: {alignment_score}",
        positive_prompt=positive_prompt_final,
        negative_prompt=negative_prompt_final
    )
    alignment_score = validate(original, edited_image)
    if alignment_score >= 0.90:
        break
```
- **Acceptance Criteria**:
  - Max 10 loops enforced
  - Each loop uses updated context
  - Early exit on 90% threshold

**FR-5.3**: Hybrid Scoring System
- **Description**: Combine intrinsic + human scores
- **Formula**:
```python
final_score = (intrinsic_score * 0.45) + (human_rating / 5.0 * 0.55)
```
- **Acceptance Criteria**:
  - Stored in database with execution_id
  - Used for model evaluation metrics
  - Displayed to user for transparency

---

### 4.6 Metadata Storage

**FR-6.1**: Execution Tracking
- **Description**: Log all execution metadata (no images)
- **Schema** (see HLD Section 7.1)
- **Acceptance Criteria**:
  - One record per execution_id
  - All prompts and scores persisted
  - Images purged immediately after execution

**FR-6.2**: Analytics Queries
- **Description**: Support reporting queries
- **Examples**:
  - Average alignment score by naive_prompt length
  - Correction loop distribution
  - Human vs intrinsic score correlation
- **Acceptance Criteria**:
  - Query response time < 1 second
  - Data exportable to CSV for analysis

---

## 5. Non-Functional Requirements

### 5.1 Performance

**NFR-1**: End-to-End Latency
- **Target**: 90% of requests complete in < 5 minutes
- **Measurement**: From prompt submission to final result
- **Components**:
  - VLM analysis: < 10s
  - Prompt generation: < 15s
  - Image editing: < 60s per iteration
  - Validation: < 5s

**NFR-2**: Concurrency
- **Target**: Support 10 concurrent editing sessions (POC)
- **Scaling**: Horizontal scaling planned for production

**NFR-3**: Throughput
- **Target**: 100 edits per day (POC phase)

---

### 5.2 Reliability

**NFR-4**: Availability
- **Target**: 95% uptime during POC phase
- **Maintenance Windows**: Announced 24h in advance

**NFR-5**: Error Handling
- **Requirement**: Graceful degradation on failures
- **Examples**:
  - VLM timeout → Retry with reduced quality
  - ComfyUI failure → Return error with partial data
  - Database unavailable → Queue writes for replay

**NFR-6**: Data Integrity
- **Requirement**: 100% metadata persistence
- **Validation**: Checksums on database writes

---

### 5.3 Scalability

**NFR-7**: Horizontal Scaling
- **Design**: Stateless execution modules
- **Future**: Load balancer + worker pools

**NFR-8**: Database Partitioning
- **Strategy**: Partition by user_id and timestamp
- **Target**: Support 1M+ executions

---

### 5.4 Security & Privacy

**NFR-9**: Data Privacy
- **Requirement**: Images deleted after execution
- **Verification**: Automated cleanup job (hourly)
- **Audit**: Logs verify deletion

**NFR-10**: Access Control
- **POC Phase**: Single-user testing environment
- **Production**: OAuth 2.0 authentication

**NFR-11**: PII Handling
- **Requirement**: No PII stored in metadata
- **Validation**: Image descriptions sanitized

---

### 5.5 Usability

**NFR-12**: Response Time
- **Target**: UI interactions < 200ms
- **Exception**: Async operations show progress

**NFR-13**: Error Messages
- **Requirement**: User-friendly, actionable feedback
- **Example**: "Alignment score too low (65%). Retrying with adjusted prompts... (Attempt 3/10)"

**NFR-14**: Documentation
- **Deliverables**:
  - User guide with 5 example use cases
  - API documentation (if exposing REST endpoints)
  - Developer setup guide

---

### 5.6 Maintainability

**NFR-15**: Code Quality
- **Standards**:
  - Type hints (Python 3.10+)
  - Docstrings for all public functions
  - Unit test coverage ≥ 80%

**NFR-16**: Logging
- **Requirement**: Structured logging for all operations
- **Levels**: DEBUG (development), INFO (production)
- **Fields**: execution_id, timestamp, component, message

**NFR-17**: Monitoring
- **Metrics**:
  - Alignment score distribution
  - Correction loop counts
  - Execution latency (p50, p95, p99)
  - Error rates by component

---

## 6. User Stories

### Epic 1: Basic Editing Flow

**US-1.1**: As a user, I want to upload an image and describe my edit in plain English so I don't need to learn prompt engineering.  
**Acceptance Criteria**:
- Upload button accepts JPG/PNG
- Text area with placeholder: "Describe your edit..."
- Submit button triggers processing

**US-1.2**: As a user, I want to see what entities the system detected in my image so I can verify it understood the scene.  
**Acceptance Criteria**:
- Entity overlay on uploaded image
- List view with entity types and descriptions
- Color-coded bounding boxes

**US-1.3**: As a user, I want to see the progress of my edit so I know the system is working.  
**Acceptance Criteria**:
- Progress bar with stages
- Current iteration count displayed
- Estimated time remaining

**US-1.4**: As a user, I want to compare the original and edited images side-by-side so I can evaluate the result.  
**Acceptance Criteria**:
- Split-screen view
- Slider to reveal original/edited
- Zoom controls synchronized

**US-1.5**: As a user, I want to rate the output quality so the system learns from my feedback.  
**Acceptance Criteria**:
- 5-star rating widget
- Optional comment field
- Submit feedback button

---

### Epic 2: Quality Assurance

**US-2.1**: As a user, I want the system to automatically retry if the first edit isn't aligned with my prompt so I don't have to manually iterate.  
**Acceptance Criteria**:
- Automatic retries up to 10 times
- Notification when retrying: "Improving alignment... (Attempt 3/10)"
- Final result only shown when score ≥ 60%

**US-2.2**: As a user, I want to see an alignment score so I can understand how well the edit matched my intent.  
**Acceptance Criteria**:
- Score displayed as percentage
- Breakdown: Preserved entities, Intended changes, Unintended changes
- Color-coded (green >90%, yellow 60-90%, red <60%)

**US-2.3**: As a user, I want to request a re-edit with the same prompt if I'm unsatisfied so I can explore variations.  
**Acceptance Criteria**:
- "Try Again" button on results page
- Restarts editing with k=0
- Previous result discarded

---

### Epic 3: Transparency

**US-3.1**: As a power user, I want to see the generated positive and negative prompts so I can learn effective prompting.  
**Acceptance Criteria**:
- Expandable "Show Prompts" section
- Displays: P0, Pn, N0, Nn
- Copy-to-clipboard button

**US-3.2**: As a developer, I want to access execution metadata via API so I can analyze system performance.  
**Acceptance Criteria**:
- REST endpoint: `GET /api/executions/{execution_id}`
- Returns JSON with all metadata fields
- Authentication required

---

## 7. Technical Architecture

### 7.1 Technology Stack

| Layer | Technology | Justification |
|-------|-----------|---------------|
| **Frontend** | React + Tailwind CSS | Rapid prototyping, component reusability |
| **Backend** | Python 3.10+ (FastAPI) | Async support, type safety, ecosystem |
| **VLM** | Gemma3 Vision API | State-of-art entity detection, cost-effective |
| **Prompt Engineering** | DSPy Framework | Structured LLM interactions, refinement modules |
| **Image Editing** | ComfyUI | Modular diffusion pipelines, extensibility |
| **Database** | PostgreSQL | JSONB for metadata, ACID compliance |
| **Orchestration** | Celery + Redis | Async task queue for long-running jobs |
| **Deployment** | Docker + Kubernetes | Reproducibility, scalability |

---

### 7.2 Data Flow (Detailed)

```
┌─────────────────────────────────────────────────────────────┐
│                         USER INPUT                          │
│  Naive Prompt: "make the sky dramatic"                     │
│  Image: landscape.jpg                                       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              STEP 1: IMAGE ANALYSIS (VLM)                   │
│  • Send image to Gemma3 API                                 │
│  • Receive: entities[], scene_description, lighting, mood   │
│  • Store: original_description (JSONB)                      │
│  • Time: ~8 seconds                                         │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│        STEP 2: INITIAL PROMPT GENERATION (DSPy CoT)         │
│  Input: naive_prompt + image_description                    │
│  Output: P0, N0                                             │
│  Example:                                                    │
│    P0: "dramatic sky, storm clouds, volumetric lighting"    │
│    N0: "bright sky, clear weather, cartoon"                 │
│  • Time: ~5 seconds                                         │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│         STEP 3: REFINEMENT LOOP (DSPy Refine × N)           │
│  For n = 1 to 3:                                            │
│    Input: naive_prompt, image_desc, P(n-1), N(n-1)         │
│    Output: Pn, Nn                                           │
│  Final: P3, N3 (most refined)                               │
│  • Time: ~5 seconds per iteration = 15s total              │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│            STEP 4: IMAGE EDITING (ComfyUI)                  │
│  Input: original_image, P3, N3                              │
│  Process: Diffusion pipeline (30 steps, CFG 7.5)            │
│  Output: edited_image_k0.png                                │
│  • Time: ~45 seconds                                        │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│          STEP 5: VALIDATION (VLM Re-analysis)               │
│  • Send edited_image_k0 to Gemma3                           │
│  • Receive: edited_entities[], edited_scene_description     │
│  • Compare: original vs edited descriptions                 │
│  • Calculate: alignment_score                               │
│  • Time: ~8 seconds                                         │
└───────────────────────┬─────────────────────────────────────┘
                        │
                ┌───────┴────────┐
                │  Score ≥ 90%?  │
                └───────┬────────┘
                        │
        ┌───────────────┼───────────────┐
        │ YES           │               │ NO (< 60%)
        ▼               ▼               ▼
  ┌─────────┐    ┌───────────┐   ┌─────────────────┐
  │PROCEED  │    │60-90%     │   │CORRECTION LOOP  │
  │TO USER  │    │Accept but │   │k = k + 1        │
  │         │    │log warning│   │Max k = 10       │
  └─────────┘    └───────────┘   └────────┬────────┘
                                           │
                                           └──► Repeat STEP 4
                                                with context
                                                
┌─────────────────────────────────────────────────────────────┐
│              STEP 6: USER REVIEW & SCORING                  │
│  • Display: Original vs Edited (side-by-side)               │
│  • Show: alignment_score, entity preservation heatmap       │
│  • Collect: human_rating (1-5 stars)                        │
│  • Calculate: final_score = 0.45×intrinsic + 0.55×human    │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│            STEP 7: METADATA PERSISTENCE                     │
│  • Store in PostgreSQL:                                     │
│    - execution_id, user_id, timestamp                       │
│    - naive_prompt, P0-Pn, N0-Nn                            │
│    - original_description, edited_description (JSONB)       │
│    - alignment_score, intrinsic_score, human_rating         │
│    - final_score, correction_loops                          │
│  • Delete images from disk                                  │
└─────────────────────────────────────────────────────────────┘
```

---

### 7.3 API Specifications

#### 7.3.1 Create Editing Session

**Endpoint**: `POST /api/v1/edit`

**Request**:
```json
{
  "naive_prompt": "make the sky dramatic",
  "image": "base64_encoded_image_data",
  "user_id": "uuid-string",
  "options": {
    "refinement_iterations": 3,
    "max_correction_loops": 10
  }
}
```

**Response** (202 Accepted):
```json
{
  "execution_id": "exec-123e4567-e89b-12d3-a456-426614174000",
  "status": "processing",
  "estimated_time_seconds": 120
}
```

#### 7.3.2 Check Status

**Endpoint**: `GET /api/v1/edit/{execution_id}/status`

**Response**:
```json
{
  "execution_id": "exec-123...",
  "status": "validating",
  "progress": {
    "stage": "correction_loop",
    "current_iteration": 2,
    "max_iterations": 10,
    "alignment_score": 0.73
  },
  "elapsed_time_seconds": 87
}
```

#### 7.3.3 Retrieve Result

**Endpoint**: `GET /api/v1/edit/{execution_id}/result`

**Response**:
```json
{
  "execution_id": "exec-123...",
  "status": "completed",
  "result": {
    "edited_image_url": "https://cdn.example.com/temp/edited-123.png",
    "alignment_score": 0.92,
    "intrinsic_score": 0.89,
    "correction_loops": 2,
    "prompts": {
      "initial": {"positive": "...", "negative": "..."},
      "final": {"positive": "...", "negative": "..."}
    },
    "delta_analysis": {
      "preserved_entities": 5,
      "mutated_entities": 1,
      "unintended_mutations": 0
    }
  },
  "expires_at": "2025-10-14T18:30:00Z"
}
```

#### 7.3.4 Submit Feedback

**Endpoint**: `POST /api/v1/edit/{execution_id}/feedback`

**Request**:
```json
{
  "human_rating": 4,
  "comments": "Sky looks great but clouds too dark"
}
```

**Response**:
```json
{
  "final_score": 0.87,
  "breakdown": {
    "intrinsic_score": 0.89,
    "human_score": 0.80
  },
  "message": "Feedback recorded. Thank you!"
}
```

---

## 8. Database Schema (Extended)

### 8.1 execution_runs Table

```sql
CREATE TABLE execution_runs (
    execution_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    naive_prompt TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'processing',
    
    -- Image Descriptions (JSONB for flexibility)
    original_description JSONB NOT NULL,
    final_description JSONB,
    
    -- Prompts (versioned)
    initial_positive_prompt TEXT NOT NULL,
    initial_negative_prompt TEXT NOT NULL,
    final_positive_prompt TEXT NOT NULL,
    final_negative_prompt TEXT NOT NULL,
    refinement_iterations INT DEFAULT 3,
    prompt_history JSONB, -- Array of {iteration, positive, negative}
    
    -- Scores
    alignment_score FLOAT CHECK (alignment_score BETWEEN 0 AND 1),
    intrinsic_score FLOAT CHECK (intrinsic_score BETWEEN 0 AND 1),
    human_rating FLOAT CHECK (human_rating BETWEEN 0 AND 5),
    final_score FLOAT CHECK (final_score BETWEEN 0 AND 1),
    
    -- Validation Metrics
    correction_loops INT DEFAULT 0,
    entities_preserved INT,
    entities_mutated INT,
    entities_unintended_mutations INT,
    
    -- Performance Metrics
    vlm_analysis_time_ms INT,
    prompt_generation_time_ms INT,
    image_editing_time_ms INT,
    validation_time_ms INT,
    total_execution_time_ms INT,
    
    -- Metadata
    comfyui_config JSONB,
    error_log TEXT,
    
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE INDEX idx_user_created ON execution_runs(user_id, created_at DESC);
CREATE INDEX idx_status ON execution_runs(status);
CREATE INDEX idx_alignment_score ON execution_runs(alignment_score);
```

### 8.2 entity_deltas Table (Detailed Tracking)

```sql
CREATE TABLE entity_deltas (
    delta_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID NOT NULL REFERENCES execution_runs(execution_id),
    entity_index INT NOT NULL,
    
    -- Original State
    original_type VARCHAR(50),
    original_position JSONB, -- {x, y, w, h}
    original_color_hex VARCHAR(7),
    original_description TEXT,
    
    -- Edited State
    edited_type VARCHAR(50),
    edited_position JSONB,
    edited_color_hex VARCHAR(7),
    edited_description TEXT,
    
    -- Delta Metrics
    mutation_type VARCHAR(50), -- 'preserved', 'color_change', 'position_shift', 'removed', 'added'
    alignment_with_prompt FLOAT,
    was_intended BOOLEAN,
    
    CONSTRAINT fk_execution FOREIGN KEY (execution_id) REFERENCES execution_runs(execution_id)
);

CREATE INDEX idx_execution_entity ON entity_deltas(execution_id, entity_index);
```

### 8.3 users Table (Simplified for POC)

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    created_at TIMESTAMP DEFAULT NOW(),
    total_executions INT DEFAULT 0,
    avg_final_score FLOAT
);
```

---

## 9. Error Handling & Edge Cases (continued)

### 9.1 VLM Failures (continued)

**Scenario**: Gemma3 API timeout or error  
**Handling**:
1. Retry with exponential backoff (3 attempts)
2. If all fail, return user-friendly error: "Unable to analyze image. Please try again."
3. Log detailed error in `execution_runs.error_log`
4. Offer fallback: "Try with a different image or contact support"

**Scenario**: VLM returns empty entity list  
**Handling**:
1. Check if image is valid (not corrupted)
2. If valid but no entities detected, proceed with scene_description only
3. Warn user: "No specific objects detected. Editing will apply to entire image."
4. Continue with reduced confidence threshold

**Scenario**: VLM entity positions out of bounds  
**Handling**:
1. Clamp positions to image dimensions
2. Log warning in metadata
3. Continue execution (non-blocking)

---

### 9.2 Prompt Generation Failures

**Scenario**: DSPy ChainOfThought produces empty prompts  
**Handling**:
1. Fallback to template-based generation:
   ```python
   positive_prompt = f"{naive_prompt}, high quality, professional"
   negative_prompt = "low quality, blurry, distorted"
   ```
2. Mark execution with `prompt_generation_fallback: true` in metadata
3. Log warning but continue

**Scenario**: Refinement loop produces degraded prompts  
**Detection**: Compare token diversity across iterations
**Handling**:
1. If diversity decreases > 30%, stop refinement early
2. Use best prompt from previous iteration
3. Log: `early_stop_reason: "prompt_degradation"`

**Scenario**: DSPy timeout (> 30s per call)  
**Handling**:
1. Cancel current refinement
2. Use last successful prompt version
3. Notify user: "Prompt optimization took longer than expected. Using partially refined prompt."

---

### 9.3 ComfyUI Editing Failures

**Scenario**: ComfyUI pipeline crash or timeout (> 120s)  
**Handling**:
1. Retry with reduced quality settings (fewer steps: 20 instead of 30)
2. If still fails, return error: "Image editing service unavailable"
3. Store partial results in database
4. Queue for manual review (admin dashboard)

**Scenario**: Edited image has artifacts or corruption  
**Detection**: Check file integrity, dimensions match original
**Handling**:
1. Automatically trigger correction loop
2. Adjust ComfyUI strength parameter (reduce by 0.1)
3. If k=10 reached, present best available result with warning

**Scenario**: Output image dimensions mismatch  
**Handling**:
1. Resize to match original using high-quality interpolation
2. Log dimension mismatch in metadata
3. Continue execution

---

### 9.4 Validation Failures

**Scenario**: Alignment score stuck below 60% after 10 loops  
**Handling**:
1. Present best result from all iterations (highest score)
2. Display warning: "Edit quality below target (score: 58%). This result may not fully match your intent."
3. Offer options:
   - "Rephrase prompt and try again"
   - "Accept current result"
   - "Cancel and refund" (if paid service)

**Scenario**: Delta analysis detects 100% unintended mutations  
**Handling**:
1. Abort execution immediately (safety mechanism)
2. Error: "Edit produced unexpected results. No changes applied."
3. Flag execution for team review
4. Refund user credits/attempts

**Scenario**: VLM descriptions completely inconsistent between runs  
**Detection**: Compare entity counts, scene descriptions (> 80% different)
**Handling**:
1. Run third VLM analysis as tiebreaker
2. Use majority consensus
3. Log inconsistency for model evaluation

---

### 9.5 User Input Edge Cases

**Scenario**: Naive prompt is too vague ("make it better")  
**Handling**:
1. Pre-validation prompt check before processing
2. Suggest specificity: "Please describe what aspect to improve (e.g., colors, lighting, objects)"
3. Provide examples of good prompts
4. Allow override if user insists

**Scenario**: Prompt requests impossible edits ("add a real dragon")  
**Handling**:
1. Proceed with best effort (system limitation acknowledgment)
2. Set expectations: "This will add a stylized dragon, not a photorealistic one"
3. Lower quality thresholds (accept 70% alignment)

**Scenario**: Contradictory prompt ("brighten the image but make it darker")  
**Detection**: DSPy reasoning flags contradiction
**Handling**:
1. Ask clarification: "Your prompt seems contradictory. Did you mean: [Option A] or [Option B]?"
2. If no response, prioritize first instruction
3. Log contradiction for analysis

**Scenario**: Prompt exceeds 500 characters  
**Handling**:
1. Truncate to 500 chars with ellipsis
2. Warn: "Prompt shortened to 500 characters for optimal processing"
3. Show truncated version for confirmation

**Scenario**: Uploaded image is too small (< 512x512) or too large (> 2048x2048)  
**Handling**:
- **Too small**: Upscale using Lanczos interpolation, warn about quality loss
- **Too large**: Downscale to 2048px (longest dimension), preserve aspect ratio
- Log original dimensions in metadata

**Scenario**: Image format unsupported (e.g., TIFF, BMP)  
**Handling**:
1. Attempt conversion to PNG using PIL
2. If conversion fails, reject with: "Please upload JPG, PNG, or WebP format"
3. Provide link to online converter

**Scenario**: Image contains no discernible content (solid color, blank)  
**Detection**: VLM returns `scene_description: "blank image"` or similar
**Handling**:
1. Warn: "Image appears blank. Editing may not produce meaningful results."
2. Allow user to proceed or cancel
3. If proceeding, use generation mode instead of editing

---

### 9.6 Database & Infrastructure Failures

**Scenario**: PostgreSQL connection lost during execution  
**Handling**:
1. Queue writes in Redis (temporary storage)
2. Retry connection every 5 seconds (max 12 attempts)
3. If unrecoverable, return error and store execution data in local file
4. Background job retries database writes when available

**Scenario**: Disk space full (cannot save temporary images)  
**Handling**:
1. Cleanup old temporary files (> 1 hour old)
2. If still insufficient, queue execution for later
3. Notify user: "System at capacity. Queued for processing (position: X)"

**Scenario**: Redis (Celery) unavailable  
**Handling**:
1. Switch to synchronous processing mode
2. Warn user: "Processing may take longer than usual"
3. Alert dev team for infrastructure check

---

### 9.7 Concurrency & Race Conditions

**Scenario**: User submits duplicate requests rapidly  
**Handling**:
1. Implement rate limiting: 1 request per 10 seconds per user
2. Detect duplicates by hash(user_id + naive_prompt + image_hash)
3. Return existing execution_id if duplicate within 5 minutes

**Scenario**: Multiple correction loops modify same execution record  
**Handling**:
1. Use database row-level locking during updates
2. Atomic increment for `correction_loops` counter
3. Append-only writes to `prompt_history` JSONB array

---

## 10. Testing Strategy

### 10.1 Unit Tests

**Coverage Target**: 80% minimum

**Critical Test Cases**:

**T-1.1**: VLM Entity Extraction
```python
def test_vlm_entity_extraction():
    image = load_test_image("portrait.jpg")
    result = vlm_analyze(image)
    assert len(result['entities']) >= 1
    assert result['entities'][0]['entity_type'] in VALID_ENTITY_TYPES
    assert 0 <= result['entities'][0]['position']['x'] <= image.width
```

**T-1.2**: Delta Analysis Algorithm
```python
def test_delta_analysis_preserved():
    original = [Entity(index=0, type="Person", color="#A3B2C1")]
    edited = [Entity(index=0, type="Person", color="#A3B2C1")]
    delta = calculate_delta(original, edited)
    assert delta['preserved_entities'] == [0]
    assert delta['mutated_entities'] == []
```

**T-1.3**: Alignment Scoring Formula
```python
def test_alignment_score_perfect():
    metrics = {
        'preserved': 5, 'total': 5,
        'intended_aligned': 2, 'intended_total': 2,
        'unintended': 0
    }
    score = calculate_alignment(metrics)
    assert score == 1.0
```

**T-1.4**: Prompt Refinement Convergence
```python
def test_refinement_convergence():
    prompts = []
    for i in range(3):
        prompt = refine_prompt(naive="make sky blue", prev=prompts[-1] if prompts else None)
        prompts.append(prompt)
    
    # Check diversity increases then stabilizes
    diversity = [calculate_token_diversity(p) for p in prompts]
    assert diversity[1] > diversity[0]  # Improvement
    assert abs(diversity[2] - diversity[1]) < 0.1  # Convergence
```

---

### 10.2 Integration Tests

**T-2.1**: End-to-End Happy Path
```python
def test_e2e_successful_edit():
    response = client.post("/api/v1/edit", json={
        "naive_prompt": "make background blurry",
        "image": base64_encode(test_image),
        "user_id": test_user_id
    })
    assert response.status_code == 202
    
    execution_id = response.json()['execution_id']
    
    # Poll until complete
    result = poll_until_complete(execution_id, timeout=180)
    
    assert result['status'] == 'completed'
    assert result['alignment_score'] >= 0.60
    assert result['correction_loops'] <= 10
```

**T-2.2**: Correction Loop Triggering
```python
def test_correction_loop_triggers():
    # Mock VLM to return low alignment
    with mock_vlm_low_alignment():
        response = client.post("/api/v1/edit", json=test_payload)
        execution_id = response.json()['execution_id']
        
        result = poll_until_complete(execution_id)
        
        assert result['correction_loops'] >= 1
        assert result['correction_loops'] <= 10
```

**T-2.3**: Timeout Handling
```python
def test_comfyui_timeout_handling():
    with mock_comfyui_timeout():
        response = client.post("/api/v1/edit", json=test_payload)
        execution_id = response.json()['execution_id']
        
        result = poll_until_complete(execution_id, timeout=300)
        
        assert result['status'] == 'failed'
        assert 'timeout' in result['error_log'].lower()
```

---

### 10.3 Load Testing

**T-3.1**: Concurrent User Simulation
- **Tool**: Locust or JMeter
- **Scenario**: 10 concurrent users, each submitting 5 edits over 10 minutes
- **Success Criteria**:
  - 0% error rate
  - P95 latency < 5 minutes
  - Database handles 50 concurrent writes

**T-3.2**: Stress Testing
- **Scenario**: Gradually increase load from 1 to 50 concurrent users
- **Success Criteria**:
  - System gracefully degrades (queuing, not crashing)
  - Find breaking point for capacity planning

---

### 10.4 User Acceptance Testing (UAT)

**Test Group**: 5 internal beta testers (non-technical)

**Test Cases**:

**UAT-1**: Natural Language Understanding
- Prompt: "make the photo look vintage"
- Expected: Sepia tones, grain, vignette
- Pass Criteria: 4/5 testers rate ≥ 4 stars

**UAT-2**: Entity Preservation
- Prompt: "change shirt color to red"
- Expected: Only shirt changes, face/background preserved
- Pass Criteria: VLM confirms no unintended mutations

**UAT-3**: Usability
- Task: Complete edit without instructions
- Pass Criteria: 5/5 testers complete within 5 minutes

**UAT-4**: Error Recovery
- Scenario: Upload corrupted image
- Expected: Clear error message, guidance to retry
- Pass Criteria: 5/5 testers understand how to proceed

---

### 10.5 Security Testing

**T-5.1**: Input Validation
```python
def test_sql_injection_prevention():
    malicious_prompt = "'; DROP TABLE execution_runs; --"
    response = client.post("/api/v1/edit", json={
        "naive_prompt": malicious_prompt,
        "image": base64_encode(test_image),
        "user_id": test_user_id
    })
    # Should process safely without SQL injection
    assert response.status_code in [202, 400]  # Not 500
```

**T-5.2**: Image Upload Validation
```python
def test_malicious_file_upload():
    # Attempt to upload executable disguised as image
    malicious_file = create_fake_image_with_script()
    response = client.post("/api/v1/edit", json={
        "naive_prompt": "test",
        "image": base64_encode(malicious_file),
        "user_id": test_user_id
    })
    assert response.status_code == 400
    assert "invalid image format" in response.json()['error'].lower()
```

**T-5.3**: Rate Limiting
```python
def test_rate_limiting():
    responses = []
    for i in range(15):  # Attempt 15 requests in rapid succession
        resp = client.post("/api/v1/edit", json=test_payload)
        responses.append(resp.status_code)
    
    # Should block after 10 requests (rate limit)
    assert responses.count(429) >= 5  # 429 = Too Many Requests
```

---

## 11. Deployment Plan

### 11.1 POC Infrastructure (Single-Node)

**Architecture**:
```
┌─────────────────────────────────────────────┐
│         Docker Host (Single Server)         │
│                                             │
│  ┌────────────┐  ┌─────────────┐          │
│  │   Nginx    │  │   FastAPI   │          │
│  │  (Reverse  │──│   Backend   │          │
│  │   Proxy)   │  │  (Python)   │          │
│  └────────────┘  └──────┬──────┘          │
│                          │                  │
│  ┌────────────┐  ┌──────▼──────┐          │
│  │   Redis    │  │  Celery     │          │
│  │  (Queue)   │──│  Workers    │          │
│  └────────────┘  └──────┬──────┘          │
│                          │                  │
│  ┌────────────┐  ┌──────▼──────┐          │
│  │ PostgreSQL │  │  ComfyUI    │          │
│  │    (DB)    │  │  Pipeline   │          │
│  └────────────┘  └─────────────┘          │
│                                             │
│  External Services:                        │
│  - Gemma3 API (Google Cloud)               │
│  - DSPy (local or hosted)                  │
└─────────────────────────────────────────────┘
```

**Specifications**:
- **Server**: 8 CPU cores, 32GB RAM, 500GB SSD
- **GPU**: 1× NVIDIA RTX 4090 (24GB VRAM) for ComfyUI
- **OS**: Ubuntu 22.04 LTS

---

### 11.2 Deployment Steps

**Phase 1: Environment Setup (Week 1)**
1. Provision cloud server (AWS g5.2xlarge or equivalent)
2. Install Docker, Docker Compose, NVIDIA drivers
3. Clone repository and set environment variables
4. Configure SSL certificates (Let's Encrypt)

**Phase 2: Service Deployment (Week 2)**
```bash
# docker-compose.yml structure
version: '3.8'
services:
  nginx:
    image: nginx:latest
    ports: ["80:80", "443:443"]
    volumes: ["./nginx.conf:/etc/nginx/nginx.conf"]
  
  backend:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/editing_system
      - REDIS_URL=redis://redis:6379
      - GEMMA3_API_KEY=${GEMMA3_API_KEY}
    depends_on: [db, redis]
  
  celery_worker:
    build: ./backend
    command: celery -A tasks worker --loglevel=info
    depends_on: [redis, backend]
  
  db:
    image: postgres:15
    volumes: ["postgres_data:/var/lib/postgresql/data"]
    environment:
      POSTGRES_DB: editing_system
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
  
  redis:
    image: redis:7-alpine
  
  comfyui:
    build: ./comfyui
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all

volumes:
  postgres_data:
```

**Phase 3: Testing & Validation (Week 3)**
1. Run automated test suite (unit + integration)
2. Execute load tests (10 concurrent users)
3. Validate end-to-end workflows with sample images
4. Security scan (OWASP ZAP, dependency audits)

**Phase 4: Beta Launch (Week 4)**
1. Deploy to production URL
2. Onboard 5 beta testers
3. Monitor logs and metrics (Grafana + Prometheus)
4. Daily standups to review issues

---

### 11.3 Monitoring & Observability

**Metrics to Track**:
```python
# Prometheus metrics
execution_count = Counter('executions_total', 'Total executions')
execution_duration = Histogram('execution_duration_seconds', 'Execution time')
alignment_score_dist = Histogram('alignment_score', 'Alignment score distribution')
correction_loops_dist = Histogram('correction_loops', 'Correction loops count')
error_rate = Counter('errors_total', 'Total errors', ['component'])
```

**Dashboards**:
- **Real-time**: Active executions, queue depth, error rate
- **Performance**: P50/P95/P99 latencies by component
- **Quality**: Alignment score trends, correction loop distribution
- **Business**: Daily active users, total executions, avg human rating

**Alerting Rules**:
- Error rate > 5% for 5 minutes → PagerDuty alert
- Queue depth > 50 → Slack warning
- Disk space < 10% → Critical alert
- Average alignment score < 70% over 1 hour → Investigation trigger

---

### 11.4 Rollback Plan

**Trigger Conditions**:
- Error rate exceeds 10%
- 3+ critical bugs reported within 1 hour
- Database corruption detected

**Rollback Procedure**:
1. Switch Nginx upstream to previous stable version
2. Restore database from last known good backup (hourly snapshots)
3. Notify active users of temporary service interruption
4. Post-mortem within 24 hours

---

## 12. Success Metrics & KPIs

### 12.1 POC Success Criteria (3-Month Horizon)

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| **Alignment Score** | ≥ 85% average | Automated calculation per execution |
| **User Satisfaction** | ≥ 4.0/5.0 average | Human ratings in database |
| **Success Rate** | ≥ 80% (score ≥ 60%) | % executions meeting threshold |
| **Iteration Efficiency** | ≤ 5 avg correction loops | Median `correction_loops` value |
| **System Reliability** | ≥ 95% uptime | Monitoring tool (UptimeRobot) |
| **Processing Time** | ≤ 5 min (P95) | Histogram analysis |

### 12.2 Learning Metrics (Model Improvement)

| Metric | Purpose |
|--------|---------|
| **Prompt Refinement Effectiveness** | Correlation between refinement iterations (n) and alignment score |
| **VLM Consistency** | Inter-run agreement on entity detection (same image analyzed twice) |
| **Human-AI Score Correlation** | Pearson coefficient between intrinsic and human scores |
| **Common Failure Patterns** | Cluster analysis of low-scoring executions |

### 12.3 Business Metrics (Post-POC)

- **User Retention**: % of users completing 5+ edits
- **Cost Per Execution**: Total infra cost / total executions
- **Time to Value**: Minutes from signup to first successful edit

---

## 13. Risks & Mitigation

### 13.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| **Gemma3 API Instability** | Medium | High | Implement fallback VLM (e.g., GPT-4V), cache VLM results |
| **ComfyUI Quality Variance** | High | Medium | A/B test multiple pipelines, allow config overrides |
| **DSPy Refinement Overfitting** | Low | Medium | Monitor prompt diversity, cap iterations at N=5 |
| **Database Scalability** | Low | High | Partition tables early, consider TimescaleDB for time-series |
| **GPU Availability** | Medium | High | Queue system with position transparency, scale horizontally |

### 13.2 Product Risks

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| **User Prompt Quality** | High | Medium | Provide examples, implement prompt suggestions |
| **Expectation Mismatch** | Medium | High | Set clear limitations in UI, show confidence scores |
| **Slow Adoption** | Medium | Medium | Invest in onboarding tutorials, demo videos |
| **Privacy Concerns** | Low | High | Emphasize image deletion policy, add privacy FAQ |

### 13.3 Operational Risks

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| **Cost Overruns (API calls)** | Medium | High | Set budget alerts, optimize VLM calls (batch processing) |
| **Team Capacity** | High | Medium | Document extensively, cross-train team members |
| **Third-Party Dependencies** | Medium | High | Version lock critical libraries, maintain local mirrors |

---

## 14. Future Roadmap

### 14.1 Phase 2: Enhanced Features (Months 4-6)

**Planned Features**:
1. **Multi-Region Support**: Auto-detect and apply region-specific edits
   - Example: "Blur the person on the left" → VLM identifies specific person
   
2. **Style Presets**: Pre-defined editing styles
   - "Cinematic", "Vintage", "HDR", "Anime"
   - Users select preset + optional custom prompt
   
3. **Batch Processing**: Upload multiple images with same prompt
   - Queue management for bulk edits
   
4. **Advanced Feedback Loop**: Let users edit prompts after seeing results
   - "Try again with different approach" → DSPy learns from rejection

### 14.2 Phase 3: Expansion to Other Domains (Months 7-12)

**Planned Domains**:
1. **Code Generation**: Naive prompt → DSPy → Optimized code prompt
2. **Video Editing**: Frame-by-frame consistency with iterative refinement
3. **Text Generation**: Blog posts, marketing copy with quality scoring

**Architecture Reusability**:
- Abstract `EditingPipeline` interface
- Domain-specific implementations inherit core refinement logic
- Unified metadata schema with domain-specific extensions

### 14.3 Phase 4: Enterprise Features (Year 2)

- **Team Collaboration**: Shared prompt libraries, approval workflows
- **API Access**: Developer-friendly REST API with SDKs
- **Custom Model Training**: Fine-tune DSPy on company-specific data
- **SLA Guarantees**: 99.9% uptime, priority processing

---

## 15. Appendices

### 15.1 Glossary

| Term | Definition |
|------|------------|
| **Naive Prompt** | Unstructured, conversational user input without prompt engineering |
| **Alignment Score** | Metric (0-1) measuring fidelity between edit intent and output |
| **Entity** | Discrete object detected in image (person, car, tree, etc.) |
| **Correction Loop** | Iterative re-editing cycle triggered by low alignment scores |
| **Intrinsic Score** | Automated quality metric based on delta analysis |
| **Human Score** | User-provided rating (1-5 stars) normalized to 0-1 scale |
| **Delta Analysis** | Comparison of original vs edited image entity descriptions |
| **VLM** | Vision Language Model (e.g., Gemma3) for image understanding |
| **DSPy** | Framework for structured LLM prompting with refinement modules |

### 15.2 Reference Documentation

**External Resources**:
1. DSPy Documentation: https://dspy.ai/
2. ComfyUI Wiki: https://github.com/comfyanonymous/ComfyUI/wiki
3. Gemma3 API Docs: https://ai.google.dev/gemini-api/docs
4. Stable Diffusion Best Practices: https://stability.ai/blog/...

**Internal Documents**:
1. HLD: High-Level Design Document (provided)
2. API Specification: Detailed OpenAPI 3.0 schema
3. Database Schema: Full DDL scripts with migrations
4. Runbook: Operational procedures for common issues

### 15.3 Sample Test Data

**Test Image Set** (for validation):
1. `portrait_simple.jpg`: Single person, plain background
2. `landscape_complex.jpg`: Outdoor scene, 10+ entities
3. `product_photo.jpg`: Commercial product on white background
4. `street_scene.jpg`: Urban environment, vehicles, people
5. `abstract_art.jpg`: Non-representational image (edge case)

**Test Prompts**:
```json
[
  {"naive_prompt": "make background blurry", "expected_entities_preserved": ["person"]},
  {"naive_prompt": "change sky to sunset", "expected_mutations": ["sky"]},
  {"naive_prompt": "remove the car", "expected_removals": ["car"]},
  {"naive_prompt": "make it look vintage", "expected_style": "sepia_tones"},
  {"naive_prompt": "add sunglasses to person", "expected_additions": ["sunglasses"]}
]
```

### 15.4 Configuration Examples

**ComfyUI Default Config**:
```json
{
  "model": "sd_xl_base_1.0.safetensors",
  "steps": 30,
  "cfg_scale": 7.5,
  "sampler": "DPM++ 2M Karras",
  "scheduler": "normal",
  "denoise_strength": 0.7,
  "seed": -1
}
```

**DSPy Refinement Config**:
```python
DSPyConfig(
    lm=dspy.OpenAI(model='gpt-4'),
    max_refinement_iterations=3,
    refinement_prompt_template="""
    Given:
    - Naive prompt: {naive_prompt}
    - Image description: {image_desc}
    - Previous positive prompt: {prev_positive}
    - Previous negative prompt: {prev_negative}
    
    Generate an improved prompt pair that:
    1. Preserves user intent from naive prompt
    2. Adds technical specificity
    3. Avoids artifacts mentioned in previous negative prompt
    
    Output:
    - Positive: [refined positive prompt]
    - Negative: [refined negative prompt]
    """
)
```

---

## 16. Approval & Sign-off

### 16.1 Document Review

| Stakeholder | Role | Status | Date | Signature |
|------------|------|--------|------|-----------|
| Product Manager | PRD Author | ✅ Approved | 2025-10-14 | [Signature] |
| Engineering Lead | Technical Review | ⏳ Pending | - | - |
| UX Designer | User Flow Review | ⏳ Pending | - | - |
| Security Officer | Security Review | ⏳ Pending | - | - |

### 16.2 Next Steps

1. **Immediate** (Week 1):
   - Engineering team reviews PRD and HLD
   - Identify any blockers or missing requirements
   - Create detailed sprint plan (2-week sprints)

2. **Short-term** (Weeks 2-4):
   - Set up development environment
   - Implement core modules (VLM, DSPy, ComfyUI integration)
   - Begin unit testing

3. **Mid-term** (Weeks 5-8):
   - Integration testing
   - Deploy to staging environment
   - Begin beta user testing

4. **Launch** (Week 12):
   - Production deployment
   - Monitor metrics against success criteria
   - Iterate based on user feedback

---

**Document Version**: 1.0  
**Created**: October 14, 2025  
**Last Updated**: October 14, 2025  
**Status**: **Draft - Awaiting Approval**  
**Confidentiality**: Internal Use Only

---

## Document Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-13 | Product Team | Initial draft structure |
| 1.0 | 2025-10-14 | Product Team | Complete PRD with all sections |

---

**End of Product Requirements Document**