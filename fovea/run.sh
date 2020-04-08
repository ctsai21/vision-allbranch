#!/bin/bash

gunicorn -k flask_sockets.worker fovea:app -b 0.0.0.0:9090
