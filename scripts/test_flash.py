import struct
import unittest
from unittest.mock import MagicMock, patch

import flash


class FlashTests(unittest.TestCase):
    def test_validate(self):
        image = bytearray(512)
        struct.pack_into("<8s6I", image, 0, b"UF2\nWQ]\x9e", 0x2000, 0x27000, 256,
                         0, 1, 0xADA52840)
        image[-4:] = b"0o\xb1\n"
        flash.validate(image)
        for bad in (b"", image[:-1], image * 2):
            self.assertRaises(ValueError, flash.validate, bad)
        for index in (0, 8, 12, 16, 20, 24, 28, 511):
            corrupt = image.copy()
            corrupt[index] ^= 1
            self.assertRaises(ValueError, flash.validate, corrupt)

    @patch("flash.api", return_value={"head": {"repo": {"full_name": "other/repo"}}})
    def test_reject_fork(self, api):
        self.assertRaises(RuntimeError, flash.download, 12, ".")
        api.assert_called_once_with("pulls/12")

    @patch("flash.usb_devices")
    @patch("flash.Path")
    def test_match_usb_location_disk_and_board(self, path, devices):
        devices.return_value = [{"locationID": 3, "IORegistryEntryChildren": [{"BSD Name": "disk7"}]}]
        volume = MagicMock()
        volume.is_symlink.return_value = False
        volume.stat.return_value.st_dev = 77
        path.return_value.glob.return_value = [volume]
        disk = path.return_value.__truediv__.return_value
        disk.stat.return_value.st_rdev = 77
        info = volume / "INFO_UF2.TXT"
        info.read_text.return_value = "Board-ID: nRF52840-SeeedXiao-v1\r\n"
        self.assertIsNone(flash.boot_volume(4))
        self.assertIs(flash.boot_volume(3), volume)
        disk.stat.return_value.st_rdev = 78
        self.assertIsNone(flash.boot_volume(3))
        disk.stat.return_value.st_rdev = 77
        info.read_text.return_value = "Board-ID: unrelated"
        self.assertRaises(RuntimeError, flash.boot_volume, 3)
