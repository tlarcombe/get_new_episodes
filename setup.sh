#!/bin/bash
# Quick setup script for get_new_episodes

set -e

echo "Setting up get_new_episodes..."

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create data and logs directories
echo "Creating data and logs directories..."
mkdir -p data logs

# Create config from example if it doesn't exist
if [ ! -f "config.yml" ]; then
    echo "Creating config.yml from example..."
    cp config.yml.example config.yml
    echo "✓ Created config.yml - please edit it with your sources"
else
    echo "✓ config.yml already exists"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit config.yml with your TV library path:"
echo "   nano config.yml"
echo ""
echo "2. Run the scanner:"
echo "   source venv/bin/activate"
echo "   python get_episodes.py"
echo ""
echo "   Or without activating venv:"
echo "   ./venv/bin/python get_episodes.py"
echo ""
echo "For more information, see README.md"
