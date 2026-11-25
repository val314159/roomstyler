from abc import ABC, abstractmethod


class Backend(ABC):
    @abstractmethod
    def generate(self, image, prompt, seed=42):
        """Return a PIL Image."""
