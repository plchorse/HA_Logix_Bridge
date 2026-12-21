#IF YOU ARE FUCKING STUPID ENOUGH TO USE THIS FOR CRITICAL INFRASTRUCTURE, MAY GOD HAVE MERCY ON YOUR DUMB ASS
#1.1.21
from pylogix import PLC
import time
from paho.mqtt import client as mqtt_client
import paho.mqtt.client as mqtt
#import configparser
import json
import random
import threading
import signal
import os

DINT_MIN = -2147483648
DINT_MAX = 2147483647
STRING_MAX_LEN = 82

stop_event = threading.Event()

def handle_shutdown(signum, frame):
    print(f"\nShutdown signal ({signum}) received. Closing bridge...")
    stop_event.set()
signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)

BRIDGE_STATUS_TOPIC = "python/mqtt/bridge_status"

send_lock = threading.Lock()

client_id = f'python-mqtt-{random.randint(0, 1000)}'

#ini_path = "/config/abmqtt.ini" if os.path.exists("/config/abmqtt.ini") else "abmqtt.ini"
#config = configparser.ConfigParser()
debug = False

announcelist = []
announce_int_topic = 0
announce_int_payload = 1
announce_int_retain = 2

availablelist = []
availability_int_topic = 0
availability_int_on_payload = 1
availability_int_qos = 2
availability_int_retain = 3
availability_int_off_payload = 4
availability_int_index = 5

subscribelist = []
subscribe_int_topic = 0
subscribe_int_index = 1
subscribe_int_lastmsg = 2

sendlist = []
sender_int_index = 0
sender_int_payload = 1

tags = []
tag_int_name = 0
tag_int_type = 1
tag_int_mqttname = 2
tag_int_state_topic = 3
tag_int_unit_of_measurement = 4
tag_int_device_class = 5
tag_int_state_class = 6
tag_int_unique_id = 7
tag_int_platform = 8
tag_int_readonly = 9
tag_int_step = 10
tag_int_behavior = 11
tag_int_qos = 12
tag_int_mode = 13
tag_int_min = 14
tag_int_max = 15

ignore_retained = False

discovery_topic_base = "discovery_topic_base"
discovery_suffix = "discovery_suffix"
discovery_id = "discovery_id"


def create_plc(ip_address):
    comm = PLC()
    comm.IPAddress = ip_address
    comm.SocketTimeout = 2.0
    return comm

def str_to_bool(value):
    if value.lower() in ("true", "t", "yes", "y", "1"):
        return True
    elif value.lower() in ("false", "f", "no", "n", "0"):
        return False
    else:
        raise ValueError(f"Cannot convert {value} to boolean")

def on_message(client, userdata, msg):
    if msg.retain:
        if ignore_retained:
            return
    decode = msg.payload.decode()
    topic = msg.topic
    if(debug):
        print(f"Message received on [{topic}]: {decode}")
    for posn, subscribe in enumerate(subscribelist):
        if subscribe[subscribe_int_topic] == topic:
            index = subscribe[subscribe_int_index]
            is_button = (tags[index][tag_int_platform] == "button")
            #if(subscribe[subscribe_int_topic] == msg.topic) and decode != subscribe[subscribe_int_lastmsg]:
            #allow rep button msgs but  prevent duplicates
            if(is_button or decode != subscribe[subscribe_int_lastmsg]):
                subscribelist[posn][subscribe_int_lastmsg] = decode
                if(debug):
                    print(f"found successfully  [{msg.topic}]")
                #check for spam. if repeat spamming, put the most latest and forget the old. save writes
                with send_lock:
                    skip = False
                    for sendindex, sendable in enumerate(sendlist):
                        if(sendable[sender_int_index] == index):
                            sendlist[sendindex] = ([index, decode])
                            skip = True
                    if(skip == False):
                        sendlist.append([index, msg.payload.decode()])
            break
        

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("✅ Connected to MQTT Broker!")
        client.publish(BRIDGE_STATUS_TOPIC, payload="online", qos=1, retain=True)
        for announce in announcelist:
            #client.publish(discovery_topic, json.dumps(discovery_payload), retain=False)
            client.publish(announce[0], announce[1], retain=announce[2])
        for subscribe in subscribelist:
            #client.subscribe(state_topic + "/cmd")
            client.subscribe(subscribe[0])
    else:
        print(f"❌ Failed to connect, return code {reason_code}")

def connect_mqtt(username, password, broker, port):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id)
    client.username_pw_set(username, password)
    client.will_set(BRIDGE_STATUS_TOPIC, payload="offline", qos=1, retain=True)
    client.on_connect = on_connect
    client.on_message = on_message 
    #client.connect(broker, port)
    #return client
    

    while not stop_event.is_set():
        try:
            client.connect(broker, port, keepalive=60)
            return client
        except Exception as ex:
            print(f"MQTT connection failed ({ex}). Retrying in 5 seconds...")
            stop_event.wait(5.0)
            
    return None

def publish(client, topic, payload, qosin):
    result = client.publish(topic, payload, qos=qosin, retain=False)
    if(debug):
        print(f"Published: {payload}")
        pass
    status = result[0]
    if(debug):
        if status == 0:
            print(f"Sent `{payload}` to topic `{topic}`")
            pass
        else:
            print(f"Failed to send message to topic {topic}")
            pass
#announce(client, tag[tag_int_mqttname], tag[tag_int_state_topic], tag[tag_int_unit_of_measurement], tag[tag_int_device_class], tag[tag_int_state_class], tag[tag_int_unique_id], value_template, tag[tag_int_value_platform])

def prepqtt(
    mqtt_name, state_topic, unit_of_measurement, device_class, state_class,
    unique_id, value_template, platform, readonly, tagtype, tagstep, qos, mode, tagmin, tagmax, index,
    discovery_topic_base, discovery_suffix, discovery_id
):
    if(qos < 0) or (qos > 3) or qos is None:
        qos = 0
    if(device_class == "none" or device_class == ""):
        device_class = None
    discovery_topic = f"{discovery_topic_base}/{platform}/{discovery_suffix}/{unique_id}/config"
    
    discovery_payload = ""
    if(debug):
        print(f"discovery topic is: {discovery_topic}")
    if(platform == "sensor"):
        discovery_payload = {
            "name": mqtt_name,
            "state_topic":  state_topic + "/state",
            "unit_of_measurement": unit_of_measurement,
            "device_class": device_class,
            "state_class": state_class, # Enables long-term statistics/graphs
            "unique_id": unique_id,
            "value_template": value_template, # Extracts 13.992 from JSON
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
            },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            "qos": qos
        }
    if(platform == "binary_sensor"):
        discovery_payload = {
            "name": mqtt_name,
            "state_topic":  state_topic + "/state",
#            "unit_of_measurement": unit_of_measurement,
            "device_class": device_class,
            "unique_id": unique_id,
            "value_template": value_template, # Extracts 13.992 from JSON
            "payload_off": "False",
            "payload_on": "True",
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
            },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            "qos": qos
        }
    if(platform == "switch"):
        discovery_payload = {
            "name": mqtt_name,
            "state_topic":  state_topic + "/state",
            "command_topic": state_topic + "/cmd",
#            "unit_of_measurement": unit_of_measurement,
            "device_class": device_class,
            "unique_id": unique_id,
            "value_template": value_template, # Extracts 13.992 from JSON
            "payload_off": "False",
            "payload_on": "True",
            "state_off": "False",
            "state_on": "True",
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
            },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            "qos": qos
        }
    if(platform == "button"):
        discovery_payload = {
            "name": mqtt_name,
            "command_topic": state_topic + "/cmd",
#            "unit_of_measurement": unit_of_measurement,
            "device_class": device_class,
            "unique_id": unique_id,
            #no value template button
#            "value_template": value_template, # Extracts 13.992 from JSON
            "payload_press": "PRESS",
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
            },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            "qos": qos
        }
    if(platform == "number"):
        if(tagtype == "DINT"):
            tagstep = 1
        discovery_payload = {
            "name": mqtt_name,
            "state_topic":  state_topic + "/state",
            "command_topic": state_topic + "/cmd",
            "unique_id": unique_id,
            "value_template": value_template, # Extracts 13.992 from JSON
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
                },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            # Optional: Formats the outbound payload sent from HA back to Python
            "unit_of_measurement": unit_of_measurement,
            "device_class": device_class,
            "command_template": "{{ value }}", 
            #"min": 0.0,
            #"max": 100.0,
            "step": tagstep,
            "mode": mode,  # Options: "auto", "box", or "slider",
            "qos": qos,
            "min": tagmin,
            "max": tagmax
            }
        if (tagtype == "DINT"):
            discovery_payload["min"] = DINT_MIN
            discovery_payload["max"] = DINT_MAX
            
        
    if(platform == "text"):
        discovery_payload = {
            "name": mqtt_name,
            "state_topic":  state_topic + "/state",
            "command_topic": state_topic + "/cmd",
            "platform": "text",
            "device_class": device_class,
            "state_class": state_class, # Enables long-term statistics/graphs
            "unique_id": unique_id,
            "value_template": value_template, # Extracts 13.992 from JSON
            "device": {
                "identifiers": discovery_id,
                "name": "Python PLC Bridge",
                "manufacturer": "Custom",
                "model": "PyLogix Bridge"
            },
            "availability_mode": "all",  # "all", "any", or "latest"
            "availability": [
                {
                    "topic": state_topic + "/availability",
                    "payload_available": "online",
                    "payload_not_available": "offline"
                },
                {
                    "topic": BRIDGE_STATUS_TOPIC,
                    "payload_available": "online",
                    "payload_not_available": "offline"
                }
                ],
            "qos": qos,
            "max": STRING_MAX_LEN
        }
    announcelist.append([discovery_topic, json.dumps(discovery_payload), False])
    #client.publish(discovery_topic, json.dumps(discovery_payload), retain=False)
    if(debug == True):
        print(discovery_topic)
        print(discovery_payload)
    #if(platform == "number"):
    if(True):
        availablelist.append([state_topic + "/availability", "online", 1, False, "offline", index])
        #client.publish(state_topic + "/availability", payload="online", qos=1, retain=False)
    if (((platform == "number") or (platform == "text") or (platform == "switch") or (platform == "button")) and (readonly == False)):
        subscribelist.append([state_topic + "/cmd", index, None])
        #client.subscribe(state_topic + "/cmd")
        #if(debug==True):
            #print( "subscribed: " + state_topic + "/cmd")
        


def run():
    options_path = "/data/options.json"
    with open(options_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    username = cfg["username"]
    password = cfg["password"]
    broker = cfg["broker"]
    port = int(cfg["port"])
    plcip = cfg["plcip"]
    discovery_topic_base = (cfg.get("discovery_topic") or "homeassistant").strip("/")
    discovery_suffix = (cfg.get("discovery_suffix") or "plc_bridge").strip("/")
    discovery_id = cfg.get("discovery_id") or "python_plc_bridge"
    refresh_ms = int(cfg["refresh_ms"])
    interval = refresh_ms / 1000.0
    debug = bool(cfg.get("debug", False))
    
    for item in cfg.get("tags", []):
        tag = [
            item["tagname"],
            item["tagtype"],
            item["mqtt_name"],
            item["state_topic"],
            item.get("unit_of_measurement") or "",
            item.get("device_class") or "none",
            item.get("state_class") or "",
            item["unique_id"],
            item["platform"],
            bool(item.get("readonly", True)),
            item.get("step", "") if item["platform"] == "number" else "",
            (item.get("behavior") or "").strip() if item["platform"] == "button" else None,
            int(item.get("qos") or 0),
            item.get("mode") or "",
            float(item.get("min") or 0),
            float(item.get("max") or 100)
        ]
        tags.append(tag)

    for index, tag in enumerate(tags):
        if(tag[tag_int_unit_of_measurement] is not None):
            tag[tag_int_unit_of_measurement] = tag[tag_int_unit_of_measurement].replace("Â", "") #god help me. 
        value_template = "{{ value_json.value }}"
        tag.append(value_template)
        prepqtt(
            tag[tag_int_mqttname],
            tag[tag_int_state_topic],
            tag[tag_int_unit_of_measurement],
            tag[tag_int_device_class],
            tag[tag_int_state_class],
            tag[tag_int_unique_id],
            value_template,
            tag[tag_int_platform],
            tag[tag_int_readonly],
            tag[tag_int_type],
            tag[tag_int_step],
            tag[tag_int_qos],
            tag[tag_int_mode],
            tag[tag_int_min],
            tag[tag_int_max],
            index,
            discovery_topic_base,
            discovery_suffix,
            discovery_id
        )

    client = connect_mqtt(username, password, broker, port)
    client.loop_start()
    comm = create_plc(plcip)
    plc_connected = True
    try:
        while(not stop_event.is_set()):
            start = time.perf_counter()
            if(not plc_connected):
                if debug:
                    print("Attemtping to reconnect to PLC...")
                try:
                    comm.Close()
                except Exception:
                    pass
                comm = create_plc(plcip)
                plc_connected = True
            #for availability in availablelist:
            #    #client.publish(state_topic + "/availability", payload="online", qos=1, retain=False)
            #    client.publish(availability[availability_int_topic], payload=availability[availability_int_payload], qos=availability[availability_int_qos], retain=availability[availability_int_retain])

            with send_lock:
                items_to_send = list(sendlist)
                sendlist.clear()
#write logic                
            for sendable in items_to_send:
                if stop_event.is_set():
                    break
                #sender_int_index = 0
                #sender_int_payload = 1
                try:
                    tag = tags[sendable[sender_int_index]]
                    if tag[tag_int_type] == "BOOL":
                        if tag[tag_int_platform] == "button":
                            match tag[tag_int_behavior].lower():
                                case "on":
                                    ret = comm.Write(tag[tag_int_name], True)
                                case "off":
                                    ret = comm.Write(tag[tag_int_name], False)
                                case "tog" | "toggle":
                                    ret = comm.Read(tag[tag_int_name])
                                    comm.Write(tag[tag_int_name], not ret.Value)
                                case _:
                                    print(f"Unknown button behavior: '{tag[tag_int_behavior]}'")
                        else:
                            ret = comm.Write(tag[tag_int_name], str_to_bool(sendable[sender_int_payload]))
                    if tag[tag_int_type] == "STRING":
                        val = str(sendable[sender_int_payload])[:STRING_MAX_LEN]
                        ret = comm.Write(tag[tag_int_name], val)
                        if(debug):
                            print(f"wrote STRING to {tag[tag_int_name]} and result was: {ret}")
                    if tag[tag_int_type] == "REAL":
                        #ret = comm.Write(tag[tag_int_name], sendable[sender_int_payload])
                        ret = comm.Write(tag[tag_int_name], float(sendable[sender_int_payload]))
                        if(debug):
                            print(f"wrote REAL {tag[tag_int_name]} and reply was: {ret}")
                    if tag[tag_int_type] == "DINT":
                        raw_val = int(float(sendable[sender_int_payload]))
                        val = max(DINT_MIN, min(DINT_MAX, raw_val))
                        ret = comm.Write(tag[tag_int_name], val)
                        if(debug):
                            print(f"wrote DINT to {tag[tag_int_name]} and reply was: {ret}")
                    if ret is not None and ret.Status != "Success":
                        raise ConnectionError(f"PLC write failed: {ret.Status}")
                except Exception as ex:
                    print(f"tag write error: {ex}")
                    plc_connected = False
                    break

#read logic
            if(plc_connected and not stop_event.is_set()):
                for index, tag in enumerate(tags):
                    qos = tag[tag_int_qos]
                    if qos < 0 or qos > 3 or qos is None:
                        qos = 0
                    if stop_event.is_set():
                        break
                    if(debug):
                        #print(tag[tag_int_name])
                        pass
                    try:
                        ret = comm.Read(tag[tag_int_name])
                        if ret.Status != "Success":
                            raise ConnectionError(f"PLC read failed: {ret.Status}")
                        if(debug):
                            print(f"Read {tag[tag_int_name]} and reply was: {ret}")
                            print(ret.Value)
                            pass
                        val = ret.Value
                        if tag[tag_int_type] == "REAL" and val is not None:
                            step_str = str(tag[tag_int_step])
                            if "." in step_str:
                                decimals= len(step_str.split(".")[1].rstrip("0"))
                                val = round(val, max(decimals, 2))
                            else:
                                val = round(val, 4)
                        data = {"value": val}
                        payload = json.dumps(data)
                        if(tag[tag_int_platform] != "button"):
                            publish(client, tag[tag_int_state_topic] + "/state", payload, qos)
                        for availability in availablelist:
                            #client.publish(state_topic + "/availability", payload="online", qos=1, retain=False)
                            if availability[availability_int_index] == index:
                                if(ret.Status == "Success"):
                                    client.publish(availability[availability_int_topic], payload=availability[availability_int_on_payload], qos=availability[availability_int_qos], retain=availability[availability_int_retain])
                                else:
                                    client.publish(availability[availability_int_topic], payload=availability[availability_int_off_payload], qos=availability[availability_int_qos], retain=availability[availability_int_retain])
                    except Exception as ex:
                        try:
                            for availability in availablelist:
                                #client.publish(state_topic + "/availability", payload="online", qos=1, retain=False)
                                if availability[availability_int_index] == index:
                                    client.publish(availability[availability_int_topic], payload=availability[availability_int_off_payload], qos=availability[availability_int_qos], retain=availability[availability_int_retain])
                                    break
                        except Exception as ex:
                            print("availability write error: ")
                            print(ex)
                            break
                        print("tag read error")
                        print(ex)
                        pass
            if(not plc_connected):
                for availability in availablelist:
                    #client.publish(state_topic + "/availability", payload="online", qos=1, retain=False)
                        if availability[availability_int_index] == index:
                            client.publish(availability[availability_int_topic], payload=availability[availability_int_off_payload], qos=availability[availability_int_qos], retain=availability[availability_int_retain])
                
            if(debug):
                #print("tick")
                pass
            elapsed = time.perf_counter() - start
            target_interval = interval if plc_connected else max(interval, 5.0)
            sleep_time = max(0, target_interval - elapsed)
            stop_event.wait(sleep_time)
    finally:
        print("Cleanup...")
        info = client.publish(BRIDGE_STATUS_TOPIC, payload="offline", qos=1, retain=True)
        for availability in availablelist:
            client.publish(
                availability[availability_int_topic],
                payload=availability[availability_int_off_payload],
                qos=availability[availability_int_qos],
                retain=availability[availability_int_retain],
            )
        info.wait_for_publish(timeout=2.0)
        client.loop_stop()
        client.disconnect()
        try:
            comm.Close()
        except Exception:
            pass
        print("Bridge stopped cleanly.")

if __name__ == '__main__':
    run()


