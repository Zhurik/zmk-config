if(CONFIG_SHIELD_CHARYBDIS_MINI_DONGLE)
  zephyr_library()
  zephyr_library_sources(bootloader_touch.c)
endif()
