#ifndef __EPSON_IR_H__
#define __EPSON_IR_H__

// Epson projector remote (NEC extended, address 0x8355).
// The 83 55 table is checked against the Flipper-IRDB Epson EB-695Wi
// profile and the Epson PowerLite remote code table. The 81 03 address uses
// the confirmed F0 0F power code. The LAN button also selects the Screen
// Mirroring source on Epson projectors that support it.
void epsonMenu();

#endif // __EPSON_IR_H__
