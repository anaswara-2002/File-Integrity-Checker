# File-Integrity-Checker
## Overview
This Python project monitors files and directories for changes to detect unauthorized modifications. It maintains a baseline of file hashes and compares it with current file states to identify additions, deletions, or modifications.

## Objectives
- Detect file changes to ensure integrity
- Learn practical file monitoring and cybersecurity techniques
- Provide a simple and clear interface for monitoring

## Technologies Used
- Python
- hashlib (for file hashing)
- JSON (for storing baseline data)
- Flask (for web interface if applicable)

## Project Structure
- `app.py` – Main application script
- `integrity_checker.py` – Core logic for hashing and comparing files
- `baseline.json` – Stores baseline hashes of monitored files
- `sample_files/` – Optional sample files for demonstration
- `requirements.txt` – Python dependencies

## How It Works
1. A baseline JSON file is created containing hashes of all monitored files.
2. Each run, the application recalculates hashes and compares them to the baseline.
3. Differences (added, deleted, or modified files) are reported.
4. Optional: Flask interface displays results in a simple UI.

## Setup Instructions
1. Clone the repository
