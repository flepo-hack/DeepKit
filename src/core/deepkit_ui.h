#ifndef __DEEPKIT_UI_H__
#define __DEEPKIT_UI_H__

#include <globals.h>

// Boot screen: the supplied portrait logo for 3 s. Any key skips it.
void deepkitBootScreen();

// Nyx, the procedural 2.5D cat home screen, also opened by the Nyx tile.
// Idle (breathing, blinking, random lines), yarn-ball chase with bouncing
// physics, sleep, paw licking and a hiss drawn as a spray of dots, all with
// speech bubbles. M5 = throw the yarn, Side = next mood, hold either button =
// slide in the side category rail (M5 open, Side back, All apps = grid).
void deepkitCatMenu();

// Home screen at boot; the same Nyx scene, so boot and the Nyx tile match.
void deepkitHomeScreen();

// Info screen shown before a manual deep sleep, then sleeps.
void deepSleepInfo();

#endif // __DEEPKIT_UI_H__
