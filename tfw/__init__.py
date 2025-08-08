"""TFW - Terraform Wrapper FTW

A lightweight Python-based terraform wrapper that provides:
- Multi-cloud support (AWS, Azure, GCP, etc.)
- Environment-based configuration management
- Interactive selection when parameters are missing
- Bash and Zsh completion support
"""

__version__ = "0.1.0"
__author__ = "TFW Contributors"
__description__ = "Terraform Wrapper FTW"

from .main import main

__all__ = ["main"]