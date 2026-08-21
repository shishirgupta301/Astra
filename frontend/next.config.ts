import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Emit a self-contained server bundle for Docker
  // (see infrastructure/frontend/Dockerfile)
  output: "standalone",
};

export default nextConfig;
