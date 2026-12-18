# Vendored browser flashing library

- `esptool-js-0.5.4.js` - the esptool-js 0.5.4 browser bundle from
  <https://unpkg.com/esptool-js@0.5.4/bundle.js> (source:
  <https://github.com/espressif/esptool-js>), Apache-2.0; see
  `esptool-js-LICENSE.txt`. The bundle also contains pako 2.1.0 (MIT AND Zlib).
- Keeping the bundle in the repository means the flasher does not load code
  from a third-party CDN at flash time and works offline on `localhost`.
