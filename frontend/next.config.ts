import type { NextConfig } from "next";

// Where the API lives (CSP must allow it). Defaults to the local API.
const api = new URL(process.env.NEXT_PUBLIC_API ?? "http://localhost:8000/api");
const apiOrigin = api.origin;
const wsOrigin = apiOrigin.replace(/^http/, "ws");

// Content-Security-Policy: scripts only from our own origin (+ the inline bootstrap Next.js needs), no framing, no plugins.
const csp = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  `img-src 'self' data: blob: ${apiOrigin}`,
  "font-src 'self' data:",
  `connect-src 'self' ${apiOrigin} ${wsOrigin}`,
  `media-src 'self' blob: ${apiOrigin}`,
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const nextConfig: NextConfig = {
  poweredByHeader: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "Content-Security-Policy", value: csp },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "no-referrer" },
        { key: "Permissions-Policy", value: "geolocation=(self), microphone=(self), camera=()" },
      ],
    }];
  },
};

export default nextConfig;
