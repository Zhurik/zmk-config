#include <zephyr/device.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/reboot.h>
#include <dt-bindings/zmk/reset.h>

static const struct device *const studio = DEVICE_DT_GET(DT_CHOSEN(zmk_studio_rpc_uart));

static void check_port(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(port_check, check_port);

static void check_port(struct k_work *work) {
    static bool pending;
    uint32_t baud, dtr;

    // Require two consecutive samples with the port closed at 1200 baud.
    bool touched = uart_line_ctrl_get(studio, UART_LINE_CTRL_BAUD_RATE, &baud) == 0 &&
                   baud == 1200 && uart_line_ctrl_get(studio, UART_LINE_CTRL_DTR, &dtr) == 0 &&
                   dtr == 0;
    if (touched && pending) {
        sys_reboot(RST_UF2);
    }
    pending = touched;
    k_work_schedule(&port_check, K_MSEC(250));
}

static int init_port_check(void) {
    if (device_is_ready(studio)) {
        k_work_schedule(&port_check, K_SECONDS(1));
    }
    return 0;
}

SYS_INIT(init_port_check, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);
