# HA_Logix_Bridge
Connect Homeassistant to Allen-Bradley Control Logix / Compact Logix PLCs using Python and MQTT

[![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fplchorse%2FHA_Logix_Bridge)


Uses Pylogix and Paho-Mqtt over python to allow Homeassistant sensor, binary_sensor, switch, button, number, or text platforms to bridge HomeAssistant to a real automation platform (AB Control/Compact Logix PLC)
works automatically with MQTT discovery and Yaml config. 

tags are accessed using text just the same as in PyLogix. refer to pylogix documentation for details [Link_text](https://github.com/dmroeder/pylogix)

Example:
PROGRAM:MainProgram.test_udt.mydints[2].1
BOOL
and so on and so forth. 

Tested on a ControlLogix 5565 and 1756-ENBT card on the same subnet as Homeassistant PC running x86 HA-OS bare-metal. 

I have no intention of refactoring support using any other driver than pylogix for allen bradley logix platform. this was work enough to get going. 

Tag types supported are DINT, REAL, STRING, and BOOL - I have no intentions of supporting any other tag types as these 4 are able to send any data that you like. 

Strings in AB are limited to 82 characters. The code truncates any strings to fit this requirement. 

Had to do some awful stuff to get 32 bit REAL to work with python 64 bit float. 

PLC tags are read and written to by a user-controlled interval in MS. Repeated messages to write a value to the same tag (EXCEPT FOR BUTTON CALLS) are discarded within one interval window. 

Supports Availability and Connection/Disconnection. --> CAUTION. Missing or Improperly named tags will cause the detection to assume communication error and restart. Ensure all tags accessed are present. 

THIS SOFTWARE IS PROVIDED FOR USE AT YOUR OWN RISK.

This software is licensed under apache 2.0 please see the license files for details. 
[Link text](https://github.com/plchorse/HA_Logix_Bridge/blob/master/LICENSE.txt)

