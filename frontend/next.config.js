/** @type {import('next').NextConfig} */
const nextConfig = {
  typescript: {
    ignoreBuildErrors: false,
  },
  experimental: {
    // Enable if needed for your components
  },
  // CORS and API configuration
  async headers() {
    return [
      {
        source: '/api/:path*',
        headers: [
          { key: 'Access-Control-Allow-Origin', value: '*' },
          { key: 'Access-Control-Allow-Methods', value: 'GET,OPTIONS,PATCH,DELETE,POST,PUT' },
          { key: 'Access-Control-Allow-Headers', value: 'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version' },
        ],
      },
    ]
  },
  // ✅ FIXED: Proxy ALL backend routes, not just /api/*
  async rewrites() {
    return [
      // Proxy all /api/* routes
      {
        source: '/api/:path*',
        destination: 'http://localhost:8000/api/:path*',
      },
      // ✅ ADD: Proxy /health route
      {
        source: '/health',
        destination: 'http://localhost:8000/health',
      },
      // ✅ ADD: Proxy /automation/* routes
      {
        source: '/automation/:path*',
        destination: 'http://localhost:8000/automation/:path*',
      },
      // ✅ ADD: Proxy /voice/* routes
      {
        source: '/voice/:path*',
        destination: 'http://localhost:8000/voice/:path*',
      },
      // ✅ ADD: Proxy /debug/* routes
      {
        source: '/debug/:path*',
        destination: 'http://localhost:8000/debug/:path*',
      },
      // ✅ ADD: Proxy /docs route (FastAPI docs)
      {
        source: '/docs',
        destination: 'http://localhost:8000/docs',
      },
    ]
  },
}

module.exports = nextConfig
