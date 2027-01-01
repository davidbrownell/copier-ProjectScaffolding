import { defineConfig } from "vite-plus";

export default defineConfig({
  staged: {
    "*": "vp check --fix",
  },
  // Oxfmt options (Prettier-compatible); defaults are used when empty
  fmt: {},
  lint: {
    options: {
      typeAware: true,
      typeCheck: true,
    },
  },
  test: {
    coverage: {
      enabled: true,
      include: ["src/**/*.ts"],
      reporter: ["text", "html"],
      thresholds: {
        branches: 95,
        functions: 95,
        lines: 95,
        statements: 95,
      },
    },
  },
  pack: {
    dts: {
      generator: "tsrs",
    },
    exports: true,
    // Validates the published shape of the package (exports, types, and module format)
    publint: true,
    attw: {
      profile: "esm-only",
    },
  },
});
