---
tags:
  - Python
directory: test
---
```python
"""
Content moderation module for the chatbot API
"""
import os
from typing import Tuple, Dict, Any
from openai import OpenAI
from dotenv import load_dotenv
from .utils import logger

# Load environment variables
load_dotenv()

class MAinClass:
    """
    Content moderation using OpenAI's Moderation API
    """
    
    def __init__(self, api_key: str = None):
        """
        Initialize the content moderator
        
        Args:
            api_key: OpenAI API key (optional, will use environment variable if not provided)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("No OpenAI API key found")
        
        self.client = OpenAI(api_key=self.api_key)
        logger.info("Content moderator initialized")
    
    def MainClassMethod(self, a, b) -> int:
        return a + b

    class SubClass1():
        """
            Subclass1 z init in SubClass1Method
        """
        self.real: float = 0
        self.imag: float = 0

        def __init__(self):
            self.real = 0.5
            self.imag = 1.5

        def SubClass1Method(a, ia, b, ib):
            return a + b, ia + ib
        
        class SubClass2():
            """
                Subclass2 z init in SubClass2Method
            """
            self.big: float = 0
            self.small: float = 0

            def __init__(self):
                self.big = 0.5
                self.small = 1.5

            def SubClass2Method(k, l):
                return k + l

```