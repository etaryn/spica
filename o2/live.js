// Serves the player for watching her live in a browser: she wanders on a blank stage, a click walks her there, arrows
// walk her, L looks up, Space stops her. `npm run live` prints the page's address; add &stats for her frame time.
import { serve } from "./serve.js";

const PORT = +(process.env.PORT || 5180);
const server = await serve(PORT);
console.log(`Spica live: http://127.0.0.1:${server.address().port}/player/index.html?live`);
