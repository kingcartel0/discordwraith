#!/bin/bash

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    npm install
fi

# Start the website server
node server.js