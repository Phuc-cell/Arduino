import time
import usb.core
import usb.util

# =====================================================
# CH341 LOW LEVEL I2C
# =====================================================

class VendorCmd:
    I2C = 0xAA

class I2CCmd:
    STA = 0x74
    STO = 0x75
    OUT = 0x80
    IN  = 0xC0
    SET = 0x60
    END = 0x00
    MAX = 32

class CH341:
    EP_OUT = 0x02
    EP_IN  = 0x82

    def __init__(self, vid=0x1A86, pid=0x5512):
        self.dev = usb.core.find(idVendor=vid, idProduct=pid)
        if self.dev is None:
            raise RuntimeError("CH341 not found")
        self.dev.set_configuration()

    def set_speed(self, khz=100):
        if khz < 100: s = 0
        elif khz < 400: s = 1
        elif khz < 750: s = 2
        else: s = 3
        self.dev.write(self.EP_OUT, [VendorCmd.I2C, I2CCmd.SET | s, I2CCmd.END])

    def _start(self):
        self.dev.write(self.EP_OUT, [VendorCmd.I2C, I2CCmd.STA, I2CCmd.END])

    def _stop(self):
        self.dev.write(self.EP_OUT, [VendorCmd.I2C, I2CCmd.STO, I2CCmd.END])

    def _ack(self):
        r = self.dev.read(self.EP_IN, 1)
        return not (r[0] & 0x80)

    def write_byte(self, b):
        self.dev.write(self.EP_OUT, [VendorCmd.I2C, I2CCmd.OUT, b, I2CCmd.END])
        if not self._ack():
            raise RuntimeError("I2C NACK")

    def write(self, addr, data):
        self._start()
        self.write_byte(addr << 1)
        for b in data:
            self.write_byte(b)
        self._stop()


# =====================================================
# LCD 1602 PCF8574
# P0=RS P1=RW P2=EN P3=BL P4=D4 P5=D5 P6=D6 P7=D7
# =====================================================

class LCD1602:
    def __init__(self, i2c, addr=0x27):
        self.i2c = i2c
        self.addr = addr
        self.BL = 0x08
        time.sleep(0.05)
        self._init()

    def _write4(self, data):
        self.i2c.write(self.addr, [data | self.BL])
        self.i2c.write(self.addr, [data | self.BL | 0x04])
        time.sleep(0.0005)
        self.i2c.write(self.addr, [data | self.BL])

    def _cmd(self, cmd):
        self._write4(cmd & 0xF0)
        self._write4((cmd << 4) & 0xF0)
        time.sleep(0.002)

    def _data(self, data):
        self._write4((data & 0xF0) | 0x01)
        self._write4(((data << 4) & 0xF0) | 0x01)

    def _init(self):
        self._write4(0x30)
        time.sleep(0.005)
        self._write4(0x30)
        time.sleep(0.001)
        self._write4(0x30)
        self._write4(0x20)

        self._cmd(0x28)  # 4bit 2line
        self._cmd(0x0C)  # display ON
        self._cmd(0x06)  # entry mode
        self._cmd(0x01)  # clear
        time.sleep(0.005)

    def print(self, text, line=1):
        addr = 0x80 if line == 1 else 0xC0
        self._cmd(addr)
        for c in text.ljust(16):
            self._data(ord(c))


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":
    i2c = CH341()
    i2c.set_speed(100)

    lcd = LCD1602(i2c, 0x27)

    lcd.print("HELLO WORLD", 1)
    lcd.print("CH341 + I2C", 2)
