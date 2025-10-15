# Low-Level Design (LLD): AI-Powered Image Editing System with Iterative Refinement

## Document Information
- **Version**: 1.0
- **Date**: October 14, 2025
- **Status**: Draft
- **Base Path**: `F:\Softwares\ComfyUI\Python\custom_nodes\comfyui-interpreter\interpreter\src`

---

## Table of Contents
1. [Core Module](#1-core-module)
2. [Models Module](#2-models-module)
3. [Services Module](#3-services-module)
4. [Utils Module](#4-utils-module)

---

## 1. CORE MODULE

### 1.1 Orchestrator

**Path**: `src/core/orchestrator.py`

#### Class: `ExecutionOrchestrator`

**Purpose**: Coordinates the complete editing workflow across all modules.

**Dependencies**:
- `models.execution.ExecutionContext`
- `services.vlm_service.VLMService`
- `services.prompt_service.PromptGenerationService`
- `services.editing_service.ImageEditingService`
- `services.validation_service.ValidationService`
- `services.scoring_service.ScoringService`

**Functions**:

##### 1.1.1 `execute_editing_workflow`

**Input**:
- `naive_prompt: str` - User's natural language editing instruction
- `image_bytes: bytes` - Original image in bytes
- `user_id: str` - UUID of the user
- `config: ExecutionConfig` - Configuration parameters

**Input Datatypes**:
```python
naive_prompt: str
image_bytes: bytes
user_id: str
config: ExecutionConfig (Pydantic model)
```

**Internal Processing**:
1. Create `ExecutionContext` with unique execution_id
2. Call `VLMService.analyze_image()` with image_bytes
3. Store original_description in context
4. Call `PromptGenerationService.generate_initial_prompts()` with naive_prompt and description
5. Call `PromptGenerationService.refine_prompts()` N times (default 3)
6. Initialize correction_loop counter k=0
7. Enter correction loop:
   - Call `ImageEditingService.edit_image()` with prompts
   - Call `VLMService.analyze_image()` on edited image
   - Call `ValidationService.calculate_alignment()` with both descriptions
   - If alignment < 0.60 and k < 10: increment k, continue loop
   - If alignment >= 0.90: break loop
   - If k >= 10: break with warning
8. Call `ScoringService.calculate_intrinsic_score()` with alignment metrics
9. Return `ExecutionResult` object

**Output**:
- `ExecutionResult` - Pydantic model containing:
  - execution_id: str
  - edited_image_bytes: bytes
  - alignment_score: float
  - intrinsic_score: float
  - correction_loops: int
  - final_prompts: PromptPair
  - metadata: dict

**Output Datatypes**:
```python
ExecutionResult (Pydantic model with above fields)
```

---

##### 1.1.2 `handle_user_feedback`

**Input**:
- `execution_id: str` - UUID of completed execution
- `human_rating: int` - User rating 1-5
- `comments: Optional[str]` - Optional feedback text

**Input Datatypes**:
```python
execution_id: str
human_rating: int (constrained 1-5)
comments: Optional[str]
```

**Internal Processing**:
1. Validate execution_id exists in database
2. Normalize human_rating to 0-1 scale (rating / 5.0)
3. Retrieve intrinsic_score from database
4. Call `ScoringService.calculate_final_score()` with both scores
5. Update database record with human_rating, final_score, comments
6. Return confirmation

**Output**:
- `FeedbackResult` - Pydantic model containing:
  - execution_id: str
  - final_score: float
  - message: str

**Output Datatypes**:
```python
FeedbackResult (Pydantic model)
```

---

### 1.2 Pipeline Manager

**Path**: `src/core/pipeline_manager.py`

#### Class: `CorrectionLoopManager`

**Purpose**: Manages iterative correction loop logic and termination conditions.

**Functions**:

##### 1.2.1 `should_continue_loop`

**Input**:
- `alignment_score: float` - Current alignment score (0-1)
- `iteration_count: int` - Current iteration number
- `max_iterations: int` - Maximum allowed iterations

**Input Datatypes**:
```python
alignment_score: float
iteration_count: int
max_iterations: int
```

**Internal Processing**:
1. Check if alignment_score >= 0.90 (success threshold)
2. If yes, return False (exit loop)
3. Check if alignment_score < 0.60 (retry threshold)
4. If no (score between 0.60-0.90), return False (acceptable)
5. Check if iteration_count >= max_iterations
6. If yes, return False (max attempts reached)
7. Otherwise return True (continue loop)

**Output**:
- `should_continue: bool` - Whether to continue loop
- `reason: LoopExitReason` - Enum explaining decision

**Output Datatypes**:
```python
Tuple[bool, LoopExitReason]
```

---

##### 1.2.2 `build_iteration_context`

**Input**:
- `iteration_number: int` - Current iteration
- `previous_score: float` - Score from last iteration
- `execution_context: ExecutionContext` - Accumulated context

**Input Datatypes**:
```python
iteration_number: int
previous_score: float
execution_context: ExecutionContext (Pydantic model)
```

**Internal Processing**:
1. Extract history from execution_context
2. Create context string with format: "Iteration {n}, previous score: {score}"
3. Include previous prompts used
4. Include mutation feedback from delta analysis
5. Return formatted context dictionary

**Output**:
- `iteration_context: dict` - Context for next editing attempt

**Output Datatypes**:
```python
dict[str, Any]
```

---

### 1.3 Configuration Manager

**Path**: `src/core/config_manager.py`

#### Class: `ConfigurationManager`

**Purpose**: Centralized configuration management with validation.

**Functions**:

##### 1.3.1 `load_config`

**Input**:
- `config_path: Optional[str]` - Path to config file (JSON/YAML)
- `env_override: bool` - Whether to override with environment variables

**Input Datatypes**:
```python
config_path: Optional[str]
env_override: bool
```

**Internal Processing**:
1. If config_path provided, read file and parse JSON/YAML
2. If env_override is True, read environment variables
3. Merge configurations (env vars take precedence)
4. Validate against `SystemConfig` Pydantic model
5. Set default values for missing optional fields
6. Return validated config object

**Output**:
- `SystemConfig` - Validated configuration

**Output Datatypes**:
```python
SystemConfig (Pydantic model)
```

---

##### 1.3.2 `get_component_config`

**Input**:
- `component_name: str` - Name of component (e.g., "vlm", "dspy", "comfyui")

**Input Datatypes**:
```python
component_name: str
```

**Internal Processing**:
1. Retrieve component section from loaded config
2. If not found, return default config for that component
3. Validate against component-specific Pydantic model
4. Return validated config

**Output**:
- `ComponentConfig` - Component-specific configuration

**Output Datatypes**:
```python
Union[VLMConfig, DSPyConfig, ComfyUIConfig, DatabaseConfig]
```

---

## 2. MODELS MODULE

### 2.1 Execution Models

**Path**: `src/models/execution.py`

#### Class: `ExecutionContext` (Pydantic BaseModel)

**Purpose**: Immutable execution state container.

**Fields**:
- `execution_id: str` - UUID
- `user_id: str` - UUID
- `naive_prompt: str` - Original user input
- `created_at: datetime` - Timestamp
- `status: ExecutionStatus` - Enum (processing, validating, completed, failed)
- `original_description: Optional[ImageDescription]` - VLM output
- `edited_description: Optional[ImageDescription]` - VLM output after editing
- `prompt_history: list[PromptPair]` - All generated prompts
- `correction_loops: int` - Number of correction iterations
- `metadata: dict` - Additional tracking data

---

#### Class: `ExecutionResult` (Pydantic BaseModel)

**Purpose**: Output container for completed execution.

**Fields**:
- `execution_id: str`
- `status: ExecutionStatus`
- `edited_image_bytes: bytes`
- `alignment_score: float`
- `intrinsic_score: float`
- `correction_loops: int`
- `final_prompts: PromptPair`
- `delta_analysis: DeltaAnalysis`
- `execution_time_ms: int`
- `error_message: Optional[str]`

---

#### Enum: `ExecutionStatus`

**Values**:
- `PROCESSING = "processing"`
- `VALIDATING = "validating"`
- `CORRECTING = "correcting"`
- `COMPLETED = "completed"`
- `FAILED = "failed"`
- `TIMEOUT = "timeout"`

---

#### Enum: `LoopExitReason`

**Values**:
- `SUCCESS_THRESHOLD = "alignment_score >= 0.90"`
- `ACCEPTABLE_THRESHOLD = "alignment_score >= 0.60"`
- `MAX_ITERATIONS = "reached max iterations"`
- `ERROR = "error occurred"`

---

### 2.2 Image Models

**Path**: `src/models/image.py`

#### Class: `ImageDescription` (Pydantic BaseModel)

**Purpose**: Structured representation of VLM analysis.

**Fields**:
- `entities: list[Entity]` - Detected objects
- `scene_description: str` - Overall scene context
- `overall_mood: str` - e.g., "bright and cheerful"
- `lighting: str` - e.g., "natural daylight"
- `confidence: float` - VLM confidence score

---

#### Class: `Entity` (Pydantic BaseModel)

**Purpose**: Individual object in image.

**Fields**:
- `index: int` - Unique identifier within image
- `position: BoundingBox` - Location coordinates
- `entity_type: str` - e.g., "Person", "Car", "Tree"
- `shape: str` - e.g., "Rectangle", "Oval"
- `color_hex: str` - Dominant color
- `description: str` - Natural language description
- `confidence: float` - Detection confidence

---

#### Class: `BoundingBox` (Pydantic BaseModel)

**Purpose**: Spatial coordinates.

**Fields**:
- `x: int` - Top-left X coordinate
- `y: int` - Top-left Y coordinate
- `width: int` - Box width
- `height: int` - Box height

---

### 2.3 Prompt Models

**Path**: `src/models/prompt.py`

#### Class: `PromptPair` (Pydantic BaseModel)

**Purpose**: Paired positive/negative prompts.

**Fields**:
- `positive: str` - What to generate/emphasize
- `negative: str` - What to avoid
- `iteration: int` - Refinement iteration number
- `timestamp: datetime` - Generation time

---

#### Class: `PromptGenerationRequest` (Pydantic BaseModel)

**Purpose**: Input for prompt generation.

**Fields**:
- `naive_prompt: str`
- `image_description: ImageDescription`
- `previous_prompt: Optional[PromptPair]`
- `context: Optional[dict]`

---

### 2.4 Validation Models

**Path**: `src/models/validation.py`

#### Class: `DeltaAnalysis` (Pydantic BaseModel)

**Purpose**: Comparison between original and edited images.

**Fields**:
- `preserved_entities: list[int]` - Entity indices unchanged
- `mutated_entities: list[EntityMutation]` - Changed entities
- `unintended_mutations: list[int]` - Unexpected changes
- `alignment_score: float` - Overall alignment metric

---

#### Class: `EntityMutation` (Pydantic BaseModel)

**Purpose**: Details of entity change.

**Fields**:
- `entity_index: int`
- `mutation_type: MutationType` - Enum
- `from_state: Entity`
- `to_state: Entity`
- `alignment_with_prompt: float`
- `was_intended: bool`

---

#### Enum: `MutationType`

**Values**:
- `PRESERVED = "preserved"`
- `COLOR_CHANGE = "color_change"`
- `POSITION_SHIFT = "position_shift"`
- `REMOVED = "removed"`
- `ADDED = "added"`
- `STYLE_CHANGE = "style_change"`

---

### 2.5 Configuration Models

**Path**: `src/models/config.py`

#### Class: `SystemConfig` (Pydantic BaseModel)

**Purpose**: Master configuration.

**Fields**:
- `vlm_config: VLMConfig`
- `dspy_config: DSPyConfig`
- `comfyui_config: ComfyUIConfig`
- `database_config: DatabaseConfig`
- `execution_config: ExecutionConfig`

---

#### Class: `VLMConfig` (Pydantic BaseModel)

**Fields**:
- `model_name: str` - Default: "gemma3"
- `api_endpoint: str`
- `api_key: Optional[str]`
- `timeout_seconds: int` - Default: 30
- `max_retries: int` - Default: 3
- `confidence_threshold: float` - Default: 0.7

---

#### Class: `DSPyConfig` (Pydantic BaseModel)

**Fields**:
- `reasoning_model: str` - Default: "ollama/qwen3:8b"
- `vision_model: str` - Default: "ollama/gemma3"
- `max_refinement_iterations: int` - Default: 3
- `temperature: float` - Default: 0.7
- `max_tokens: int` - Default: 500

---

#### Class: `ComfyUIConfig` (Pydantic BaseModel)

**Fields**:
- `workflow_path: str`
- `model_name: str` - Default: "sd_xl_base_1.0.safetensors"
- `steps: int` - Default: 30
- `cfg_scale: float` - Default: 7.5
- `sampler: str` - Default: "DPM++ 2M Karras"
- `denoise_strength: float` - Default: 0.7
- `timeout_seconds: int` - Default: 120

---

#### Class: `ExecutionConfig` (Pydantic BaseModel)

**Fields**:
- `max_correction_loops: int` - Default: 10
- `success_threshold: float` - Default: 0.90
- `retry_threshold: float` - Default: 0.60
- `enable_early_stopping: bool` - Default: True

---

## 3. SERVICES MODULE

### 3.1 VLM Service

**Path**: `src/services/vlm_service.py`

#### Class: `VLMService`

**Purpose**: Interface to Vision Language Model (Gemma3).

**Dependencies**:
- `dspy.LM`
- `models.image.ImageDescription`
- `models.config.VLMConfig`

**Functions**:

##### 3.1.1 `__init__`

**Input**:
- `config: VLMConfig`

**Internal Processing**:
1. Initialize DSPy LM with ollama/gemma3
2. Store config parameters
3. Set up retry decorator with exponential backoff

**Output**: None (constructor)

---

##### 3.1.2 `analyze_image`

**Input**:
- `image_bytes: bytes` - Image binary data
- `context: Optional[str]` - Additional context for analysis

**Input Datatypes**:
```python
image_bytes: bytes
context: Optional[str]
```

**Internal Processing**:
1. Encode image_bytes to base64 string
2. Construct DSPy prompt with system instructions:
   - "Analyze this image and extract entities, scene description, mood, and lighting"
3. If context provided, append to prompt
4. Call DSPy vision model with image and prompt
5. Parse JSON response into Entity objects
6. Validate bounding boxes within image dimensions
7. Filter entities below confidence threshold
8. Create ImageDescription object
9. Handle exceptions (timeout, API errors)

**Output**:
- `ImageDescription` - Structured analysis result

**Output Datatypes**:
```python
ImageDescription (Pydantic model)
```

---

##### 3.1.3 `re_analyze_with_retry`

**Input**:
- `image_bytes: bytes`
- `max_attempts: int` - Default: 3

**Input Datatypes**:
```python
image_bytes: bytes
max_attempts: int
```

**Internal Processing**:
1. Initialize attempt counter
2. Loop up to max_attempts:
   - Call `analyze_image()`
   - If successful and confidence > threshold, return result
   - If failed, wait exponentially (2^attempt seconds)
3. If all attempts fail, raise VLMServiceException

**Output**:
- `ImageDescription` or raises exception

**Output Datatypes**:
```python
ImageDescription
```

---

### 3.2 Prompt Generation Service

**Path**: `src/services/prompt_service.py`

#### Class: `PromptGenerationService`

**Purpose**: DSPy-powered prompt engineering with refinement.

**Dependencies**:
- `dspy.ChainOfThought`
- `dspy.Refine`
- `models.prompt.PromptPair`
- `models.config.DSPyConfig`

**Functions**:

##### 3.2.1 `__init__`

**Input**:
- `config: DSPyConfig`

**Internal Processing**:
1. Configure DSPy with ollama/qwen3:8b as reasoning model
2. Initialize ChainOfThought module
3. Initialize Refine module
4. Load prompt templates from config

**Output**: None (constructor)

---

##### 3.2.2 `generate_initial_prompts`

**Input**:
- `naive_prompt: str` - User's original input
- `image_description: ImageDescription` - VLM analysis

**Input Datatypes**:
```python
naive_prompt: str
image_description: ImageDescription
```

**Internal Processing**:
1. Construct DSPy input dictionary:
   ```python
   {
     "naive_prompt": naive_prompt,
     "image_context": image_description.model_dump_json(),
     "task": "Generate positive and negative prompts for image editing"
   }
   ```
2. Call `dspy.ChainOfThought` with input
3. Extract reasoning steps from output
4. Parse positive_prompt and negative_prompt from response
5. Validate prompts (length, quality checks)
6. Create PromptPair with iteration=0
7. Return PromptPair

**Output**:
- `PromptPair` - Initial prompt pair

**Output Datatypes**:
```python
PromptPair (Pydantic model)
```

---

##### 3.2.3 `refine_prompts`

**Input**:
- `naive_prompt: str`
- `image_description: ImageDescription`
- `previous_prompt: PromptPair`
- `iteration: int`
- `feedback: Optional[dict]` - Alignment feedback from validation

**Input Datatypes**:
```python
naive_prompt: str
image_description: ImageDescription
previous_prompt: PromptPair
iteration: int
feedback: Optional[dict]
```

**Internal Processing**:
1. Construct refinement input:
   ```python
   {
     "naive_prompt": naive_prompt,
     "image_context": image_description.model_dump_json(),
     "previous_positive": previous_prompt.positive,
     "previous_negative": previous_prompt.negative,
     "iteration": iteration,
     "feedback": feedback or {}
   }
   ```
2. Call `dspy.Refine` module
3. Extract refined positive and negative prompts
4. Check token diversity compared to previous (avoid degradation)
5. If diversity decreases > 30%, return previous prompt
6. Create new PromptPair with iteration=n
7. Return refined PromptPair

**Output**:
- `PromptPair` - Refined prompt pair

**Output Datatypes**:
```python
PromptPair
```

---

##### 3.2.4 `refine_multiple_iterations`

**Input**:
- `naive_prompt: str`
- `image_description: ImageDescription`
- `initial_prompt: PromptPair`
- `num_iterations: int` - Default: 3

**Input Datatypes**:
```python
naive_prompt: str
image_description: ImageDescription
initial_prompt: PromptPair
num_iterations: int
```

**Internal Processing**:
1. Initialize current_prompt = initial_prompt
2. Initialize prompt_history list
3. Loop from 1 to num_iterations:
   - Call `refine_prompts()` with current_prompt
   - Append result to prompt_history
   - Update current_prompt to result
   - If convergence detected (< 10% change), break early
4. Return final prompt and full history

**Output**:
- `final_prompt: PromptPair`
- `history: list[PromptPair]`

**Output Datatypes**:
```python
Tuple[PromptPair, list[PromptPair]]
```

---

### 3.3 Image Editing Service

**Path**: `src/services/editing_service.py`

#### Class: `ImageEditingService`

**Purpose**: Interface to ComfyUI editing pipeline.

**Dependencies**:
- `PIL.Image`
- `base64`
- `models.prompt.PromptPair`
- `models.config.ComfyUIConfig`

**Functions**:

##### 3.3.1 `__init__`

**Input**:
- `config: ComfyUIConfig`

**Internal Processing**:
1. Load ComfyUI workflow JSON from config.workflow_path
2. Validate workflow structure
3. Initialize ComfyUI API client (if applicable)
4. Set timeout parameters

**Output**: None (constructor)

---

##### 3.3.2 `edit_image`

**Input**:
- `original_image_bytes: bytes`
- `prompt_pair: PromptPair`
- `iteration_context: Optional[dict]`

**Input Datatypes**:
```python
original_image_bytes: bytes
prompt_pair: PromptPair
iteration_context: Optional[dict]
```

**Internal Processing**:
1. Decode image_bytes to PIL.Image
2. Validate image dimensions (512-2048 range)
3. Resize if necessary (preserve aspect ratio)
4. Prepare ComfyUI workflow parameters:
   ```python
   {
     "positive_prompt": prompt_pair.positive,
     "negative_prompt": prompt_pair.negative,
     "steps": config.steps,
     "cfg_scale": config.cfg_scale,
     "denoise_strength": config.denoise_strength,
     "seed": -1  # Random seed
   }
   ```
5. If iteration_context provided, adjust denoise_strength (reduce by 0.1 per iteration)
6. Execute ComfyUI workflow (subprocess or API call)
7. Wait for completion with timeout
8. Load result image from output path
9. Convert back to bytes (PNG format)
10. Validate output integrity (dimensions match, file not corrupted)
11. Return edited image bytes

**Output**:
- `edited_image_bytes: bytes`

**Output Datatypes**:
```python
bytes
```

---

##### 3.3.3 `edit_with_fallback`

**Input**:
- `original_image_bytes: bytes`
- `prompt_pair: PromptPair`
- `iteration_context: Optional[dict]`

**Input Datatypes**:
```python
original_image_bytes: bytes
prompt_pair: PromptPair
iteration_context: Optional[dict]
```

**Internal Processing**:
1. Try `edit_image()` with normal settings
2. If timeout or error:
   - Reduce steps from 30 to 20
   - Reduce denoise_strength by 0.2
   - Retry once
3. If still fails, raise EditingServiceException with details

**Output**:
- `edited_image_bytes: bytes`

**Output Datatypes**:
```python
bytes
```

---

### 3.4 Validation Service

**Path**: `src/services/validation_service.py`

#### Class: `ValidationService`

**Purpose**: Calculate alignment scores and delta analysis.

**Dependencies**:
- `models.image.ImageDescription`
- `models.validation.DeltaAnalysis`
- `models.prompt.PromptPair`

**Functions**:

##### 3.4.1 `calculate_delta`

**Input**:
- `original_desc: ImageDescription`
- `edited_desc: ImageDescription`
- `prompt_pair: PromptPair`

**Input Datatypes**:
```python
original_desc: ImageDescription
edited_desc: ImageDescription
prompt_pair: PromptPair
```

**Internal Processing**:
1. Extract entities from both descriptions
2. Create entity matching map by spatial proximity:
   - For each original entity, find closest edited entity
   - Match if distance < threshold and type matches
3. Classify entities:
   - Preserved: Position and color unchanged (±5%)
   - Mutated: Changed but matched
   - Removed: No match in edited
   - Added: New in edited, no match in original
4. For each mutation, check alignment with prompt:
   - Parse positive_prompt for intent keywords
   - Check if mutation matches intent (NLP similarity)
   - Calculate alignment score per mutation (0-1)
5. Identify unintended mutations (alignment < 0.5)
6. Create EntityMutation objects for all changes
7. Create DeltaAnalysis object with classified entities

**Output**:
- `DeltaAnalysis` - Detailed comparison

**Output Datatypes**:
```python
DeltaAnalysis (Pydantic model)
```

---

##### 3.4.2 `calculate_alignment`

**Input**:
- `delta_analysis: DeltaAnalysis`
- `total_entities: int`
- `intended_mutations: int` - Expected number of changes

**Input Datatypes**:
```python
delta_analysis: DeltaAnalysis
total_entities: int
intended_mutations: int
```

**Internal Processing**:
1. Calculate preservation score:
   ```
   preservation_score = len(preserved_entities) / total_entities
   ```
2. Calculate mutation alignment score:
   ```
   mutation_score = sum(m.alignment_with_prompt for m in mutated_entities if m.was_intended) / intended_mutations
   ```
   - If intended_mutations = 0, mutation_score = 1.0
3. Calculate unintended mutation penalty:
   ```
   penalty = len(unintended_mutations) / total_entities
   ```
4. Compute weighted alignment:
   ```
   alignment = (preservation_score * 0.4) + (mutation_score * 0.4) + ((1 - penalty) * 0.2)
   ```
5. Clamp result to [0.0, 1.0]
6. Update delta_analysis.alignment_score
7. Return alignment score

**Output**:
- `alignment_score: float` (0.0 to 1.0)

**Output Datatypes**:
```python
float
```

---

##### 3.4.3 `validate_with_context`

**Input**:
- `original_desc: ImageDescription`
- `edited_desc: ImageDescription`
- `prompt_pair: PromptPair`
- `execution_context: ExecutionContext`

**Input Datatypes**:
```python
original_desc: ImageDescription
edited_desc: ImageDescription
prompt_pair: PromptPair
execution_context: ExecutionContext
```

**Internal Processing**:
1. Call `calculate_delta()` to get DeltaAnalysis
2. Extract intended_mutations from naive_prompt parsing (count target objects)
3. Call `calculate_alignment()` with delta and counts
4. Create validation metadata:
   ```python
   {
     "alignment_score": score,
     "preserved_count": len(preserved),
     "mutated_count": len(mutated),
     "unintended_count": len(unintended),
     "timestamp": datetime.now()
   }
   ```
5. Return tuple of score and delta

**Output**:
- `alignment_score: float`
- `delta_analysis: DeltaAnalysis`

**Output Datatypes**:
```python
Tuple[float, DeltaAnalysis]
```

---

### 3.5 Scoring Service

**Path**: `src/services/scoring_service.py`

#### Class: `ScoringService`

**Purpose**: Calculate intrinsic and final hybrid scores.

**Functions**:

##### 3.5.1 `calculate_intrinsic_score`

**Input**:
- `delta_analysis: DeltaAnalysis`
- `execution_metadata: dict`

**Input Datatypes**:
```python
delta_analysis: DeltaAnalysis
execution_metadata: dict
```

**Internal Processing**:
1. Base score is delta_analysis.alignment_score
2. Apply quality modifiers:
   - If correction_loops > 5: reduce by 0.05 per excess loop
   - If execution_time > threshold: reduce by 0.02
3. Apply confidence weighting from VLM:
   ```
   weighted_score = base_score * avg_entity_confidence
   ```
4. Clamp final score to [0.0, 1.0]
5. Return intrinsic_score

**Output**:
- `intrinsic_score: float`

**Output Datatypes**:
```python
float
```

---

##### 3.5.2 `calculate_final_score`

**Input**:
- `intrinsic_score: float`
- `human_rating: float` (0-1 normalized)

**Input Datatypes**:
```python
intrinsic_score: float
human_rating: float
```

**Internal Processing**:
1. Validate inputs are in [0, 1] range
2. Calculate weighted average:
   ```
   final_score = (intrinsic_score * 0.45) + (human_rating * 0.55)
   ```
3. Round to 2 decimal places
4. Return final_score

**Output**:
- `final_score: float`

**Output Datatypes**:
```python
float
```

---

##### 3.5.3 `generate_score_breakdown`

**Input**:
- `intrinsic_score: float`
- `human_rating: float`
- `delta_analysis: DeltaAnalysis`

**Input Datatypes**:
```python
intrinsic_score: float
human_rating: float
delta_analysis: DeltaAnalysis
```

**Internal Processing**:
1. Create breakdown dictionary:
   ```python
   {
     "intrinsic_score": intrinsic_score,
     "intrinsic_weight": 0.45,
     "human_rating": human_rating,
     "human_weight": 0.55,
     "final_score": calculate_final_score(intrinsic, human),
     "components": {
       "preservation": preserved_count / total,
       "intended_changes": aligned_mutations / total_mutations,
       "unintended_penalty": unintended_count / total
     }
   }
   ```
2. Add descriptive labels (high/medium/low)
3. Return breakdown

**Output**:
- `score_breakdown: dict`

**Output Datatypes**:
```python
dict[str, Any]
```

---

### 3.6 Database Service

**Path**: `src/services/database_service.py`

#### Class: `DatabaseService`

**Purpose**: Handle all database operations for execution metadata.

**Dependencies**:
- `asyncpg` or `sqlalchemy` (async mode)
- `models.execution.ExecutionContext`
- `models.config.DatabaseConfig`

**Functions**:

##### 3.6.1 `__init__`

**Input**:
- `config: DatabaseConfig`

**Internal Processing**:
1. Initialize database connection pool
2. Load connection string from config
3. Set pool size parameters (min=5, max=20)
4. Test connection on startup
5. Create tables if not exists (migrations)

**Output**: None (constructor)

---

##### 3.6.2 `save_execution_metadata`

**Input**:
- `execution_context: ExecutionContext`
- `execution_result: ExecutionResult`
- `delta_analysis: DeltaAnalysis`

**Input Datatypes**:
```python
execution_context: ExecutionContext
execution_result: ExecutionResult
delta_analysis: DeltaAnalysis
```

**Internal Processing**:
1. Begin database transaction
2. Extract all fields from input models
3. Serialize JSONB fields:
   - original_description
   - final_description
   - prompt_history
   - delta_analysis
4. Prepare INSERT statement for `execution_runs` table
5. Execute insert with parameterized query
6. Commit transaction
7. If error occurs, rollback and raise DatabaseException
8. Return execution_id

**Output**:
- `execution_id: str` - Confirmed UUID

**Output Datatypes**:
```python
str
```

---

##### 3.6.3 `update_human_feedback`

**Input**:
- `execution_id: str`
- `human_rating: float`
- `final_score: float`
- `comments: Optional[str]`

**Input Datatypes**:
```python
execution_id: str
human_rating: float
final_score: float
comments: Optional[str]
```

**Internal Processing**:
1. Validate execution_id exists
2. Prepare UPDATE statement:
   ```sql
   UPDATE execution_runs
   SET human_rating = $1,
       final_score = $2,
       comments = $3,
       updated_at = NOW()
   WHERE execution_id = $4
   ```
3. Execute update with parameters
4. Check rows affected (should be 1)
5. Commit transaction
6. Return success boolean

**Output**:
- `success: bool`

**Output Datatypes**:
```python
bool
```

---

##### 3.6.4 `get_execution_by_id`

**Input**:
- `execution_id: str`

**Input Datatypes**:
```python
execution_id: str
```

**Internal Processing**:
1. Prepare SELECT query:
   ```sql
   SELECT * FROM execution_runs WHERE execution_id = $1
   ```
2. Execute query
3. Fetch one row
4. If not found, raise ExecutionNotFoundException
5. Deserialize JSONB fields back to Pydantic models
6. Construct ExecutionContext object
7. Return object

**Output**:
- `ExecutionContext` - Reconstructed context

**Output Datatypes**:
```python
ExecutionContext
```

---

##### 3.6.5 `save_entity_deltas`

**Input**:
- `execution_id: str`
- `entity_mutations: list[EntityMutation]`

**Input Datatypes**:
```python
execution_id: str
entity_mutations: list[EntityMutation]
```

**Internal Processing**:
1. Begin transaction
2. For each mutation in entity_mutations:
   - Extract fields (original state, edited state, mutation type)
   - Serialize position JSONBs
   - Prepare INSERT for `entity_deltas` table
   - Execute insert
3. Commit transaction after all inserts
4. Return count of inserted records

**Output**:
- `inserted_count: int`

**Output Datatypes**:
```python
int
```

---

##### 3.6.6 `get_execution_statistics`

**Input**:
- `user_id: Optional[str]` - Filter by user, None for all
- `start_date: Optional[datetime]`
- `end_date: Optional[datetime]`

**Input Datatypes**:
```python
user_id: Optional[str]
start_date: Optional[datetime]
end_date: Optional[datetime]
```

**Internal Processing**:
1. Build dynamic query with filters:
   ```sql
   SELECT 
     COUNT(*) as total_executions,
     AVG(alignment_score) as avg_alignment,
     AVG(final_score) as avg_final_score,
     AVG(correction_loops) as avg_loops,
     AVG(total_execution_time_ms) as avg_time_ms
   FROM execution_runs
   WHERE (user_id = $1 OR $1 IS NULL)
     AND (created_at >= $2 OR $2 IS NULL)
     AND (created_at <= $3 OR $3 IS NULL)
   ```
2. Execute query with parameters
3. Fetch result row
4. Convert to dictionary
5. Return statistics

**Output**:
- `statistics: dict` - Aggregated metrics

**Output Datatypes**:
```python
dict[str, float]
```

---

## 4. UTILS MODULE

### 4.1 Image Utilities

**Path**: `src/utils/image_utils.py`

#### Class: `ImageProcessor`

**Purpose**: Image manipulation and validation utilities.

**Functions**:

##### 4.1.1 `validate_image`

**Input**:
- `image_bytes: bytes`

**Input Datatypes**:
```python
image_bytes: bytes
```

**Internal Processing**:
1. Try to load image using PIL.Image.open()
2. Check if image is corrupted (catch exceptions)
3. Verify format is supported (JPG, PNG, WebP)
4. Check dimensions are within range (512-2048)
5. Check file size < 10MB
6. Return validation result with details

**Output**:
- `is_valid: bool`
- `validation_details: dict`

**Output Datatypes**:
```python
Tuple[bool, dict[str, Any]]
```

---

##### 4.1.2 `resize_image`

**Input**:
- `image_bytes: bytes`
- `target_size: tuple[int, int]` - (width, height)
- `preserve_aspect: bool` - Default True

**Input Datatypes**:
```python
image_bytes: bytes
target_size: tuple[int, int]
preserve_aspect: bool
```

**Internal Processing**:
1. Load image from bytes using PIL
2. Get current dimensions
3. If preserve_aspect is True:
   - Calculate aspect ratio
   - Resize to fit within target_size maintaining ratio
   - Use Lanczos resampling for quality
4. Else:
   - Resize directly to target_size (may distort)
5. Convert back to bytes (PNG format)
6. Return resized image bytes

**Output**:
- `resized_image_bytes: bytes`

**Output Datatypes**:
```python
bytes
```

---

##### 4.1.3 `encode_image_base64`

**Input**:
- `image_bytes: bytes`

**Input Datatypes**:
```python
image_bytes: bytes
```

**Internal Processing**:
1. Encode bytes using base64.b64encode()
2. Convert to UTF-8 string
3. Add data URI prefix if needed: "data:image/png;base64,"
4. Return encoded string

**Output**:
- `base64_string: str`

**Output Datatypes**:
```python
str
```

---

##### 4.1.4 `decode_image_base64`

**Input**:
- `base64_string: str`

**Input Datatypes**:
```python
base64_string: str
```

**Internal Processing**:
1. Remove data URI prefix if present
2. Decode using base64.b64decode()
3. Validate resulting bytes are valid image
4. Return image bytes

**Output**:
- `image_bytes: bytes`

**Output Datatypes**:
```python
bytes
```

---

##### 4.1.5 `calculate_image_hash`

**Input**:
- `image_bytes: bytes`

**Input Datatypes**:
```python
image_bytes: bytes
```

**Internal Processing**:
1. Use hashlib.sha256() to hash bytes
2. Return hexadecimal digest
3. Use for deduplication checks

**Output**:
- `image_hash: str`

**Output Datatypes**:
```python
str
```

---

### 4.2 Prompt Utilities

**Path**: `src/utils/prompt_utils.py`

#### Class: `PromptAnalyzer`

**Purpose**: Analyze and validate prompt quality.

**Functions**:

##### 4.2.1 `calculate_token_diversity`

**Input**:
- `prompt_text: str`

**Input Datatypes**:
```python
prompt_text: str
```

**Internal Processing**:
1. Tokenize prompt (split by spaces, remove punctuation)
2. Convert to lowercase
3. Calculate unique token count
4. Calculate diversity ratio:
   ```
   diversity = unique_tokens / total_tokens
   ```
5. Return diversity score (0-1)

**Output**:
- `diversity_score: float`

**Output Datatypes**:
```python
float
```

---

##### 4.2.2 `extract_intent_keywords`

**Input**:
- `naive_prompt: str`

**Input Datatypes**:
```python
naive_prompt: str
```

**Internal Processing**:
1. Define keyword categories:
   - Actions: ["remove", "add", "change", "make", "blur", "sharpen"]
   - Targets: ["background", "sky", "person", "color", "lighting"]
   - Styles: ["vintage", "dramatic", "bright", "dark", "cinematic"]
2. Parse prompt for keywords using regex
3. Extract matched keywords by category
4. Return structured intent dictionary

**Output**:
- `intent: dict` - Categorized keywords

**Output Datatypes**:
```python
dict[str, list[str]]
```

---

##### 4.2.3 `validate_prompt_quality`

**Input**:
- `prompt_text: str`
- `min_length: int` - Default 10
- `max_length: int` - Default 500

**Input Datatypes**:
```python
prompt_text: str
min_length: int
max_length: int
```

**Internal Processing**:
1. Check length is within bounds
2. Check for empty or whitespace-only
3. Check for excessive repetition (same word > 3 times)
4. Calculate diversity score
5. Check for forbidden patterns (SQL injection, scripts)
6. Return validation result with issues list

**Output**:
- `is_valid: bool`
- `issues: list[str]`

**Output Datatypes**:
```python
Tuple[bool, list[str]]
```

---

##### 4.2.4 `compare_prompt_similarity`

**Input**:
- `prompt1: str`
- `prompt2: str`

**Input Datatypes**:
```python
prompt1: str
prompt2: str
```

**Internal Processing**:
1. Tokenize both prompts
2. Create token sets
3. Calculate Jaccard similarity:
   ```
   similarity = len(set1 ∩ set2) / len(set1 ∪ set2)
   ```
4. Also calculate cosine similarity using TF-IDF vectors
5. Return average of both metrics

**Output**:
- `similarity_score: float` (0-1)

**Output Datatypes**:
```python
float
```

---

### 4.3 Validation Utilities

**Path**: `src/utils/validation_utils.py`

#### Class: `EntityMatcher`

**Purpose**: Match entities between original and edited images.

**Functions**:

##### 4.3.1 `calculate_spatial_distance`

**Input**:
- `bbox1: BoundingBox`
- `bbox2: BoundingBox`

**Input Datatypes**:
```python
bbox1: BoundingBox
bbox2: BoundingBox
```

**Internal Processing**:
1. Calculate center points of both boxes:
   ```
   center1 = (bbox1.x + bbox1.width/2, bbox1.y + bbox1.height/2)
   center2 = (bbox2.x + bbox2.width/2, bbox2.y + bbox2.height/2)
   ```
2. Calculate Euclidean distance between centers:
   ```
   distance = sqrt((center1.x - center2.x)^2 + (center1.y - center2.y)^2)
   ```
3. Return distance

**Output**:
- `distance: float`

**Output Datatypes**:
```python
float
```

---

##### 4.3.2 `match_entities`

**Input**:
- `original_entities: list[Entity]`
- `edited_entities: list[Entity]`
- `distance_threshold: float` - Default 50 pixels

**Input Datatypes**:
```python
original_entities: list[Entity]
edited_entities: list[Entity]
distance_threshold: float
```

**Internal Processing**:
1. Create empty matching dictionary
2. For each original_entity:
   - Calculate distances to all edited_entities
   - Filter by entity_type match
   - Find minimum distance match
   - If distance < threshold, add to matches
   - Otherwise mark as removed
3. Identify edited_entities not in matches (added entities)
4. Return matching map and unmatched lists

**Output**:
- `matches: dict[int, int]` - Original index → Edited index
- `removed_indices: list[int]`
- `added_indices: list[int]`

**Output Datatypes**:
```python
Tuple[dict[int, int], list[int], list[int]]
```

---

##### 4.3.3 `calculate_color_distance`

**Input**:
- `color_hex1: str` - e.g., "#A3B2C1"
- `color_hex2: str`

**Input Datatypes**:
```python
color_hex1: str
color_hex2: str
```

**Internal Processing**:
1. Convert hex to RGB tuples
2. Calculate Delta E (CIE Lab color difference):
   - Convert RGB to Lab color space
   - Calculate Euclidean distance in Lab space
3. Return normalized distance (0-1 scale)

**Output**:
- `color_distance: float` (0-1)

**Output Datatypes**:
```python
float
```

---

##### 4.3.4 `classify_mutation_type`

**Input**:
- `original_entity: Entity`
- `edited_entity: Entity`

**Input Datatypes**:
```python
original_entity: Entity
edited_entity: Entity
```

**Internal Processing**:
1. Check position change:
   - Calculate spatial distance
   - If > 10% of image dimension: POSITION_SHIFT
2. Check color change:
   - Calculate color distance
   - If > 0.3: COLOR_CHANGE
3. Check if both position and color changed: STYLE_CHANGE
4. If minimal changes: PRESERVED
5. Return MutationType enum

**Output**:
- `mutation_type: MutationType`

**Output Datatypes**:
```python
MutationType (Enum)
```

---

### 4.4 Logging Utilities

**Path**: `src/utils/logging_utils.py`

#### Class: `StructuredLogger`

**Purpose**: Centralized structured logging with context.

**Functions**:

##### 4.4.1 `__init__`

**Input**:
- `component_name: str`
- `log_level: str` - Default "INFO"

**Internal Processing**:
1. Initialize Python logger with component_name
2. Set log level from string
3. Configure JSON formatter for structured logs
4. Add console and file handlers
5. Set format: {"timestamp", "level", "component", "message", "context"}

**Output**: None (constructor)

---

##### 4.4.2 `log_execution_start`

**Input**:
- `execution_id: str`
- `user_id: str`
- `naive_prompt: str`

**Input Datatypes**:
```python
execution_id: str
user_id: str
naive_prompt: str
```

**Internal Processing**:
1. Create structured log entry:
   ```python
   {
     "event": "execution_started",
     "execution_id": execution_id,
     "user_id": user_id,
     "naive_prompt": naive_prompt,
     "timestamp": datetime.now().isoformat()
   }
   ```
2. Log at INFO level
3. Optionally send to monitoring system

**Output**: None (side effect: log written)

---

##### 4.4.3 `log_component_timing`

**Input**:
- `execution_id: str`
- `component: str` - e.g., "vlm_analysis", "image_editing"
- `duration_ms: int`

**Input Datatypes**:
```python
execution_id: str
component: str
duration_ms: int
```

**Internal Processing**:
1. Create performance log entry
2. Include execution_id for correlation
3. Log duration and component name
4. Emit metric to monitoring system

**Output**: None

---

##### 4.4.4 `log_error`

**Input**:
- `execution_id: str`
- `component: str`
- `error: Exception`
- `context: dict`

**Input Datatypes**:
```python
execution_id: str
component: str
error: Exception
context: dict
```

**Internal Processing**:
1. Extract error type, message, traceback
2. Create error log entry with full context
3. Include execution_id for debugging
4. Log at ERROR level
5. Optionally trigger alert if critical

**Output**: None

---

### 4.5 Async Utilities

**Path**: `src/utils/async_utils.py`

#### Class: `AsyncTaskManager`

**Purpose**: Helper for managing async operations with DSPy.

**Functions**:

##### 4.5.1 `run_async_with_timeout`

**Input**:
- `coro: Coroutine` - Async function to execute
- `timeout_seconds: int`

**Input Datatypes**:
```python
coro: Coroutine
timeout_seconds: int
```

**Internal Processing**:
1. Wrap coroutine with asyncio.wait_for()
2. Set timeout parameter
3. Execute coroutine
4. If timeout occurs, cancel task and raise TimeoutException
5. Return result or raise exception

**Output**:
- `result: Any` - Coroutine return value

**Output Datatypes**:
```python
Any
```

---

##### 4.5.2 `batch_process_async`

**Input**:
- `tasks: list[Coroutine]`
- `max_concurrent: int` - Default 5

**Input Datatypes**:
```python
tasks: list[Coroutine]
max_concurrent: int
```

**Internal Processing**:
1. Create semaphore with max_concurrent limit
2. Wrap each task with semaphore acquire/release
3. Use asyncio.gather() to run all tasks
4. Collect results in order
5. Handle exceptions per task (don't fail all)
6. Return list of results

**Output**:
- `results: list[Any]`

**Output Datatypes**:
```python
list[Any]
```

---

##### 4.5.3 `retry_async_operation`

**Input**:
- `coro_func: Callable` - Async function to retry
- `max_attempts: int` - Default 3
- `backoff_factor: float` - Default 2.0
- `exceptions: tuple[Exception]` - Exceptions to catch

**Input Datatypes**:
```python
coro_func: Callable
max_attempts: int
backoff_factor: float
exceptions: tuple[Exception]
```

**Internal Processing**:
1. Initialize attempt counter
2. Loop up to max_attempts:
   - Try executing coro_func()
   - If successful, return result
   - If exception in exceptions tuple:
     - Calculate backoff delay: backoff_factor^attempt
     - Sleep asynchronously for delay
     - Increment attempt and retry
3. If all attempts fail, raise last exception

**Output**:
- `result: Any` - Function return value

**Output Datatypes**:
```python
Any
```

---

### 4.6 Error Handling

**Path**: `src/utils/exceptions.py`

#### Custom Exception Classes

**Purpose**: Domain-specific exceptions for clear error handling.

##### Exception: `VLMServiceException`

**Attributes**:
- `message: str` - Error description
- `image_hash: Optional[str]` - Problematic image identifier
- `api_response: Optional[dict]` - Raw API response

**Usage**: Raised when VLM analysis fails

---

##### Exception: `PromptGenerationException`

**Attributes**:
- `message: str`
- `naive_prompt: str` - Original user input
- `iteration: int` - Refinement iteration when failed

**Usage**: Raised when DSPy prompt generation fails

---

##### Exception: `ImageEditingException`

**Attributes**:
- `message: str`
- `comfyui_error: Optional[str]` - ComfyUI error details
- `execution_id: str`

**Usage**: Raised when ComfyUI editing fails

---

##### Exception: `ValidationException`

**Attributes**:
- `message: str`
- `alignment_score: float` - Achieved score
- `threshold: float` - Required threshold

**Usage**: Raised when validation fails below minimum threshold

---

##### Exception: `DatabaseException`

**Attributes**:
- `message: str`
- `operation: str` - e.g., "insert", "update"
- `table: str` - Affected table

**Usage**: Raised on database operation failures

---

##### Exception: `ConfigurationException`

**Attributes**:
- `message: str`
- `config_key: str` - Missing/invalid configuration key

**Usage**: Raised when configuration is invalid

---

### 4.7 Metric Collection

**Path**: `src/utils/metrics.py`

#### Class: `MetricsCollector`

**Purpose**: Collect and expose system metrics for monitoring.

**Functions**:

##### 4.7.1 `record_execution_metric`

**Input**:
- `metric_name: str` - e.g., "alignment_score", "execution_time_ms"
- `value: float`
- `labels: dict` - Additional dimensions

**Input Datatypes**:
```python
metric_name: str
value: float
labels: dict[str, str]
```

**Internal Processing**:
1. Validate metric_name exists in registry
2. Record value with timestamp
3. Store in time-series buffer
4. If buffer full, flush to monitoring backend
5. Update in-memory statistics (mean, p95, p99)

**Output**: None

---

##### 4.7.2 `get_current_metrics`

**Input**: None

**Internal Processing**:
1. Retrieve all metrics from buffer
2. Calculate aggregations (count, avg, min, max)
3. Format as dictionary
4. Return snapshot

**Output**:
- `metrics_snapshot: dict`

**Output Datatypes**:
```python
dict[str, Any]
```

---

##### 4.7.3 `export_prometheus_format`

**Input**: None

**Internal Processing**:
1. Retrieve current metrics
2. Format in Prometheus exposition format:
   ```
   # HELP metric_name Description
   # TYPE metric_name gauge
   metric_name{label="value"} value timestamp
   ```
3. Return formatted string

**Output**:
- `prometheus_text: str`

**Output Datatypes**:
```python
str
```

---

## 5. INTEGRATION PATTERNS

### 5.1 DSPy Integration Pattern

**Path**: Various service files

#### Pattern: DSPy Module Initialization

**Example Location**: `src/services/prompt_service.py`

**Setup Steps**:
1. Configure DSPy LM:
   ```python
   import dspy
   
   reasoning_lm = dspy.LM("ollama/qwen3:8b")
   vision_lm = dspy.LM("ollama/gemma3")
   
   dspy.configure(lm=reasoning_lm)
   ```

2. Create custom signature:
   ```python
   class PromptGeneration(dspy.Signature):
       """Generate positive and negative prompts for image editing."""
       naive_prompt = dspy.InputField(desc="User's casual editing instruction")
       image_description = dspy.InputField(desc="Structured image analysis")
       positive_prompt = dspy.OutputField(desc="Technical positive prompt")
       negative_prompt = dspy.OutputField(desc="Technical negative prompt")
   ```

3. Instantiate module:
   ```python
   prompt_generator = dspy.ChainOfThought(PromptGeneration)
   ```

**Usage in Service**:
- Call with structured inputs
- Extract outputs from prediction object
- Handle exceptions (timeouts, model errors)

---

#### Pattern: DSPy Refinement Loop

**Example Location**: `src/services/prompt_service.py`

**Setup Steps**:
1. Create refinement signature:
   ```python
   class PromptRefinement(dspy.Signature):
       """Refine prompts based on previous iteration."""
       naive_prompt = dspy.InputField()
       previous_positive = dspy.InputField()
       previous_negative = dspy.InputField()
       iteration = dspy.InputField()
       feedback = dspy.InputField(desc="Optional validation feedback")
       refined_positive = dspy.OutputField()
       refined_negative = dspy.OutputField()
   ```

2. Use Refine module:
   ```python
   refiner = dspy.Refine(PromptRefinement)
   ```

3. Iterative calling:
   ```python
   current_prompt = initial_prompt
   for i in range(num_iterations):
       result = refiner(
           naive_prompt=naive,
           previous_positive=current_prompt.positive,
           previous_negative=current_prompt.negative,
           iteration=i,
           feedback=validation_feedback if i > 0 else None
       )
       current_prompt = PromptPair(
           positive=result.refined_positive,
           negative=result.refined_negative,
           iteration=i+1
       )
   ```

---

### 5.2 Async Processing Pattern

**Path**: `src/core/orchestrator.py`

#### Pattern: Async Workflow Orchestration

**Implementation**:
```python
async def execute_editing_workflow_async(
    self,
    naive_prompt: str,
    image_bytes: bytes,
    config: ExecutionConfig
) -> ExecutionResult:
    # Create context
    context = ExecutionContext(...)
    
    # VLM analysis (async)
    original_desc = await self.vlm_service.analyze_image_async(image_bytes)
    
    # Prompt generation (async)
    initial_prompts = await self.prompt_service.generate_initial_prompts_async(
        naive_prompt, original_desc
    )
    
    # Refinement loop (async)
    refined_prompts = await self.prompt_service.refine_multiple_iterations_async(
        naive_prompt, original_desc, initial_prompts, config.refinement_iterations
    )
    
    # Correction loop
    k = 0
    best_result = None
    best_score = 0.0
    
    while k < config.max_correction_loops:
        # Edit image (async)
        edited_bytes = await self.editing_service.edit_image_async(
            image_bytes, refined_prompts, iteration_context={k: k}
        )
        
        # Validate (async)
        edited_desc = await self.vlm_service.analyze_image_async(edited_bytes)
        score, delta = await self.validation_service.validate_with_context_async(
            original_desc, edited_desc, refined_prompts, context
        )
        
        # Track best result
        if score > best_score:
            best_score = score
            best_result = (edited_bytes, delta)
        
        # Check exit conditions
        should_continue, reason = self.pipeline_manager.should_continue_loop(
            score, k, config.max_correction_loops
        )
        
        if not should_continue:
            break
        
        k += 1
    
    # Calculate scores
    intrinsic = self.scoring_service.calculate_intrinsic_score(best_result[1], {...})
    
    return ExecutionResult(
        execution_id=context.execution_id,
        edited_image_bytes=best_result[0],
        alignment_score=best_score,
        intrinsic_score=intrinsic,
        correction_loops=k,
        final_prompts=refined_prompts,
        delta_analysis=best_result[1],
        ...
    )
```

---

### 5.3 Error Recovery Pattern

**Path**: Various service files

#### Pattern: Retry with Exponential Backoff

**Implementation Example**:
```python
from src.utils.async_utils import retry_async_operation

async def analyze_image_with_retry(self, image_bytes: bytes) -> ImageDescription:
    async def _analyze():
        return await self._call_vlm_api(image_bytes)
    
    return await retry_async_operation(
        coro_func=_analyze,
        max_attempts=3,
        backoff_factor=2.0,
        exceptions=(VLMServiceException, asyncio.TimeoutError)
    )
```

---

## 6. DATA FLOW EXAMPLES

### 6.1 Successful Execution Flow

**Scenario**: User uploads image and requests "make sky dramatic"

**Step-by-Step Data Flow**:

1. **User Input → Orchestrator**
   - Input: `naive_prompt="make sky dramatic"`, `image_bytes`
   - Creates: `ExecutionContext(execution_id="uuid-123", ...)`

2. **Orchestrator → VLM Service**
   - Input: `image_bytes`
   - VLM analyzes image
   - Output: `ImageDescription(entities=[...], scene_description="outdoor landscape")`

3. **Orchestrator → Prompt Service (Initial)**
   - Input: `naive_prompt`, `ImageDescription`
   - DSPy ChainOfThought generates
   - Output: `PromptPair(positive="dramatic stormy sky...", negative="bright clear sky...")`

4. **Orchestrator → Prompt Service (Refinement)**
   - Input: Previous `PromptPair` + same context
   - Iterates 3 times
   - Output: `PromptPair(positive="dramatic cumulus clouds, volumetric lighting...", ...)`

5. **Orchestrator → Editing Service**
   - Input: `image_bytes`, refined `PromptPair`
   - ComfyUI edits image
   - Output: `edited_image_bytes`

6. **Orchestrator → VLM Service (Re-analysis)**
   - Input: `edited_image_bytes`
   - Output: `ImageDescription` (edited version)

7. **Orchestrator → Validation Service**
   - Input: Original and edited `ImageDescription`, `PromptPair`
   - Calculates delta, matches entities
   - Output: `alignment_score=0.92`, `DeltaAnalysis(...)`

8. **Check Loop Condition**
   - Score 0.92 >= 0.90 → Exit loop

9. **Orchestrator → Scoring Service**
   - Input: `DeltaAnalysis`, execution metadata
   - Output: `intrinsic_score=0.89`

10. **Orchestrator → Database Service**
    - Input: All metadata
    - Saves execution record
    - Output: Confirmation

11. **Return to User**
    - Output: `ExecutionResult` with edited image and scores

---

### 6.2 Correction Loop Flow

**Scenario**: First edit produces alignment_score=0.55 (< 0.60)

**Flow**:

1. After step 7 above, score is 0.55

2. **Pipeline Manager Decision**
   - Input: `alignment_score=0.55`, `iteration=0`, `max=10`
   - Checks: 0.55 < 0.60 (retry threshold)
   - Output: `should_continue=True`, reason="score below retry threshold"

3. **Build Iteration Context**
   - Input: Current context, previous score, delta analysis
   - Creates context dict:
     ```python
     {
       "iteration": 1,
       "previous_score": 0.55,
       "feedback": {
         "unintended_mutations": ["sky color too intense"],
         "missing_changes": ["clouds not dramatic enough"]
       }
     }
     ```

4. **Orchestrator → Editing Service (Retry)**
   - Input: Original `image_bytes`, same `PromptPair`, iteration_context
   - Adjusts ComfyUI parameters:
     - Reduce denoise_strength: 0.7 → 0.6
     - Adjust CFG scale based on feedback
   - Output: New `edited_image_bytes`

5. **Repeat Validation**
   - VLM re-analyzes edited image
   - Validation service calculates new alignment
   - Output: `alignment_score=0.78`

6. **Check Loop Condition Again**
   - Score 0.78 is between 0.60-0.90 (acceptable range)
   - Output: `should_continue=False`, reason="acceptable threshold met"

7. **Continue to Scoring**
   - Proceeds with best result (iteration 1 with score 0.78)
   - Rest of flow continues normally

---

### 6.3 Maximum Iterations Reached Flow

**Scenario**: Score never exceeds 0.60 after 10 attempts

**Flow**:

1. Loop runs 10 times (k=0 to k=9)
2. Each iteration:
   - Tracks best score and corresponding result
   - Adjusts editing parameters progressively
   - Logs each attempt with scores

3. **After 10th Iteration**
   - Pipeline Manager checks: `k >= max_iterations`
   - Output: `should_continue=False`, reason="max iterations reached"
   - Selects best result from all attempts (e.g., iteration 7 with score 0.58)

4. **Warning Generation**
   - Create warning message:
     ```python
     {
       "level": "WARNING",
       "message": "Edit quality below target after 10 attempts",
       "best_score": 0.58,
       "total_attempts": 10
     }
     ```

5. **Orchestrator Decision**
   - Still calculates intrinsic score
   - Flags execution with `quality_warning=True`
   - Includes warning in ExecutionResult

6. **Database Service**
   - Saves with status: "completed_with_warnings"
   - Stores all iteration history for analysis

7. **Return to User**
   - Returns best available result
   - Shows warning banner in UI
   - Offers options: "Accept", "Rephrase and Retry", "Cancel"

---

## 7. DEPENDENCY INJECTION PATTERN

### 7.1 Service Container

**Path**: `src/core/container.py`

#### Class: `ServiceContainer`

**Purpose**: Centralized dependency injection for loose coupling.

**Functions**:

##### 7.1.1 `__init__`

**Input**:
- `config: SystemConfig`

**Internal Processing**:
1. Store config reference
2. Initialize empty service registry
3. Register core services:
   - VLMService
   - PromptGenerationService
   - ImageEditingService
   - ValidationService
   - ScoringService
   - DatabaseService

**Output**: None (constructor)

---

##### 7.1.2 `register_service`

**Input**:
- `service_name: str`
- `service_class: type`
- `dependencies: list[str]` - Names of required services
- `config_key: str` - Configuration section name

**Input Datatypes**:
```python
service_name: str
service_class: type
dependencies: list[str]
config_key: str
```

**Internal Processing**:
1. Validate service_class has required interface
2. Store registration in registry:
   ```python
   {
     "service_name": {
       "class": service_class,
       "dependencies": dependencies,
       "config_key": config_key,
       "instance": None  # Lazy initialization
     }
   }
   ```
3. Return registration confirmation

**Output**: None

---

##### 7.1.3 `get_service`

**Input**:
- `service_name: str`

**Input Datatypes**:
```python
service_name: str
```

**Internal Processing**:
1. Check if service already instantiated (singleton pattern)
2. If yes, return cached instance
3. If no:
   - Retrieve registration from registry
   - Resolve dependencies recursively (get each dependency)
   - Get component config from SystemConfig
   - Instantiate service with dependencies and config
   - Cache instance
   - Return instance
4. If service not found, raise ServiceNotFoundException

**Output**:
- `service_instance: Any` - Instantiated service

**Output Datatypes**:
```python
Any (specific service type)
```

---

##### 7.1.4 `initialize_all`

**Input**: None

**Internal Processing**:
1. Iterate through all registered services
2. Call `get_service()` for each (triggers lazy initialization)
3. Validate all services initialized successfully
4. Run health checks on each service
5. Return initialization report

**Output**:
- `initialization_report: dict`

**Output Datatypes**:
```python
dict[str, bool]  # service_name -> success
```

---

### 7.2 Usage Example

**Path**: `src/main.py` or application entry point

**Pattern**:
```python
from src.core.container import ServiceContainer
from src.models.config import SystemConfig
from src.core.orchestrator import ExecutionOrchestrator

# Load configuration
config = SystemConfig.load_from_file("config.yaml")

# Initialize container
container = ServiceContainer(config)

# Register services
container.register_service(
    "vlm_service",
    VLMService,
    dependencies=[],
    config_key="vlm_config"
)
container.register_service(
    "prompt_service",
    PromptGenerationService,
    dependencies=[],
    config_key="dspy_config"
)
# ... register other services

# Get orchestrator with injected dependencies
orchestrator = ExecutionOrchestrator(
    vlm_service=container.get_service("vlm_service"),
    prompt_service=container.get_service("prompt_service"),
    editing_service=container.get_service("editing_service"),
    validation_service=container.get_service("validation_service"),
    scoring_service=container.get_service("scoring_service"),
    database_service=container.get_service("database_service")
)

# Use orchestrator
result = await orchestrator.execute_editing_workflow(...)
```

---

## 8. TESTING UTILITIES

### 8.1 Mock Services

**Path**: `src/utils/test_mocks.py`

#### Class: `MockVLMService`

**Purpose**: Mock VLM service for testing without API calls.

**Functions**:

##### 8.1.1 `analyze_image`

**Input**:
- `image_bytes: bytes`
- `context: Optional[str]`

**Internal Processing**:
1. Generate deterministic mock data based on image hash
2. Create fixed entity list:
   ```python
   entities = [
     Entity(index=0, type="Person", position=BoundingBox(100, 100, 50, 150), ...),
     Entity(index=1, type="Sky", position=BoundingBox(0, 0, 800, 300), ...)
   ]
   ```
3. Return ImageDescription with predictable data
4. Optionally simulate delays for timing tests

**Output**:
- `ImageDescription` - Mock analysis

---

#### Class: `MockPromptService`

**Purpose**: Mock prompt generation for testing.

**Functions**:

##### 8.1.2 `generate_initial_prompts`

**Input**:
- `naive_prompt: str`
- `image_description: ImageDescription`

**Internal Processing**:
1. Return pre-defined prompt templates:
   ```python
   positive = f"{naive_prompt}, high quality, professional"
   negative = "low quality, blurry, distorted"
   ```
2. No actual DSPy calls
3. Instant return for fast tests

**Output**:
- `PromptPair` - Mock prompts

---

### 8.2 Test Fixtures

**Path**: `src/utils/test_fixtures.py`

#### Class: `TestDataFactory`

**Purpose**: Generate test data for various scenarios.

**Functions**:

##### 8.2.1 `create_test_image`

**Input**:
- `width: int` - Default 512
- `height: int` - Default 512
- `content: str` - e.g., "solid_blue", "gradient", "noise"

**Input Datatypes**:
```python
width: int
height: int
content: str
```

**Internal Processing**:
1. Use PIL to generate image based on content type
2. For "solid_blue": Create solid color image
3. For "gradient": Create linear gradient
4. For "noise": Generate random noise pattern
5. Convert to bytes (PNG format)
6. Return bytes

**Output**:
- `image_bytes: bytes`

**Output Datatypes**:
```python
bytes
```

---

##### 8.2.2 `create_execution_context`

**Input**:
- `override_fields: dict` - Optional field overrides

**Input Datatypes**:
```python
override_fields: dict[str, Any]
```

**Internal Processing**:
1. Create default ExecutionContext with test data
2. Apply overrides from input dict
3. Validate resulting context
4. Return context

**Output**:
- `ExecutionContext` - Test context

**Output Datatypes**:
```python
ExecutionContext
```

---

##### 8.2.3 `create_test_entities`

**Input**:
- `count: int` - Number of entities
- `image_dimensions: tuple[int, int]` - Image size for positioning

**Input Datatypes**:
```python
count: int
image_dimensions: tuple[int, int]
```

**Internal Processing**:
1. Generate `count` entities with random but valid positions
2. Ensure no overlap between entities
3. Assign realistic entity types (Person, Car, Tree, etc.)
4. Generate plausible descriptions
5. Return entity list

**Output**:
- `entities: list[Entity]`

**Output Datatypes**:
```python
list[Entity]
```

---

## 9. PERFORMANCE OPTIMIZATION

### 9.1 Caching Layer

**Path**: `src/utils/cache.py`

#### Class: `ResultCache`

**Purpose**: Cache expensive operations (VLM, prompt generation).

**Functions**:

##### 9.1.1 `__init__`

**Input**:
- `max_size: int` - Default 100
- `ttl_seconds: int` - Time to live, default 3600

**Internal Processing**:
1. Initialize LRU cache with max_size
2. Store TTL parameter
3. Create cleanup thread for expired entries
4. Initialize hit/miss counters

**Output**: None (constructor)

---

##### 9.1.2 `get`

**Input**:
- `cache_key: str`

**Input Datatypes**:
```python
cache_key: str
```

**Internal Processing**:
1. Check if key exists in cache
2. If exists, check TTL (not expired)
3. If valid, increment hit counter and return value
4. If not found or expired, increment miss counter, return None

**Output**:
- `cached_value: Optional[Any]`

**Output Datatypes**:
```python
Optional[Any]
```

---

##### 9.1.3 `set`

**Input**:
- `cache_key: str`
- `value: Any`
- `custom_ttl: Optional[int]` - Override default TTL

**Input Datatypes**:
```python
cache_key: str
value: Any
custom_ttl: Optional[int]
```

**Internal Processing**:
1. Calculate expiry time: now + (custom_ttl or default_ttl)
2. Store value with metadata:
   ```python
   {
     "value": value,
     "created_at": datetime.now(),
     "expires_at": expiry_time
   }
   ```
3. If cache full, evict least recently used entry
4. Return confirmation

**Output**: None

---

##### 9.1.4 `generate_cache_key`

**Input**:
- `operation: str` - e.g., "vlm_analysis"
- `inputs: dict` - Operation inputs

**Input Datatypes**:
```python
operation: str
inputs: dict[str, Any]
```

**Internal Processing**:
1. Serialize inputs to stable JSON string
2. Hash serialized inputs (SHA256)
3. Combine operation name and hash:
   ```python
   key = f"{operation}:{hash_value}"
   ```
4. Return cache key

**Output**:
- `cache_key: str`

**Output Datatypes**:
```python
str
```

---

### 9.2 Batch Processing

**Path**: `src/utils/batch_processor.py`

#### Class: `BatchProcessor`

**Purpose**: Optimize multiple similar operations.

**Functions**:

##### 9.2.1 `batch_vlm_analysis`

**Input**:
- `images: list[bytes]` - Multiple images
- `vlm_service: VLMService`

**Input Datatypes**:
```python
images: list[bytes]
vlm_service: VLMService
```

**Internal Processing**:
1. Create list of async tasks for each image
2. Use `AsyncTaskManager.batch_process_async()` with max_concurrent=5
3. Collect results in order
4. Handle individual failures gracefully
5. Return list of ImageDescriptions

**Output**:
- `descriptions: list[ImageDescription]`

**Output Datatypes**:
```python
list[ImageDescription]
```

---

## 10. CONFIGURATION FILES

### 10.1 System Configuration Schema

**Path**: `config/system_config.yaml` (example)

```yaml
vlm_config:
  model_name: "gemma3"
  api_endpoint: "http://localhost:11434"
  timeout_seconds: 30
  max_retries: 3
  confidence_threshold: 0.7

dspy_config:
  reasoning_model: "ollama/qwen3:8b"
  vision_model: "ollama/gemma3"
  max_refinement_iterations: 3
  temperature: 0.7
  max_tokens: 500

comfyui_config:
  workflow_path: "./workflows/default_edit.json"
  model_name: "sd_xl_base_1.0.safetensors"
  steps: 30
  cfg_scale: 7.5
  sampler: "DPM++ 2M Karras"
  denoise_strength: 0.7
  timeout_seconds: 120

database_config:
  connection_string: "postgresql://user:pass@localhost:5432/image_editing"
  pool_size: 20
  pool_min: 5

execution_config:
  max_correction_loops: 10
  success_threshold: 0.90
  retry_threshold: 0.60
  enable_early_stopping: true
  enable_caching: true
  cache_ttl_seconds: 3600

logging_config:
  level: "INFO"
  format: "json"
  output_file: "./logs/system.log"
  enable_metrics: true
```

---

## 11. FILE SIZE COMPLIANCE

### Module Size Summary

**Estimated Lines per File** (ensuring < 200 LOC):

| File Path | Estimated LOC | Status |
|-----------|---------------|--------|
| `core/orchestrator.py` | ~180 | ✓ |
| `core/pipeline_manager.py` | ~120 | ✓ |
| `core/config_manager.py` | ~100 | ✓ |
| `core/container.py` | ~150 | ✓ |
| `models/execution.py` | ~80 | ✓ |
| `models/image.py` | ~60 | ✓ |
| `models/prompt.py` | ~40 | ✓ |
| `models/validation.py` | ~70 | ✓ |
| `models/config.py` | ~120 | ✓ |
| `services/vlm_service.py` | ~150 | ✓ |
| `services/prompt_service.py` | ~180 | ✓ |
| `services/editing_service.py` | ~140 | ✓ |
| `services/validation_service.py` | ~190 | ✓ |
| `services/scoring_service.py` | ~90 | ✓ |
| `services/database_service.py` | ~170 | ✓ |
| `utils/image_utils.py` | ~130 | ✓ |
| `utils/prompt_utils.py` | ~120 | ✓ |
| `utils/validation_utils.py` | ~140 | ✓ |
| `utils/logging_utils.py` | ~100 | ✓ |
| `utils/async_utils.py` | ~110 | ✓ |
| `utils/exceptions.py` | ~60 | ✓ |
| `utils/metrics.py` | ~90 | ✓ |
| `utils/cache.py` | ~120 | ✓ |
| `utils/batch_processor.py` | ~80 | ✓ |
| `utils/test_mocks.py` | ~150 | ✓ |
| `utils/test_fixtures.py` | ~110 | ✓ |

**All files comply with < 200 LOC requirement**

---

## 12. SOLID PRINCIPLES COMPLIANCE

### 12.1 Single Responsibility Principle (SRP)

**Examples**:
- ✓ `VLMService`: Only handles VLM API communication
- ✓ `ValidationService`: Only calculates alignment and delta
- ✓ `ScoringService`: Only computes scores
- ✓ Each utility class has one focused purpose

---

### 12.2 Open-Closed Principle (OCP)

**Examples**:
- ✓ Services implement abstract interfaces (extendable)
- ✓ New VLM providers can be added without modifying core logic
- ✓ Configuration-driven behavior (change without code modification)

---

### 12.3 Liskov Substitution Principle (LSP)

**Examples**:
- ✓ `MockVLMService` can replace `VLMService` in tests
- ✓ All service implementations follow interface contracts
- ✓ Pydantic models maintain consistent validation rules

---

### 12.4 Interface Segregation Principle (ISP)

**Examples**:
- ✓ Services expose minimal public methods
- ✓ No monolithic interfaces with unused methods
- ✓ Each service has specific, focused interface

---

### 12.5 Dependency Inversion Principle (DIP)

**Examples**:
- ✓ Orchestrator depends on service abstractions, not concrete implementations
- ✓ ServiceContainer handles dependency injection
- ✓ Services receive dependencies via constructor (inversion of control)

---

## 13. CROSS-CUTTING CONCERNS

### 13.1 Error Handling Strategy

**Pattern Applied Everywhere**:
1. Use custom exceptions for domain errors
2. Catch exceptions at service boundaries
3. Log errors with structured context
4. Return typed error responses (not raw exceptions)
5. Bubble up critical errors, handle recoverable ones

---

### 13.2 Logging Strategy

**Applied to All Modules**:
1. Structured JSON logging
2. Correlation IDs (execution_id) in all logs
3. Component name tagging
4. Performance timing logs
5. Error logs with full context

---

### 13.3 Validation Strategy

**Applied to All Inputs**:
1. Pydantic models for all data structures
2. Input validation at service entry points
3. Output validation before returns
4. Type hints everywhere for static analysis

---

### 13.4 Async/Await Strategy

**Applied to I/O Operations**:
1. All external API calls are async
2. Database operations are async
3. ComfyUI execution is async
4. Use proper timeout handling

---

## 14. DEPLOYMENT STRUCTURE

### 14.1 Directory Layout

```
src/
├── core/
│   ├── __init__.py
│   ├── orchestrator.py
│   ├── pipeline_manager.py
│   ├── config_manager.py
│   └── container.py
├── models/
│   ├── __init__.py
│   ├── execution.py
│   ├── image.py
│   ├── prompt.py
│   ├── validation.py
│   └── config.py
├── services/
│   ├── __init__.py
│   ├── vlm_service.py
│   ├── prompt_service.py
│   ├── editing_service.py
│   ├── validation_service.py
│   ├── scoring_service.py
│   └── database_service.py
└── utils/
    ├── __init__.py
    ├── image_utils.py
    ├── prompt_utils.py
    ├── validation_utils.py
    ├── logging_utils.py
    ├── async_utils.py
    ├── exceptions.py
    ├── metrics.py
    ├── cache.py
    ├── batch_processor.py
    ├── test_mocks.py
    └── test_fixtures.py
```

---

## 15. SUMMARY

### Key Design Decisions

1. **Modular Architecture**: Each module has single responsibility
2. **Dependency Injection**: Loose coupling via ServiceContainer
3. **Async-First**: All I/O operations are asynchronous
4. **Type Safety**: Pydantic models everywhere
5. **Testability**: Mock services and test fixtures provided
6. **Performance**: Caching and batch processing utilities
7. **Observability**: Structured logging and metrics collection
8. **SOLID Compliance**: All principles followed consistently
9. **File Size**: All files < 200 LOC as required
10. **No Implementation**: LLD contains algorithms and data flows, no actual code

---

**Document Status**: Complete and Ready for Implementation  
**Version**: 1.0  
**Date**: October 15, 2025