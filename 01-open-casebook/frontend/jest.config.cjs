module.exports = {
  preset: "ts-jest",
  testEnvironment: "jsdom",
  // Tests live in frontend/tests, separate from application code in frontend/src.
  roots: ["<rootDir>/tests"],
  testMatch: ["**/*.test.ts", "**/*.test.tsx"],
  setupFilesAfterEnv: ["<rootDir>/tests/setupTests.ts"],
  moduleNameMapper: {
    "\\.(css)$": "<rootDir>/tests/styleMock.cjs",
  },
};
