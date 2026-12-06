# the microphone module (docs/MODULES.md, module 2): its sources built when CONFIG_TW_MOD_MIC is on.
# Requirements must not depend on the configuration (ESP-IDF settles them before it reads it):
# only the sources do
set(srcs)
if(CONFIG_TW_MOD_MIC)
    set(srcs "tw_mod_mic.c")
endif()
idf_component_register(SRCS ${srcs}
                       INCLUDE_DIRS "."
                       PRIV_INCLUDE_DIRS "${CMAKE_CURRENT_LIST_DIR}/../../../firmware/tw_node/main"
                       PRIV_REQUIRES nvs_flash log esp_driver_i2s esp_driver_gpio)
