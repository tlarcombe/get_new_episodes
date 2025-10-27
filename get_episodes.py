#!/usr/bin/env python3
"""
Convenience wrapper script to run get_new_episodes.
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from get_new_episodes.main import main

if __name__ == "__main__":
    sys.exit(main())
