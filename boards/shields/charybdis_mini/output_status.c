#include <errno.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <lvgl.h>

#include <zmk/display.h>
#include <zmk/endpoints.h>
#include <zmk/events/ble_active_profile_changed.h>
#include <zmk/events/endpoint_changed.h>
#include <zmk/events/usb_conn_state_changed.h>

#define COLOR_ACTIVE "57E389"
#define COLOR_CONNECTED "5DBAFF"
#define COLOR_DISCONNECTED "FFAA46"
#define COLOR_INACTIVE "787E89"

static lv_obj_t *status;

struct output_state {
    enum zmk_transport transport;
    int profile;
    bool ble_connected;
    bool usb_ready;
};

static struct output_state get_output_state(const zmk_event_t *event) {
    return (struct output_state){
        .transport = zmk_endpoints_selected().transport,
        .profile = zmk_ble_active_profile_index(),
        .ble_connected = zmk_ble_active_profile_is_connected(),
        .usb_ready = zmk_usb_is_hid_ready(),
    };
}

static void render_output(struct output_state state) {
    if (!status) {
        return;
    }

    const char *usb = COLOR_INACTIVE;
    if (state.usb_ready) {
        usb = state.transport == ZMK_TRANSPORT_USB ? COLOR_ACTIVE : COLOR_CONNECTED;
    }

    const char *bt = COLOR_DISCONNECTED;
    if (state.ble_connected) {
        bt = state.transport == ZMK_TRANSPORT_BLE ? COLOR_ACTIVE : COLOR_CONNECTED;
    }

    // Keep the selected profile visible even when USB takes over.
    const char *slots[] = {COLOR_INACTIVE, COLOR_INACTIVE, COLOR_INACTIVE, COLOR_INACTIVE,
                           COLOR_INACTIVE};
    if ((unsigned int)state.profile < ARRAY_SIZE(slots)) {
        slots[state.profile] = bt;
    }
    lv_label_set_text_fmt(status, "#%s USB#   BT  #%s 1#  #%s 2#  #%s 3#  #%s 4#  #%s 5#",
                          usb, slots[0], slots[1], slots[2], slots[3], slots[4]);
}

ZMK_DISPLAY_WIDGET_LISTENER(prospector_output, struct output_state, render_output, get_output_state)
ZMK_SUBSCRIPTION(prospector_output, zmk_endpoint_changed);
ZMK_SUBSCRIPTION(prospector_output, zmk_ble_active_profile_changed);
ZMK_SUBSCRIPTION(prospector_output, zmk_usb_conn_state_changed);

static void create_output_status(void *data) {
    status = lv_label_create(lv_scr_act());
    lv_label_set_recolor(status, true);
    lv_obj_set_style_text_color(status, lv_color_hex(0xFFFFFF), 0);
    lv_obj_align(status, LV_ALIGN_TOP_MID, 0, 12);
    prospector_output_init();
}

// Schedule the first draw after LVGL init, on ZMK's first display tick.
static int schedule_output_status(void) {
    if (!lv_disp_get_default()) {
        return -ENODEV;
    }
    return lv_async_call(create_output_status, NULL) == LV_RES_OK ? 0 : -ENOMEM;
}

BUILD_ASSERT(CONFIG_APPLICATION_INIT_PRIORITY < 99);
SYS_INIT(schedule_output_status, APPLICATION, 99);
