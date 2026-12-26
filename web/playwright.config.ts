import { defineConfig } from "@playwright/test";

/** Needs the API on port 8000 with the law loaded. The chat model is replaced by fixed replies. */
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  use: { baseURL: "http://127.0.0.1:3000", channel: process.env.BROWSER_CHANNEL },
  webServer: { command: "npm run start", url: "http://127.0.0.1:3000/ar", reuseExistingServer: true },
});
