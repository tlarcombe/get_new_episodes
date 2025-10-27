# Get New Episodes

Scan your local TV library and identify missing episodes by comparing against TVMaze database.

[![GitHub](https://img.shields.io/badge/GitHub-get_new_episodes-blue?logo=github)](https://github.com/tlarcombe/get_new_episodes)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- **Library scanning**: Automatically discovers TV shows and episodes in your local library
- **Episode pattern matching**: Recognizes multiple filename patterns (S01E01, 1x01, etc.)
- **TVMaze integration**: Compares local episodes against aired episodes from TVMaze API
- **Missing episode detection**: Identifies episodes that have aired but aren't in your library
- **Smart show matching**: Automatically searches TVMaze by show name
- **Manual mapping**: Override automatic matching with manual TVMaze ID mappings
- **Flexible filtering**: Check specific shows or get summary reports
- **Detailed logging**: Debug issues with verbose mode

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/tlarcombe/get_new_episodes.git
   cd get_new_episodes
   ```

2. **Run the setup script**:
   ```bash
   ./setup.sh
   ```

   Or manually:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   cp config.yml.example config.yml
   ```

3. **Edit `config.yml`** with your library path:
   ```yaml
   library:
     path: "/mnt/raid0/media/tv"  # Your TV library path
   ```

## Usage

### Basic Usage

Scan your library and check for missing episodes:

```bash
python get_episodes.py
```

Or:

```bash
python -m src.get_new_episodes.main
```

### Command-Line Options

```bash
# Use custom config file
python get_episodes.py -c /path/to/config.yml

# Override library path
python get_episodes.py -l /path/to/tv/library

# Enable verbose logging (shows API calls, file scanning, etc.)
python get_episodes.py -v

# Check specific show only
python get_episodes.py --show "The Diplomat"

# Show summary only (don't list individual missing episodes)
python get_episodes.py --summary
```

## Configuration

Edit `config.yml` to configure your library path and optional show mappings.

### Library Path

Point to your TV shows directory:

```yaml
library:
  path: "/mnt/raid0/media/tv"
```

### Expected Directory Structure

The scanner works with common TV library structures:

```
/mnt/raid0/media/tv/
├── Show Name/
│   ├── Season 01/
│   │   ├── Show.Name.S01E01.mkv
│   │   ├── Show.Name.S01E02.mkv
│   │   └── ...
│   ├── Season 02/
│   │   └── ...
│   └── ...
└── Another Show/
    ├── Another.Show.1x01.mp4
    ├── Another.Show.1x02.mp4
    └── ...
```

### Supported Filename Patterns

The scanner recognizes these episode patterns:
- `S01E01`, `s01e01` (season 1, episode 1)
- `1x01` (season 1, episode 1)
- `Season 1 Episode 1`
- `Season.1.Episode.1`

### Supported Video Formats

`.mkv`, `.mp4`, `.avi`, `.m4v`, `.ts`, `.mov`

### Manual TVMaze Mapping

If the automatic TVMaze search doesn't find the correct show (or finds the wrong one), you can manually specify TVMaze IDs:

```yaml
library:
  path: "/mnt/raid0/media/tv"
  tvmaze_mapping:
    "The Diplomat": 68919
    "Another Show": 12345
```

**Finding TVMaze Show IDs:**
1. Visit https://www.tvmaze.com
2. Search for your show
3. The ID is in the URL: `https://www.tvmaze.com/shows/{ID}/show-name`

## Example Output

```
================================================================================
MISSING EPISODES REPORT
================================================================================

The Diplomat
  (matched to: The Diplomat (2023))
  Local: 8 episodes
  Aired: 14 episodes
  Missing: 6 episodes

  S02E01 - When a Stranger Calls (aired 2024-10-31)
    URL: https://www.tvmaze.com/episodes/2943712/the-diplomat-2x01-when-a-stranger-calls
  S02E02 - St. Paul's (aired 2024-10-31)
    URL: https://www.tvmaze.com/episodes/2943713/the-diplomat-2x02-st-pauls
  ...

Another Show
  Local: 24 episodes
  Aired: 24 episodes
  ✓ All aired episodes present!

================================================================================
SUMMARY: 1 show(s) with missing episodes (6 total)
================================================================================
```

## Automation

### Weekly Cron Job

Run every Sunday morning:

```bash
# Edit crontab
crontab -e

# Add this line (adjust path)
0 9 * * 0 cd /home/user/get_new_episodes && ./venv/bin/python get_episodes.py > logs/weekly-check.log 2>&1
```

### Manual Check After Adding New Shows

```bash
# Quick check for a specific show
python get_episodes.py --show "The Diplomat"

# Full library scan
python get_episodes.py --summary
```

## Project Structure

```
get_new_episodes/
├── src/
│   └── get_new_episodes/
│       ├── __init__.py
│       ├── main.py              # Entry point
│       ├── library_scanner.py   # Scans local TV library
│       ├── comparator.py        # Compares local vs TVMaze
│       ├── models.py            # Data models
│       └── providers/
│           ├── base.py          # Base provider class
│           └── tvmaze.py        # TVMaze API client
├── logs/                        # Log files
├── config.yml                   # Your configuration
├── config.yml.example           # Example configuration
├── requirements.txt             # Python dependencies
├── get_episodes.py              # Convenience launcher
└── README.md                    # This file
```

## How It Works

1. **Library Scan**: Recursively scans your TV library directory to discover shows and episodes
2. **Pattern Matching**: Extracts season/episode numbers from filenames using regex patterns
3. **TVMaze Search**: For each local show, searches TVMaze API to find matching show
4. **Episode Comparison**: Fetches all aired episodes from TVMaze and compares with local episodes
5. **Report Generation**: Lists missing episodes with air dates and URLs

## Development

### Install Development Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run Tests

```bash
pytest
```

### Code Formatting

```bash
black src/
```

### Type Checking

```bash
mypy src/
```

### Adding a New Provider

1. Create a new file in `src/get_new_episodes/providers/`
2. Extend `BaseProvider` class
3. Implement `get_episodes()` method
4. Register in `episode_manager.py`

Example:

```python
from get_new_episodes.providers.base import BaseProvider
from get_new_episodes.models import Episode

class MyProvider(BaseProvider):
    def get_episodes(self) -> List[Episode]:
        # Fetch episodes from your source
        return [Episode(...)]
```

## Troubleshooting

### No shows found in library

- Verify library path is correct: `ls /mnt/raid0/media/tv`
- Check that show directories exist
- Ensure video files have recognizable episode patterns (S01E01, 1x01, etc.)

### Show not found on TVMaze

- Check spelling of show directory name
- Try searching manually at https://www.tvmaze.com
- Add manual mapping in config.yml if found

### Episodes not detected

- Run with `-v` to see which files are being scanned
- Check filename patterns match supported formats
- Ensure files have video extensions (.mkv, .mp4, etc.)

### Wrong show matched

- Add manual TVMaze ID mapping in config.yml
- Check TVMaze for the correct show ID

### Rate limiting

- The tool includes 500ms delays between TVMaze API calls
- If you have many shows, expect scanning to take time
- TVMaze API is free and doesn't require authentication

## License

MIT License - feel free to use and modify as needed.
