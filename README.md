# Voxel Explorer — Python 3D sandbox starter

This is an original block-building prototype using Panda3D. It is inspired by
voxel sandbox games, but it is not Minecraft and contains no Minecraft assets.

## Windows setup

Use Python 3.11 or 3.12. In Command Prompt, inside this folder:

```bat
py -m pip install --upgrade pip
py -m pip install panda3d
py game\main.py
```

If the window opens, test WASD, mouse look, Space, left/right click, 1–5 and E.

## Android mechanics included in source

- Large on-screen directional buttons.
- Jump, break, place and inventory buttons.
- Five block-selection buttons.
- A touch-first input path that can be extended with drag-look.

Important: this code is a desktop-tested starter architecture, not a guaranteed
Android-ready APK. Panda3D Android packaging depends on the Panda3D release,
Android SDK/NDK, Gradle and supported Python runtime. Touch events and display
scaling must be tested on the target device. Do not submit this prototype to
Google Play as a finished game.

## Android build path

1. Install Android Studio and its SDK tools.
2. Follow the official Panda3D Android deployment guide for the exact
   Panda3D version you use:
   https://docs.panda3d.org/1.10/python/deployment/android
3. Use a supported Linux build environment (often Ubuntu/WSL2) if the selected
   Panda3D Android toolchain requires it.
4. Build a debug APK and install it on your phone.
5. Test touch controls, orientation, performance, pause/resume and save data.
6. Configure app ID, icon, version, privacy/data declarations and signing.
7. Build a signed Android App Bundle (AAB) for Play Console.

## Current prototype limitations

- Procedural colored cube geometry, no texture atlas yet.
- Small generated terrain and trees.
- Approximate ray picking and simple floor collision.
- Touch movement uses large tap-to-step buttons; continuous joystick and
  swipe-look should be implemented and tested on device.
- No persistent world save, crafting, mobs, multiplayer, audio or chunk mesh
  optimization yet.
