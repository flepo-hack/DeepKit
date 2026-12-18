#ifndef __DEEPKIT_NYX_H__
#define __DEEPKIT_NYX_H__

#include "deepkit_nyx_data.h"

// Draw the static Nyx cat head centred on (cx, cy). The 35x30 glyph is scaled
// by an integer factor (3 = 105x90 px on the 240x135 panel). Transparent
// pixels are skipped, so the caller clears the area behind it once.
void dkNyxDraw(int cx, int cy, int scale);

#endif // __DEEPKIT_NYX_H__
