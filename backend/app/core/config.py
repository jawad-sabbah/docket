import os
from pathlib import Path

from dotenv import dotenv_values

# Docket project root
ROOT_DIR = Path(__file__).resolve().parents[3]

# Load environment configuration
settings = {
    **dotenv_values(ROOT_DIR / "infrastructure" / ".env"),
    **dotenv_values(ROOT_DIR / "backend" / ".env"),
    **os.environ,
}
