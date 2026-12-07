#ifndef __DEEPKIT_UI_H__
#define __DEEPKIT_UI_H__

#include <globals.h>

// Boot screen: the DeepKit wordmark types itself in, the cat mark pulses and a
// progress bar fills. Any key skips it.
void deepkitBootScreen();

// Nyx, the hacker cat home screen, also opened by the Nyx tile.
// She types on a laptop, the terminal scrolls real-looking commands and the
// scene reacts to the buttons: M5 = hack burst, Side = pet, hold either =
// category rail. After 15 s without a key she curls up; the configured idle
// timeout still enters real deep sleep.
void deepkitCatMenu();

// Home screen at boot; the same scene, so boot and the Nyx tile match.
void deepkitHomeScreen();

// Info screen shown before a manual deep sleep, then sleeps.
void deepSleepInfo();

#endif // __DEEPKIT_UI_H__
