import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Docker imajı için küçük, bağımsız çıktı.
  output: "standalone",
};

export default nextConfig;
