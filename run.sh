#!/usr/bin/with-contenv bashio

bashio::log.info "Starting Allen-Bradley PLC MQTT Bridge..."

# Verify options.json exists before starting
if ! bashio::fs.file_exists '/data/options.json'; then
    bashio::log.fatal "Configuration file /data/options.json not found!"
    exit 1
fi

# Pass control to Python with unbuffered stdout (-u) so logs appear immediately in the HA UI
exec python3 -u /abmqtt.py
