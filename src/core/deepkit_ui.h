#ifndef __DEEPKIT_UI_H__
#define __DEEPKIT_UI_H__

#include <globals.h>

// Full DeepKit boot sequence: blinking wordmark -> hissing ASCII cat -> logo card.
// Any key skips it.
void deepkitBootScreen();

// Nyx, the ASCII cat tamagotchi (play with hairball / sleep).
void deepkitCatMenu();

#endif // __DEEPKIT_UI_H__
