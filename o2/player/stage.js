// Her desktop stage: where the camera looks and how far she may walk, so that she stands a set share of the screen
// tall with her soles on the window's bottom (the taskbar's top edge). Pure numbers, no scene; pixels are CSS pixels.
//   desktopStage({ screenHeight, width, height, tall, herHeight, edge })
//     -> { metresPerPx, height, centre: [x, y, z] (Blender metres), bounds: [minX, maxX] (metres) }
export function desktopStage({ screenHeight, width, height, tall, herHeight, edge }) {
  const metresPerPx = herHeight / (tall * screenHeight);
  const shown = height * metresPerPx;
  const half = Math.max(0, width / 2 - edge) * metresPerPx;
  return {
    metresPerPx,
    height: shown,
    centre: [0, 0, shown / 2],
    bounds: [half ? -half : 0, half],
  };
}
