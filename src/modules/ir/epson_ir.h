#ifndef __EPSON_IR_H__
#define __EPSON_IR_H__

// Epson projector remote (NEC extended, address 0x8355).
// Codes taken from the Epson EB-695Wi IRDB profile and the Epson
// PowerLite remote code table. The LAN button also selects the
// Screen Mirroring source on Epson projectors that support it.
void epsonMenu();

#endif // __EPSON_IR_H__
