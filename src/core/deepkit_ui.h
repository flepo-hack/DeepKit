#ifndef __DEEPKIT_UI_H__
#define __DEEPKIT_UI_H__

#include <globals.h>

// Full DeepKit boot sequence: pixel-art cat walks in, plays with a glowing
// ball, then settles into the glowing logo. No text overlays.
// Any key skips it.

void deepkitBootScreen();

// Nyx, the pixel-art cat tamagotchi: walk, play with the ball, sleep.
// M5 = play, Side = sleep, hold Side = back. Button glyphs, no text.
void deepkitCatMenu();

// Home screen: clock + falling snowflakes; any key opens the menu.
void deepkitHomeScreen();

// Info screen shown before a manual deep sleep, then sleeps.
void deepSleepInfo();

#endif // __DEEPKIT_UI_H__
