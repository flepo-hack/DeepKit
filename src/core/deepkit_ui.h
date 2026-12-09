#ifndef __DEEPKIT_UI_H__
#define __DEEPKIT_UI_H__

#include <globals.h>

// Boot screen: the v5 boot Nyx glyph (black cat, white eyes/red pupils, white outline) sits
// above the DeepKit wordmark, which types itself in; a progress bar fills.
// Any key skips it.
void deepkitBootScreen();

// Nyx home screen, also opened by the Nyx tile. The same v5 boot Nyx glyph is
// the whole scene, with the small "DeepKit / S3" wordmark underneath. M5 (short or
// long) opens the category rail; Side leaves the home screen and returns to
// the normal main menu. The configured idle timeout still enters real deep
// sleep, so the scene never keeps the stick awake.
void deepkitCatMenu();

// Home screen at boot; the same cat, so boot and the Nyx tile match.
void deepkitHomeScreen();

// Info screen shown before a manual deep sleep, then sleeps.
void deepSleepInfo();

#endif // __DEEPKIT_UI_H__
