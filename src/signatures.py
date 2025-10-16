"""
DSPy Signatures and Pydantic Models
Defines data structures and LLM interaction patterns
"""

import dspy
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================================
# PYDANTIC V2 DATA MODELS
# ============================================================================

class EntityType(str, Enum):
    """Types of entities detectable in images, categorized for granularity (approx. 100 types)."""

    # ------------------------------------
    # I. LIVING ORGANISMS (17)
    # ------------------------------------
    PERSON = "Person"
    # Animals
    MAMMAL = "Mammal"
    BIRD = "Bird"
    REPTILE = "Reptile"
    AMPHIBIAN = "Amphibian"
    FISH = "Fish"
    INSECT = "Insect"
    PET = "Pet"
    # Plants
    TREE = "Tree"
    FLOWER = "Flower"
    GRASS = "Grass"
    CROPS = "Crops"
    SHRUB = "Shrub"
    FUNGUS = "Fungus"
    MOSS = "Moss"
    PLANT = "Plant" # Generic Flora

    # ------------------------------------
    # II. BUILT ENVIRONMENT & STRUCTURES (14)
    # ------------------------------------
    BUILDING = "Building"        # Generic structure
    HOUSE = "House"
    SKYSCRAPER = "Skyscraper"
    CHURCH = "Church"
    SCHOOL = "School"
    STADIUM = "Stadium"
    TOWER = "Tower"
    BRIDGE = "Bridge"
    ROAD = "Road"
    SIDEWALK = "Sidewalk"
    FENCE = "Fence"
    WINDOW = "Window"
    DOOR = "Door"
    WALL = "Wall"

    # ------------------------------------
    # III. TRANSPORTATION (9)
    # ------------------------------------
    VEHICLE = "Vehicle"          # Generic vehicle
    CAR = "Car"
    TRUCK = "Truck"
    BUS = "Bus"
    TRAIN = "Train"
    MOTORCYCLE = "Motorcycle"
    BICYCLE = "Bicycle"
    AIRCRAFT = "Aircraft"
    BOAT = "Boat"

    # ------------------------------------
    # IV. FURNITURE & INDOOR OBJECTS (12)
    # ------------------------------------
    FURNITURE = "Furniture"      # Generic furniture
    CHAIR = "Chair"
    TABLE = "Table"
    SOFA = "Sofa"
    BED = "Bed"
    SHELF = "Shelf"
    CABINET = "Cabinet"
    LAMP = "Lamp"
    CURTAIN = "Curtain"
    CARPET = "Carpet"
    PICTURE_FRAME = "PictureFrame"
    VASE = "Vase"

    # ------------------------------------
    # V. ELECTRONICS & APPLIANCES (8)
    # ------------------------------------
    APPLIANCE = "Appliance"      # Generic appliance
    COMPUTER = "Computer"
    TELEVISION = "Television"
    PHONE = "Phone"
    REFRIGERATOR = "Refrigerator"
    OVEN = "Oven"
    MICROWAVE = "Microwave"
    WASHING_MACHINE = "WashingMachine"

    # ------------------------------------
    # VI. ATTIRE & ACCESSORIES (10)
    # ------------------------------------
    CLOTHING = "Clothing"        # Generic clothing item
    SHIRT = "Shirt"
    PANTS = "Pants"
    DRESS = "Dress"
    SHOES = "Shoes"
    HAT = "Hat"
    ACCESSORY = "Accessory"      # Generic accessory
    JEWELRY = "Jewelry"
    BACKPACK = "Backpack"
    TIE = "Tie"

    # ------------------------------------
    # VII. CONSUMABLES & UTENSILS (10)
    # ------------------------------------
    FOOD = "Food"                # Generic food item
    FRUIT = "Fruit"
    VEGETABLE = "Vegetable"
    BREAD = "Bread"
    MEAT = "Meat"
    DESSERT = "Dessert"
    BEVERAGE = "Beverage"
    CUP = "Cup"
    PLATE = "Plate"
    CUTLERY = "Cutlery"

    # ------------------------------------
    # VIII. TOOLS & EQUIPMENT (9)
    # ------------------------------------
    EQUIPMENT = "Equipment"      # Generic equipment
    TOOL = "Tool"
    SPORTING_GOOD = "SportingGood"
    MUSICAL_INSTRUMENT = "MusicalInstrument"
    CAMERA = "Camera"
    WRITING_IMPLEMENT = "WritingImplement" # Pen, pencil, marker
    CONTAINER = "Container"      # Box, bin, jar
    BOOK = "Book"
    TOY = "Toy"

    # ------------------------------------
    # IX. NATURAL ENVIRONMENT & PHENOMENA (15)
    # ------------------------------------
    NATURE = "Nature"            # Broad landscape
    SKY = "Sky"
    WATER = "Water"              # Broad water body
    MOUNTAIN = "Mountain"
    BEACH = "Beach"
    FOREST = "Forest"
    DESERT = "Desert"
    RIVER = "River"
    LAKE = "Lake"
    CLOUD = "Cloud"
    SNOW = "Snow"
    ICE = "Ice"
    SUN = "Sun"
    MOON = "Moon"
    FIRE = "Fire"

    # ------------------------------------
    # X. ABSTRACT/MISCELLANEOUS (4)
    # ------------------------------------
    OBJECT = "Object"            # Catch-all generic physical item
    SIGN = "Sign"                # Textual signs/labels
    DOCUMENT = "Document"        # Paper, report, printed text
    OTHER = "Other"              # Fallback for unclassified entities



class BoundingBox(BaseModel):
    """Spatial coordinates for entity location"""
    x: int = Field(ge=0, description="Top-left X coordinate")
    y: int = Field(ge=0, description="Top-left Y coordinate")
    width: int = Field(gt=0, description="Box width")
    height: int = Field(gt=0, description="Box height")


class Entity(BaseModel):
    """Individual object detected in image"""
    index: int = Field(ge=0, description="Unique identifier")
    position: BoundingBox
    entity_type: EntityType
    color_hex: str = Field(pattern=r'^#[0-9A-Fa-f]{6}$', description="Dominant color")
    description: str = Field(min_length=3, max_length=200)
    confidence: float = Field(ge=0.0, le=1.0, description="Detection confidence")


class ImageDescription(BaseModel):
    """VLM analysis output structure"""
    entities: List[Entity] = Field(default_factory=list)
    scene_description: str = Field(min_length=10, max_length=1000)
    overall_mood: str = Field(max_length=500)
    lighting: str = Field(max_length=500)
    timestamp: datetime = Field(default_factory=datetime.now)
    
    @field_validator('entities')
    @classmethod
    def validate_entities(cls, v):
        """Ensure entity indices are unique"""
        indices = [e.index for e in v]
        if len(indices) != len(set(indices)):
            raise ValueError("Entity indices must be unique")
        return v


class PromptPair(BaseModel):
    """Positive and negative prompts for image editing"""
    positive: str = Field(min_length=10, max_length=1000, description="What to generate")
    negative: str = Field(min_length=5, max_length=1000, description="What to avoid")
    iteration: int = Field(ge=0, description="Refinement iteration number")
    timestamp: datetime = Field(default_factory=datetime.now)
    reasoning: Optional[str] = Field(None, max_length=1000, description="Generation reasoning")
    
    @field_validator('positive', 'negative')
    @classmethod
    def validate_no_empty_strings(cls, v):
        """Ensure prompts are not just whitespace"""
        if not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace only")
        return v.strip()


class RefinementContext(BaseModel):
    """Context for prompt refinement iterations"""
    naive_prompt: str
    image_description: ImageDescription
    previous_prompt: Optional[PromptPair] = None
    iteration_number: int = Field(ge=0)
    feedback: Optional[str] = None


class ProcessingResult(BaseModel):
    """Final output containing all generated prompts"""
    naive_prompt: str
    initial_prompt: PromptPair
    refined_prompts: List[PromptPair]
    final_prompt: PromptPair
    total_iterations: int
    image_description: ImageDescription
    processing_time_seconds: float


# ============================================================================
# DSPY SIGNATURES
# ============================================================================

class AnalyzeImage(dspy.Signature):
    """
    Analyze an image and extract structured information about entities,
    scene composition, mood, and lighting conditions.
    """
    
    image_path: str = dspy.InputField(desc="Path to the image file to analyze")
    context: Optional[str] = dspy.InputField(
        desc="Optional additional context about the image",
        default=None
    )
    
    # Structured outputs
    entities: List[dict] = dspy.OutputField(
        desc="List of detected entities with position, type, color, and description"
    )
    scene_description: str = dspy.OutputField(
        desc="Overall description of the scene composition and main elements"
    )
    overall_mood: str = dspy.OutputField(
        desc="The emotional tone or atmosphere (e.g., 'bright and cheerful', 'moody and dramatic')"
    )
    lighting: str = dspy.OutputField(
        desc="Description of lighting conditions (e.g., 'natural daylight', 'studio lighting')"
    )


class GenerateInitialPrompts(dspy.Signature):
    """
    Transform a naive user prompt into technical positive and negative prompts
    for image editing, considering the image's current state.
    """
    
    naive_prompt: str = dspy.InputField(
        desc="User's casual, conversational editing instruction"
    )
    image_description: str = dspy.InputField(
        desc="Structured description of the image including entities and scene details"
    )
    
    positive_prompt: str = dspy.OutputField(
        desc="Technical prompt describing what to generate/emphasize with quality terms and style specifications"
    )
    negative_prompt: str = dspy.OutputField(
        desc="Technical prompt describing what to avoid (artifacts, unwanted styles, low quality elements)"
    )
    reasoning: str = dspy.OutputField(
        desc="Brief explanation of prompt generation strategy and key decisions"
    )


class RefinePrompts(dspy.Signature):
    """
    Iteratively improve positive and negative prompts based on previous
    iteration and image context. Focus on specificity and technical accuracy.
    """
    
    naive_prompt: str = dspy.InputField(desc="Original user instruction")
    image_description: str = dspy.InputField(desc="Image analysis details")
    previous_positive: str = dspy.InputField(desc="Previous iteration's positive prompt")
    previous_negative: str = dspy.InputField(desc="Previous iteration's negative prompt")
    iteration: int = dspy.InputField(desc="Current refinement iteration number")
    feedback: Optional[str] = dspy.InputField(
        desc="Optional feedback about previous prompt quality",
        default=None
    )
    
    refined_positive: str = dspy.OutputField(
        desc="Improved positive prompt with enhanced specificity and technical terms"
    )
    refined_negative: str = dspy.OutputField(
        desc="Improved negative prompt with additional exclusions and quality controls"
    )
    improvement_notes: str = dspy.OutputField(
        desc="Description of what was improved from previous iteration"
    )


class EvaluatePromptQuality(dspy.Signature):
    """
    Assess the quality and specificity of generated prompts.
    Used to determine if further refinement is beneficial.
    """
    
    positive_prompt: str = dspy.InputField(desc="Positive prompt to evaluate")
    negative_prompt: str = dspy.InputField(desc="Negative prompt to evaluate")
    naive_prompt: str = dspy.InputField(desc="Original user intent")
    
    quality_score: float = dspy.OutputField(
        desc="Quality score from 0.0 to 1.0 based on specificity, coherence, and alignment"
    )
    specificity_score: float = dspy.OutputField(
        desc="How specific and detailed the prompts are (0.0 to 1.0)"
    )
    coherence_score: float = dspy.OutputField(
        desc="How well the prompts align with the naive intent (0.0 to 1.0)"
    )
    suggestions: List[str] = dspy.OutputField(
        desc="Specific suggestions for further improvement"
    )