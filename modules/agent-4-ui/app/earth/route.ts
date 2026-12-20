import {createReadStream,existsSync} from 'node:fs'
import {join} from 'node:path'
import {Readable} from 'node:stream'
export const runtime='nodejs'
export const dynamic='force-dynamic'
export function GET(request:Request){
 const file=join(process.cwd(),'../agent-2-earth/varuna-earth.html')
 if(!existsSync(file))return Response.redirect(new URL('/earth-fallback',request.url),307)
 const stream=createReadStream(file)
 return new Response(Readable.toWeb(stream) as ReadableStream,{headers:{'Content-Type':'text/html; charset=utf-8'}})
}
