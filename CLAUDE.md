# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**get_new_episodes** is a Python application that scans a local TV library and identifies missing episodes by comparing against the TVMaze API database. It's designed to help manage a media server by identifying which aired episodes are not yet in the local collection.

**Key Use Case**: You have `/mnt/raid0/media/tv` with TV show directories. The tool scans this directory, extracts episode information from filenames, queries TVMaze for what episodes have aired, and reports what's missing.

## Development Commands

### Setup

```bash
# Quick setup
./setup.sh

# Or manual setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config.yml.example config.yml

# Edit config with your library path
nano config.yml
```

### Running

```bash
# Basic scan of entire library
python get_episodes.py

# Or using module syntax
python -m src.get_new_episodes.main

# Verbose output for debugging
python get_episodes.py -v

# Check specific show
python get_episodes.py --show "The Diplomat"

# Summary mode (counts only, no episode lists)
python get_episodes.py --summary

# Override library path
python get_episodes.py -l /path/to/tv/library

# Custom config file
python get_episodes.py -c /path/to/config.yml
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/get_new_episodes

# Run specific test file
pytest tests/test_library_scanner.py

# Run with verbose output
pytest -v
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

## Architecture

This application has been refactored from a generic episode tracker to a specialized TV library management tool.

### Core Components

1. **main.py** - Entry point that orchestrates the workflow:
   - Loads configuration
   - Initializes LibraryScanner with library path
   - Scans local library to discover shows and episodes
   - Initializes TVMazeProvider
   - Uses Comparator to find missing episodes
   - Displays formatted results

2. **library_scanner.py** - Local library discovery:
   - `LibraryScanner`: Recursively scans TV library directory
   - `LocalShow`: Represents a show with its episodes
   - `LocalEpisode`: Represents a single local episode file
   - Pattern matching: Extracts season/episode from filenames (S01E01, 1x01, etc.)
   - Supports common video formats (.mkv, .mp4, .avi, .m4v, .ts, .mov)

3. **providers/tvmaze.py** - TVMaze API integration:
   - `TVMazeProvider`: Interfaces with TVMaze API
   - `search_show()`: Search for show by name (returns TVMaze ID)
   - `get_aired_episodes()`: Fetch only episodes that have already aired
   - Rate limiting: 500ms delay between API calls
   - No authentication required (free API)

4. **comparator.py** - Comparison logic:
   - `Comparator`: Compares local library against TVMaze data
   - `ShowComparison`: Results for a single show
   - `MissingEpisode`: Represents an episode that aired but isn't local
   - Handles automatic show matching via TVMaze search
   - Supports manual TVMaze ID mapping from config

5. **models.py** - Data models:
   - `Episode`: Generic episode data structure (used by TVMaze provider)
   - Includes season, episode number, title, air date, URL, description

### Data Flow

```
main.py
  ↓
  ├─> LibraryScanner.scan()
  │     ├─> Discover show directories
  │     ├─> Find video files recursively
  │     ├─> Parse filenames for episode patterns
  │     └─> Return List[LocalShow]
  ↓
  ├─> Comparator.compare_all_shows()
  │     ├─> For each LocalShow:
  │     │     ├─> TVMazeProvider.search_show() (if no manual mapping)
  │     │     ├─> TVMazeProvider.get_aired_episodes()
  │     │     └─> _find_missing_episodes()
  │     └─> Return List[ShowComparison]
  ↓
  └─> Display results (formatted report)
```

### Library Scanner Details

**Episode Pattern Recognition** (`library_scanner.py:LibraryScanner`):
- Regex patterns match: `S01E01`, `s01e01`, `1x01`, `Season 1 Episode 1`
- Extracts (season, episode) tuple from filename
- Handles both flat and nested directory structures

**Directory Structure Support**:
```
/mnt/raid0/media/tv/
  Show Name/
    Season 01/
      Show.Name.S01E01.mkv
      Show.Name.S01E02.mkv
    Season 02/
      ...
  Another Show/
    Another.Show.1x01.mp4
    Another.Show.1x02.mp4
```

### TVMaze Integration

**API Endpoints Used**:
- `GET /search/shows?q={show_name}` - Search for show
- `GET /shows/{show_id}/episodes` - Get all episodes for a show

**Rate Limiting**:
- 500ms delay (`time.sleep(0.5)`) between requests
- Be respectful of free API

**Show Matching Strategy**:
1. Check if manual mapping exists in `config.yml`
2. If not, search TVMaze API by show directory name
3. Use first (best) match from search results
4. If no match found, skip show with warning

**Aired Episodes Only**:
- `get_aired_episodes()` filters episodes where `published_date <= datetime.now()`
- Prevents reporting "missing" episodes that haven't aired yet

### Configuration

**config.yml Structure**:
```yaml
library:
  path: "/mnt/raid0/media/tv"

  # Optional manual TVMaze ID mappings
  tvmaze_mapping:
    "Local Show Name": tvmaze_id
    "The Diplomat": 68919

tvmaze: {}  # No config needed (public API)
```

**Configuration Loading** (`main.py:load_config()`):
- Loads YAML file
- Library path can be overridden with `-l` flag
- TVMaze mapping is optional (automatic search used if not provided)

## Common Development Tasks

### Testing the Library Scanner

```bash
# Create a test directory structure
mkdir -p test_library/TestShow/Season\ 01
touch "test_library/TestShow/Season 01/TestShow.S01E01.mkv"
touch "test_library/TestShow/Season 01/TestShow.S01E02.mkv"

# Run scanner on test directory
python get_episodes.py -l test_library -v
```

### Adding New Episode Pattern

Edit `library_scanner.py:LibraryScanner.EPISODE_PATTERNS`:

```python
EPISODE_PATTERNS = [
    re.compile(r'[Ss](\d{1,2})[Ee](\d{1,3})'),  # Existing
    re.compile(r'(\d{1,2})x(\d{1,3})'),         # Existing
    re.compile(r'YOUR_NEW_PATTERN_HERE'),       # Add new pattern
]
```

### Debugging Show Matching

```bash
# Use verbose mode to see TVMaze search results
python get_episodes.py --show "Problem Show" -v
```

Look for log lines:
```
Searching TVMaze for: Problem Show
Found TVMaze ID: 12345 for 'Problem Show (2020)'
```

If wrong show matched, add manual mapping to `config.yml`.

### Finding TVMaze IDs

1. Search at https://www.tvmaze.com
2. Click on the show
3. Note the ID from URL: `https://www.tvmaze.com/shows/{ID}/show-name`
4. Add to config:
   ```yaml
   library:
     tvmaze_mapping:
       "Your Show Name": ID
   ```

### Adding Support for New Video Formats

Edit `library_scanner.py:LibraryScanner.VIDEO_EXTENSIONS`:

```python
VIDEO_EXTENSIONS = {'.mkv', '.mp4', '.avi', '.m4v', '.ts', '.mov', '.webm'}  # Add .webm
```

### Running on grathsrv05

This tool is designed to run on the grathsrv05 server:

```bash
# Clone to server
cd ~/projects
git clone <repo> get_new_episodes
cd get_new_episodes

# Setup
./setup.sh

# Edit config
nano config.yml
# Set library path: /mnt/raid0/media/tv

# Run
source venv/bin/activate
python get_episodes.py
```

**Automation Option**: Add to crontab for weekly checks
```bash
crontab -e
# Add: 0 9 * * 0 cd ~/projects/get_new_episodes && ./venv/bin/python get_episodes.py > logs/weekly.log 2>&1
```

## Testing Strategy

### Unit Tests

1. **Library Scanner Tests**:
   - Test pattern matching with various filename formats
   - Test directory traversal
   - Test video format recognition
   - Mock filesystem with temporary directories

2. **TVMaze Provider Tests**:
   - Mock HTTP responses from TVMaze API
   - Test show search
   - Test episode fetching
   - Test aired vs future episode filtering

3. **Comparator Tests**:
   - Mock LocalShow and Episode objects
   - Test missing episode detection
   - Test edge cases (no local episodes, no aired episodes)

### Integration Tests

- Create small test library with known structure
- Compare against known TVMaze show IDs
- Verify correct missing episodes reported

## Important Implementation Notes

- **Episode Uniqueness**: Episodes are identified by (show_name, season, episode) tuple
- **Rate Limiting**: MUST include delays between TVMaze API calls to be respectful
- **Error Handling**: If TVMaze search fails for a show, skip it with warning (don't crash)
- **Air Dates**: Only report episodes where `air_date <= now()` to avoid false positives
- **Filename Parsing**: Case-insensitive regex matching for episode patterns
- **Performance**: For large libraries (100+ shows), expect 1-2 minutes due to rate limiting

## Removed Features (From Original Design)

The original project was a generic episode tracker with:
- RSS feed support (podcasts)
- YouTube channel tracking
- State file tracking seen episodes
- Episode manager for multiple providers

These have been **removed** in favor of the focused TV library comparison use case. The files remain but are not used:
- `episode_manager.py` - Not used (kept for reference)
- `providers/rss.py` - Not used
- `providers/youtube.py` - Not used

If you need to restore these features, they exist in the codebase but are not integrated into `main.py`.

## Future Enhancements

Potential features to add:

1. **Multiple API Sources**: Support TMDB, TVDB in addition to TVMaze
2. **Download Integration**: Integrate with Sonarr, download clients
3. **Notifications**: Email/webhook when missing episodes detected
4. **Web UI**: Flask/FastAPI interface for browsing library
5. **Quality Tracking**: Track episode quality (720p, 1080p, 4K)
6. **Special Episodes**: Better handling of specials (S00Exx)
7. **Multi-Episode Files**: Handle multi-episode files (S01E01-E02)
8. **Anime Support**: Different naming patterns for anime
9. **Database**: SQLite for caching TVMaze results
10. **Statistics**: Show completion percentages, library size, etc.

## Code Style

- Type hints for all function signatures
- Docstrings for classes and public methods
- Follow PEP 8 (enforced by black and flake8)
- Keep modules focused (scanner, comparator, provider)
- Log at appropriate levels: DEBUG for details, INFO for key events, ERROR for failures
- Use dataclasses for data structures (LocalShow, LocalEpisode, MissingEpisode, etc.)

## Debugging Tips

### No Episodes Detected

Check with verbose mode:
```bash
python get_episodes.py -v --show "Your Show" 2>&1 | grep "Could not parse"
```

This shows which files couldn't be parsed.

### TVMaze API Errors

```bash
python get_episodes.py -v 2>&1 | grep "TVMaze"
```

Look for HTTP errors, rate limiting, or connection issues.

### Show Name Mismatches

If local directory is "The.Show.2020" but TVMaze has "The Show (2020)":
1. Try manual mapping in config
2. Or rename directory to match TVMaze exactly

## Performance Considerations

- **API Calls**: Rate limited to 2 requests/second (500ms delay)
- **File Scanning**: Fast (local filesystem I/O)
- **Bottleneck**: TVMaze API calls for shows with no manual mapping
- **Optimization**: Pre-populate `tvmaze_mapping` for all shows to skip searches

**Example**: Library with 50 shows
- 50 show searches = 25 seconds
- 50 episode list fetches = 25 seconds
- Total: ~50 seconds + processing time

With manual mapping:
- 0 show searches = 0 seconds
- 50 episode list fetches = 25 seconds
- Total: ~25 seconds + processing time
