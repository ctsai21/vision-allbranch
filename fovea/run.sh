#!/bin/bash

PORT=9090
# Set application root dir so it can be run from any location
APPDIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"

if [[ $* == -d ]]; then
    # Dev mode should auto-reload the application when code changes
    # Pass dev.env to application
    echo "Starting Fovea in development mode..."
    uvicorn fovea:app --host localhost --port $PORT --app-dir="$APPDIR" --reload --env-file="$APPDIR/dev.env"
else
    echo "Starting Fovea in normal mode..."
    uvicorn fovea:app --host localhost --port $PORT --app-dir="$APPDIR"
fi
