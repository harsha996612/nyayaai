import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Avoid selecting an unrelated package-lock.json from a parent Desktop folder.
  turbopack: {
    root: process.cwd(),
  },
};

export default nextConfig;
