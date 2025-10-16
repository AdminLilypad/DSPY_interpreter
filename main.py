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

# Local imports
from config import initialize_dspy, get_configurator, ModelConfig #noqa
from signatures import (
    AnalyzeImage, GenerateInitialPrompts, RefinePrompts,
    ImageDescription, PromptPair, ProcessingResult, Entity,
    BoundingBox, EntityType
)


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
        # Switch to vision model temporarily
        with dspy.settings.context(lm=self.vision_lm):
            result = self.image_analyzer(
                image_path=image_path,
                context=context or ""
            )
        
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
            except Exception:
                continue
        
        return ImageDescription(
            entities=entities,
            scene_description=result.scene_description,
            overall_mood=result.overall_mood,
            lighting=result.lighting
        )
    
    def generate_initial_prompts(
        self, 
        naive_prompt: str, 
        image_desc: ImageDescription
    ) -> PromptPair:
        """Generate initial positive/negative prompt pair."""
        result = self.initial_generator(
            naive_prompt=naive_prompt,
            image_description=image_desc.model_dump_json()
        )
        
        return PromptPair(
            positive=result.positive_prompt,
            negative=result.negative_prompt,
            iteration=0,
            reasoning=result.reasoning
        )
    
    def refine_prompts(
        self,
        naive_prompt: str,
        image_desc: ImageDescription,
        previous_prompt: PromptPair,
        iteration: int,
        feedback: Optional[str] = None
    ) -> PromptPair:
        """Refine prompts based on previous iteration."""
        result = self.prompt_refiner(
            naive_prompt=naive_prompt,
            image_description=image_desc.scene_description,
            previous_positive=previous_prompt.positive,
            previous_negative=previous_prompt.negative,
            iteration=iteration,
            feedback=feedback
        )
        
        return PromptPair(
            positive=result.refined_positive,
            negative=result.refined_negative,
            iteration=iteration,
            reasoning=result.improvement_notes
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
        
        # Step 1: Analyze image
        image_desc = self.analyze_image(image_path)
        
        # Step 2: Generate initial prompts
        initial_prompt = self.generate_initial_prompts(naive_prompt, image_desc)
        
        # Step 3: Iterative refinement
        refined_prompts = []
        current_prompt = initial_prompt
        
        for i in range(1, num_refinements + 1):
            refined = self.refine_prompts(
                naive_prompt=naive_prompt,
                image_desc=image_desc,
                previous_prompt=current_prompt,
                iteration=i
            )
            refined_prompts.append(refined)
            current_prompt = refined
        
        processing_time = time.time() - start_time
        
        return ProcessingResult(
            naive_prompt=naive_prompt,
            initial_prompt=initial_prompt,
            refined_prompts=refined_prompts,
            final_prompt=current_prompt,
            total_iterations=num_refinements,
            image_description=image_desc,
            processing_time_seconds=processing_time
        )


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
        
        # CHANGED: Ask for image path FIRST
        
        image_path_raw = Prompt.ask(
            "[yellow]Enter image path[/yellow]",
            default="sample_image.jpg"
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
        
        # CHANGED: Ask for editing instruction SECOND
        naive_prompt = Prompt.ask(
            "[yellow]Enter your editing instruction[/yellow]",
            default="make the sky more dramatic"
        )
        
        num_refinements = IntPrompt.ask(
            "[yellow]Number of refinement iterations[/yellow]",
            default=3,
            choices=["1", "2", "3", "4", "5"]
        )
        
        # CHANGED: Return in new order (image_path comes first)
        return image_path, naive_prompt, num_refinements


# Also update the main() function call:
# FIND THIS LINE:
#     naive_prompt, image_path, num_refinements = ui.get_user_input()
# 
# REPLACE WITH:
#     image_path, naive_prompt, num_refinements = ui.get_user_input()
    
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
        
        self.console.print(Panel(
            f"[green]✓ Positive:[/green]\n{prompt.positive}\n\n"
            f"[red]✗ Negative:[/red]\n{prompt.negative}",
            title=f"Iteration {prompt.iteration}",
            border_style="yellow"
        ))
        
        if prompt.reasoning:
            self.console.print(f"[dim]Reasoning: {prompt.reasoning}[/dim]")
    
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
        ui.console.print(f"[bold red]✗ Error initializing models:[/bold red] {e}")
        return
    
    # Get user input
    image_path, naive_prompt, num_refinements = ui.get_user_input()
    
    # # Validate image path
    # if not Path(image_path).exists():
    #     ui.console.print(f"[bold red]✗ Image not found:[/bold red] {image_path}")
    #     ui.console.print("[yellow]Creating mock image description for demo...[/yellow]")
    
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
            ui.console.print(f"[bold red]✗ Processing error:[/bold red] {e}")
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
        with open(output_file, "w") as f:
            f.write(f"Naive Prompt: {result.naive_prompt}\n\n")
            f.write(f"Final Positive Prompt:\n{result.final_prompt.positive}\n\n")
            f.write(f"Final Negative Prompt:\n{result.final_prompt.negative}\n")
        ui.console.print(f"[green]✓ Saved to {output_file}[/green]")


if __name__ == "__main__":
    main()