#!/bin/bash

PORT=9090

if [[ $* == -d ]]; then
    # Dev mode should auto-reload the application when code changes
    UV_ARGS="--reload"
    # Pass dev.env to application
    UV_ARGS="$UV_ARGS --env-file=dev.env"
    echo "Starting Fovea in development mode..."
else
    echo "Starting Fovea in normal mode..."
fi

uvicorn fovea:app --host 0.0.0.0 --port $PORT $UV_ARGS
