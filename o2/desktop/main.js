// Her on the desktop: a transparent, frameless window over the whole primary screen, above other windows and the
// taskbar, showing the live player in its desktop mode; her floor is the taskbar's top edge. Clicks pass through it except where she
// is drawn (the page says when the pointer is on her). A tray icon quits. Runs on this machine only, loading her
// git-ignored model: it is never packaged or shared.
//   npm run desktop             she lives on the desktop
//   npm run desktop -- --check  checks her, measures her frame rate, saves renders/desktop.png and quits
import { app, BrowserWindow, Tray, Menu, nativeImage, screen, ipcMain } from "electron";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { serve } from "../serve.js";
import { check } from "./check.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const config = JSON.parse(
  await readFile(join(HERE, "..", "player", "desktop.config.json"), "utf8"),
);
let win;
let tray;

// the window: the whole primary screen but desktop.gapTop pixels at its top; her floor is the work area's bottom (the
// taskbar's top edge), as a line inside it. Returns what the page needs to place her.
function place() {
  const display = screen.getPrimaryDisplay();
  const { x, y, width, height } = display.bounds;
  const top = y + config.gapTop;
  win.setBounds({ x, y: top, width, height: height - config.gapTop });
  const area = display.workArea;
  return { screenHeight: height, floorY: area.y + area.height - top };
}

// a small disc in her parka's palest blue, drawn here so the app carries no image file
function trayIcon() {
  const size = 16;
  const pixels = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const inside = Math.hypot(x - 7.5, y - 7.5) <= 7;
      pixels.set(inside ? [0xf4, 0xe8, 0xdc, 0xff] : [0, 0, 0, 0], (y * size + x) * 4); // BGRA
    }
  return nativeImage.createFromBitmap(pixels, { width: size, height: size });
}

app.whenReady().then(async () => {
  const server = await serve(0);
  win = new BrowserWindow({
    transparent: true,
    frame: false,
    resizable: false,
    movable: false,
    maximizable: false,
    skipTaskbar: true,
    hasShadow: false,
    show: false,
    backgroundColor: "#00000000",
    webPreferences: { preload: join(HERE, "preload.cjs"), backgroundThrottling: false },
  });
  const stage = place();
  win.setAlwaysOnTop(true, "pop-up-menu"); // above the taskbar: her legs hang over it when she sits
  win.setIgnoreMouseEvents(true, { forward: true });
  ipcMain.on("over-her", (_event, on) => win.setIgnoreMouseEvents(!on, { forward: true }));
  screen.on("display-metrics-changed", () => win.webContents.send("screen", place()));
  await win.loadURL(
    `http://127.0.0.1:${server.address().port}/player/index.html?live&desktop&screenH=${stage.screenHeight}&floorY=${stage.floorY}`,
  );
  win.showInactive();

  tray = new Tray(trayIcon());
  tray.setToolTip("Spica");
  tray.setContextMenu(Menu.buildFromTemplate([{ role: "quit" }]));

  if (process.argv.includes("--check")) app.exit(await check(win));
});
app.on("window-all-closed", () => app.quit());
