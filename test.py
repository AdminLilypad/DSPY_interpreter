import dspy
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum



# make LLM objects

eye = dspy.LM(model="ollama/gemma3:4b",temperature=.3,max_tokens=5000)
brain = dspy.LM(model="ollama/qwen3:8b", temperature=.4,max_tokens=5000)

# default
dspy.configure(lm=brain)


