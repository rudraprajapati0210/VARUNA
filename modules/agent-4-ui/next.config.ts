import type {NextConfig} from 'next'
const config:NextConfig={async rewrites(){return [
{source:'/api/v1/chat/:path*',destination:'http://127.0.0.1:18001/api/v1/chat/:path*'},
{source:'/api/v1/weather/:path*',destination:'http://127.0.0.1:18003/api/v1/weather/:path*'},
{source:'/api/v1/risk/:path*',destination:'http://127.0.0.1:18005/api/v1/risk/:path*'},
{source:'/api/v1/knowledge/:path*',destination:'http://127.0.0.1:18001/api/v1/knowledge/:path*'},
]}}
export default config
