import unittest
from unittest.mock import Mock, patch

from panda import McuType, Panda
from panda.python.usb import PandaUsbHandle


class TestDos(unittest.TestCase):
  def test_usb_probe_only_reads(self):
    handle = Mock()
    handle.controlRead.return_value = bytes(8)
    with patch.object(Panda, "usb_connect", return_value=(None, handle, "serial", False)), patch.object(Panda, "spi_connect") as spi:
      with Panda("serial", usb_only=True, disable_checks=False, configure_can=False) as panda:
        assert panda.get_usb_serial() == "serial"
      handle.controlWrite.assert_not_called()
      spi.assert_not_called()

  def test_mcu_selection(self):
    p = Panda.__new__(Panda)
    for hw, mcu in [(Panda.HW_TYPE_DOS, McuType.F4), (Panda.HW_TYPE_TRES, McuType.H7), (Panda.HW_TYPE_CUATRO, McuType.H7)]:
      with patch.object(p, "get_type", return_value=hw):
        assert p.is_internal()
        assert p.get_mcu_type() == mcu
    with patch.object(p, "get_type", return_value=Panda.HW_TYPE_UNKNOWN), self.assertRaises(ValueError):
      p.get_mcu_type()

  def test_legacy_bootstub(self):
    p = Panda.__new__(Panda)
    p.bootstub = True
    handle = Mock()
    p._handle = PandaUsbHandle(handle, bootstub_hw_type=Panda.HW_TYPE_DOS)
    handle.controlRead.return_value = bytes.fromhex("ff00c13edeadd00d00000000")
    assert p.get_mcu_type() == McuType.F4
    handle.controlRead.return_value = b""
    with self.assertRaises(ValueError):
      p.get_mcu_type()

  def test_wrong_image_never_erases(self):
    for target, other in [(McuType.F4, McuType.H7), (McuType.H7, McuType.F4)]:
      handle = Mock()
      image = bytes(4) + (other.config.app_address + 9).to_bytes(4, 'little') + bytes(24)
      with self.assertRaises(ValueError):
        Panda.flash_static(handle, image, target)
      handle.controlWrite.assert_not_called()
