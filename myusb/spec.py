
def bcd_to_str(bcd: int) -> str:
    return f"{bcd >> 8:x}.{bcd & 0xFF:02x}"
