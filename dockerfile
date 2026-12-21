ARG BUILD_FROM="ghcr.io/home-assistant/amd64-base-python:3.12-alpine3.20"
FROM $BUILD_FROM

RUN pip3 install --no-cache-dir pylogix paho-mqtt

COPY abmqtt.py /abmqtt.py
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]
