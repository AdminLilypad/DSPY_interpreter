"""
DSPy Configuration Module for Ollama Integration
Handles model setup and configuration management
"""

import dspy
from typing import Optional
from dataclasses import dataclass


@dataclass
class ModelConfig:
    """Configuration for DSPy models"""
    vision_model: str = "ollama/gemma3:4b"
    reasoning_model: str = "ollama/qwen3:8b"
    temperature: float = 0.3
    max_tokens: int = 5000
    num_retries: int = 6
    cache: bool = True
    default_refinement_iterations: int = 3


class DSPyConfigurator:
    """
    Manages DSPy model initialization and configuration.
    Follows Single Responsibility Principle - only handles model setup.
    """
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or ModelConfig()
        self._vision_lm: Optional[dspy.LM] = None
        self._reasoning_lm: Optional[dspy.LM] = None
    
    def initialize_models(self) -> tuple[dspy.LM, dspy.LM]:
        """
        Initialize vision and reasoning models.
        Returns tuple of (vision_lm, reasoning_lm)
        """
        # Vision model for image analysis
        self._vision_lm = dspy.LM(
            model=self.config.vision_model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            cache=self.config.cache,
            num_retries=self.config.num_retries
        )
        
        # Reasoning model for prompt generation and refinement
        self._reasoning_lm = dspy.LM(
            model=self.config.reasoning_model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            cache=self.config.cache,
            num_retries=self.config.num_retries
        )
        
        # Set reasoning model as default for DSPy
        dspy.configure(lm=self._reasoning_lm)
        
        return self._vision_lm, self._reasoning_lm
    
    @property
    def vision_lm(self) -> dspy.LM:
        """Get vision language model"""
        if self._vision_lm is None:
            raise RuntimeError("Models not initialized. Call initialize_models() first")
        return self._vision_lm
    
    @property
    def reasoning_lm(self) -> dspy.LM:
        """Get reasoning language model"""
        if self._reasoning_lm is None:
            raise RuntimeError("Models not initialized. Call initialize_models() first")
        return self._reasoning_lm
    
    def get_refinement_iterations(self) -> int:
        """Get configured refinement iterations count"""
        return self.config.default_refinement_iterations
    
    def update_refinement_iterations(self, iterations: int) -> None:
        """Update refinement iterations (user-adjustable)"""
        if not 1 <= iterations <= 10:
            raise ValueError("Refinement iterations must be between 1 and 10")
        self.config.default_refinement_iterations = iterations


# Global configurator instance
_configurator: Optional[DSPyConfigurator] = None


def get_configurator(config: Optional[ModelConfig] = None) -> DSPyConfigurator:
    """
    Get or create the global DSPy configurator instance.
    Implements Singleton pattern for configuration management.
    """
    global _configurator
    if _configurator is None:
        _configurator = DSPyConfigurator(config)
    return _configurator


def initialize_dspy(config: Optional[ModelConfig] = None) -> tuple[dspy.LM, dspy.LM]:
    """
    Convenience function to initialize DSPy with Ollama models.
    Returns tuple of (vision_lm, reasoning_lm)
    """
    configurator = get_configurator(config)
    return configurator.initialize_models()