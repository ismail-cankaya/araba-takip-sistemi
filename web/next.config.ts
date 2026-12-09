import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Docker imajı için küçük, bağımsız çıktı.
  output: "standalone",
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"] },
    },
  },
};

export default nextConfig;
