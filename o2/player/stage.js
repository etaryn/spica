// Her desktop stage: where the camera looks and how far she may walk, so that she stands a set share of the screen
// tall with her soles on her floor line (the taskbar's top edge). Pure numbers, no scene; pixels are CSS pixels.
//   desktopStage({ screenHeight, width, height, floorY, tall, herHeight, edge })
//     floorY: her floor line's pixels from the window's top (the window's bottom unless given)
//     -> { metresPerPx, height, centre: [x, y, z] (Blender metres), bounds: [minX, maxX] (metres) }
export function desktopStage({
  screenHeight,
  width,
  height,
  floorY = height,
  tall,
  herHeight,
  edge,
}) {
  const metresPerPx = herHeight / (tall * screenHeight);
  const shown = height * metresPerPx;
  const half = Math.max(0, width / 2 - edge) * metresPerPx;
  // the window's top is floorY above her floor, so its middle is that less half its height
  const centre = [0, 0, floorY * metresPerPx - shown / 2];
  return { metresPerPx, height: shown, centre, bounds: [half ? -half : 0, half] };
}
