#ifndef __DEEPKIT_ICONS_WRAPPER_H__
#define __DEEPKIT_ICONS_WRAPPER_H__

#include "deepkit_icons_data.h"
#include <Arduino.h>

DKIconId dkIconForLabel(const String &label);
void dkDrawIcon(DKIconId id, int x, int y, int size, uint16_t color);
void dkDrawIconCentered(DKIconId id, int cx, int cy, int size, uint16_t color);

#endif
