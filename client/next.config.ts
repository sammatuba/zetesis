import remarkGfm from 'remark-gfm'
import createMDX from '@next/mdx'

/** @type {import('next').NextConfig} */
const nextConfig = {
    // Configure `pageExtensions` to include markdown and MDX files
    pageExtensions: ['js', 'jsx', 'md', 'mdx', 'ts', 'tsx'],
    // Enable source maps in production for error tracking
    productionBrowserSourceMaps: true,
    // Transpile packages that import CSS from node_modules
    transpilePackages: ['react-pdf-highlighter-extended', 'pdfjs-dist'],
    // Add image remote patterns configuration
    images: {
        remotePatterns: [
            {
                protocol: 'https' as const,
                hostname: 'lh3.googleusercontent.com',
                port: '',
                pathname: '/**',
            }
        ],
    },
    // Pages of the original project that this fork removed. A saved link lands on
    // a page that exists.
    async redirects() {
        return [
            { source: '/home', destination: '/login', permanent: false },
            { source: '/pricing', destination: '/', permanent: false },
            { source: '/subscribed', destination: '/', permanent: false },
            { source: '/about', destination: '/', permanent: false },
            { source: '/blog', destination: '/', permanent: false },
            { source: '/blog/:path*', destination: '/', permanent: false },
            { source: '/tos', destination: '/login', permanent: false },
            { source: '/privacy', destination: '/login', permanent: false },
        ]
    },
}

const withMDX = createMDX({
    // Add markdown plugins here, as desired
    options: {
        remarkPlugins: [remarkGfm],
    }
})

// Merge MDX config with Next.js config
export default withMDX(nextConfig)
