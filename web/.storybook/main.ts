// Storybook for the shared UI components (T12). Uses the app's Vite config (Tailwind, React).
import type { StorybookConfig } from "@storybook/react-vite";

const config: StorybookConfig = {
  framework: "@storybook/react-vite",
  stories: ["../src/**/*.stories.@(ts|tsx)"],
  core: { disableTelemetry: true },
};

export default config;
