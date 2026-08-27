#!/bin/bash

# 1. Define base paths
JOBS_DIR="/Users/user/jobs"
ANALYZER_DIR="/Users/user/code/systemic-accessibility-analyzer/analyzer"

# 2. Navigate to the analyzer directory so local module imports work
cd "$ANALYZER_DIR" || { echo "Failed to navigate to analyzer directory"; exit 1; }

# 3. (Optional) Activate your virtual environment! 
# source ../venv/bin/activate 

# 4. Loop through every item in the jobs directory that is a folder
for JOB_PATH in "$JOBS_DIR"/*/; do
    
    # Remove the trailing slash to get a clean path
    JOB_PATH="${JOB_PATH%/}"
    
    # Extract just the folder name for logging
    JOB_NAME=$(basename "$JOB_PATH")

    # Define the specific reports and output directories for this job
    REPORTS_DIR="$JOB_PATH/reports"
    OUTPUT_DIR="$JOB_PATH/analysis-canonical-test"

    echo "=================================================="
    echo "Processing Job: $JOB_NAME"
    
    # Check if the reports directory exists before running the Python script
    if [ -d "$REPORTS_DIR" ]; then
        
        # 1. Force create the output directory just in case Python expects it to exist
        mkdir -p "$OUTPUT_DIR"
        
        # 2. Run the python script and check if it succeeds
        if python3 run_job_analysis.py \
            --reports-dir "$REPORTS_DIR" \
            --output-dir "$OUTPUT_DIR"; then
            
            echo "✅ Successfully completed: $JOB_NAME"
        else
            echo "❌ Python script failed for: $JOB_NAME"
        fi
    else
        echo "⚠️  Skipping: $JOB_NAME (No 'reports' directory found)"
    fi
done

echo "=================================================="
echo "All job analyses complete."