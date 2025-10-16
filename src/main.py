"""
Main Pipeline with Terminal UI
Orchestrates image analysis and prompt generation workflow
"""

import dspy
import time
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.prompt import Prompt, IntPrompt
from rich.markdown import Markdown
import logging
import sys

# Local imports
from config import initialize_dspy, get_configurator, ModelConfig
from signatures import (
    AnalyzeImage, GenerateInitialPrompts, RefinePrompts,
    ImageDescription, PromptPair, ProcessingResult, Entity,
    BoundingBox, EntityType
)

# Configure logging with UTF-8 encoding
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('prompt_refiner.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def truncate_to_char_limit(text: str, max_chars: int, suffix: str = "...") -> str:
    """Safely truncate text to character limit"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars - len(suffix)] + suffix


def safe_str_conversion(value, default: str = "") -> str:
    """Safely convert value to string with fallback"""
    try:
        if value is None:
            return default
        result = str(value).strip()
        return result if result else default
    except Exception as e:
        logger.warning(f"String conversion failed: {e}, using default")
        return default


def sanitize_for_logging(text: str) -> str:
    """Remove problematic unicode characters for Windows console"""
    if not text:
        return text
    # Replace common problematic characters
    replacements = {
        '\u2192': '->',  # rightward arrow
        '\u2190': '<-',  # leftward arrow
        '\u2022': '*',   # bullet
        '\u2013': '-',   # en dash
        '\u2014': '--',  # em dash
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


# ============================================================================
# PROCESSING PIPELINE
# ============================================================================

class ImagePromptProcessor(dspy.Module):
    """
    Main processing pipeline that orchestrates image analysis and
    iterative prompt refinement using DSPy.
    """
    
    def __init__(self, vision_lm: dspy.LM, reasoning_lm: dspy.LM):
        super().__init__()
        self.vision_lm = vision_lm
        self.reasoning_lm = reasoning_lm
        
        # Initialize DSPy modules with specific models
        self.image_analyzer = dspy.ChainOfThought(AnalyzeImage)
        self.initial_generator = dspy.ChainOfThought(GenerateInitialPrompts)
        self.prompt_refiner = dspy.ChainOfThought(RefinePrompts)
    
    def analyze_image(self, image_path: str, context: Optional[str] = None) -> ImageDescription:
        """
        Analyze image using vision model and return structured description.
        """
        logger.info(f"Analyzing image: {image_path}")
        
        # Switch to vision model temporarily
        with dspy.settings.context(lm=self.vision_lm):
            result = self.image_analyzer(
                image_path=image_path,
                context=context or ""
            )
        
        logger.debug(f"Raw image analysis completed")
        
        # Parse entities from raw output
        entities = []
        for idx, entity_dict in enumerate(result.entities[:10]):  # Limit to 10 entities
            try:
                entities.append(Entity(
                    index=idx,
                    position=BoundingBox(
                        x=entity_dict.get('x', 0),
                        y=entity_dict.get('y', 0),
                        width=entity_dict.get('width', 100),
                        height=entity_dict.get('height', 100)
                    ),
                    entity_type=EntityType(entity_dict.get('type', 'Other')),
                    color_hex=entity_dict.get('color', '#808080'),
                    description=entity_dict.get('description', 'Unknown object'),
                    confidence=entity_dict.get('confidence', 0.7)
                ))
            except Exception as e:
                logger.warning(f"Failed to parse entity {idx}: {e}")
                continue
        
        return ImageDescription(
            entities=entities,
            scene_description=safe_str_conversion(result.scene_description),
            overall_mood=safe_str_conversion(result.overall_mood),
            lighting=safe_str_conversion(result.lighting)
        )
    
    def generate_initial_prompts(
        self, 
        naive_prompt: str, 
        image_desc: ImageDescription
    ) -> PromptPair:
        """Generate initial positive/negative prompt pair with validation."""
        logger.info("Generating initial prompts")
        
        try:
            result = self.initial_generator(
                naive_prompt=naive_prompt,
                image_description=image_desc.model_dump_json()
            )
            
            logger.debug("Initial generation completed")
            
            # Convert and validate outputs
            positive = safe_str_conversion(result.positive_prompt, "No positive prompt generated")
            negative = safe_str_conversion(result.negative_prompt, "No negative prompt generated")
            reasoning = safe_str_conversion(result.reasoning) if hasattr(result, 'reasoning') else None
            
            # Sanitize for logging
            logger.info(f"Initial prompt lengths - Positive: {len(positive)}, Negative: {len(negative)}")
            
            # Truncate if needed
            positive = truncate_to_char_limit(positive, 2000)
            negative = truncate_to_char_limit(negative, 1500)
            if reasoning:
                reasoning = truncate_to_char_limit(reasoning, 800)
            
            return PromptPair(
                positive=positive,
                negative=negative,
                iteration=0,
                reasoning=reasoning
            )
            
        except Exception as e:
            logger.error(f"Error generating initial prompts: {e}", exc_info=True)
            raise
    
    def refine_prompts(
        self,
        naive_prompt: str,
        image_desc: ImageDescription,
        previous_prompt: PromptPair,
        iteration: int,
        feedback: Optional[str] = None
    ) -> PromptPair:
        """Refine prompts based on previous iteration with validation and fallback."""
        logger.info(f"Refining prompts - Iteration {iteration}")
        
        try:
            result = self.prompt_refiner(
                naive_prompt=naive_prompt,
                image_description=image_desc.scene_description,
                previous_positive=previous_prompt.positive,
                previous_negative=previous_prompt.negative,
                iteration=iteration,
                feedback=feedback
            )
            
            logger.debug(f"Refinement iteration {iteration} completed")
            
            # Convert and validate outputs with fallback
            refined_positive = safe_str_conversion(
                result.refined_positive if hasattr(result, 'refined_positive') else None,
                previous_prompt.positive  # Fallback to previous
            )
            refined_negative = safe_str_conversion(
                result.refined_negative if hasattr(result, 'refined_negative') else None,
                previous_prompt.negative  # Fallback to previous
            )
            improvement_notes = safe_str_conversion(
                result.improvement_notes if hasattr(result, 'improvement_notes') else None,
                "Model returned empty response"
            )
            
            # Check if LLM returned empty/None values
            if not refined_positive or len(refined_positive) < 10:
                logger.warning(f"Iteration {iteration}: LLM returned empty positive prompt, using previous")
                refined_positive = previous_prompt.positive
            
            if not refined_negative or len(refined_negative) < 5:
                logger.warning(f"Iteration {iteration}: LLM returned empty negative prompt, using previous")
                refined_negative = previous_prompt.negative
            
            logger.info(f"Refined prompt lengths - Positive: {len(refined_positive)}, Negative: {len(refined_negative)}")
            
            # Truncate if needed
            refined_positive = truncate_to_char_limit(refined_positive, 2000)
            refined_negative = truncate_to_char_limit(refined_negative, 1500)
            improvement_notes = truncate_to_char_limit(improvement_notes, 800)
            
            return PromptPair(
                positive=refined_positive,
                negative=refined_negative,
                iteration=iteration,
                reasoning=improvement_notes
            )
            
        except Exception as e:
            logger.error(f"Error refining prompts at iteration {iteration}: {e}", exc_info=True)
            # Fallback: return previous prompt with incremented iteration
            logger.warning(f"Using previous prompt as fallback for iteration {iteration}")
            return PromptPair(
                positive=previous_prompt.positive,
                negative=previous_prompt.negative,
                iteration=iteration,
                reasoning=f"Refinement failed, using previous prompt: {str(e)[:100]}"
            )
    
    def forward(
        self, 
        naive_prompt: str, 
        image_path: str,
        num_refinements: int = 3
    ) -> ProcessingResult:
        """
        Complete processing pipeline: analyze image, generate initial prompts,
        and iteratively refine.
        """
        start_time = time.time()
        logger.info(f"Starting pipeline - Prompt: '{naive_prompt}', Refinements: {num_refinements}")
        
        try:
            # Step 1: Analyze image
            logger.info("Step 1: Image Analysis")
            image_desc = self.analyze_image(image_path)
            
            # Step 2: Generate initial prompts
            logger.info("Step 2: Initial Prompt Generation")
            initial_prompt = self.generate_initial_prompts(naive_prompt, image_desc)
            
            # Step 3: Iterative refinement
            logger.info("Step 3: Iterative Refinement")
            refined_prompts = []
            current_prompt = initial_prompt
            
            for i in range(1, num_refinements + 1):
                logger.info(f"Refinement iteration {i}/{num_refinements}")
                try:
                    refined = self.refine_prompts(
                        naive_prompt=naive_prompt,
                        image_desc=image_desc,
                        previous_prompt=current_prompt,
                        iteration=i
                    )
                    refined_prompts.append(refined)
                    current_prompt = refined
                except Exception as e:
                    logger.error(f"Iteration {i} failed: {e}")
                    # Use previous prompt and continue
                    fallback = PromptPair(
                        positive=current_prompt.positive,
                        negative=current_prompt.negative,
                        iteration=i,
                        reasoning=f"Iteration failed: {str(e)[:100]}"
                    )
                    refined_prompts.append(fallback)
                    current_prompt = fallback
            
            processing_time = time.time() - start_time
            logger.info(f"Pipeline completed in {processing_time:.2f}s")
            
            return ProcessingResult(
                naive_prompt=naive_prompt,
                initial_prompt=initial_prompt,
                refined_prompts=refined_prompts,
                final_prompt=current_prompt,
                total_iterations=num_refinements,
                image_description=image_desc,
                processing_time_seconds=processing_time
            )
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            raise


# ============================================================================
# TERMINAL UI
# ============================================================================

class TerminalUI:
    """Rich-based terminal interface for user interaction."""
    
    def __init__(self):
        self.console = Console()
    
    def display_banner(self):
        """Display welcome banner."""
        banner = """
        # 🎨 Image Editing Prompt Generator

        Transform casual prompts into professional image editing instructions
        using DSPy-powered iterative refinement.
        """
        
        self.console.print(Panel(Markdown(banner), border_style="blue"))
    
    def get_user_input(self) -> tuple[str, str, int]:
        """Get image path, naive prompt, and refinement count from user."""
        self.console.print("\n[bold cyan]Step 1: Input Configuration[/bold cyan]")
        
        # Ask for image path FIRST
        image_path_raw = Prompt.ask(
            "[yellow]Enter image path[/yellow]",
            default="'F:\Softwares\ComfyUI\Python\custom_nodes\comfyui-interpreter\interpreter\Img.jpeg'"
        )
        
        # Strip quotes and normalize path
        image_path = image_path_raw.strip().strip('"').strip("'")
        image_path = Path(image_path).resolve()
        
        # Validate image exists before proceeding
        if not image_path.exists():
            self.console.print(f"[bold red]⚠ Warning:[/bold red] Image not found at {image_path}")
            proceed = Prompt.ask(
                "[yellow]Continue with mock analysis?[/yellow]",
                choices=["y", "n"],
                default="n"
            )
            if proceed == "n":
                raise FileNotFoundError(f"Image not found: {image_path}")
        
        # Convert back to string for downstream processing
        image_path = str(image_path)
        
        # Ask for editing instruction SECOND
        naive_prompt = Prompt.ask(
            "[yellow]Enter your editing instruction[/yellow]",
            default="turn the color of the blue tin roofs from blue to green without changing anything else and keeping the buildings and environment exactly same."
        )
        
        num_refinements = IntPrompt.ask(
            "[yellow]Number of refinement iterations[/yellow]",
            default=3,
            choices=["1", "2", "3", "4", "5"]
        )
        
        return image_path, naive_prompt, num_refinements
    
    def display_image_analysis(self, image_desc: ImageDescription):
        """Display image analysis results."""
        self.console.print("\n[bold cyan]Step 2: Image Analysis[/bold cyan]")
        
        table = Table(title="Detected Entities")
        table.add_column("Index", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Description", style="green")
        table.add_column("Confidence", style="yellow")
        
        for entity in image_desc.entities[:5]:  # Show top 5
            table.add_row(
                str(entity.index),
                entity.entity_type.value,
                entity.description[:50],
                f"{entity.confidence:.2%}"
            )
        
        self.console.print(table)
        self.console.print(f"\n[bold]Scene:[/bold] {image_desc.scene_description}")
        self.console.print(f"[bold]Mood:[/bold] {image_desc.overall_mood}")
        self.console.print(f"[bold]Lighting:[/bold] {image_desc.lighting}")
    
    def display_prompt_pair(self, prompt: PromptPair, title: str):
        """Display a single prompt pair."""
        self.console.print(f"\n[bold cyan]{title}[/bold cyan]")
        
        # Display character counts
        pos_len = len(prompt.positive)
        neg_len = len(prompt.negative)
        
        self.console.print(Panel(
            f"[green]✓ Positive ({pos_len} chars):[/green]\n{prompt.positive}\n\n"
            f"[red]✗ Negative ({neg_len} chars):[/red]\n{prompt.negative}",
            title=f"Iteration {prompt.iteration}",
            border_style="yellow"
        ))
        
        if prompt.reasoning:
            self.console.print(f"[dim]Reasoning: {prompt.reasoning[:200]}[/dim]")
    
    def display_results(self, result: ProcessingResult):
        """Display complete processing results."""
        self.console.print("\n" + "=" * 70)
        self.console.print("[bold green]✓ Processing Complete![/bold green]")
        self.console.print(f"Total time: {result.processing_time_seconds:.2f}s")
        self.console.print("=" * 70)
        
        # Initial prompt
        self.display_prompt_pair(result.initial_prompt, "Initial Generated Prompts")
        
        # Refined prompts
        for refined in result.refined_prompts:
            self.display_prompt_pair(refined, f"Refinement #{refined.iteration}")
        
        # Final summary
        self.console.print("\n[bold cyan]Final Prompts (Ready for ComfyUI)[/bold cyan]")
        self.console.print(Panel(
            f"[bold green]Positive:[/bold green]\n{result.final_prompt.positive}\n\n"
            f"[bold red]Negative:[/bold red]\n{result.final_prompt.negative}",
            border_style="green"
        ))


# ============================================================================
# MAIN RUNNER
# ============================================================================

def main():
    """Main execution function with embedded runner."""
    ui = TerminalUI()
    ui.display_banner()
    
    # Initialize DSPy with Ollama models
    try:
        ui.console.print("\n[yellow]Initializing models...[/yellow]")
        vision_lm, reasoning_lm = initialize_dspy()
        ui.console.print("[green]✓ Models initialized successfully![/green]")
    except Exception as e:
        logger.error(f"Model initialization failed: {e}", exc_info=True)
        ui.console.print(f"[bold red]✗ Error initializing models:[/bold red] {e}")
        return
    
    # Get user input
    try:
        image_path, naive_prompt, num_refinements = ui.get_user_input()
    except Exception as e:
        logger.error(f"Input collection failed: {e}", exc_info=True)
        ui.console.print(f"[bold red]✗ Input error:[/bold red] {e}")
        return
    
    # Initialize processor
    processor = ImagePromptProcessor(vision_lm, reasoning_lm)
    
    # Process with progress indicator
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=ui.console
    ) as progress:
        task = progress.add_task("Processing...", total=None)
        
        try:
            result = processor(
                naive_prompt=naive_prompt,
                image_path=image_path,
                num_refinements=num_refinements
            )
            progress.update(task, completed=True)
        except Exception as e:
            progress.stop()
            logger.error(f"Processing failed: {e}", exc_info=True)
            ui.console.print(f"[bold red]✗ Processing error:[/bold red] {e}")
            import traceback
            ui.console.print(f"[dim]{traceback.format_exc()}[/dim]")
            return
    
    # Display results
    ui.display_image_analysis(result.image_description)
    ui.display_results(result)
    
    # Save option
    save = Prompt.ask(
        "\n[yellow]Save prompts to file?[/yellow]",
        choices=["y", "n"],
        default="n"
    )
    
    if save == "y":
        output_file = f"prompts_{int(time.time())}.txt"
        with open(output_file, "w", encoding='utf-8') as f:
            f.write(f"Naive Prompt: {result.naive_prompt}\n\n")
            f.write(f"Final Positive Prompt:\n{result.final_prompt.positive}\n\n")
            f.write(f"Final Negative Prompt:\n{result.final_prompt.negative}\n")
        ui.console.print(f"[green]✓ Saved to {output_file}[/green]")
        logger.info(f"Results saved to {output_file}")


if __name__ == "__main__":
    main()