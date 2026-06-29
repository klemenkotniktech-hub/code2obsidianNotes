---
tags:
  - Python
directory: test
---
```python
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


```