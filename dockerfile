ARG BUILD_FROM
FROM $BUILD_FROM

RUN pip3 install --no-cache-dir pylogix paho-mqtt

COPY abmqtt.py /abmqtt.py
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]
