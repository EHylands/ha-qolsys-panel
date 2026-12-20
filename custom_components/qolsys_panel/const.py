"""Constants for the Qolsys Panel integration."""

DOMAIN = "qolsys_panel"
CONFIG_DIR = "qolsys_panel"

CONF_RANDOM_MAC = "random_mac"
CONF_IMEI = "imei"
# IP address Home Assistant pairs from and reports to the panel. Entries created
# before this was stored auto-detect it from the default network interface.
CONF_PLUGIN_IP = "plugin_ip"

OPTION_MOTION_SENSOR_DELAY_ENABLED = "option_motion_sensor_delay_enabled"
OPTION_MOTION_SENSOR_DELAY = "option_motion_sensor_delay"
OPTION_TRIGGER_POLICE = "option_trigger_police"
OPTION_TRIGGER_AUXILLIARY = "option_trigger_auxilliary"
OPTION_TRIGGER_FIRE = "option_trigger_fire"
OPTION_PEEK_IN_PICTURE = "option_peek_in_picture"
OPTION_ARM_CODE = "option_arm_code"
OPTION_DISARM_CODE = "option_disarm_code"
OPTION_MQTT_QOS = "option_mqtt_qos"
OPTION_MQTT_TIMEOUT = "option_mqtt_timeout"
OPTION_MQTT_COMMAND_TIMEOUT = "option_mqtt_command_timeout"

SECTION_ADVANCED = "advanced"

SERVICE_TRIGGER_POLICE = "trigger_police"
SERVICE_TRIGGER_AUXILLIARY = "trigger_auxilliary"
SERVICE_TRIGGER_FIRE = "trigger_fire"
SERVICE_QUICK_EXIT = "quick_exit"
SERVICE_CHANGE_MASTER_VOLUME = "change_master_volume"
SERVICE_PICTURE_PEEK_IN = "update_picture_peek_in"

DEFAULT_QUICK_EXIT_DURATION = 120
DEFAULT_ARM_CODE_REQUIRED = False
DEFAULT_DISARM_CODE_REQUIRED = True
DEFAULT_TRIGGER_POLICE = False
DEFAULT_TRIGGER_AUXILLIARY = False
DEFAULT_TRIGGER_FIRE = False
DEFAULT_MOTION_SENSOR_DELAY_ENABLED = False
DEFAULT_MOTION_SENSOR_DELAY = 310
DEFAULT_PEEK_IN_PICTURE = True
