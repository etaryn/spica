// Her desktop window's bridge: the page says when the pointer is on her (so the window takes clicks there and lets
// every other click through), and hears the screen's new height when the screen changes. Nothing else is exposed.
// eslint-disable-next-line @typescript-eslint/no-require-imports -- a sandboxed preload runs as CommonJS only
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktop", {
  overHer: (on) => ipcRenderer.send("over-her", on),
  onScreen: (fn) => ipcRenderer.on("screen", (_event, height) => fn(height)),
});
