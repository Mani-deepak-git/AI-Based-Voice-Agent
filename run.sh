#!/bin/bash
# Linux/Mac shell script to run the agentic calendar RAG system

echo "========================================"
echo "Agentic Calendar RAG System"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    exit 1
fi

# Check if requirements are installed
echo "Checking dependencies..."
python3 -c "import sentence_transformers" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install dependencies"
        exit 1
    fi
fi

# Set environment variables if not already set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "WARNING: OPENAI_API_KEY not set. LLM functionality will be limited."
    echo "You can set it with: export OPENAI_API_KEY=your_key_here"
    echo ""
fi

# Set default paths
export DOCS_PATH=${DOCS_PATH:-"data/docs"}
export GOOGLE_CREDENTIALS_PATH=${GOOGLE_CREDENTIALS_PATH:-"credentials.json"}

echo "Starting application..."
echo ""

# Run the application
python3 app/main.py


