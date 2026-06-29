---
tags:
  - Python
directory: test
---
```python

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