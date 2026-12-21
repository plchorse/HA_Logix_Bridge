ARG BUILD_FROM="ghcr.io/home-assistant/amd64-base-python:3.11-alpine3.19"
FROM $BUILD_FROM

RUN pip3 install --no-cache-dir --break-system-packages pylogix paho-mqtt

COPY abmqtt.py /abmqtt.py
COPY translations/en.yaml /translations/en.yaml
COPY config.yaml /config.yaml
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]
